// P3.27: сторожевая функция «дом жив» — работает на стороне Netlify по расписанию,
// поэтому срабатывает даже если ноут выключен, интернет дома упал или сторож мёртв.
//
// Логика: читает пульс (blob last_beat, пишет /beat в tg.mjs).
//   молчание > STALE_MIN      -> тревога в Telegram (не чаще ALERT_EVERY_MIN)
//   пульс вернулся            -> сообщение «снова на связи»
//   force (ручной прогон)     -> тревога отправляется без проверки порога (для проверки канала)
//
// Ручной прогон: /beat?k=<HEARTBEAT_TOKEN>&check=1[&alarm=1]
// Ответ содержит диагностику отправки (env, статус Telegram) — чтобы сбой было видно сразу.
//
// Переменные окружения сайта: HEARTBEAT_TOKEN, TG_BOT_TOKEN, TG_CHAT_ID,
//   опционально STALE_MIN (по умолчанию 15), ALERT_EVERY_MIN (60).
import { getStore } from "@netlify/blobs";

// Классический cron (5 полей) — поддерживается гарантированно; UTC.
export const config = { schedule: "*/5 * * * *" };

const STALE_MIN = Number(process.env.STALE_MIN || 15);
const ALERT_EVERY_MIN = Number(process.env.ALERT_EVERY_MIN || 60);
const TG = "https://api.telegram.org";

function envInfo() {
  const token = (process.env.TG_BOT_TOKEN || "").trim();
  const chat = (process.env.TG_CHAT_ID || "").trim();
  return { has_token: !!token, token_len: token.length, has_chat: !!chat, chat_len: chat.length };
}

async function sendTelegram(text) {
  const token = (process.env.TG_BOT_TOKEN || "").trim();
  const chat = (process.env.TG_CHAT_ID || "").trim();
  if (!token || !chat) {
    console.log("check: TG_BOT_TOKEN/TG_CHAT_ID не заданы");
    return { ok: false, error: "env_missing", env: envInfo() };
  }
  try {
    const r = await fetch(`${TG}/bot${token}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }),
    });
    const body = (await r.text()).slice(0, 300);
    console.log("check: telegram", r.status, body);
    return { ok: r.ok, status: r.status, body };
  } catch (e) {
    console.log("check: telegram error", String(e));
    return { ok: false, error: String(e) };
  }
}

export async function runCheck({ force = false } = {}) {
  const store = getStore("johnny");
  const beat = await store.get("last_beat", { type: "json" });
  const state = (await store.get("alert_state", { type: "json" })) || {};
  const now = Date.now();
  const ageMin = beat && beat.ts ? (now - beat.ts) / 60000 : Infinity;
  const stale = force || ageMin > STALE_MIN;

  const out = {
    age_min: Number.isFinite(ageMin) ? Math.round(ageMin) : null,
    stale_min: STALE_MIN,
    stale,
    force,
    sent: false,
  };

  if (stale) {
    const last = state.alerted_at || 0;
    if (force || now - last > ALERT_EVERY_MIN * 60000) {
      const text = Number.isFinite(ageMin)
        ? `🔴 Джонни молчит ${Math.round(ageMin)} мин (порог ${STALE_MIN}). Проверь ноут, интернет и питание.`
        : "🔴 Пульс Джонни не приходил ни разу. Проверь: запущен ли сторож и задан ли CLOUD_HEARTBEAT_URL.";
      const tg = await sendTelegram(text);
      out.tg = tg;
      out.sent = tg.ok === true;
      if (out.sent) await store.setJSON("alert_state", { ...state, alerted_at: now });
    } else {
      out.skipped = "throttle";
      out.tg = envInfo();
    }
    return out;
  }

  if (state.alerted_at) {
    const silence = Math.round((now - state.alerted_at) / 60000);
    const tg = await sendTelegram(`🟢 Джонни снова на связи (молчал ~${silence} мин).`);
    out.tg = tg;
    out.sent = tg.ok === true;
    if (out.sent) await store.setJSON("alert_state", { ...state, alerted_at: 0 });
    return out;
  }

  out.tg = envInfo();
  return out;
}

export default async () => {
  const res = await runCheck();
  console.log("check:", JSON.stringify(res));
};
