// Netlify Function v2 — прозрачный прокси в Telegram Bot API.
// Зачем: *.workers.dev блокируется по SNI в домашней сети, а *.netlify.app — нет.
// Безопасность: пропускаются только пути /bot<token>/<method> (не открытый прокси).
import { getStore } from "@netlify/blobs";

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
    await getStore(STORE).setJSON("last_beat", {
      ts: Date.now(),
      at: new Date().toISOString(),
      ip: req.headers.get("x-nf-client-connection-ip") || "",
      note: (url.searchParams.get("note") || "").slice(0, 200),
    });
    return new Response("ok\n");
  }

  if (!url.pathname.startsWith("/bot")) {
    return new Response("Johnny TG relay: используйте /bot<token>/<method>\n", { status: 404 });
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

  const r = await fetch(target, init);
  return new Response(r.body, { status: r.status, headers: r.headers });
};
