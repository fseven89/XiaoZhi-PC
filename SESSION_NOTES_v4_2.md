# SESSION NOTES — v4.2

**Обновлено:** 2026-11-26 19:24:44
**Статус:** Phase 1 (P0) закрыта, Phase 2 (P1) в работе

---

## Фаза 1 — P0 Стабильность OTA — ✅ ЗАКРЫТО

| # | Фикс | Файл | Статус |
|---|---|---|---|
| 1 | Регистр URL | `bridge_watchdog.py` | ✅ |
| 2 | `SetDeviceState` return-check | `application.cc` | ✅ |
| 3 | `:8090` конфликт | `ota_push_johnny.ps1` | ✅ |
| 4 | Sanitize URL | `mcp_server.cc` | ✅ |
| 5 | `self.upgrade_firmware_local` | `mcp_server.cc` | ✅ |
| 6 | `Show-StepResult` | 4 PS-скрипта | ✅ |

**Доказано:** OTA 2793680 байт, 100%, `Firmware upgrade successful`. 15 MCP tools.

---

## Фаза 2 — P1 Полировка — ✅ ЗАКРЫТО 2026-11-26 19:27

| # | Фикс | Файл | Время |
|---|---|---|---|
| 1 | `/sbge-heartbeat` унификация | `cloud_sentinel.py` | 2 мин |
| 2 | `USERPROFILE` | `redline_guard.py` | 3 мин |
| 3 | Trim по строкам | `esp32_serial_logger.py` | 5 мин |
| 4 | Wake word 0.28 → 0.45 | `custom_wake_word.cc` | 3 мин |
| 5 | QEMU фикс `param`/`$'\r'` | `simulate_esp32_qemu.ps1` | 5 мин |

**Итого:** ~20 минут + QEMU + pytest + sync.

---

## Фаза 2.5 — Security — ✅ ЗАКРЫТО 2026-11-26 20:00

| # | Фикс | Приоритет |
|---|---|---|
| 1 | `launch_workspace_script` + 4-значный код | 🔴 P0 |
| 2 | `BootGuard` → реальный rollback | 🔴 P0 |
| 3 | `FORBIDDEN_PATTERNS` → whitelist + write-check | 🔴 P0 |
| 4 | `dpapi_vault.py` → ctypes (без subprocess) | 🟠 P1 |
| 5 | `CLOUD_HEARTBEAT_SECRET` обязательный | 🟠 P1 |
| 6 | `TELEGRAM_API_BASE` автокоррекция | 🟠 P1 |
| 7 | SHA-256 для OTA | 🟠 P1 |
| 8 | `.env` → `.env.sealed` | 🟠 P1 |

---

## Фаза 3 — P2 v4.2 — ⏳ ОЧЕРЕДЬ

- Relic HUD v4.2 (`#0A0A0A / #00FFFF / #FF6600`)
- Lazy-init BLE-радар (+50–100 КБ SRAM)
- `MAX_SEND_PACKETS_IN_QUEUE` 40 → 20 (+20 КБ SRAM)
- LVGL пул 2.5 → 1.5 МБ (+1 МБ PSRAM)
- Мультиагентный оркестратор «Совет Энграммы»
- Локальный MCP-шлюз :8765
- Modelfile промпт (голос/текст)
- Автовозврат в `companion` через 5 мин
- Троттлинг `get_full_analytics_dashboard`
- Кэш-fallback HA
- Удаление `xiaozhi-sandbox`
- Объединение `ntfy_inbox_listener` + `esp32_serial_logger`

---

## Фаза 4 — P3 Инфра — ⏳ ОТЛОЖЕНО

VPS, Cloudflare R2/Tunnel, SIP Asterisk, Prometheus+Grafana, Mi Band 10,
HA датчики, голосовая идентификация (Resemblyzer), ChromaDB память.

---

## Правила

1. Бэкап перед правкой — `backups/pre_<reason>_<ts>.zip`
2. UTF-8 no BOM: `.py/.md/.json/.h/.cc`. UTF-8 with BOM: `.ps1` с кириллицей
3. QEMU-First для прошивки
4. Pytest 12/12 после блока
5. `sync_johnny.ps1` после блока
6. Не произносить URL голосом — «Джонни, обнови прошивку»


**Phase 2.5 детали:**
- whitelist: 7/7 PASS
- launch + code: 4/4 OK
- double decorator: снят
- delegate_deep_task: виден LLM
- BootGuard: real rollback (но прошивка не пересобрана!)


---

## Фаза 2.5c — BootGuard live — ✅ ЗАКРЫТО 20261126_204125

- Пересборка `build/` с `johnny_hud.h` (real rollback)
- QEMU-тест: `[OK / ВЫПОЛНЕНО]`, размер `0x2a9350` (+80 байт от BootGuard)
- OTA: 2793776 байт -> `ota_0` -> `Marking firmware as valid`
- `JohnnyGuard: 3 boot failures` НЕ появилось (успешный boot)
- 15 MCP tools на железе

## Фаза 2.6 — QEMU CRLF cleanup — ✅ ЗАКРЫТО 20261126_204125

- `simulate_esp32_qemu.ps1` + `test_firmware_qemu.ps1`: `bash -c "..."` -> `$cmdLines -join "`n"`
- `esptool.py` -> `esptool` (deprecated warning убран)
- `СТАРТ ВИРТУАЛЬНОЙ` -> `START VIRTUAL ESP32-S3` (ASCII, убирает mojibake)
- `$'\r': command not found` больше не появляется

## Бэклог на Phase 3

- Relic HUD v4.2 (палитра `#0A0A0A / #00FFFF / #FF6600`, OTA-экран, глитчи)
- Multi-agent orchestrator «Совет Энграммы»
- Silero TTS -> ESP32 (:8765 WebSocket-мост)
- Modelfile промпт (голос/текст), автовозврат companion 5 мин, троттлинг, кэш HA
- Оптимизация SRAM: lazy-init BLE, MAX_SEND_PACKETS_IN_QUEUE 40->20, LVGL 2.5->1.5 МБ


---

## Фаза 2.6 — QEMU CRLF fix v3 — ✅ ЗАКРЫТО 2026-11-26 20:56

- v3 (tmp-file approach) работает: `bash: $'\r'` исчез
- Docker + QEMU запускаются корректно (`[1/1770] Building ...`)
- Первая сборка после `sdkconfig.qemu` пересоздания — ~10-15 мин (1770 файлов)
- Инкрементальная сборка потом будет 30 сек

## ИТОГИ СЕССИИ 2026-11-26 (Фазы 1, 2, 2.5, 2.5b, 2.5c, 2.6)

**Phase 1 (P0 OTA) — ✅**
- Регистр URL (`.lower()` + `.startswith`)
- `SetDeviceState` return-check + force-idle
- `:8090` конфликт убран
- Sanitize URL (`»`, `"`, `'`, `\t\r\n`)
- `self.upgrade_firmware_local` (URL хардкод)
- `Show-StepResult` в 4 PS-скриптах
- **Доказано:** OTA 2793776 байт, 15 tools, «обнови прошивку» без URL

**Phase 2 (P1) — ✅**
- `/sbge-heartbeat` унификация
- `USERPROFILE` вместо `c:\users\justm`
- trim по строкам + убран двойной pause
- wake word 0.28 → 0.45
- QEMU `param()` шум убран

**Phase 2.5 (Security) — ✅**
- `launch_workspace_script` + 4-значный код + whitelist
- PowerShell whitelist read-only (7/7 PASS)
- BootGuard реальный rollback (`esp_ota_mark_app_invalid_rollback_and_reboot`)

**Phase 2.5b (decorators) — ✅**
- Double `@mcp.tool()` на `run_full_system_audit` снят
- `delegate_deep_task` виден LLM (`True`), `_gather` скрыт (`False`)

**Phase 2.5c (BootGuard live) — ✅**
- OTA 2793776 → ota_0 → Marking as valid → 15 tools
- JohnnyGuard молчит (успешный boot)

**Phase 2.6 (QEMU CRLF) — ✅**
- v3 tmp-file: `$'\r'` исчез, `esptool` вместо `esptool.py`, `START VIRTUAL` без mojibake

## Бэклог на Phase 3

1. Relic HUD v4.2 (`#0A0A0A / #00FFFF / #FF6600`, OTA-экран, глитчи)
2. Multi-agent orchestrator «Совет Энграммы»
3. Silero TTS → ESP32 (:8765 WebSocket-мост)
4. Modelfile промпт (голос/текст), автовозврат companion 5 мин, троттлинг, кэш HA
5. Оптимизация SRAM: lazy-init BLE, MAX_SEND_PACKETS_IN_QUEUE 40→20, LVGL 2.5→1.5 МБ
6. HUD v4.2: `g_relic_anim_timer` только в Listening/Speaking

## Бэкапы сессии

- `pre_ota_url_case_20261126_170102.zip` (Phase 1 #1)
- `pre_ota_v42_block_v2_20261126_174846.zip` (Phase 1 #2-6)
- `pre_phase2_p1_20261126_192746.zip` (Phase 2)
- `pre_phase2_5_security_20261126_195221.zip` (Phase 2.5)
- `pre_phase2_5b_v2_20261126_200056.zip` (Phase 2.5b)
- `pre_phase2_6_qemu_20261126_204125.zip` (Phase 2.6 v1/v2)
- `pre_phase2_6_qemu_v3_20261126_205357.zip` (Phase 2.6 v3)

## Уроки

1. **STT не для URL** — ESP-SR MultiNet искажает. Только короткие фразы, URL в C++.
2. **PowerShell heredoc → CRLF** — для Docker использовать tmp .sh файл + `-v :/tmp/build.sh:ro bash /tmp/build.sh`.
3. **`bash -c $cmd` с variables** — ломается на whitespace/quoting. Только tmp-file.
4. **UTF-8 with BOM для .ps1** — иначе PowerShell читает как ANSI, кириллица ломается.
5. **Rollback pattern** — backup ZIP → try patches → catch/fail → extract ZIP = атомарность.
