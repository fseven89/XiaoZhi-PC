# ADR 0002: Telegram и тревога — через релей на Netlify (обход блокировки)

> Статус: ✅ Accepted · Дата: 2026-12-15

## Контекст

- Домашняя сеть блокирует внешние каналы: **`*.workers.dev`** (SNI-блок: TCP проходит, TLS зависает ~19 с) и **`api.telegram.org`** (по IP).
- Через Cloudflare Worker `blue-pond-f7d4.justmiker.workers.dev` шли **две** функции: прокси Telegram Bot API и пульс СБГЭ (`/sbge-heartbeat` + cron). Обе отвалились ⇒ Telegram мёртв в обе стороны (`sendMessage` и `getUpdates`), тревога «потеря дома» слепа.
- Локальные обходы проверены и **не помогают**: фрагментация ClientHello (8 вариантов), `vpn-config` (SOCKS `direct` без upstream) — замер 15.12.
- Замер доступности с домашнего хоста: `netlify.app` ✅, `hc-ping.com` ✅, `onrender.com`/`railway.app` ✅; `workers.dev`/`pages.dev`/`vercel.app`/`fly.dev` ❌.

## Решение

1. **Telegram → релей на Netlify Functions** (`netlify/functions/tg.mjs`): прозрачный прокси в `https://api.telegram.org` **только для путей `/bot<token>/<method>`** (не открытый прокси). Домен `*.netlify.app` не блокируется. Клиент переключается одной переменной: `.env` → `TELEGRAM_API_BASE`.
2. **Тревога → healthchecks.io** (dead-man's-switch): пульс на `hc-ping.com`, сирена уходит с их серверов. Cloudflare Worker выводится из эксплуатации (полная замена — ROADMAP **P3.27**: Netlify Functions + Blobs + Scheduled Function).
3. Netlify-сайт обязан быть публичным: аккаунтный `sso_login` снимается в *Team settings → Visitor access*.

**Обоснование:** бесплатно (free-тариф Netlify), без своего домена и без VPS; правки кода минимальны (одна env-переменная); проблема решается сменой площадки, а не борьбой с DPI.

## Последствия

**Положительные:**
- Telegram восстановлен в обе стороны. Проверено: `getMe` → 200 `ok:true` (`Xiaohzi_PC_bridge_bot`), тестовое сообщение доставлено (`message_id 184`).
- Воркер перестаёт быть единой точкой отказа; после P3.27 он не нужен вовсе.

**Отрицательные / риски:**
- Зависимость от Netlify: free-лимиты (125k вызовов/мес; cron ≥ 1 мин; функция ≤ 30 с; расписания только на publication-деплое).
- Релей публичный: зная URL, можно проксировать **чужой** Bot API через нас (ограничено префиксом `/bot`). При необходимости — общий секрет в заголовке (правка 3 мест вызова).
- Токен бота всё ещё лежит открытым текстом в `ha-config\secrets.yaml` ⇒ **ротировать** (P1.8).

**Альтернативы (отвергнуты):** Custom Domain на воркере (нужен платный домен); VPS + `cloud_sentinel.py` (платно, дольше); Tailscale (не даёт выхода наружу); локальный обход DPI (проверен — не работает).

## Связанные файлы

- `netlify/functions/tg.mjs`, `netlify/netlify.toml`, `netlify/README.md`
- `.env` → `TELEGRAM_API_BASE`; `pc_agent.py` (`_get_telegram_config`), `ntfy_inbox_listener.py` (`TG_API_BASE`)
- `docs/AI_NOTES.md` (раздел 15.12), `docs/ROADMAP.md` (P3.27–P3.33)
- `docs/adr/0001-two-ai-cascades.md` — смежное решение про каскады ИИ
