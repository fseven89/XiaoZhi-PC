// Netlify Function v2 — прозрачный прокси в Telegram Bot API.
// Зачем: *.workers.dev блокируется по SNI в домашней сети, а *.netlify.app — нет.
// Безопасность: пропускаются только пути /bot<token>/<method> (не открытый прокси).
export const config = { path: "/*" };

const TELEGRAM = "https://api.telegram.org";
const STRIP = new Set(["host", "connection", "content-length", "accept-encoding"]);

export default async (req) => {
  const url = new URL(req.url);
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
