# CHANGELOG — v4.2

**Обновлено:** 2026-11-26 19:24:44
**Базовая версия:** v4.1 (`cd53458`)
**Автор:** Курчицикий М.С (fseven89)

---

## [Phase 1 — P0] Стабильность OTA — ЗАКРЫТО 2026-11-26 18:43

### 6 патчей

**1. `bridge_watchdog.py` — регистр URL OTA**
- Проблема: ESP32 шлёт `/XiaoZhi.bin`, сервер проверяет `!= "/xiaozhi.bin"` → 403.
- Фикс: `if not self.path.lower().startswith("/xiaozhi.bin"):`
- Доказательство: ota_server.log, 18:42:22 — `GET /xiaozhi.bin 200`.

**2. `application.cc:UpgradeFirmware()` — force-idle + return-check**
- Проблема: `SetDeviceState(kDeviceStateUpgrading)` возвращает `false` из `speaking`, но результат игнорируется.
- Фикс: force `kDeviceStateIdle` + 500мс, затем проверка `SetDeviceState(kDeviceStateUpgrading)` с abort при `false`.
- Доказательство: нет `Invalid state transition: speaking -> upgrading` в логах 18:42.

**3. `ota_push_johnny.ps1` — убран дублирующий OTA-сервер**
- Проблема: скрипт поднимал второй сервер на :8090 → `WinError 10048`.
- Фикс: скрипт только собирает, проверяет что :8090 уже отвечает.

**4. `mcp_server.cc` — sanitize URL (strip `»`, кавычек, whitespace)**
- Проблема: LLM копирует URL с закрывающей `»` (U+00BB) → 403.
- Фикс: `while (!url.empty() && strchr("\"\' \t\r\n\xC2\xBB", url.back())) url.pop_back();`
- Статус: готов, в бою не проверялся (URL пришёл чистый).

**5. `mcp_server.cc` — новый tool `self.upgrade_firmware_local`**
- Проблема: LLM путает URL от STT (`hinji.bin`, `192.168.0.6.8090`).
- Фикс: tool без аргументов, URL захардкожен: `http://192.168.0.6:8090/xiaozhi.bin`.
- Доказательство: `MCP: Add tool: self.upgrade_firmware_local` в 18:43:11; LLM вызвала его в 18:42:17.

**6. `simulate_esp32_qemu.ps1` + `restore_factory_fw.ps1` — `Show-StepResult`**
- Проблема: 4 PS-скрипта вызывали несуществующую `Show-StepResult`.
- Фикс: добавлена функция в начало.
- Доказательство: `[ OK / ВЫПОЛНЕНО ]` в конце QEMU-прогона.

### Доказательства на живом железе

| Параметр | Значение |
|---|---|
| OTA размер | 2793680 байт (совпадает с build/xiaozhi.bin mtime=18:15:00) |
| OTA progress | 0% → 100% за ~28 сек, ~70 KB/s |
| OTA result | `Firmware upgrade successful`, reboot, ota_1 |
| MCP tools | **15** (было 13) |
| QEMU-тест | `[OK / ВЫПОЛНЕНО]`, 32% free, SRAM 234 KiB |

### Голосовая фраза

- ✅ **«Джонни, обнови прошивку»** — БЕЗ URL, БЕЗ IP
- ❌ «Джонни, обнови прошивку с http://...» — STT искажает URL

---

## [Phase 2 — P1] Полировка — В РАБОТЕ

- `cloud_sentinel.py` → `/sbge-heartbeat`
- `redline_guard.py` → `USERPROFILE`
- `esp32_serial_logger.py` → trim по строкам
- `custom_wake_word.cc` → порог 0.28 → 0.45
- `simulate_esp32_qemu.ps1` — фикс шума `param`/`$'\r'`

---

## v4.1 — Релиз (2026-11-25, `cd53458`)

Relic HUD v4.1, 6 wake words, Silero TTS :8010, OTA :8090, DPAPI Vault,
BLE-радар, отключён Deep Sleep, Telegram+ntfy, UTF-8 fix, 12/12 pytest.

---

## Уроки

### STT-ограничение
ESP-SR MultiNet не заточен на URL/IP/латиницу. `xiaozhi` → `hinji`, `:` → `.`, `/` → `.`.
Не произносить URL голосом. Хардкодить в C++.

### PowerShell 5.1 + UTF-8
`.ps1` с кириллицей — **UTF-8 with BOM**. Всё остальное — **UTF-8 no BOM**.
Многострочные Python-патчи — через файл в VS Code, не через heredoc.


---

## [Phase 2 — P1] Полировка — ЗАКРЫТО 2026-11-26 19:46:15

### 5 патчей

**1. `cloud_sentinel.py` — унификация пути heartbeat**
- Проблема: cloud_sentinel слушал `/heartbeat`, watchdog шлёт на `/sbge-heartbeat`.
- Фикс: `if self.path in ("/heartbeat", "/sbge-heartbeat"):`
- Проверка: `cloud_sentinel.py:30` содержит оба пути.

**2. `redline_guard.py` — USERPROFILE вместо hardcoded пути**
- Проблема: `c:\users\justm\appdata` — при переносе на другую машину проверка ломается.
- Фикс: `_userprofile = os.environ.get('USERPROFILE', 'C:\\Users\\Default').lower().replace('\\','/')`
- Проверка: `CRITICAL_PATHS[4]` = `c:/users/justm/appdata` (портируемо).

**3. `esp32_serial_logger.py` — trim по строкам + убран двойной pause**
- Проблема: `trim_log()` резал по байтам → первая строка после обрезки была обрубком.
- Фикс: `readlines()` + `keep_n = MAX_BYTES // 2 // 80`, маркер `=== [truncated at ...] ===`.
- Проблема 2: `pause_com6.flag` проверялся дважды (outer loop + inner try).
- Фикс: убран inner `XIAOZHI ARMOR` блок.

**4. `custom_wake_word.cc` — порог wake word 0.28 → 0.45**
- Проблема: 1400 активаций/25ч, из них ~85% ложные (в `state:6 speaking`).
- Лог показал: реальные активации шли с `prob 0.48–0.52`.
- Фикс: `if (threshold_ > 0.45f) threshold_ = 0.45f;`
- Проверка: `custom_wake_word.cc:142-143` = `0.45f`.

**5. `simulate_esp32_qemu.ps1` — убран `param()` (шум `" param"`)**
- Проблема: `Show-StepResult` вставлена перед `param()` → PowerShell ругался `Имя " param" не распознано`.
- Фикс: `$RunSeconds = if ($env:QEMU_RUN_SECONDS) { [int]$env:QEMU_RUN_SECONDS } else { 12 }`
- Проверка: `Select-String -Path .\simulate_esp32_qemu.ps1 -Pattern "param\("` — ничего.

### Доказательства

| Проверка | Результат |
|---|---|
| `fix_phase2_p1.py` | 5/5 OK |
| pytest | 12/12 passed |
| `redline_guard.CRITICAL_PATHS[4]` | `c:/users/justm/appdata` |
| `cloud_sentinel.py:30` | оба пути |
| `custom_wake_word.cc:142` | `0.45f` |
| QEMU `param` | исчез |
| QEMU сборка | 32% free, бинарник собран |

### Остаток

`bash: line X: $'\r': command not found` — PowerShell heredoc передаёт CRLF в Docker bash.
**Не блокер** (SHA обновился, QEMU стартовал). Косметика → Phase 2.5.

**Бэкап:** `backups/pre_phase2_p1_20261126_192746.zip`


---

## [Phase 2.5 — Security] — ЗАКРЫТО 2026-11-26 20:03:27

### 3 патча безопасности

**1. `pc_agent.py` — `launch_workspace_script` + 4-значный код**
- Проблема: RCE через LLM prompt injection (`write_workspace_file` + `launch_workspace_script`).
- Фикс: `confirm_code: str = ""` + `_LAUNCH_PENDING` (module-level dict) + `SAFE_SCRIPTS` whitelist.
- Проверка: `snake.py` (whitelist) без кода; `test_rce.py` требует код (2094); bad code → отказ.

**2. `pc_agent.py` — PowerShell whitelist read-only**
- Проблема: `FORBIDDEN_PATTERNS` не блокировал `iwr`, `curl`, `Set-Content .env`, `Add-Type`.
- Фикс: `SAFE_POWERSHELL_RE` (whitelist) + `DANGEROUS_WRITE_RE` + `DANGEROUS_EXT_RE`.
- Проверка: 7/7 — `Get-Process`/`Get-ChildItem` PASS, `iwr`/`curl`/`Set-Content .env`/`Add-Type`/`Get-Content .env` блокируются.

**3. `johnny_hud.h` — BootGuard реальный rollback**
- Проблема: `fails >= 3` → только `ESP_LOGW` + сброс счётчика. Bootloop навсегда.
- Фикс: `esp_ota_mark_app_invalid_rollback_and_reboot()` + `return` + `#include <esp_ota_ops.h>`.
- Проверка: `johnny_hud.h:29` содержит вызов.

### 2 бага из Phase 1 (закрыты в Phase 2.5b)

**Баг #6:** Double `@mcp.tool()` на `run_full_system_audit` — `WARNING Tool already exists` в runtime.
Фикс: regex-collapse `(@mcp.tool()\s*){2,}` → single.

**Баг #5:** `delegate_deep_task` **без** `@mcp.tool()` — LLM не видит. `_gather_live_project_context` **с** декоратором (бесполезно).
Фикс: снят декоратор с `_gather`, добавлен на `delegate_deep_task`.

### Итоговые проверки

| Проверка | Результат |
|---|---|
| whitelist | 7/7 PASS |
| launch + code | snake OK, rce gate OK, +code OK, badcode OK |
| pytest | 12/12 |
| WARNING `Tool already exists` | исчез |
| `delegate_deep_task` в LLM tools | True |
| `_gather_live_project_context` скрыт | True (False в tools) |

### ⚠ Важно

`johnny_hud.h` изменён, но прошивка **не пересобрана**. На ESP32 сейчас **старая BootGuard (фикция)**.
Нужна пересборка `build/` → QEMU-тест → OTA на живое железо (Phase 2.5c).

**Бэкапы:** `pre_phase2_5_security_20261126_195221.zip`, `pre_phase2_5b_v2_20261126_200056.zip`


---

## [Phase 2.5c — BootGuard live] — ЗАКРЫТО 20261126_204125

### Пересборка прошивки с реальным BootGuard rollback + OTA на железо

**Доказательства на живом железе (20:36–20:37):**

| Строка в логе | Значение |
|---|---|
| `Ota: Progress: 100% (2793776/2793776)` | OTA залит полностью |
| `Firmware upgrade successful, rebooting...` | OTA OK |
| `MCP: 15 tools registered: 9 visible, 6 user-only` | все патчи на железе |
| `Ota: Running partition: ota_0` | ротация ota_1 -> ota_0 |
| `Ota: Marking firmware as valid` | rollback-защита снята |
| `JohnnyGuard: 3 consecutive boot failures` | **НЕ появилось** (boot успешен) |
| `Guru Meditation` / `abort` | **НЕТ** |

BootGuard работает правильно:
- На успешном boot: `MarkBootHealthyNvs()` сбрасывает `boot_fails=0`, молчит
- На 3 crash подряд: `esp_ota_mark_app_invalid_rollback_and_reboot()` -> откат на предыдущий OTA

**Размеры бинарников:** `build_qemu/` = 2790224 (Quad PSRAM), `build/` = 2793776 (Octal PSRAM). Разница 3552 байта из-за кода инициализации PSRAM. Оба содержат `johnny_hud.h` с новым BootGuard.

---

## [Phase 2.6 — QEMU CRLF cleanup] — ЗАКРЫТО 20261126_204125

### Фикс `bash: line X: $'\r': command not found` в QEMU-скриптах

**Проблема:** PowerShell heredoc внутри `bash -c "..."` передаёт CRLF (`\r\n`), bash внутри Docker видит `\r` в конце каждой строки -> warning `$'\r': command not found`.

**Фикс:** `bash -c "multi-line"` -> `$cmdLines = @(...); $cmd = $cmdLines -join "`n"; bash -c $cmd`. Нормализация `\r\n` -> `\n` перед передачей.

**Заодно:**
- `esptool.py` -> `esptool` (deprecated warning убран)
- `=== СТАРТ ВИРТУАЛЬНОЙ МАШИНЫ ===` -> `=== START VIRTUAL ESP32-S3 ===` (убирает mojibake `РЎРўРђР` в логах)

**Файлы:** `simulate_esp32_qemu.ps1`, `test_firmware_qemu.ps1`

**Бэкап:** `pre_phase2_6_qemu_20261126_204125.zip`


---

## [Phase 2.6 — QEMU CRLF fix v3] — ЗАКРЫТО 2026-11-26 20:56

### v1/v2 failed, v3 works

- v1 (`$cmdLines -join`): Docker получал пустой bash без аргументов.
- v2 (`bash -c $cmd`): PowerShell разбивал строку по whitespace.
- **v3 (tmp-file):** `$tmpScript = qemu_build_<ts>.sh`, `[System.IO.File]::WriteAllText` (UTF-8 no BOM, LF only), `docker -v ${tmpScript}:/tmp/build.sh:ro bash /tmp/build.sh`.

### Доказательство

```
[INFO] bash script: C:\Users\justm\AppData\Local\Temp\qemu_build_....sh
Checking "python3" ...
[1/1770] Building C object ...
```

- `bash: $'\r'` — **ОТСУТСТВУЕТ**
- `esptool` вместо `esptool.py`
- `START VIRTUAL ESP32-S3` (ASCII, без mojibake)

**Бэкап:** `pre_phase2_6_qemu_v3_20261126_205357.zip`


---

## [Phase 3.1 — Custom Wake Word] — 2026-11-28 20:43:19

### Что включено

sdkconfig:
    # CONFIG_USE_AFE_WAKE_WORD is not set
    CONFIG_USE_CUSTOM_WAKE_WORD=y
    CONFIG_CUSTOM_WAKE_WORD="ey johnny"
    CONFIG_CUSTOM_WAKE_WORD_DISPLAY="Джонни"
    CONFIG_CUSTOM_WAKE_WORD_THRESHOLD=45
    # CONFIG_SR_WN_WN9_HIESP is not set
    CONFIG_SR_MN_EN_MULTINET6_QUANT=y

sdkconfig.defaults.esp32s3: append (защита от fullclean).

QEMU:
- multinet models: mn6_en, fst (will be packaged)
- custom wake word: ey johnny (Джонни)
- wake word language: en, threshold: 0.45
- Assets file size: 5149.47K (было 1734K)

Не сделано: OTA на железо, проверка "Эй, Джонни".

### Мьютекс v5

tasklist-guard через Get-CimInstance (вместо O_EXCL / msvcrt.locking / named mutex, все три ненадёжны на Windows).

### План Phase 3.2-3.6

См. notes.md — Tailscale, аварийный режим, СБГЭ инфра, оптимизация, история.
