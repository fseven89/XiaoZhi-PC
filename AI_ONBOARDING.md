# AI ONBOARDING — XiaoZhi-PC «Джонни Сильверхенд»

**Обновлено:** 2026-11-26 19:24:44
**Версия:** v4.1 → v4.2 (Phase 1 закрыта)
**Автор:** Курчицикий М.С (fseven89)

---

## TL;DR

**XiaoZhi-PC** — гибридный ассистент с энграммой Джонни Сильверхенда (Cyberpunk 2077).
Три контура:

1. **ESP32-S3 терминал** (колонка): `COOLKIT_XZ_02`, 1.54" ST7789, COM6.
2. **ПК-узел** (`C:/XiaoZhi-PC`): MCP-сервер (39+ tools), Ollama, Docker, HA.
3. **Облако:** Cloudflare Worker, Telegram Bot, ntfy.sh, xiaozhi.me.

Прошивка: `xiaozhi-esp32`, ESP-IDF v6.0.3, профиль `nologo/xingzhi-cube-1.54tft-wifi`.

---

## 🚨 ОБЯЗАТЕЛЬНО ПРОЧИТАТЬ (по порядку)

1. `workspace/MASTER_CONTEXT.md` — единый слепок
2. `DEV_RULES.md` — 6 правил
3. `CHANGELOG_V4_2.md` — что сделано
4. `SESSION_NOTES_v4_2.md` — план по фазам
5. `ARCHITECTURE.md` — схема
6. `HARDWARE_PASSPORT.md` — распиновка

---

## Текущее состояние

**Phase 1 (P0)** — ✅ ЗАКРЫТО 2026-11-26 18:43. OTA стабилизирован, 15 MCP tools.
**Phase 2 (P1)** — ⏳ В РАБОТЕ. 5 мелких фиксов (~20 мин).
**Phase 2.5 (Security)** — ⏳ ОЧЕРЕДЬ. RCE-защита, BootGuard, FORBIDDEN whitelist.
**Phase 3 (P2)** — ⏳ HUD v4.2, multi-agent, Silero TTS→ESP32.
**Phase 4 (P3)** — ⏳ VPS, SIP, Prometheus, Mi Band.

---

## Сервисы

| Сервис | Порт | Fallback |
|---|---|---|
| Ollama `johnny-local` | 11434 | ❌ |
| Silero TTS | 8010 (Docker) | Windows SAPI |
| Home Assistant | 8123 (Docker) | ❌ |
| OTA-сервер | 8090 (watchdog) | — |
| Wi-Fi upload | 8787 | Telegram/ntfy |
| Cloudflare Worker | — | ntfy напрямую |
| Telegram Bot | — | ntfy.sh |
| ntfy.sh | — | ❌ |
| ProxyAPI.ru | — | Ollama через СБГЭ |
| api.xiaozhi.me | wss | ❌ |
| Cloud_sentinel | 8765 | ❌ (не развёрнут) |

**Каскад LLM (ИТ-СБГЭ):** DeepSeek → GPT-4o-mini → Ollama → UPS-буфер.

---

## Правила (всегда)

| Правило | Как |
|---|---|
| Бэкап перед правкой | `backups/pre_<reason>_<ts>.zip` |
| UTF-8 no BOM | `.py .md .json .h .cc` |
| UTF-8 with BOM | `.ps1` с кириллицей |
| QEMU-First | прошивка → QEMU → OTA |
| Pytest | после блока 12/12 |
| Sync | после блока `sync_johnny.ps1` |
| GPIO | не трогать 38, 21, 19/20, 26..37 |
| URL голосом | НЕЛЬЗЯ — только короткие фразы |

---

## Быстрый старт

```powershell
Get-Content C:/XiaoZhi-PC/workspace/MASTER_CONTEXT.md -Raw | Select-Object -First 300
Get-Content C:/XiaoZhi-PC/DEV_RULES.md -Raw
Get-Content C:/XiaoZhi-PC/CHANGELOG_V4_2.md -Raw
Get-Content C:/XiaoZhi-PC/SESSION_NOTES_v4_2.md -Raw
docker ps
Test-NetConnection 127.0.0.1 -Port 11434
Test-NetConnection 127.0.0.1 -Port 8010
Test-NetConnection 127.0.0.1 -Port 8090
Test-NetConnection 127.0.0.1 -Port 8123
Test-NetConnection 127.0.0.1 -Port 8787
C:/XiaoZhi-PC/venv/Scripts/pytest.exe -q C:/XiaoZhi-PC/tests
Get-Content C:/XiaoZhi-PC/logs/esp32_live.log -Tail 50
```

---

## Ключевые файлы

| Файл | Размер | Назначение |
|---|---|---|
| `pc_agent.py` | 72 КБ | 39 MCP-tools |
| `bridge_watchdog.py` | 5.6 КБ | Родитель + OTA :8090 |
| `application.cc` | 60 КБ | Main loop ESP32 |
| `mcp_server.cc` | 34 КБ | MCP ESP32 (15 tools) |
| `lcd_display.cc` | 68 КБ | HUD Relic |
| `audio_service.cc` | 36 КБ | Аудио I2S |
| `custom_wake_word.cc` | 14 КБ | MultiNet |
| `ota.cc` | 21 КБ | OTA логика |
| `johnny_hud.h` | 5 КБ | HUD tools |
| `johnny_ble_radar.h` | 3 КБ | BLE scan |
| `failover_power_grid.py` | 7.6 КБ | Каскад СБГЭ |
| `redline_guard.py` | 5.2 КБ | Защита |

---

## Если непонятно

1. Сначала `MASTER_CONTEXT.md`
2. Потом `SESSION_NOTES_v4_2.md`
3. Потом `CHANGELOG_V4_2.md`
4. Если всё ещё — попросить **конкретный файл**

**НЕ гадать.** Если данных нет — сказать «НЕДОСТАТОЧНО ДАННЫХ».
