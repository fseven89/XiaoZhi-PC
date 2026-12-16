# XiaoZhi-PC — заметка для ИИ-ассистента (читать первой)

> Статус: 🟡 живой · Обновлено: 2026-12-15

Обновлено: 2026-12-04 23:30. Этот файл прикладывается в начале каждой сессии. Правду о состоянии дают **замеры**, а не документы и не отчёты ИИ.

## 1. Что за проект (в одном абзаце)

Гибридный голосовой ассистент «энграмма Джонни Сильверхенда»: терминал ESP32-S3 (колонка на столе) ↔ облако `api.xiaozhi.me` (ASR/LLM/TTS) ↔ ПК-узел `C:\XiaoZhi-PC` (MCP-агент с 45 инструментами, сторож, Docker, Ollama). Плюс облачный сторож в Cloudflare Worker: пульс ПК и тревоги в ntfy, когда ПК выключен.

## 2. Проверить состояние за минуту

**Перед выходом из дома — предполётная проверка:**

```powershell
.\tools\preflight_johnny.ps1            # ≈20 с; код выхода 0 = готов, 1 = есть блокеры
.\tools\preflight_johnny.ps1 -Fix       # если контур лежит — поднимет через sync_johnny.ps1
```

Проверяет: 5 синглтонов · пять портов · heartbeat моста · подключение к облаку · `/sbge-status` · 3 контейнера · COM6 и свежесть телеметрии · паники за сутки · питание ПК · диск · бэкапы · чистоту git · состояние автозапуска.

```powershell
.\sync_johnny.ps1                                                   # pytest + рестарт + слепок (≈33 с)
Get-CimInstance Win32_Process -Filter "Name='python.exe' or Name='pythonw.exe'" | Group-Object { ($_.CommandLine -split '\\')[-1] } | Select Count,Name
8090,8010,8123,8787,11434 | ForEach-Object { "{0}: {1}" -f $_, (Get-NetTCPConnection -LocalPort $_ -State Listen -EA SilentlyContinue).LocalPort }
Get-Content C:\XiaoZhi-PC\logs\esp32_live.log -Tail 20               # SRAM, АКБ, состояния платы
docker ps                                                            # 3 контейнера
```

Ожидаемо: **5 логических синглтонов** (каждый в паре venv-лаунчер→интерпретатор), все пять портов слушают, SRAM ~125 КБ свободно, АКБ 95–97, паник за сутки нет.

Облако:
```powershell
# ⚠️ С 15.12: Worker недоступен (*.workers.dev заблокирован) — команда вернёт ошибку
$s=(Select-String -Path C:\XiaoZhi-PC\.env -Pattern '^CLOUD_HEARTBEAT_SECRET\s*=\s*(.+)$').Matches.Groups[1].Value.Trim()
(Invoke-WebRequest 'https://blue-pond-f7d4.justmiker.workers.dev/sbge-status' -Headers @{'X-SBGE-Token'=$s}).Content
```
⚠️ **Сейчас не работает:** домен `*.workers.dev` заблокирован (15.12). Telegram переехал на релей `https://johnny-tg-relay.netlify.app`, тревога ждёт **P3.27** (Netlify Functions + Blobs + cron). Живое состояние — `logs/bridge_watchdog.log` и `AI_NOTES` раздел 15.12.

## 3. Где что лежит (карта документации)

| Вопрос | Документ |
|---|---|
| Кто за что отвечает, потоки, точки отказа, инварианты | `ARCHITECTURE.md` |
| Живые факты (авто) | `FACTS_GENERATED.md` (снимок 04.12 — `archive/FACT_BASE_2026-12-04.md`) |
| Состояние, дефекты, оценки по 10 критериям, оптимизации | `archive/AUDIT_2026-12-04.md` |
| Все идеи и работы со статусами | `ROADMAP.md` |
| Правила работы | `DEV_RULES.md` |
| Железо и пины | `HARDWARE_PASSPORT.md` |
| Сеть, роутеры, Tailscale | `docs/NETWORK.md` |
| Летопись изменений | `CHANGELOG.md` |
| Порядок чтения и архив | `README.md` (в этой папке) |

## 3b. Карта ФАЙЛОВ проекта (что за что отвечает, где копать)

| Файл/папка | Что это | Когда копать |
|---|---|---|
| `pc_agent.py` | Ядро ПК-агента: 45 MCP-тулов, redline, бэкапы, Telegram/ntfy | логика агента, тулы, безопасность |
| `mcp_pipe.py` | Мост облако↔ПК: async-трубы stdin/stdout↔WebSocket | разрыв связи, трубы, heartbeat |
| `bridge_watchdog.py` | Сторож: следит за контуром, перезапускает, пульс в облако | контур лежит, автоперезапуск |
| `core/redline_guard.py` | Фильтр точки невозврата + DLP (секреты наружу) | блокировки команд, подтверждение кодом |
| `core/self_learning_engine.py` | Самообучение: анализ логов, извлечение уроков | уроки, battery eco |
| `core/dpapi_vault.py` | Сейф DPAPI (дополняет .env, не перекрывает) | секреты, vault |
| `sync_johnny.ps1` | Единая синхронизация: pytest→мост→слепок→git | запуск всего контура |
| `tools/preflight_johnny.ps1` | Предполётная проверка (9 разделов) | «готов ли Джонни к работе» |
| `tools/patch_stage2_firmware.py` | Патч прошивки (порог, ota_in_progress_, комментарии) | правки xiaozhi-esp32 |
| `tools/analyze_minidumps.py` | Анализ дампов BSOD (коды + драйверы) | краши Windows |
| `tests/` | 31 тест (conftest изолирует прод-пути) | проверка после правок |
| `ha-config/` | Home Assistant: configuration.yaml, automations.yaml, .storage | сущности HA, автоматизации |
| `xiaozhi-esp32/` | Клон прошивки (сборка ЗАБЛОКИРОВАНА до стабилизации) | прошивка, OTA |
| `secrets/.env` | Секреты (17 ключей), главнее vault.dpapi | токены, ключи |
| `backups/` | ZIP-бэкапы (ротация 5) + .bak файлов | откат, история |
| `logs/` | Журналы: watchdog, audit, events | диагностика |
| `workspace/` | Рабочая папка агента (MASTER_CONTEXT.md, notes.md) | слепок контекста |
| `docs/` | Документация: AI_NOTES, ARCHITECTURE, README + archive | контекст, карта |

## 4. Состояние на 04.12.2026 23:30

**Работает:** ПК-агент (45 тулов), сторож и мост, OTA-сервер :8090, Silero TTS :8010, Home Assistant :8123 (108 сущностей, 25 недоступны), inbox :8787, Ollama :11434, Telegram через Worker, ntfy, Tailscale; облачный каскад на Вводе №1 (DeepSeek); тревоги доходят на телефон.

**Не работает / открыто:** хост нестабилен (28 событий WHEA «memory, corrected», 26 баг-чеков, неожиданные выключения) — **MemTest86 пройден 08.12 (9ч, 0)**, но **WHEA 47** (Kingston Fury нестабильна); плата теряла USB трижды (в журнале логгера 1 181 неудачное открытие COM6); `johnny-tuned` галлюцинирует; гараж офлайн; 25 сущностей HA недоступны; прошивка **2.7.0 прошита** (wake word работает).

## 5. Ловушки, которые уже ломали сессии (не наступать)

1. **`.env` против `vault.dpapi`.** Сейф раньше перекрывал `.env`, правка ключа молча не доезжала. Сейчас `.env` читается первым с `override=True`, сейф только дополняет. **Если правите секрет — процесс надо перезапустить.**
2. **Два чека на PowerShell.** Сессия ИИ работает в PowerShell 7.7.0, а `pc_agent.run_safe_powershell` вызывает `powershell.exe` — это Windows PowerShell 5.1. Оба утверждения верны каждое в своём контексте.
3. **Порог wake word 0.45** — **снят** в **2.7.0** (`custom_wake_word.cc:140-147`, `< 0.30f`). **Можно** **поднять** **до** **0.48** (через `sdkconfig.docker:1166` + пересборка).
4. **`ota_in_progress_` выставляется** в **2.7.0** (`application.cc:1334`), проверяется в `mcp_server.cc:177,200` — защита от двойного OTA **работает**.
5. **QEMU читает `sdkconfig`, сборка — `sdkconfig.docker`** (различие в AFE wake word). Симуляция проверяет не то, что прошивается.
6. **Второй клон прошивки** (`workspace/xiaozhi-esp32`) — **удалён 11.12** (P2.7), поиск и бэкапы ускорены.
7. **Минидампы не дают виновника** по строкам: там список модулей, а не причина. Нужен WinDbg с символами.
8. **`capture_esp32_logs`** работает только через паузу логгера, и открывать порт можно лишь без дёргания DTR/RTS — иначе плата перезагружается (исправлено).
9. **Тесты** изолированы (`tests/conftest.py`) — не возвращайте им прод-пути.
10. **Отчёты ИИ** (`full_system_audit`, `ai_comparison`, `crash_report`) — гипотеза, не доказательство (правило 9).

## 6. Правила в работе (полностью — `DEV_RULES.md`)

QEMU-first · сборка только с `-D SDKCONFIG=/project/sdkconfig.docker` · правка подтверждается `git diff -w` · бэкап вне репозитория перед правкой · `.py/.md/.json/.h/.cc` — UTF-8 без BOM, `.ps1` с кириллицей — с BOM · секреты не покидают ПК · один фоновый процесс одного типа · URL и IP голосом не произносить · пины 38, 21, 19/20, 26..37 не трогать · не вызывать `nimble_port_deinit()`.

## 7. Открытые вопросы (решения нет)

1. **Автозапуск — решён 04.12, уточнён 08.12:** задача `XiaoZhi-MCP-Bridge` (`pythonw.exe` → `bridge_watchdog.py`, триггеры Logon+Boot, RunLevel Limited, `MultipleInstances=IgnoreNew`). **08.12 задача была отключена** (LastResult 267014 = «отключена») — снова включена (`Enable-ScheduledTask`). Дети (труба, логгер, инбокс) стартуют без окон через `CREATE_NO_WINDOW`. **ВАЖНО (08.12):** `pythonw.exe` форкается — создаёт дочерний процесс с той же командной строкой (дерево: svchost→pythonw→pythonw). Это даёт дублей сторожей, которые не отсекаются мютексом (гонка при одновременном форке). Решение в работе: переход на `python.exe` + `CREATE_NO_WINDOW` (вариант B) и/или задержка перед запуском в задаче (вариант C).
2. **MemTest86 — ПРОЙДЕН 08.12 (9 часов, 0 ошибок).** ⚠️ Поправка 10.12: «чистый» MemTest86 НЕ означает стабильную память — ловит только мёртвые ячейки, не маргинальную нестабильность. Диагноз 10.12: WHEA 47 (Memory) продолжается → память Kingston Fury нестабильна. **Сборка и прошивка СНОВА ЗАБЛОКИРОВАНЫ до замены RAM.**
3. Промпт агента на xiaozhi.me: убрать `system_self_heal` (такого тула нет).
4. **Два каскада ИИ (11.12):** `_call_gemini_proxy` (`pc_agent.py`: Cloudflare → ProxyAPI) и `failover_power_grid.execute_with_avr` (Ollama → DeepSeek → GPT-4o-mini → Ollama). `pc_agent` вызывает **свой** каскад в `compare_ai_brains`, `delegate_deep_task`, `ask_coder_pro`; `failover_power_grid` — только через `sbge_query` / `sbge_telemetry` / `ask_johnny_resilient`. **Требует решения:** свести в один или чётко разделить (СБГЭ — для голоса, `_call_gemini_proxy` — для тулов).

5. **`cloud_sentinel.py` — решён 06.12 (не развёртывать):** VPS-демон (порт 8765, heartbeat + тревога ntfy при молчании ПК >90 с) оставлен как dormant-заготовка. Причины: (а) облачного VPS сейчас нет — контур локальный; (б) дефолтный секрет `johnny_sbge_2077` слабый, в прод так нельзя; (в) heartbeat-отправитель на стороне домашнего ПК не реализован. Вернуться к развёртыванию только при появлении VPS + сильном секрете в .env + отправителе пульса.



### 7.1. Видение ИИ (из VISION_AI.md, перенесено 12.12.2026)

**Что сделано правильно:**
- QEMU-first + pytest (31 тест) + redline/DLP + бэкап перед каждой правкой — зрелость уровня продакшн-команды.
- `AI_NOTES` как handoff между сессиями — правильный паттерн.
- Preflight за ~20 секунд — операционная гигиена.
- Каскад СБГЭ с `prefer_local=True` — экономия токенов.
- Разделение «канон в корне / рабочие в docs / архив» — структура чистая.

**Ключевые риски (по убыванию):**
1. **Единая точка отказа — ноутбук.** Весь функционал висит на ПК, который нестабилен (WHEA 47). Проект «всегда-онлайн», хост — не сервер.
2. **Слишком много движущихся частей** для соло-разработчика (ESP32 + облако + ПК + Docker + Ollama + Cloudflare Worker + HA + Tailscale = 7+ подсистем).
3. **Документация живёт своей жизнью** (26+ файлов, дважды чинили расхождения). Документ должен быть короче кода.
4. **Секреты в `_audit/report.txt`** (JWT, sk-, токен бота). **Удалено 08.12**, но урок.
5. **Экономика LLM** — платный proxyapi.ru при живом локальном Ollama.

**Приоритеты модернизации:**
| Этап | Что | Почему первым |
|---|---|---|
| 0 | ✅ **В работе (10.12):** RMA на Kingston Fury | блокер №1 |
| 1 | ✅ **Сделано (08.12):** убрать `_audit/report.txt` | безопасность не ждёт |
| 2 | ✅ **Сделано (10.12):** патч `johnny-local` → `johnny-tuned` | экономия токенов |
| 3 | ⏳ Встроить `execute_with_avr` (СБГЭ) в боевой поток | сейчас только при ручном вызове |
| 4 | ⏳ Динамическая подгрузка описаний тулов | режет контекст, ускоряет LLM |
| 5 | ✅ **Сделано (11.12):** DOC_STANDARD + lint | убирает расхождения |

**Принцип:** «Снизить амбицию, повысить надёжность». Не добавлять фичи, пока контур не переживает неделю без касания руками.


### 7.2. Заикание Джонни — UDP-потери (12.12.2026)

**Симптом:** в конце длинного диалога (космос, 14:03) Джонни **заикается** и **не отвечает**. В логе: `MQTT: Received audio packet with wrong sequence: N, expected: N-1` (N = 81, 162, 251, 358…).

**Причина:** UDP-пакеты (Opus-аудио) приходят **не по порядку** или **с потерями**. Это **не** прошивка (2.7.0), **не** Wi-Fi (RSSI **-50…-69** — норма), а **серверная** (xiaozhi.me, UDP **не гарантирует** доставку).

**Что проверено:**
    - `App version: 2.7.0` — OTA **применилась**.
    - `Wake word detected: Джонни` — **работает**.
    - `RSSI: -50…-69` (канал 1) — **норма** (2.4 ГГц).
    - `wrong sequence` — **следствие** UDP-потерь, **не** ошибка прошивки.

**Варианты решения:**
    | Вариант | Действие | Шанс |
    |---|---|---|
    | 1. Игнорировать | Заикание — косметика, диалог работает | 100% (заикание останется) |
    | 2. **WebSocket** | xiaozhi.me → Devices → Protocol → **WebSocket** (TCP retransmit, без потерь) | **Средний** (если сервер позволяет) |
    | 3. Сменить сервер | xiaozhi.me (UDP) → платный (WebSocket/TCP) | Низкий (не хочешь платить) |

**Решение:** **игнорировать** (вариант 1). Заикание — редко (1 раз в несколько диалогов). Если станет критично — **попробовать WebSocket** (вариант 2, **серверная** настройка, **не** прошивка).


## ✅ Итог 15.12.2026 — VS Code + Continue (аудит и настройка)

**VS Code (23 расширения):** аудит — крашей нет (`exthost.log` чист), дубли убраны (Black/isort), **Ruff** — единый форматтер; исключения watcher/search (`venv/build/managed_components/.espressif/logs`); `telemetry off`; убраны орфаны gemini/claude. Добавлены `.vscode/tasks.json` (7 задач: QEMU/сборка/OTA/preflight/sync/lint/validate) и `.vscode/extensions.json`.
- `c_cpp_properties.json`: локальный xtensa gcc 13.2.0 + `build/config` + forcedInclude `sdkconfig.h` + IDF-компоненты. ⚠️ Docker-`compile_commands.json` (пути `/opt/esp/...`) **НЕ подключаем** — для Windows-IntelliSense не годится.
- **Решение по ESP-IDF — вариант (б):** сборка только в **Docker** (`build_johnny_fw.ps1`), локальный `python_env` не ставим; VS Code — для кода/IntelliSense. В workspace: `cmake.configureOnOpen: false`.

**Continue 2.0 (RF-friendly):** канон `tools/continue/config.yaml` → `~/.continue/config.yaml`. Модели: локальные Ollama (`qwen2.5-coder:7b` — код; `johnny-tuned` — персона; `qwen2.5-coder:1.5b` — Tab; `nomic-embed-text` — embed) + ProxyAPI (`deepseek-chat`, `gpt-4o-mini`, `api.proxyapi.ru`). Есть rules/prompts/subagent-«агенты», docs, MCP `filesystem`. Ключ — в `~/.continue/.env` (`PROXYAPI_RU_KEY`), **не** в yaml. Валидатор — `tools/continue/validate.ps1`.
- ⚠️ Эмбеддинги Ollama конфликтуют с проектом (он держит `johnny-tuned` `keep_alive:24h`) → задано `OLLAMA_MAX_LOADED_MODELS=2` (нужен **перезапуск Ollama**).
- ⚠️ `xiaozhi-esp32` — **вложенный** репо, идёт **merge** (ahead 4 / behind 45), конфликт `main/mcp_server.cc` — отложено по решению владельца.

Открыто: xiaozhi-esp32 merge · перезапуск Ollama · «C/C++: Reset IntelliSense Database».

**Дополнение (оптимизация):** добавлен `.devcontainer/devcontainer.json` (образ `espressif/idf:release-v6.0` → IntelliSense совпадает со сборкой + `idf.py` из VS Code); форматирование C/C++ по `xiaozhi-esp32/.clang-format` (`C_Cpp.clang_format_style: file`, без авто-формата при сохранении); Continue `qwen2.5-coder:7b` contextLength 16384→8192; рекомендация `ms-vscode-remote.remote-containers`.

**Чистка сервисов (15.12):** Ollama — удалены `llama3.1:8b`, `qwen2.5:7b-instruct` (~9.6 ГБ), `johnny-local` оставлен (нужен проекту); удалён висячий Docker-образ `mcp/playwright` (1.44 ГБ). В `docker-compose.yml`: HA пин `2026.11.2`, ротация логов (json-file 10m×3), healthcheck для silero (бэкап в `backups\`). Аудит: `workspace/DOCKER_HA_AUDIT_2026-12-15.md`. Доп.: `.wslconfig` memory 4→6 ГБ, processors 4→6 (вступит после `wsl --shutdown`); HA `recorder.purge_keep_days=10` (после рестарта HA).

**⚠️ HA — потеря данных (07.12) и бэкапы (15.12):** `core.config_entries` был **забит нулями** (сбой записи на диск, 07.12) → «пропали интеграции»; владелец восстановил (Sonoff / justmiker@gmail.com + Xiaomi MIoT uid 1630593266; MIoT требует верификации входа). Настроены автобэкапы: `tools/backup_ha.ps1` → `backups\ha\` (задача `XiaoZhi-HA-Backup`, ежедневно 03:00, хранит 10); `pc_agent.py::_create_auto_backup` теперь включает `ha-config`. Детали: `workspace/HA_RECOVERY_BACKUPS_2026-12-15.md`.

**🔴 Блокер Cloudflare (15.12, только фиксация — решений нет):** Worker `blue-pond-f7d4.justmiker.workers.dev` недоступен из домашней сети — TCP/TLS таймаут/сброс, при том что `cloudflare.com`/`1.1.1.1` = 200 ⇒ **DPI-блок `*.workers.dev` (РФ)**. Ломает пульс СБГЭ (`bridge_watchdog.py`) и Telegram-уведомления (оба шли через воркер). Варианты: Custom Domain (нужен домен) / VPS + `cloud_sentinel.py` / Tailscale. Детали: `workspace/CLOUDFLARE_2026-12-15.md`. Отдельно: токен Telegram-бота — открытым текстом в `ha-config\secrets.yaml` (ротировать).

**➡️ Решение выбрано (15.12, бесплатно, без домена и VPS):** замер доступности с домашнего хоста — `netlify.app` ✅, `hc-ping.com` ✅, `onrender.com`/`railway.app`/`github.io` ✅, а `workers.dev`/`pages.dev`/`vercel.app`/`fly.dev` ❌. Значит: **Telegram → релей на Netlify Functions** (`netlify/functions/tg.mjs`, прозрачный прокси в Bot API), **тревога → healthchecks.io** (dead-man's-switch вместо пульса в Worker). Файлы готовы, ждут деплоя владельцем (аккаунт Netlify бесплатный). Локальный обход DPI фрагментацией ClientHello — проверен, **не работает** (см. сессию 15.12).

**✅ Telegram восстановлен (15.12):** релей задеплоен — `https://johnny-tg-relay.netlify.app` (Netlify Function `netlify/functions/tg.mjs`, деплой через `netlify deploy --prod --dir .`). Проверено: `getMe` → 200 `ok:true` (`Xiaohzi_PC_bridge_bot`), тестовое сообщение доставлено (message_id 184). `.env`: `TELEGRAM_API_BASE` пере-keyed с воркера на релей. Заметка: Netlify-сайт по умолчанию был закрыт логином (account `sso_login`) — снято владельцем в Team settings → Visitor access. **Осталось:** тревога (healthchecks.io) + рестарт контура.

**Netlify — что ещё можно (15.12, внесено в ROADMAP P3.27–P3.33):** заменить Worker целиком (Functions + Blobs + Scheduled Function: пульс, `/sbge-status`, cron-тревога); статус-страница «Джонни» с телефона; фото-инбокс вне дома; фан-аут уведомлений (Telegram+ntfy+e-mail); документация как сайт; релеи для других блокировок (шаблон `tg.mjs`); Telegram-webhook вместо polling. Лимиты free: cron ≥ 1 мин, функция ≤ 30 с, расписания — только на publish-деплое.

**Блок P0 + P1.9 (15.12):** **P0.3 закрыт** — `requirements.txt` (прямые, точные пины) + новый `requirements.lock.txt` (`pip freeze`, 81 пакет, Python 3.15); версии ядра сходятся, pytest 31/31. **P0.4/P0.6/P0.9 — уже сделаны в коде** (проверено, ROADMAP отражает): `build_johnny_fw.ps1` — рабочий скрипт (`docker compose --profile firmware ... -D SDKCONFIG=/project/sdkconfig.docker build`); атомарная запись `os.replace` в `self_learning_engine.py`/`failover_power_grid.py`; лок сторожа заменён именованным мютексом v10 (08.12). **P1.9 закрыт** — fallback `TELEGRAM_API_BASE` = `https://api.telegram.org` в обоих местах.

**INSTRUCTION_FOR_DUMMIES сжат (15.12):** 38,1 → **17,5 КБ** (533 → 292 строки). Оставлены: §0 словарик терминов, §1–§4 (что это / три контура / карта канона / «если коротко»), §12 диаграммы (на неё ссылается README — анкер сохранён) и §13 git. Разделы 6–11 удалены как дубли канона (нумерация намеренно не сплошная), §12.2/§12.3 сжаты до ссылок на `ARCHITECTURE` §4 и `FILES_INDEX`. Поправлены ссылки-потребители: `DEV_RULES` (26 + проверки), `RUNBOOK` §6, `FILES_INDEX`. Бэкап: `backups\INSTRUCTION_FOR_DUMMIES.20261215-215325.md`.

**Аудит проекта (15.12):** `tools/audit_project.ps1` + `docs/AUDIT_2026-12-15.md` — **3 High / 4 Medium / 5 Low / 9 ✅** (контур здоров: pytest, бэкап, порты, плата). **H1 закрыт (P0.12):** аудит-лог хранил секреты — `_log_event` писал `args` сырыми, `_redact_secrets` знал только 6 значений `.env`. Правка: `_redact_obj(args)` + 6 форматов (`sk-`, JWT, `bot…:`, `cfut_`, `ghp_`, `key=value`), лог вычищен (3 строки из 2311) + бэкап, 4 теста → **pytest 35/35**. Контрольный скан: 0 секретов в логах. Осталось: H2 тревога (P3.27), H3 токен бота (P1.8).

**P0.13 порты/инбокс (15.12):** инбокс :8787 был **без авторизации** и без лимита размера (`rfile.read(clen)` — DoS клиентским заголовком). Добавлен `INBOX_UPLOAD_TOKEN` (`?k=` или `X-Inbox-Token`; пусто = предупреждение в лог) и лимит 25 МБ (403/413). OTA проверен — отдаёт только `/xiaozhi.bin*`. Новый `tools/firewall_scope_ports.ps1`: Allow-правила только для профиля Private (дома Private, в публичной сети порты закрыты). 4 теста → pytest **39/39**. Ссылка инбокса теперь `http://192.168.0.6:8787/?k=<INBOX_UPLOAD_TOKEN>`; правила брандмауэра — `-Apply` от админа.

**P1.8 токен бота (15.12):** корень утечки — HA слал уведомления через **мёртвый Worker**, а URL с токеном лежал в `ha-config/secrets.yaml`. Теперь: `!env_var TELEGRAM_NOTIFY_URL`/`NTFY_NOTIFY_URL` в `configuration.yaml`, значения в `.env`, контейнер получает их через `docker-compose.yml` (пересоздан, 200, ошибок нет); `secrets.yaml` без токена (скан чистый). Готов `tools/rotate_telegram_token.ps1` (скрытый ввод, бэкап, проверка `getMe` через релей). **Осталось:** `/revoke` в BotFather → запустить инструмент. Побочный эффект: HA-уведомления снова работают (через релей).

**Обзор возможностей (15.12, по запросу):** стек выбран верно (Python-клей + C++-прошивка), пересматривать языки не нужно: узкое место — облако, а не язык. Замером проверено, что из «железа» **не задействовано:** BLE (только Wi-Fi-провизор через `blufi`), световой сон и `esp_pm_configure` (в коде нет), ESP-NOW, свободные GPIO (1,2,3,11,12,17,41,42,47,48), контур батареи в `config.h` платы **не описан** (заявка из доков не подтверждена); PSRAM (`CONFIG_SPIRAM=y`) используется. Из софта — MCP `resources`/`prompts` не используются, у Ollama нет RAG по канону, HA без автоматизаций. Идеи оформлены как **P3.35–P3.43**.

**Эксперимент «глубокий аудит» (15.12, проверен по пунктам):** владелец дал Джонни задание на аудит → отчёты **не открывали файлы**. **Ложные утверждения:** «нет git» (факт 146 файлов + CI), «нет тестов» (39/39), «нет документации» (19), «нет логирования» (`RotatingFileHandler` в `mcp_pipe`); первый файл — код `os.walk` и выдуманные пути (`docker/docker-compose.yml`, `main.cpp`). **Но часть пунктов случайно верна** (модель угадала типовой чек-лист): нет лимитов ресурсов Docker (**P2.19**), дубли PS-хелперов «в 2 файлах» (**P2.20**), слабая валидация входа `mcp_pipe` (**P2.21**), «низкая модульность» (= наш M4), «нет обработки ошибок» (= наш M3: S110=48). Главный дефект — **перепутаны уровни:** ложное названо критическим, реальное — низким. Причина: аудит промптом без обязанности использовать тулы + тяжёлая задача в слабой модели. Задачи: **P3.44** (тул-аудит + гейт доказательств + маршрутизация + `verify_report`), **P3.45** (база разборов). Отчёты: `workspace/agent_reports_2026-12-15/`.

**Приём фото из Telegram сломан и починен (16.12):** владелец прислал фото → Джонни ответил **404**. Причина по коду: `ntfy_inbox_listener.py:142` качает файл по пути `{релей}/file/bot<token>/<path>`, а релей пропускал только `/bot…` → отдавал свой 404. Фикс: `tg.mjs` пропускает и `/file/bot…` (проверено: `/nope` — релейный текст, `/file/bot…/x` — телеграмный JSON-404, т. е. путь доходит до Telegram; `getMe` 200). **Нужна проверка владельцем:** прислать фото ещё раз. Урок: список разрешённых путей релея — узкое место, сверять с тем, что реально строит код.

**Приём фото из Telegram — сделано (16.12):** при загадочной «ошибке 443» выяснилось замером, что из домашней сети `*.netlify.app` **не пропускает потоки больше ~десятков КБ**: POST 32 КБ → нет ответа за 19 с, POST 200 КБ → обрыв на 65 343 байт, GET фото 129 КБ → ReadTimeout с «port=443»; запросы до функции Netlify не доходят вообще (их лимит 6 МБ). Контроль: `ntfy.sh` — PUT+GET 200 КБ байт-в-байт за 1,9 с, `api.proxyapi.ru` — 200 КБ ✓. Решение: релей `/tgfile?file_id=…` качает файл у Telegram на сервере и **перекладывает его в ntfy**, слушатель забирает из ntfy-потока и кладёт в инбокс — **проверено сквозняком** (`12:50:08 ntfy входящее: file_4.bin 8192 байт → сохранён`). Квоты ntfy.sh: 15 МБ/вложение, 100 МБ/посетитель, ~250 сообщений/день; Bot API — 20 МБ. Полезная мелочь: ntfy-поток при переподключении терял сообщения — добавлен `since=<последнее>`.

**Правила для ИИ (15.12):** создан `AGENTS.md` в корне — операционная карточка (что читать первым, 8 жёстких правил, карта «что где лежит», очередь); SOUL ассистента дополнен пунктом «Доказательство: утверждение без замера — не утверждение; чего не проверял — пиши «не проверял»» + реалии (Docker из Windows, порты, инструменты аудита). Осталось по **P3.46**: `docs/AI_RULES.md` + Continue/Modelfile/промпт Джонни.

**P3.27 пульс «дом жив» (16.12):** замер подтвердил диагноз — `CLOUD_VPS_URL` = мёртвый `blue-pond-*.workers.dev`, пульс уходил в таймаут. Решение на своём релее (без сторонних сервисов): `netlify/functions/tg.mjs` → `/beat` (токен `HEARTBEAT_TOKEN`, запись в Blobs), новый `netlify/functions/check.mjs` — scheduled `@every 5m`: молчание > `STALE_MIN`=15 мин → Telegram-тревога, возврат → «🟢 снова на связи», не чаще `ALERT_EVERY_MIN`=60 мин. На ПК: `bridge_watchdog.send_cloud_heartbeat` предпочитает `CLOUD_HEARTBEAT_URL` (старый путь — фолбэк), в `.env.example` добавлен ключ. Переменные сайта заливает `tools/netlify_set_env.ps1` (значения не печатаются). Добавлен `netlify/package.json` (@netlify/blobs ^11.1.13). **Осталось:** `netlify login` → деплой → проверка тревоги.

**P3.27 «дом жив» — сделано (16.12):** пульс идёт в релей (`/beat` → Blobs), тревогу шлёт cron-функция `check.mjs` (стандартный `*/5 * * * *`, а не `@every`), ручные прогоны — `/beat?k=…&check=1[&alarm=1]` и чтение состояния `?show=1`. **Замеры:** `age_min 0` (пульс есть), тревога доставлена (`sent:true`, message_id 193), «🟢 снова на связи» прислал сам cron, таймауты в мёртвый Worker прекратились. Грабли: после ротации токена у релея осталась **своя старая копия** → 401 (`netlify_set_env.ps1` + передеплой обязательны).

**Порядок в .env (16.12, по запросу владельца):** замер — 31 ключ, дубликатов ключей нет, но 2 комментария и порядок «как добавлялось»; реальные дефекты: мёртвый `CLOUD_VPS_URL` рядом с новым ключом (источник H2), дубли *значений* (токен бота в двух ключах, ntfy-топик в двух), 11 сирот (10×`ROUTER_*` + `LLM_PROVIDER`), дрейф `.env.example`. Сделано: `tools/tidy_env.ps1` (`-Check`/`-Fix`, значения не печатает) → **7 разделов, 32 ключа** (добавлен явный `HA_URL`), производные ключи помечены, сироты — в «архив»; значения сверены байт-в-байт с бэкапом; шаблон выровнен.

**⚠️ Утечка 16.12 (моя ошибка):** команда вывела значение `HA_TOKEN` (JWT) в консоль → попало в историю сессии. Правка: правило 4 `AGENTS.md` («никогда не печатать строки `.env` целиком»), новый `tools/rotate_ha_token.ps1`, ротация запланирована.

**M2+M3 (P2.15/P2.16) — долг ruff закрыт (16.12):** исходно 447 замечаний при «зелёном» CI (`--select F821,E9`). Сделано: `ruff.toml` (набор правил явный и общий для локальной проверки, хука и CI), механический проход **−172** автофиксом (`I001`, `UP009/020/006/045`, `RUF010`, `F401`, `W605`…), ручные: `PLW1510` 18 через скрипт `tools/patch_ruff_plw1510.py` (v1 вставлял аргумент первым → SyntaxError, откатили через git; v2 берёт позиции ИЗ ruff и дописывает в конец), `S110/S112` **52** через `tools/patch_s110_logging.py` (глухие `pass` → логируемые; файлам без логгера добавлен модульный). Осознанные исключения — в `ignore` с комментариями (кириллица RUF001/2/3, `%`-формат UP031, широкие `except` BLE001, `SIM115` и др.). **Итог: `ruff check .` → All checks passed!**, pytest 39/39. Грабли: (1) автофикс импортов вскрыл скрытый дефект `bridge_watchdog.py` — `_log` вызывался выше определения (NameError при сбое на модульном уровне) → логгер перенесён в начало; (2) при правке файлов скриптом позиции из ruff нужно брать ИЗ ruff, а вставки в начало файла делать ПОСЛЕ правок (иначе строки разъезжаются — наступил дважды).

**Ревизия структуры (16.12, по запросу владельца):** замер — 36 файлов в корне при 23 подкаталогах, 51 в `tools/` (без разделения «инструмент ↔ одноразовый патч»), 330 бэкапов (70 МБ); мусора и дублей по хэшу нет, все `.py` упомянуты в доках. Сделано: **корень = 4 точки входа**, библиотечные модули → `core/` (9 файлов, скрипт `tools/move_to_core.py`, 16 импортов поправлено, pytest 39/39), одноразовые патчи → `tools/archive/` (14, `git mv` — история сохранена), создан **`tools/gen_project_map.ps1`** (карта `docs/PROJECT_MAP.md` + гейт `-Check`), гейт подключён в CI, обновлены `docs/FILES_INDEX.md` и `docs/ARCHITECTURE.md`. Грабли: (1) сгенерированная карта сама «документировала» все файлы — проверку пришлось ужесточить (исключить PROJECT_MAP/FACTS_GENERATED из источников); (2) классификатор путал тесты и ручные инструменты с сиротами — роли уточнены. **Осталось: M4/P2.17** (распил `pc_agent.py` 1409 строк + `config.py`) и политика для `backups/`/`logs/`.

## ✅ Итог 15.12.2026 — Docs-as-Code: модернизация

**Хук версионирован:** `tools/githooks/pre-commit` + `tools/install_hooks.ps1` (`core.hooksPath=tools/githooks`); в хук добавлен `check_docs` (было только `lint_docs`).
**Инструменты:** `tools/docs_check.ps1` (lint+check) + VS Code task «Docs: lint + check»; `tools/rotate_ainotes.ps1` (dry-run по умолч.) — сессия 11.12 перенесена в `AI_NOTES_ARCHIVE.md`; `tools/gen_facts.ps1` → `docs/FACTS_GENERATED.md` (45 тулов, HA 2026.11.2, 5 моделей Ollama, WHEA 48ч=2).
**Чистка:** `docs/RMA_EVIDENCE_2026-12-12.md` (v1, битая кодировка) → `docs/archive/`; ссылки в `ROADMAP.md`/`FILES_INDEX.md` обновлены.
**Зафиксировано:** `DOC_STANDARD.md` §6 дополнен.
**CI работает (✅ #5, 315aac8):** `.github/workflows/ci.yml` (windows-latest, checkout@v5/setup-python@v6) — Docs-as-Code + ruff(F821/E9) + pytest; на push в `main`/PR/вручную. Предыдущие №1–4 падали на шаге pytest — вылечено (портируемые пути, skip wake-word вне репо, `redline_guard` граница `>=`).
**Волна 3:** реестр утверждений вынесен в `tools/claims.json` (9 пар; линтер читает файл). Консолидация: в архив ушли `MASTER_FACTS.md`, `PROJECT_FILES_GUIDE.md`, `AI_NOTES_ARCHIVE.md`, `AUDIT_2026-12-04.md`, `KNOWLEDGE_BASE.md`, `FACT_BASE_2026-12-04.md` (docs 24→18; суть KB влита в `ARCHITECTURE` §1/§9; роль живых фактов — `FACTS_GENERATED.md`, снимки в `archive/`); все ссылки переведены.
**Гигиена контура:** `sync_johnny.ps1` — уникальный pytest basetemp (битая `%TEMP%\pytest-xz` ломала старт); `pytest.ini` — `asyncio_default_fixture_loop_scope=function`; pytest 31/31, sync завершён.

**CI-фикс (15.12):** тесты читали абсолютный `C:\XiaoZhi-PC` → переведены на портируемый `Path(__file__).parents[1]` (`tests/conftest.py`, `tests/test_p15_coverage.py`); wake-word тест — `skip`, если нет `xiaozhi-esp32`; `redline_guard.verify_confirmation` — граница `>` → `>=` (детерминированное истечение при `ttl=0`).

**Бенчмарк ИИ (15.12):** `tools/ai_benchmark.py` → `workspace/ai_benchmark_2026-12-15.json`. **Находка и фикс: Ввод №1 (Cloudflare) отдавал HTTP 410 — модель `llama-3.1-8b-instruct` снята.** Переключён на бесплатный `@cf/meta/llama-3.3-70b-instruct-fp8-fast` (`.env` + дефолт в `pc_agent.py`) — теперь **3/3 на всех задачах** наравне с платным gpt-4o-mini. Локальная — 0/2 на анализе лога.

## ✅ Итог 13.12.2026 — сеть, разгрузка ПК, предполётная проверка

**Сеть:**
- **Xiaomi 4A (192.168.0.8):** 5 ГГц ширина `auto → 80 МГц`, канал **149** зафиксирован (ч/з API `xqnetwork/set_all_wifi`; ширина применяется **только при явном канале** — с `auto` роутер запрос принимает, но игнорирует). SSID/пароль/шифрование не менялись.
- **RV6699:** 2,4 ГГц канал `auto → 6`; DHCP-резервации: ноутбук `.6`, ESP32-S3 `.7`.
- Карта сети — `docs/NETWORK.md` (ссылка в README). ⚠️ В итоге 12.12 записано «ширину 5 ГГц не меняли» — теперь **изменено** (80 МГц).

**Разгрузка ПК:**
- Службы → **Disabled:** `GameInputRedistService`, `GamingServices`, `GamingServicesNet`, `ImControllerService`, `FvSvc`, `DiagTrack`, `WerSvc`, `PcaSvc`, `TrkWks`, `DusmSvc`, `MapsBroker`, `WMPNetworkSvc`, `InstallService`, `stisvc`, `SysMain`; → **Manual:** `ClickToRunSvc`, `NvContainerLocalSystem`.
- Убран автозапуск `MicrosoftEdgeAutoLaunch`; выключены «Виджеты» и подсказки Windows. Defender: исключение `C:\XiaoZhi-PC`. `.wslconfig`: `autoMemoryReclaim=gradual`, `sparseVhd=true`.
- Скрипты (все с `-Rollback`): `tools/trim_background.ps1`, `tools/disable_gaming_services.ps1`, `tools/optimize_more.ps1`; бэкапы конфигов — в `backups\`. **Не трогали:** Tailscale, RustDesk, Docker, Defender.

**Предполётная проверка (13.12 06:31, elevated):**
- ✅ 5 синглтонов · 5 портов (8090/8010/8123/8787/11434) · мост+облако XiaoZhi · 3 контейнера · COM6+телеметрия (SRAM 128 423, АКБ 100 %) · паник нет · питание от сети · диск 130 ГБ · бэкапы · автозапуск Running.
- ⚠️ Ложный `[FAIL] Синглтоны` при **неэлевированном** preflight — он не читает `CommandLine` процессов контура. Запускать `preflight_johnny.ps1` **от администратора**.
- **БЛОКЕР (вне дома):** ❌ Cloudflare Worker `blue-pond-f7d4.justmiker.workers.dev` не отвечает (`/sbge-heartbeat`, `/sbge-status` виснут; TCP 443 открыт) → пульс и тревоги ntfy **не работают**. Лечится передеплоем `cloudflare/worker.js` (`npx wrangler login && npx wrangler deploy`); CF-токена в `.env` нет.
- Открыто: Git 3 незакоммичено; `workspace/SERVER_OPTIONS_REPORT.md` — обзор вариантов сервера (не проект).

## ✅ Итог 17.12.2026 — P2.12, P2.13 (3/4), P2.14, INSTRUCTION (13 + 0)

**Сделано:**
- P2.12: `RUNBOOK.md` (перезапуск контура, откат прошивки, диагностика WHEA, preflight, быстрая проверка) — ✅ закрыт.
- P2.13: 3 из 4 тулов (`pc_get_token_usage` 29, `docker_container_stats` 18, `ha_set_automation` 31) — ✅ частично (3/4, `tuya_local_control` отложен).
- P2.14: дубль `monkeypatch` в `test_local_skipped_when_prefer_local_false` — ✅ закрыт (11.12).
- `INSTRUCTION`: раздел 13 (Git и коммиты) + раздел 0 (словарь: WHEA, MemTest86, SPD, RMA, IMC, MCE, Zen2, AGESA, XMP, JEDEC, pre-commit, ruff, pytest, git) — 41 insertion.
- `ROADMAP`: P2.13 → ✅ частично (3/4), P2.14 → ✅ (11.12).

**Проверка:** `pytest` 31/31, `ruff` OK, `pre-commit` (секреты + ruff + pytest) — работает.

**Следующий шаг:** RMA Kingston (WHEA 12.12 10:01, **48ч прошло** — 18.12). Прошивка 2.7.0 — работает, не трогать.

## ✅ Итог 12.12.2026 — сеть (RV6699 + Xiaomi 4A) + Tailscale

- **RV6699 (192.168.0.1):** Wi-Fi 2,4 ГГц канал `auto → 6` (зафиксирован; остальные поля Wi-Fi без изменений). Учётка `admin` — группа `user`, разделы NAT/проброса недоступны.
- **Xiaomi 4A (192.168.0.8):** R4AV2 Gigabit, прошивка 2.30.540, режим проводного ретранслятора (AP). 2,4 ГГц выкл, 5 ГГц вкл (`Fseven_5G`, канал 149). Ширину 5 ГГц не меняли — оборвало бы линк (ноутбук на нём).
- **Tailscale:** ноутбук `100.64.117.56` онлайн → доступ к серверу без проброса портов.
- **Карта сети:** `docs/NETWORK.md` (создан).
- Следующий шаг: (опц.) DHCP-резервации по MAC на RV6699; завести будущий сервер в tailnet.

## ✅ Итог 12.12.2026 — аудит документации (25 расхождений устранены)

**Сделано (коммиты `fbe8d0b`, `1b8939d`):**
- **Числа тулов → 45 везде** (README, FACT_BASE, PROJECT_FILES_GUIDE, KNOWLEDGE_BASE, INSTRUCTION, ARCHITECTURE). Замер: `Select-String pc_agent.py '@mcp\.tool\(\)'` = **45**.
- **Диагноз памяти** — README (корень + docs): «память ни при чём» → «Kingston Fury нестабильна (WHEA 47, последнее 12.12 10:01; 4 за 10.12–12.12)».
- **RMA v2** — создан (VS Code, UTF-8), чистый (`Count: 0` кракозябр). v1 — 📦 архив (битый Notepad++ ANSI).
- **`johnny-local` → `johnny-tuned`** — ARCHITECTURE, DEV_RULES, KNOWLEDGE_BASE, INSTRUCTION, AI_NOTES (живая запись). История — не тронута.
- **2.7.0** — порог снят, `ota_in_progress_` выставляется (ARCHITECTURE, KNOWLEDGE_BASE, OTA_SAFETY_NOTES, VOICE_TEST, PROJECT_FILES_GUIDE).
- **CHANGELOG** — кракозябры вылечены (`fix_encoding.py --apply`, 223 строки, C1=0).
- **Мелкие:** ROADMAP §7, DEV_RULES (31/31, правило 27), RUNBOOK (`$s`), AI_BENCHMARK (`ailover`→`failover`), HARDWARE_PASSPORT (MAC платы).
- **Линтер:** восстановлен из git, `exit=0`.

**Осталось (техдолг, не блокирует):**
- Линтер — 4 дефекта (даты 8→15 строк, паттерны без «вероятно», якоря, самоссылки). **`exit=0` уже есть**, но **не ловит** самоссылки/якоря.
- Оптимизация процесса: `fix_docs.ps1` + `docs/fixes.json`, `check_docs.ps1`, `MASTER_FACTS.md`, правила 31–32 (PowerShell 7.7.1 / VS Code).

**Ловушки сессии (в копилку):**
- **PowerShell 5.1** портит кириллицу в `here-string`, `Out-File`, `ReadAllText(cp1251)`. **RMA v1** — битый **из-за Notepad++ ANSI**.
- **`git checkout`** вернул **битый** RMA v1 (он **в git** был битый).
- **`lint_docs.ps1`** сломан **`WriteAllText` в 5.1** — восстановлен **`git checkout`**.
- **`ReadAllBytes`** с **относительным** путём падает, если **не в `C:\XiaoZhi-PC`**. **Всегда** — **абсолютный** путь + `cd`.

## ✅ Итог 14.12.2026 — Docs-as-Code (линтер + check_docs + pre-commit)

**Сделано:**
- **`lint_docs.ps1`** — восстановлен (мусор в конце удалён), `exit=0`, 31 файл.
- **`check_docs.ps1`** — создан: проверяет тулы, `johnny-tuned`, WHEA, RMA, кодировку. `exit=0` после правки 4 строк (AI_NOTES 57, 201; INSTRUCTION 330; README 12 → **45**).
- **`pre-commit`** — блок `.md` **до** `exit 0`: `MD_CHANGED` → `lint_docs` → коммит блокируется при ошибке. **Проверено** на `_test.md` (заблокирован: «НЕТ СТАТУСА»).
- **`sync_johnny.ps1`** — `[1b/5] lint_docs` + `[1c/5] check_docs` **до** рестарта.
- **`DEV_RULES.md`** — **v8** (14.12), правила **36–44** (Docs-as-Code), **31/31**.
- **Коммит** `6bb80ad` (7 файлов), push — ✅.

**Проверено:**
- `lint_docs` → `exit=0`; `check_docs` → `exit=0`.
- `pre-commit` на `_test.md` → `[pre-commit] Найдены .md` → `lint_docs` → `❌ НЕТ СТАТУСА` → коммит заблокирован. **Docs-as-Code работает.**

**Осталось (техдолг):**
- `lint_docs.ps1` — нет перевода строки в конце.
- 4 дефекта линтера (даты 8→15, «вероятно», якоря, самоссылки).
- `sync_johnny` — баг: не убивает старый сторож (мютекс).
- Worker — тревоги (ReadTimeout).
- BSOD (`0x139`, `0x0A`) — разобрать дампы для RMA.

## ✅ Итог 14.12.2026 — BSOD: виновник StoreMI (удалён), RMA — пауза

**Сделано:**
- **StoreMI** (AMD) — **удалён** (4 `StoreMI Bottom Device`, 5 `StoreMI Controller [storport]`). В Диспетчере — только стандартные NVMe-контроллеры.
- **DAEMON Tools** — `dtproscsibus.inf` удалён (`pnputil /delete-driver`).
- **Диски** — Healthy (SK Hynix 512 ГБ, SPCC 2 ТБ), тома C/D/E на месте.
- **Дампы** — `storport.sys` во всех 4, `dns.sys` в одном, `0x0A` ×3. **Не WHEA**.

**Вывод:** виновник BSOD — **StoreMI** (конфликт с нативным NVMe), не память. **RMA Kingston — пауза** до 48ч наблюдения (до 16.12).

**Осталось:**
- **Наблюдение 48ч** — если BSOD нет, RMA отменить.
- **Worker** — отложен (домена нет; тревоги не работают, голос жив).
- **`sync_johnny`** — баг с мёртвым сторожем (не убивает старый процесс).

## 💭 Размышления 15.12.2026 — разум, визуал, энграммы

**Разум (самообучение):**
- Сейчас: `self_learning_engine` (4 шаблона), память на xiaozhi.me (20 записей), `MASTER_FACTS`. **Это не «разум» — это рефлексия по шаблону.**
- Чего нет: долгосрочной памяти (ChromaDB), обучения на диалогах, влияния уроков на промпт.
- **Идея:** «разум» = память (ChromaDB) + рефлексия (`self_learning` → промпт) + профиль пользователя. **Не fine-tuning** (дорого, рискованно). **P3.1 + P3.15.**

**Визуал (Doom-стиль):**
- Сейчас: Relic HUD (рамка 232×78, портрет 64×64, спектр, субтитры, тема).
- **Хотелка:** портрет на весь экран (240×240), меняется от ситуации (эмоции, режимы), статус-бар сверху (время, сеть, заряд, режим), бегущая строка внизу (уже есть), реакции, «Relic malfunction» (глитчи), OTA под стиль, режимы — разный HUD.
- **Объём:** переработка `lcd_display.cc`, 5–6 портретов 240×240 (RGB565, ~700 КБ в assets), статус-бар, анимация, OTA-прогресс, `lv_style` по режиму.

**Энграммы (бизнес):**
- «Энграмма = профиль» (промпт + память + визуал + голос). **Сейчас размазано по коду.**
- Бизнес требует: DIY ESP32 (свой девайс), архитектуры «энграмма = профиль», памяти (ChromaDB).
- **Порядок:** «разум» → «визуал» → «железо». **Не наоборот.**

**Приоритеты:**
1. Наблюдение 48ч (BSOD) — блокер.
2. ChromaDB (память) — «разум».
3. `self_learning` → промпт — «рефлексия».
4. Worker (тревоги) — блокер.
5. «Relic malfunction» (HUD) — визуал.
6. DIY ESP32 — бизнес (долго).
