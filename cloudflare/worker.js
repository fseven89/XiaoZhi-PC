/**
 * XiaoZhi-PC — Cloudflare Worker «СБГЭ-сторож»
 * Версия 2 (2026-12-04).
 *
 * Что изменилось против v1:
 *  1) Секрет больше не зашит в код — читается из переменной окружения SBGE_TOKEN.
 *  2) Исправлен URL ntfy: было `https://ntfy.sh{NTFY_TOPIC}` (без «/» и без ${}),
 *     из-за чего тревоги не уходили вообще. Стало `https://ntfy.sh/${topic}`.
 *  3) Операции с KV обёрнуты в try/catch: пульс не должен падать из-за KV.
 *  4) Добавлен диагностический GET /sbge-status (только с токеном).
 *
 * Маршруты:
 *   POST/GET /sbge-heartbeat — пульс от bridge_watchdog.py, заголовок X-SBGE-Token
 *   GET      /sbge-status    — состояние: status, last_ping, возраст пульса
 *   прочее                   — прокси в api.telegram.org (Bot API)
 *
 * Обязательно:
 *   Settings → Variables and Secrets → Secret «SBGE_TOKEN» = значение CLOUD_HEARTBEAT_SECRET из .env
 *   Triggers → Cron `*​/1 * * * *`
 */

const NTFY_TOPIC = "johnny_pc_felq98sbdnmp";
const TIMEOUT_MS = 300000; // 5 минут без пульса = тревога (терпим к сбоям Worker'а)
const RECOVERY_MIN_ONLINE_MS = 300000; // «ВОССТАНОВЛЕН» слать только если ONLINE держался >= 5 мин

async function sendNtfy(title, msg, priority = "high", tags = "rotating_light") {
  const url =
    `https://ntfy.sh/${encodeURIComponent(NTFY_TOPIC)}` +
    `?title=${encodeURIComponent(title)}&priority=${priority}&tags=${tags}`;
  try {
    const r = await fetch(url, { method: "POST", body: msg });
    if (!r.ok) console.error("ntfy: HTTP", r.status, await r.text());
    return r.ok;
  } catch (e) {
    console.error("ntfy fetch failed:", e && e.message);
    return false;
  }
}

async function kvGet(env, key) {
  try {
    return await env.SBGE_KV.get(key);
  } catch (e) {
    console.error("KV get failed:", key, e && e.message);
    return null;
  }
}

async function kvPut(env, key, value) {
  try {
    await env.SBGE_KV.put(key, value);
    return true;
  } catch (e) {
    console.error("KV put failed:", key, e && e.message);
    return false;
  }
}

function json(obj, status = 200) {
  return new Response(JSON.stringify(obj, null, 2), {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const expected = (env.SBGE_TOKEN || "").trim();

    // --- Пульс от домашнего узла ---
    if (url.pathname === "/sbge-heartbeat") {
      if (!expected) {
        console.error("SBGE_TOKEN не задан в настройках Worker");
        return new Response("SBGE_TOKEN not configured", { status: 503 });
      }
      if (request.headers.get("X-SBGE-Token") !== expected) {
        return new Response("Forbidden", { status: 403 });
      }

      const prevStatus = await kvGet(env, "status");
      const prevOnlineSince = await kvGet(env, "online_since");
      const now = Date.now();
      const kvOk = await kvPut(env, "last_ping", now.toString());

      // Гистерезис: «ВОССТАНОВЛЕН» только если предыдущий ONLINE длился >= RECOVERY_MIN_ONLINE_MS
      if (prevStatus === "OFFLINE") {
        const onlineMs = prevOnlineSince ? now - parseInt(prevOnlineSince, 10) : 0;
        if (onlineMs >= RECOVERY_MIN_ONLINE_MS) {
          await sendNtfy(
            "XiaoZhi СБГЭ: ВВОД ВОССТАНОВЛЕН",
            `Домашний узел XiaoZhi-PC снова в сети (ONLINE держался ${Math.round(onlineMs / 60000)} мин).`,
            "default",
            "white_check_mark"
          );
        }
      }

      // Фиксируем время начала ONLINE-сессии (для гистерезиса)
      if (prevStatus !== "ONLINE") {
        await kvPut(env, "online_since", now.toString());
      }
      await kvPut(env, "status", "ONLINE");

      return new Response(kvOk ? "HEARTBEAT_OK" : "HEARTBEAT_OK_KV_FAILED", { status: 200 });
    }

    // --- Диагностика (только с токеном) ---
    if (url.pathname === "/sbge-status") {
      if (!expected || request.headers.get("X-SBGE-Token") !== expected) {
        return new Response("Forbidden", { status: 403 });
      }
      const lastPing = await kvGet(env, "last_ping");
      const status = await kvGet(env, "status");
      const ageMs = lastPing ? Date.now() - parseInt(lastPing, 10) : null;
      return json({
        status: status || "UNKNOWN",
        last_ping_ms: lastPing ? parseInt(lastPing, 10) : null,
        last_ping_iso: lastPing ? new Date(parseInt(lastPing, 10)).toISOString() : null,
        age_ms: ageMs,
        age_min: ageMs === null ? null : Math.round(ageMs / 60000),
      });
    }

    // --- Всё остальное: прокси в Telegram Bot API ---
    url.hostname = "api.telegram.org";
    return fetch(new Request(url, request));
  },

  // Cron: раз в минуту проверяем свежесть пульса
  async scheduled(event, env) {
    const lastPingStr = await kvGet(env, "last_ping");
    if (!lastPingStr) return;

    const diffMs = Date.now() - parseInt(lastPingStr, 10);
    const curStatus = await kvGet(env, "status");

    if (diffMs > TIMEOUT_MS && curStatus !== "OFFLINE") {
      await kvPut(env, "status", "OFFLINE");
      const mins = Math.round(diffMs / 60000);
      await sendNtfy(
        "АВР СБГЭ: ПОТЕРЯ ПУЛЬСА ДОМАШНЕГО ПК!",
        `Домашний ноутбук XiaoZhi-PC не отвечает уже ${mins} мин. Проверь свет, Wi-Fi или статус системы.`
      );
    }
  },
};
