# FILES_INDEX — справочник файлов XiaoZhi-PC

> Статус: 🟡 живой · Обновлено: 2026-12-15
> Назначение: единый справочник всех файлов проекта ...

## 1. Код (.py)

| Файл | Назначение | Кто создаёт | Когда трогать |
|---|---|---|---|
| `pc_agent.py` | Ядро ПК-агента: 45 MCP-тулов, redline, бэкапы, Telegram/ntfy | вручную | логика агента, тулы, безопасность |
| `bridge_watchdog.py` | Сторож: супервизор, OTA :8090, Docker, Ollama, пульс в облако | вручную | логика мониторинга, автозапуск детей |
| `mcp_pipe.py` | Труба MCP: WSS ↔ stdio, health-пинг, реконнект | вручную | протокол обмена, труба |
| `core/local_voice_server.py` | Голосовой сервер :8091 (FastAPI): STT + СБГЭ + TTS | вручную | API /voice, /voice-audio, /status |
| `core/failover_power_grid.py` | Каскад СБГЭ: Ollama → DeepSeek → GPT-4o-mini → Ollama | вручную | логика переключения |
| `core/esp32_serial_logger.py` | Логгер COM6 → logs/esp32_live.log (ротация 5 МБ, 3 архива) | вручную | формат лога, ротация |
| `ntfy_inbox_listener.py` | Инбокс :8787: Telegram long-poll, ntfy-стрим, HTTP | вручную | формат уведомлений |
| `core/dpapi_vault.py` | Сейф DPAPI: чтение/запись секретов | вручную | схема хранения секретов |
| `core/redline_guard.py` | Защита красных линий: 12 путей, 7 шаблонов, DLP | вручную | новые опасные операции |
| `core/self_learning_engine.py` | Самообучение: анализ логов → lessons_learned.json | вручную | уроки, правила |
| `core/system_analytics.py` | Сводный дашборд по журналам | вручную | отчёты |
| `core/vision_inbox.py` | Мультимодальный разбор фото (gpt-4o-mini) | вручную | анализ изображений |
| `core/cloud_sentinel.py` | Локальный аналог Worker на :8765 (не развёрнут) | вручную | заготовка для VPS |

## 2. Скрипты (.ps1)

### Корень

| Файл | Назначение | Когда трогать |
|---|---|---|
| `sync_johnny.ps1` | Единая синхронизация: pytest → lint_docs → check_docs → рестарт → слепок | при изменении логики запуска/рестарта |
| `build_johnny_fw.ps1` | Сборка прошивки (Docker, `-D SDKCONFIG`) | при сборке прошивки |
| `ota_push_johnny.ps1` | OTA-пуш (сборка + проверка :8090) | при OTA |
| `simulate_esp32_qemu.ps1` | QEMU-прогон прошивки | перед OTA |
| `test_firmware_qemu.ps1` | Тест прошивки в QEMU (merge-bin → 16 МБ) | при тестировании |
| `restore_factory_fw.ps1` | Откат заводским дампом 16 МБ | при откате |
| `fix_task_timelimit.ps1` | Убирает лимит 72 ч у задачи `XiaoZhi-MCP-Bridge` | при пересоздании задачи |

### tools/

| Файл | Назначение | Когда трогать |
|---|---|---|
| `preflight_johnny.ps1` | Предполётная проверка (10 блоков, `-Fix`) | перед выходом из дома |
| `lint_docs.ps1` | Линтер документации (ссылки, даты, статус, противоречия) | перед коммитом `.md` |
| `check_docs.ps1` | Проверка фактов (тулы, `johnny-tuned`, WHEA, RMA) | перед коммитом `.md` |
| `docs_check.ps1` | Одна команда: `lint_docs` + `check_docs` | перед коммитом `.md` |
| `audit_project.ps1` | Аудит проекта: факты по 6 блокам → `workspace\audit_<дата>.json` | при аудите |
| `firewall_scope_ports.ps1` | Порты контура — правила Allow только для Private-профиля (`-Apply`/`-Revert`, от админа) | при смене сети/портов |
| `rotate_telegram_token.ps1` | P1.8: ротация токена бота (скрытый ввод, бэкап `.env`, проверка `getMe`) | при ротации токена |
| `claims.json` | Реестр взаимоисключающих утверждений (для `lint_docs`) | при новом противоречии |
| `ai_benchmark.py` | Бенчмарк моделей (3 задачи × 3 модели, замер) | при смене моделей |
| `cf_models_check.py` | Проверка Ввода №1 Cloudflare (жива ли модель, 410) | при сбоях ИИ-каскада |
| `netlify/` | Релей Telegram → Bot API (Netlify Function + `README`) | при смене релея |
| `gen_facts.ps1` | Генерирует `docs/FACTS_GENERATED.md` из замеров | при изменении живых цифр |
| `rotate_ainotes.ps1` | Ротация сессий `AI_NOTES.md` → архив (dry-run по умолч.) | когда AI_NOTES пухнет |
| `install_hooks.ps1` + `githooks/pre-commit` | Версионируемый git-hook (Docs-as-Code + секреты + ruff/pytest) | после клона репозитория |
| `enable_boot_autostart.ps1` | Автозапуск при загрузке (S4U, `-SetAutoReboot`, `-Revert`) | от админа, один раз |
| `stabilize_host.ps1` | Гигиена хоста (дампы, AutoReboot, отключение Radmin/DAEMON) | от админа, при сбоях |
| `trim_background.ps1` | Отключение фоновых служб (обратимо, `-Rollback`) | от админа, при оптимизации |
| `disable_gaming_services.ps1` | Отключение игровых служб (обратимо) | от админа |
| `optimize_more.ps1` | Доп. оптимизация (реестр, службы, `-Rollback`) | от админа |
| `disable_unneeded.ps1` | Отключение мусорных служб/задач (обратимо) | от админа |
| `update_project_diary.ps1` | Дневник проекта (git log за 7 дней) | при обновлении дневника |

## 3. Документация (.md)

### docs/ — канон (18 файлов)

| Файл | Назначение | Обновлять |
|---|---|---|
| `AI_NOTES.md` | Живой контекст: итоги сессий, ловушки, открытые вопросы | после каждого этапа |
| `archive/AI_NOTES_ARCHIVE.md` | 📦 Архив: исторические итоги | не трогать (архив) |
| `ARCHITECTURE.md` | Карта ответственности: контуры, модули, порты, потоки, инварианты | при изменении архитектуры |
| `archive/AUDIT_2026-12-04.md` | 📦 Архив: аудит 04.12 (состояние, дефекты, оценки) | не трогать (архив) |
| `CHANGELOG.md` | Летопись изменений с доказательствами | после каждого этапа |
| `CLOUD_DEPLOY.md` | Развёртывание облака (VPS, Cloudflare) | при изменении облака |
| `DEV_RULES.md` | Регламент работы (v8, 44 правила) | при новом правиле |
| `DOC_STANDARD.md` | Стандарт оформления документации | при изменении стандарта |
| `AUDIT_2026-12-15.md` | Аудит проекта: 3 High / 4 Medium / 5 Low + доказательства | при следующем аудите |
| `AGENTS.md` (корень) | Операционная карточка для ИИ-агентов: что читать первым, жёсткие правила, карта файлов | при смене правил/очереди |
| `archive/FACT_BASE_2026-12-04.md` | 📦 Архив: факт-база замеров 04.12 (живое → `FACTS_GENERATED.md`) | не трогать (архив) |
| `FILES_INDEX.md` | **Этот файл** — справочник файлов | при добавлении/удалении файла |
| `HARDWARE_PASSPORT.md` | Железо: ТТХ, пины, замеры | при изменении железа |
| `INSTRUCTION_FOR_DUMMIES.md` | Для чайников: словарик терминов, ориентация, карта канона (+ §12 диаграммы) | редко |
| `archive/KNOWLEDGE_BASE.md` | 📦 Архив: суть/цели/решения (впитано в `ARCHITECTURE` §1/§9) | не трогать (архив) |
| `archive/MASTER_FACTS.md` | Устарел → `FACTS_GENERATED.md` | не трогать (архив) |
| `NETWORK.md` | Карта сети: роутеры, Wi-Fi, DHCP, Tailscale | при изменении сети |
| `OTA_SAFETY_NOTES.md` | Заметки по безопасности OTA | при изменении OTA |
| `archive/PROJECT_FILES_GUIDE.md` | Старая карта файлов (устарела → `FILES_INDEX`) | не трогать (архив) |
| `README.md` | Указатель по `docs/` и архиву | при изменении навигации |
| `RMA_EVIDENCE_2026-12-12_v2.md` | RMA Kingston Fury 3200 (v2, актуальный) | при RMA |
| `FACTS_GENERATED.md` | Живые факты из замеров (авто, `gen_facts.ps1`) | не редактировать вручную |
| `archive/RMA_EVIDENCE_2026-12-12.md` | 📦 Архив: v1 (битая кодировка) | не трогать (архив) |
| `ROADMAP.md` | Этапы и критерии приёмки (P0–P3) | при планировании |
| `RUNBOOK.md` | Типовые сценарии: перезапуск, откат, диагностика WHEA | при новом сценарии |
| `VOICE_TEST_SCENARIO.md` | Сценарий голосовой проверки (8 команд) | при изменении теста |

### Корень

| Файл | Назначение |
|---|---|
| `README.md` | Вход в проект: состав, состояние, быстрые команды |

### Прочее

| Файл | Назначение |
|---|---|
| `tools/cleanup_plan.md` | План уборки (архив) |
| `workspace/MASTER_CONTEXT.md` | Слепок контекста (собирается `sync_johnny`) |

## 4. Данные (.json)

| Файл | Назначение | Кто пишет | Когда трогать |
|---|---|---|---|
| `state.json` | Состояние системы (режим, счётчики) | `pc_agent.py` | при изменении состояния |
| `workspace/lessons_learned.json` | Уроки самообучения (правила) | `core/self_learning_engine.py` | при изменении уроков |
| `workspace/ups_task_buffer.json` | Буфер задач ИБП (СБГЭ) | `core/failover_power_grid.py` | при изменении СБГЭ |
| `workspace/llm_cache.json` | Кэш LLM (TTL 24ч) | `_call_gemini_proxy` | при изменении кэша |
| `ha-config/.storage/*.json` | Состояние Home Assistant | HA | **не трогать** (секреты) |

## 5. Бинарники (.bin, .zip)

| Файл | Размер | Назначение | Когда трогать |
|---|---|---|---|
| `xiaozhi-esp32/build/xiaozhi.bin` | 2.8 МБ | Прошивка (сборка) | после сборки |
| `xiaozhi-esp32/build/generated_assets.bin` | 5.2 МБ | Ассеты (голоса, шрифты) | после сборки |
| `xiaozhi-esp32/build/ota_data_initial.bin` | 8 КБ | OTA-данные | после сборки |
| `firmware-backup/factory_16mb_backup.bin` | 16 МБ | Заводской дамп (откат) | **не трогать** |
| `workspace/kingston_rma_evidence.zip` | — | RMA-доказательства | при RMA |

## 6. Журналы (.log, .jsonl)

| Файл | Размер | Кто пишет | Ротация |
|---|---|---|---|
| `logs/bridge_watchdog.log` | 359 КБ | `bridge_watchdog.py` | 1 МБ × 3 |
| `logs/esp32_live.log` | 3.7 МБ | `core/esp32_serial_logger.py` | trim 5 МБ |
| `logs/esp32_serial_logger.log` | 124 Б | `core/esp32_serial_logger.py` | 5 МБ × 3 (правило 18) |
| `logs/mcp_pipe.log` | 95 КБ | `mcp_pipe.py` | 1 МБ × 3 |
| `logs/pc_agent.err.log` | 110 КБ | `pc_agent.py` | 5 МБ × 3 |
| `logs/johnny_audit.jsonl` | 796 КБ | `pc_agent.py` | 5 МБ × 3 |
| `logs/ai_decisions_audit.jsonl` | 344 КБ | `pc_agent.py` | 5 МБ × 3 |
| `logs/sbge_failover_audit.jsonl` | 10 КБ | `core/failover_power_grid.py` | ручная |
| `logs/pythonw_diag.log` | 1.5 МБ | сторож | 2 МБ × 3 |
| `logs/watchdog_guard.log` | 13 КБ | сторож | ручная |
| `logs/ota_server.log` | 7.5 КБ | OTA-сервер | ручная |

**Разовые (маленькие, <1 КБ):** `build_johnny_fw.log`, `docker_pull_idf.log`, `esp32_serial.log`, `lvs_stderr.log`, `lvs_stdout.log`, `update_project_diary.log`, `voice_server_debug.log`, `voice_server_stderr.log`, `voice_server_stdout.log` — **можно** **в** **`archive/logs/`** .

## 7. Секреты (не в git)

| Файл | Назначение |
|---|---|
| `.env` | 17 ключей (главный источник) |
| `vault.dpapi` | DPAPI-сейф (дополняет `.env`) |
| `ha-config/secrets.yaml` | Секреты Home Assistant |
| `ha-config/.storage/` | Состояние HA (секреты) |
| `firmware-backup/` | Заводской дамп |
| `vpn-config/` | VPN-конфиги (не используется) |

## 8. Конфиги

| Файл | Назначение |
|---|---|
| `xiaozhi-esp32/sdkconfig` | Конфигурация для QEMU |
| `xiaozhi-esp32/sdkconfig.docker` | Конфигурация для prod-сборки |
| `xiaozhi-esp32/sdkconfig.defaults.esp32s3` | Дефолты платы |
| `xiaozhi-esp32/main/idf_component.yml` | Зависимости (74) |
| `xiaozhi-esp32/partitions/v2/16m.csv` | Разметка флеша |
| `docker-compose.yml` | Docker (HA, Silero, sandbox) |
| `requirements.txt` + `requirements.lock.txt` | Python-зависимости: прямые (пины) + полный слепок venv |
| `.gitignore` | Игнор (временные файлы) |
| `.github/workflows/ci.yml` | CI (Docs-as-Code + ruff + pytest), windows-latest |
| `.gitattributes` | `* text=auto eol=lf` |
## Структура (пересмотр 16.12.2026)

- **Корень — только точки входа:** `pc_agent.py`, `mcp_pipe.py`, `bridge_watchdog.py`, `ntfy_inbox_listener.py`.
- **`core/` — библиотечные модули (9):** `redline_guard.py`, `self_learning_engine.py`, `system_analytics.py`, `failover_power_grid.py`, `cloud_sentinel.py`, `vision_inbox.py`, `dpapi_vault.py`, `esp32_serial_logger.py`, `local_voice_server.py`. Импорт: `from core import <модуль>`.
- **`tools/archive/` — одноразовые патч-скрипты (14):** `patch_*_<дата>.py`, `patch_stage*.py`. Не удалять, не запускать без нужды.
- **Карта и гейт:** `tools/gen_project_map.ps1` → `docs/PROJECT_MAP.md` (генерируется, руками не править) + `-Check` для pre-commit/CI.

| Новый файл | Назначение |
|---|---|
| `tools/gen_project_map.ps1` | Карта проекта + гейт структуры (`-Check`: сироты, мусор, недокументированные) |
| `tools/move_to_core.py` | Разовый перенос модулей в `core/` с правкой импортов (16.12) |
| `tools/tidy_env.ps1` | Порядок в `.env`: разделы, отчёт о дублях и сиротах (значения не печатает) |
| `tools/rotate_ha_token.ps1` | Ротация долгоживущего токена Home Assistant |
| `tools/netlify_set_env.ps1` | Заливка переменных на релей из `.env` (значения маскируются) |
| `tools/scan_secrets_in_logs.py` | Поиск секретов открытым текстом в логах/бэкапах (находка 06.12) |
| `tools/patch_ruff_plw1510.py`, `tools/patch_s110_logging.py` | Патчеры линта (см. `AI_NOTES.md`, 16.12) |
| `tests/test_inbox_auth.py` | Тесты авторизации инбокса :8787 |

## Мелкие уборки 16.12.2026

- `cloudflare/worker.js` → `tools/archive/cloudflare/`; корневой `archive/tools/*.ps1` (3) → `tools/archive/`.
- Создан `tools/tidy_data.ps1` — политика бэкапов/логов (30 дней → месячные архивы; dry-run по умолчанию).
- Исправлена **ложная тревога линтера** доков: он не схлопывал двойные дефисы в якорях, хотя GitHub для заголовков вида `(архитектура + потоки)` даёт именно `--`.
- `build/` (пустой), `archive/` (после переноса), `.continue/` (пустой) — остались пустыми каталогами: удаление за владельцем.
