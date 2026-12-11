> ## ⚠️ ПРОВЕРЕНО 2026-12-04 — ОПИСАННОГО НИЖЕ ИСПРАВЛЕНИЯ В КОДЕ НЕТ
>
> Поиск по `xiaozhi-esp32/main/application.cc`: **ни `ota_in_progress_`, ни `exchange(` не найдены.**
> Флаг объявлен в `application.h:152` (`std::atomic<bool> ota_in_progress_{false}`) и доступен через
> `IsOtaInProgress()`, но **нигде не выставляется**, поэтому проверки в `mcp_server.cc:177,200`
> всегда видят `false` — защита от повторного OTA мёртвая.
>
> Этот документ описывает **замысел**, а не текущее состояние. Готовый патч —
> `tools/patch_stage2_firmware.py`, правка 2 (RAII-обёртка, выставляющая флаг).
> См. `FACT_BASE_2026-12-04.md`, разделы 14 и 20.

# OTA Safety — reentrancy protection notes

> Статус: 🟡 требует правки · Обновлено: 2026-12-10

## Architecture (who answers for what)

### `Application::UpgradeFirmware(url, version)` — application.cc
- Single entry point for OTA firmware update.
- Sets `kDeviceStateUpgrading` via `SetDeviceState`.
- Delegates to `Ota::StartUpgrade()` (via `ota_->StartUpgrade`).
- On success: `display->SetChatMessage("system", ...)` -> `vTaskDelay(1000)` -> `Reboot()`.
- On failure: **must** reset `kDeviceStateUpgrading` back to `kDeviceStateIdle`.
- **⏳ Запланировано (патч `tools/patch_stage2_firmware.py`, правка 2):** `std::atomic<bool> ota_in_progress_` — check/set at entry, reset on error.

### `Application::CheckNewVersion()` — application.cc ~ lines 520-540
- Automatic loop in `Run()` after network connect.
- Checks `ota_->HasNewVersion()` — if true, calls `UpgradeFirmware()`.
- **⏳ Запланировано (патч `tools/patch_stage2_firmware.py`, правка 2):** checks `!ota_in_progress_` before calling (skips if OTA already running).

### MCP-tool `self.upgrade_firmware(url)` — mcp_server.cc ~ line 178
- Called by LLM via WebSocket (user says "update firmware by URL").
- Validates URL starts with `http://192.168.`.
- Schedules `app.UpgradeFirmware(url)` via `app.Schedule()`.
- **⏳ Запланировано (патч `tools/patch_stage2_firmware.py`, правка 2):** checks `ota_in_progress_` before Schedule, returns error if busy.

### MCP-tool `self.upgrade_firmware_local` — mcp_server.cc ~ line 198
- Same, fixed URL `http://192.168.0.6:8090/xiaozhi.bin`.
- **⏳ Запланировано (патч `tools/patch_stage2_firmware.py`, правка 2):** same `ota_in_progress_` check.

### `Ota::Upgrade(firmware_url, callback)` — ota.cc ~ line 303
- Static method, performs HTTP download + flash write.
- **Has NO** own mutex/atomic lock.
- Safety ensured by `ota_in_progress_` at Application level.
- Direct calls to Ota::Upgrade from other code are NOT protected.

### `Ota::StartUpgrade(callback)` — ota.cc ~ line 431
- Simply calls `Upgrade(firmware_url_, callback)`.
- No lock — relies on Application.

## Why the vulnerability existed
1. `CheckNewVersion` could auto-start OTA.
2. Simultaneously LLM could call `self.upgrade_firmware` or `self.upgrade_firmware_local`.
3. Both calls were scheduled via `Schedule()` and executed sequentially in main loop.
4. Second `UpgradeFirmware` call entered `kDeviceStateUpgrading` (first already set it) and either hung or corrupted OTA.
5. `Ota::Upgrade` has no reentrancy protection — HTTP stack could crash.

## What is planned (⏳, не сделано)
1. `std::atomic<bool> ota_in_progress_{false}` in `application.h` private section.
2. `UpgradeFirmware` — `if (ota_in_progress_.exchange(true)) return false;` at entry; `ota_in_progress_ = false` on every return (except successful reboot).
3. `CheckNewVersion` — `if (ota_in_progress_) continue;` before call.
4. MCP tools — check `app.IsOtaInProgress()` before Schedule.

## Warnings
- **Never call `Ota::Upgrade` directly** — always through `Application::UpgradeFirmware`.
- **Do NOT add mutex in Ota::Upgrade** — it's a static method running in main task; mutex would mask problems, not solve them.
- **After failed OTA** device stays in `kDeviceStateIdle`, flag `ota_in_progress_` cleared — can retry.
- **After successful OTA** — `Reboot()`, flag not cleared (no need — device reboots).
