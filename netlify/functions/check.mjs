// P3.27: сторожевая функция «дом жив» — работает на стороне Netlify по расписанию,
// поэтому срабатывает даже если ноут выключен, интернет дома упал или сторож мёртв.
//
// Логика: читает пульс (blob last_beat, пишет /beat в tg.mjs).
//   молчание > STALE_MIN      -> тревога в Telegram (не чаще ALERT_EVERY_MIN)
//   пульс вернулся            -> сообщение «снова на связи»
//
// Переменные окружения сайта: HEARTBEAT_TOKEN, TG_BOT_TOKEN, TG_CHAT_ID,
//   опционально STALE_MIN (по умолчанию 15), ALERT_EVERY_MIN (60).
import { getStore } from "@netlify/blobs";

export const config = { schedule: "@every 5m" };

const STALE_MIN = Number(process.env.STALE_MIN || 15);
const ALERT_EVERY_MIN = Number(process.env.ALERT_EVERY_MIN || 60);
const TG = "https://api.telegram.org";

async function sendTelegram(text) {
  const token = (process.env.TG_BOT_TOKEN || "").trim();
  const chat = (process.env.TG_CHAT_ID || "").trim();
  if (!token || !chat) {
    console.log("check: TG_BOT_TOKEN/TG_CHAT_ID не заданы — тревога не отправлена");
    return false;
  }
  try {
    const r = await fetch(`${TG}/bot${token}/sendMessage`, {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text, disable_web_page_preview: true }),
    });
    console.log("check: telegram", r.status);
    return r.ok;
  } catch (e) {
    console.log("check: telegram error", String(e));
    return false;
  }
}

export default async () => {
  const store = getStore("johnny");
  const beat = await store.get("last_beat", { type: "json" });
  const state = (await store.get("alert_state", { type: "json" })) || {};
  const now = Date.now();
  const ageMin = beat && beat.ts ? (now - beat.ts) / 60000 : Infinity;

  if (ageMin > STALE_MIN) {
    const last = state.alerted_at || 0;
    if (now - last > ALERT_EVERY_MIN * 60000) {
      const text = Number.isFinite(ageMin)
        ? `🔴 Джонни молчит ${Math.round(ageMin)} мин (порог ${STALE_MIN}). Проверь ноут, интернет и питание.`
        : "🔴 Пульс Джонни не приходил ни разу. Проверь: запущен ли сторож и задан ли CLOUD_HEARTBEAT_URL.";
      if (await sendTelegram(text)) {
        await store.setJSON("alert_state", { ...state, alerted_at: now });
      }
    }
    return;
  }

  if (state.alerted_at) {
    const silence = Math.round((now - state.alerted_at) / 60000);
    if (await sendTelegram(`🟢 Джонни снова на связи (молчал ~${silence} мин).`)) {
      await store.setJSON("alert_state", { ...state, alerted_at: 0 });
    }
  }
};
