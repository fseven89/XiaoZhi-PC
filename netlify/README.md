# Netlify-релей для Telegram (обход блокировки `*.workers.dev`)

> Статус: 🟡 готово к деплою · Обновлено: 2026-12-15

**Зачем.** Домашняя сеть блокирует `*.workers.dev` по SNI (Telegram-прокси в Cloudflare Worker
мёртв), а `api.telegram.org` заблокирован по IP. Домен `*.netlify.app` из дома **доступен** —
значит бесплатный Netlify Function возвращает Telegram Bot API в работу.

**Что делает** `functions/tg.mjs`: прозрачный прокси на `https://api.telegram.org` только для
путей `/bot<token>/<method>` (не открытый прокси).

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
- Пульс СБГЭ (`/sbge-heartbeat`) остаётся на Worker; для него отдельное решение — `healthchecks.io`
  (домен `hc-ping.com` из дома доступен).
