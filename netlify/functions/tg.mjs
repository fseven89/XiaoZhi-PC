// Netlify Function v2 — прозрачный прокси в Telegram Bot API.
// Зачем: *.workers.dev блокируется по SNI в домашней сети, а *.netlify.app — нет.
// Безопасность: пропускаются только пути /bot<token>/<method> и /file/bot<token>/<path> (не открытый прокси).
import { getStore } from "@netlify/blobs";
import { runCheck } from "./check.mjs";

export const config = { path: "/*" };

const TELEGRAM = "https://api.telegram.org";
const STRIP = new Set(["host", "connection", "content-length", "accept-encoding"]);
const STORE = "johnny";

export default async (req) => {
  const url = new URL(req.url);

  // --- P3.27: пульс «дом жив». POST/GET /beat?k=<HEARTBEAT_TOKEN> ---
  if (url.pathname.replace(/\/+$/, "") === "/beat") {
    const token = (url.searchParams.get("k") || req.headers.get("x-heartbeat-token") || "").trim();
    const expect = (process.env.HEARTBEAT_TOKEN || "").trim();
    if (!expect) return new Response("HEARTBEAT_TOKEN не задан на релее\n", { status: 503 });
    if (token !== expect) return new Response("токен не принят\n", { status: 403 });
    const store = getStore(STORE);

    // ?check=1 — прогнать сторож вручную (для проверки), ?alarm=1 — отправить тревогу принудительно
    if (url.searchParams.get("check") === "1") {
      const res = await runCheck({ force: url.searchParams.get("alarm") === "1" });
      return new Response(JSON.stringify(res, null, 2) + "\n",
        { headers: { "content-type": "application/json; charset=utf-8" } });
    }

    // ?show=1 — чтение состояния (для проверки и будущей статус-страницы P3.28)
    if (url.searchParams.get("show") === "1") {
      const beat = await store.get("last_beat", { type: "json" });
      const state = (await store.get("alert_state", { type: "json" })) || {};
      const ageMin = beat && beat.ts ? Math.round((Date.now() - beat.ts) / 60000) : null;
      return new Response(
        JSON.stringify({ ok: true, age_min: ageMin, last_beat: beat, alert_state: state }, null, 2) + "\n",
        { headers: { "content-type": "application/json; charset=utf-8" } }
      );
    }

    await store.setJSON("last_beat", {
      ts: Date.now(),
      at: new Date().toISOString(),
      ip: req.headers.get("x-nf-client-connection-ip") || "",
      note: (url.searchParams.get("note") || "").slice(0, 200),
    });
    return new Response("ok\n");
  }

  // Входящие файлы (фото/документы): api.telegram.org/file/bot<token>/<path>
  const allowed = url.pathname.startsWith("/bot") || url.pathname.startsWith("/file/bot");
  if (!allowed) {
    return new Response("Johnny TG relay: используйте /bot<token>/<method> или /file/bot<token>/<path>\n", {
      status: 404,
    });
  }

  const target = new URL(url.pathname + url.search, TELEGRAM);
  const headers = new Headers();
  for (const [k, v] of req.headers) {
    if (!STRIP.has(k.toLowerCase())) headers.set(k, v);
  }

  const init = { method: req.method, headers };
  if (req.method !== "GET" && req.method !== "HEAD") {
    init.body = Buffer.from(await req.arrayBuffer());
  }

  const r = await fetch(target, { ...init, signal: AbortSignal.timeout(30000) }).catch(
    (e) => new Response(`relay: upstream error: ${String(e)}\n`, { status: 504 })
  );

  // Тело буферизуем целиком: потоковая отдача файлов подвисала (фото ~130 КБ — клиент получал
  // ReadTimeout с port=443). Лимит ответа функции ~6 МБ — для больших файлов нужен P3.29 (через Blobs).
  const body = await r.arrayBuffer();
  const outHeaders = new Headers(r.headers);
  outHeaders.delete("content-encoding"); // тело уже распаковано fetch'ем
  outHeaders.delete("content-length");   // длина пересчитается по буферу
  outHeaders.delete("transfer-encoding");
  return new Response(body, { status: r.status, headers: outHeaders });
};
