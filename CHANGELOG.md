## [2026-12-04] — Ревизия артефактов workspace и оставшихся документов

### Прочитано
19 файлов из `workspace/` и `logs/`, плюс `AI_ONBOARDING.md`, оба `AUDIT_*`, `docs/OTA_SAFETY_NOTES.md`.
Два файла сознательно не читались как агрегаты уже прочитанного: `PROJECT_MASTER_ARCHIVE_V4.md` (1118 строк)
и `workspace/REVIEW_BUNDLE.md` (255 КБ, собирается `tools/build_review_bundle.py`).

### Главное
- **`docs/OTA_SAFETY_NOTES.md` описывает исправление, которого нет в коде:** в `application.cc` нет
  ни `ota_in_progress_`, ни `exchange(`. Отсюда и мёртвая защита от повторного OTA. Правка готова в этапе 2.
- **`rma_whea_events.csv` — 28 событий WHEA-Logger 47** (Memory, Corrected Machine Check) от 23.06.2026
  до 03.12.2026 с физическими адресами — готовый пакет доказательств для RMA Kingston.
- **`dialog_tally.txt` восстановим:** `tools/fix_encoding.py` лечит 73 строки (двойная перекодировка), в отличие
  от 5 комментариев прошивки, где текст потерян (`?`).
- **Проверка отчётов ИИ:** `ai_comparison.md` — галлюцинация без единого числа; `vscode_full_analysis_report.md`
  предлагает Copilot (противоречит правилу 6) и VS Code как линию СБГЭ (противоречит `MODERNIZATION_STAGE_v1`);
  `test_full_audit.txt` — три строки без содержания.
- **`AUDIT_FULL` опередил код:** там написано «сторож теперь сообщает всё», но `send_cloud_heartbeat()` всё ещё
  глотал ошибки до сегодняшней правки F.

## [2026-12-04] — Этап 1b: секрет .env главнее сейфа, пульс в облако заработал

### Найдено измерением
После деплоя Worker v2 (SBGE_TOKEN, cron `*/1 * * * *`) прямой POST из отдельного процесса давал 200,
а сторож продолжал получать 403. Замер показал причину: **`vault.dpapi` и `.env` содержали разные секреты**
(оба длиной 21), и сейф накладывался РАНЬШЕ `.env`, поэтому в процессах побеждало старое значение.

### Исправлено
- `pc_agent.py`: `load_dotenv(..., override=True)` выполняется до наложения сейфа; сейф теперь только дополняет пропущенное.
- `bridge_watchdog.py`: тот же порядок; `send_cloud_heartbeat` читает `.env` с `override=True`.
- `bridge_watchdog.py`: мёртвый `except Exception: pass` заменён логированием — видно статус и тело ответа облака.
- Убран захардкоженный fallback-секрет `johnny_sbge_2077`: при отсутствии ключа пишется явная строка.
- Сейф перезапечатан под текущий `.env` (бэкап старого — в `%TEMP%`).

### Доказательства
- `/sbge-status`: `status: ONLINE`, возраст пульса 6,1 с → 1,4 с, `last_ping_ms` растёт — пульс идёт от сторожа.
- `POST /sbge-heartbeat` без верного токена → 403, с верным — 200 `HEARTBEAT_OK`.
- **Канал тревог впервые дошёл до телефона:** в топике ntfy три сообщения —
  «ПОТЕРЯ ПУЛЬСА ДОМАШНЕГО ПК» (22:06) и два «ВВОД ВОССТАНОВЛЕН» (22:14, 22:22).
  До правки URL в `sendNtfy` был сломан (`https://ntfy.sh{TOPIC}` без `/` и `${}`) — ни одна тревога не могла уйти.
- `pytest`: 12 passed. `git diff -w`: 16 вставок / 8 удалений.

### Замечание по промпту агента на xiaozhi.me (требует правки на стороне облака)
Роль ссылается на инструмент `system_self_heal`, которого в `pc_agent.py` нет (проверено поиском).
Остальные упомянутые тулы существуют; количество включённых сервисов (40) совпадает с числом `@mcp.tool()`
в файле. Лишнее имя способно давать ошибки вызова — убрать из промпта.

## [2026-12-04] — Этап 1: правки хоста (без сборки прошивки)

### Исправлено
- `bridge_watchdog.py`: путь к Docker Desktop берётся из `HKCU\...\Run` (фактический — `%LOCALAPPDATA%\Programs\DockerDesktop\Docker Desktop.exe`). Старый хардкод `Program Files\Docker\Docker\...` на этой машине не существует, то есть автоподъём Docker Desktop не работал вообще.
- `pc_agent.py`, `_redact_secrets`: `MCP_ENDPOINT` заменён на `XIAOZHI_MCP_ENDPOINT`, добавлен `DEEPSEEK_API_KEY`. Раньше JWT MCP-эндпоинта не маскировался и попадал в `logs/johnny_audit.jsonl`.
- `pc_agent.py`, `git_sync_project`: переписан без shell и без несуществующего `ROADMAP.md`; только whitelist файлов, `.env`/`vault.dpapi`/`ha-config` не входят. Раньше тул всегда упирался в блокировку whitelist — то есть не работал.
- `pc_agent.py`, `capture_esp32_logs`: теперь ставит `logs\pause_com6.flag` (логгер освобождает порт) и открывает COM6 без дёргания DTR/RTS. Раньше вызов гарантированно давал ошибку «порт занят», а после снятия логгера — перезагружал плату.

### Доказательства
- `pytest`: 12 passed (3,7 с).
- Живой захват лога: до захвата uptime платы 94 932 мс, после — 114 932 мс → **сброса не было** (ранее плата перезагружалась: uptime падал до ~6 500 мс).
- `_find_docker_desktop()` возвращает реальный путь; 3 кандидата, выбран существующий.
- Дифф: `git diff -w` → 87 вставок / 9 удалений в двух файлах.
- `sync_johnny.ps1`: pytest 12/12, «по одному экземпляру» всех пяти процессов, слепок пересобран.

### Коммиты
- `50d6bed` (код + скрипты правок).

### Осталось в очереди (требует сборки прошивки — после MemTest86)
- порог wake word: снять ограничитель `> 0.45f`;
- выставить `ota_in_progress_` в `UpgradeFirmware`;
- SHA-256 проверка образа при OTA (сейчас только `esp_ota_end`);
- порча комментариев: 4 строки в `lcd_display.cc`, 1 в `custom_wake_word.cc`.

## [2026-12-04] — Гигиена: сейф, тесты, бэкапы

### Исправлено (каждое — с диффом и замером)
- `dpapi_vault.py:55`: `os.environ[k] = v` → `os.environ.setdefault(k, v)`.
  Причина: сейф от 25.11 безусловно перекрывал `.env`, из-за чего новый `LLM_API_KEY`
  не доходил до процессов (`ask_coder_pro` → 401, каскад уходил в ДГУ Ollama за 604 мс).
- `pc_agent.py:is_mutating`: убраны `"docker "` и `"git "` — они давали полный автобэкап
  (~368 МБ) на каждый `docker ps` / `git status`.
- `pc_agent.py:_create_auto_backup`: ротация 20 → 5 архивов (правило 5); обход `workspace`
  без `xiaozhi-esp32`, `managed_components`, `venv`, `ha-config`, `backups`, `__pycache__`, `build*`.
- Добавлен `tests/conftest.py`: автоподмена WORKSPACE_DIR / BACKUPS_DIR / STATE_FILE /
  AUDIT_FILE / AI_AUDIT_FILE на `tmp_path` — тесты больше не пишут в боевые пути.

### Доказательства
- `git diff -w`: 6 вставок / 4 удаления в двух файлах, `tests/conftest.py` — новый.
- `pytest`: 12 passed за **1,4 с** (было 33 с); после прогона `backups` = 95 (не вырос),
  `workspace` = 13 159 файлов, `state.json` не изменён (20:20:59), `johnny_audit.jsonl` не вырос.
- `sync_johnny.ps1`: синглтоны по одному, слепок пересобран, мост поднят.
- Живой вызов: `[ВВОД №1 (Cloud DeepSeek) | 977 мс]`.

### Осталось
- `backups/`: 95 файлов / 7,2 ГБ. Ротация включается при следующем создании архива
  (обрежет до 5) — старое не удалено без решения владельца.
- `/sbge-heartbeat` на Worker отдаёт 403 (секрет в `.env` ≠ секрет в панели Cloudflare).

## [v4.3] — 2026-12-03 — Восстановление сборки + аудит

### Исправлено
- `main/idf_component.yml` восстановлен из HEAD (урезан с ~176 строк до 3, из-за чего
  пропали `esp_audio_codec`, `esp_audio_effects`, `esp_codec_dev`, `esp_lvgl_port`, `esp_lcd_*`).
  Итог: 74 зависимости, `esp-sr 2.4.7`, `assets.bin` 5149.47K с wake word «ey johnny».
- Прошивка собирается под правильную плату: `CONFIG_BOARD_TYPE_XINGZHI_CUBE_1_54TFT_WIFI`
  (было `BREAD_COMPACT_WIFI` — docker-compose не пробрасывал `SDKCONFIG`).
- `components/esphome__esp-hub75/CMakeLists.txt`: добавлены `esp_driver_dma`, `esp_hal_dma`
  (`fatal error: esp_private/gdma.h` на IDF 6.0).
- `main/CMakeLists.txt`: снята порча UTF-8 (`—` → `—`).
- Git: `core.autocrlf=false` + `.gitattributes` (`* text=auto eol=lf`) — устранён
  «весь репозиторий modified». `.gitignore` восстановлен из HEAD~1 и дополнен.
- Из индекса убраны `sdkconfig.old`, `main/assets/lang_config.h`.

### Добавлено
- `DEV_RULES.md` v5 — 13 правил, впервые введён «Периметр доверия» (п.9–11).
- `docs/PROJECT_STATE.md` — суть и полный состав проекта.
- `docs/AUDIT_2026-12-03.md` — аудит с доказательствами.
- `ROADMAP_V5.md` — план модернизации по 6 этапам.

### Обнаружено (не исправлено)
- Автобэкапы без ротации: ~660 МБ на ZIP, `backups/` = 11.32 ГБ.
- Облако: ProxyAPI 401 (ключ) + 404 (адрес) — обе ступени каскада мертвы.
- Дубли: 8x pc_agent.py, 7x ntfy, 7x mcp_pipe, 6x esp32_serial_logger.
- 4 BSOD (0x50, 0x1E x2, 0x135), падение Defender и OpenSSH; MemTest86 не выполнен.
- MCP timeout 30 с рвёт тяжёлые инструменты.

## 2026-12-04 — Чистка автозагрузки, guard-лок сторожа

### Убрано из автозагрузки
- Задача планировщика XiaoZhi-MCP-Bridge переведена в Disabled: python-скрипты больше не стартуют при входе в систему.
- Проверены реестр Run/RunOnce, папки Startup и службы — других источников не было.

### Исправлено
- Guard сторожа: logs\watchdog.lock считал мёртвый PID живым и молча отказывал в старте (DENIED писался только в logs\watchdog_guard.log).
- sync_johnny.ps1: ожидание while State -eq Running вместо for-цикла; перед стартом удаляет watchdog.lock, но только если python-процессов не осталось.

### В бэклог v1.1
- bridge_watchdog.py: неверный путь Docker Desktop, брать из HKCU Run.
- Заменить PID-файл на именованный мютекс Global\XiaoZhiWatchdog.
- Сообщения [OK]/[!] в sync_johnny.ps1 вводят в заблуждение.

### Проверки
- pytest: 12 passed.
- Полный прогон sync_johnny.ps1: фолбэк сработал, лок ACQUIRED on attempt 1, по одному экземпляру каждого скрипта.
