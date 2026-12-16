# Netlify-релей для Telegram (обход блокировки `*.workers.dev`)

> Статус: 🟡 готово к деплою · Обновлено: 2026-12-15

**Зачем.** Домашняя сеть блокирует `*.workers.dev` по SNI (Telegram-прокси в Cloudflare Worker
мёртв), а `api.telegram.org` заблокирован по IP. Домен `*.netlify.app` из дома **доступен** —
значит бесплатный Netlify Function возвращает Telegram Bot API в работу.

**Что делает** `functions/tg.mjs`: прозрачный прокси на `https://api.telegram.org` только для
путей `/bot<token>/<method>` и `/file/bot<token>/<path>` (скачивание присланных файлов/фото) — не открытый прокси.

## Деплой (5 минут, аккаунт Netlify — бесплатный)

```powershell
cd C:\XiaoZhi-PC\netlify
npm i -g netlify-cli          # один раз
netlify login                 # откроет браузер
netlify deploy --prod --dir . # создаст сайт, вернёт URL вида https://<случайное-имя>.netlify.app
```

## Подключение к контуру

1. В `.env` заменить:
   ```
   TELEGRAM_API_BASE=https://<случайное-имя>.netlify.app
   ```
2. Перезапустить контур (`sync_johnny.ps1` от админа).
3. Проверка (должен вернуть `"ok":true` и данные бота):
   ```powershell
   $t = (Get-Content .env | Select-String '^TELEGRAM_BOT_TOKEN=').Line.Split('=',2)[1]
   Invoke-WebRequest "https://<имя>.netlify.app/bot$t/getMe" -UseBasicParsing | Select-Object -Expand Content
   ```

## Почему не Cloudflare

- `workers.dev` и `*.pages.dev` — заблокированы по SNI.
- Custom Domain на воркере решил бы проблему, но нужен свой домен (платно) — Netlify бесплатен.

## Ограничения

- Держать канал жив (polling `getUpdates`) на free-tier можно: лимит 125k вызовов/мес.
- При смене бота токен не меняется — релей токен-агностичен (путь `/bot<token>/...`).

## Пульс «дом жив» (P3.27)

Тот же релей стал сторожем: ноут шлёт пульс, **Netlify проверяет его по расписанию и сам пишет в Telegram** —
значит тревога сработает, даже если ноут выключен, интернет дома упал или сторож мёртв.

| Кусок | Что делает |
|---|---|
| `functions/tg.mjs` → `/bot…` | прокси в Bot API (`getMe`, `sendMessage`, `getUpdates`, …) |
| `functions/tg.mjs` → `/file/bot…` | скачивание входящих файлов напрямую. **16.12: путь работает, но из домашней сети потоки больше ~десятков КБ не проходят** (см. ниже) |
| `functions/tg.mjs` → `/tgfile?file_id=…` | **рабочий приём файлов:** релей сам качает файл у Telegram и **перекладывает его в ntfy** (`NTFY_TOPIC`), клиент забирает из ntfy-потока; `?show=1`-аналога нет, ответ — JSON с размером и `ntfy_url` |
| `functions/tg.mjs` → `/beat` | принимает `POST/GET /beat?k=<HEARTBEAT_TOKEN>` (или заголовок `X-Heartbeat-Token`), пишет пульс в Netlify Blobs (`last_beat`); `?show=1` — чтение состояния, `?check=1[&alarm=1]` — ручной прогон сторожа |
| `functions/check.mjs` | по расписанию `*/5 * * * *` читает пульс: молчание > `STALE_MIN` (15 мин) → тревога в Telegram (не чаще `ALERT_EVERY_MIN` = 60 мин); пульс вернулся → «🟢 снова на связи» |

Переменные сайта (задаются скриптом `tools\netlify_set_env.ps1` из `.env`):
`HEARTBEAT_TOKEN`, `TG_BOT_TOKEN`, `TG_CHAT_ID`, `STALE_MIN`, `ALERT_EVERY_MIN`.

Со стороны ПК: в `.env` → `CLOUD_HEARTBEAT_URL=https://<сайт>.netlify.app/beat` (если не задан — старый путь
`CLOUD_VPS_URL/sbge-heartbeat`, который сейчас мёртв). Смысл `CLOUD_HEARTBEAT_SECRET` — общий токен пульса.

> **Сетевой замер 16.12.2026 (важно):** из домашней сети `*.netlify.app` **не пропускает потоки больше ~десятков КБ** —
> POST 32 КБ → нет ответа (19 с), POST 200 КБ → обрыв на 65 343 байт, GET фото 129 КБ → виснет
> (в Python — ошибка с `port=443`); при этом запросы до функции Netlify вообще не доходят (у них лимит 6 МБ).
> `ntfy.sh` и `api.proxyapi.ru` по 200 КБ–1,1 МБ проходят за 2–3 с. Поэтому: **релей — только мелкие JSON**,
> **файлы — через ntfy**. Квоты ntfy.sh: 15 МБ/вложение, 100 МБ/посетитель, ~250 сообщений/день; Bot API — 20 МБ.

> Настройка расписания: в коде `export const config = { schedule: "@every 5m" }`. Так рекомендует Netlify;
> альтернатива — `[functions."check"] schedule = "@every 5m"` в `netlify.toml`. Минимальный шаг — 1 минута,
> лимит выполнения — 30 с, расписания работают только на опубликованных деплоях.
