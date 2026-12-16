// Netlify Function v2 — прозрачный прокси в Telegram Bot API.
// Зачем: *.workers.dev блокируется по SNI в домашней сети, а *.netlify.app — нет.
// Безопасность: пропускаются только пути /bot<token>/<method> и /file/bot<token>/<path> (не открытый прокси).
import { getStore } from "@netlify/blobs";
import { runCheck } from "./check.mjs";

export const config = { path: "/*" };

const TELEGRAM = "https://api.telegram.org";
const STRIP = new Set(["host", "connection", "content-length", "accept-encoding"]);
const STORE = "johnny";

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj, null, 2) + "\n", {
    status,
    headers: { "content-type": "application/json; charset=utf-8" },
  });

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

  // --- P3.29: приём файлов из Telegram. Файл качает САМ сервер и кладёт в Blobs,
  // клиент забирает готовое (потоковая отдача через функцию подвисала на фото).
  if (url.pathname.replace(/\/+$/, "").startsWith("/tgfile")) {
    const token = (url.searchParams.get("k") || req.headers.get("x-heartbeat-token") || "").trim();
    const expect = (process.env.HEARTBEAT_TOKEN || "").trim();
    if (!expect || token !== expect) return new Response("токен не принят\n", { status: 403 });
    const store = getStore(STORE);

    // /tgfile/<key> — отдать ранее сохранённый файл
    const keyInPath = url.pathname.replace(/^\/tgfile\/?/, "");
    if (keyInPath) {
      const data = await store.getWithMetadata(decodeURIComponent(keyInPath), { type: "arrayBuffer" });
      if (!data) return new Response("нет такого файла\n", { status: 404 });
      const mime = (data.metadata && data.metadata.mime) || "application/octet-stream";
      return new Response(data.data, { headers: { "content-type": mime } });
    }

    // /tgfile?file_id=... — скачать из Telegram и сохранить в Blobs
    const fileId = (url.searchParams.get("file_id") || "").trim();
    const bot = (process.env.TG_BOT_TOKEN || "").trim();
    if (!fileId || !bot) return json({ ok: false, error: "нужны file_id и TG_BOT_TOKEN" }, 400);
    const t0 = Date.now();
    try {
      const rInfo = await fetch(
        `${TELEGRAM}/bot${bot}/getFile?file_id=${encodeURIComponent(fileId)}`,
        { signal: AbortSignal.timeout(20000) }
      );
      const info = await rInfo.json();
      if (!info.ok) return json({ ok: false, step: "getFile", info, ms: Date.now() - t0 }, 502);
      const fp = info.result.file_path;
      const declared = info.result.file_size || 0;
      const rBin = await fetch(`${TELEGRAM}/file/bot${bot}/${fp}`, { signal: AbortSignal.timeout(45000) });
      if (!rBin.ok) return json({ ok: false, step: "download", status: rBin.status, ms: Date.now() - t0 }, 502);
      const buf = Buffer.from(await rBin.arrayBuffer());
      const key = `files/${Date.now()}_${String(fp).split("/").pop()}`;
      const mime = rBin.headers.get("content-type") || "application/octet-stream";
      const name = String(fp).split("/").pop() || "file.bin";
      await store.set(key, buf, { metadata: { mime, telegram_path: fp, declared } });

      // Перекладываем в ntfy: из домашней сети *.netlify.app не тянет потоки больше
      // ~десятков КБ (замер 16.12.2026), а ntfy отдаёт и мегабайты. Слушатель заберёт
      // вложение из своего ntfy-потока автоматически.
      let ntfyUrl = "";
      let ntfyStatus = null;
      const ntfyTopic = (process.env.NTFY_TOPIC || "").trim();
      if (ntfyTopic) {
        const up = await fetch(`https://ntfy.sh/${ntfyTopic}_in`, {
          method: "PUT",
          headers: { Filename: name, "Content-Type": mime },
          body: buf,
          signal: AbortSignal.timeout(30000),
        }).catch(() => ({ ok: false, status: 0 }));
        ntfyStatus = up.status;
        if (up.ok) {
          try {
            const j = await up.json();
            ntfyUrl = (j.attachment && j.attachment.url) || "";
          } catch {
            ntfyUrl = "";
          }
        }
      }
      return json({
        ok: true,
        key,
        size: buf.length,
        declared,
        ms: Date.now() - t0,
        telegram_path: fp,
        ntfy_status: ntfyStatus,
        ntfy_url: ntfyUrl,
      });
    } catch (e) {
      return json({ ok: false, step: "exception", error: String(e), ms: Date.now() - t0 }, 504);
    }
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
