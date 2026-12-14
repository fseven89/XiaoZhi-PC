# XiaoZhi-PC — заметка для ИИ-ассистента (читать первой)

> Статус: 🟡 живой · Обновлено: 2026-12-13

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
$s=(Select-String -Path C:\XiaoZhi-PC\.env -Pattern '^CLOUD_HEARTBEAT_SECRET\s*=\s*(.+)$').Matches.Groups[1].Value.Trim()
(Invoke-WebRequest 'https://blue-pond-f7d4.justmiker.workers.dev/sbge-status' -Headers @{'X-SBGE-Token'=$s}).Content
```
Ожидаемо: `status: ONLINE`, возраст пульса < 30 с.

## 3. Где что лежит (карта документации)

| Вопрос | Документ |
|---|---|
| Кто за что отвечает, потоки, точки отказа, инварианты | `ARCHITECTURE.md` |
| Все факты с источниками (замеры) | `FACT_BASE_2026-12-04.md` |
| Состояние, дефекты, оценки по 10 критериям, оптимизации | `AUDIT_2026-12-04.md` |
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
| `redline_guard.py` | Фильтр точки невозврата + DLP (секреты наружу) | блокировки команд, подтверждение кодом |
| `self_learning_engine.py` | Самообучение: анализ логов, извлечение уроков | уроки, battery eco |
| `dpapi_vault.py` | Сейф DPAPI (дополняет .env, не перекрывает) | секреты, vault |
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
| `docs/` | Документация: AI_NOTES, FACT_BASE, AUDIT, README | контекст, факты |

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

## ✅ Итог 11.12.2026 — ревизия документации (6 патчей + 1 повтор)

**Исправлено (только .md, код не тронут):**
- `HARDWARE_PASSPORT.md`: GPIO 21 — «свободен» → «hold + проверить `power_manager.h`».
- `ROADMAP.md`: P0.2 — «⏳ ждёт» → «✅ частично (остаток: `esp32_serial_logger.log` 7.1 МБ не ротируется)».
- `ROADMAP.md`: P1.3 — «✅ сделано» → «✅ сервер готов, ⏳ `ota.cc` не сверяет SHA-256».
- `ARCHITECTURE.md`: порты — сноска «замер 20:00 = закрыты, после 20:03 = LISTEN, замер 11.12 = все LISTEN».
- `FACT_BASE_2026-12-04.md`: число тулов 42/16/15, MemTest86 (Kingston нестабильна), `build_johnny_fw.ps1` (рабочий скрипт), порты после 20:03.
- `AI_NOTES.md`: добавлен открытый вопрос «два каскада ИИ».
- `INSTRUCTION_FOR_DUMMIES.md`: pytest 31/31, 45 инструментов, wake word (патч применён), MemTest86 (Kingston нестабильна), WHEA 28.
- `OTA_SAFETY_NOTES.md`: «Added» → «⏳ Запланировано» (тело больше не противоречит шапке).
- `PROJECT_FILES_GUIDE.md`: каскад (Ollama первый), 42, 31, ротация `johnny_audit.jsonl`, клон удалён.
- `VISION_AI.md`: этап 0 (RMA), 1 и 2 — сделано.
- `VOICE_TEST_SCENARIO.md`: MemTest86 → замена памяти.

**Проверка:** `lint_docs.ps1` → exit 0, 0 ошибок. BOM — False для всех 5 файлов.

**Следующий шаг:** проверить `ARCHITECTURE.md`, `HARDWARE_PASSPORT.md`, `README.md` на фактические расхождения (`lint_docs` не ловит факты).
#### ✅ Итог 11.12.2026 — 6 фиксов кода + P1.9

**Сделано (6 фиксов + 3.1):**
- `failover_power_grid.py`: `keep_alive=24h` → `5m` (3 места).
- `mcp_pipe.py`: ротация `pc_agent.err.log` (5 МБ, 3 архива).
- `pc_agent.py`: `_create_auto_backup` пропускает `build*`, `*.zip`, `*.bin`, `*.elf`, `*.map`, `*.a`, `*.o` (P1.9).
- `tests/conftest.py`: изолирован `_LLM_CACHE_FILE`.
- `bridge_watchdog.py`: удалён дублирующий мютекс v9.
- `esp32_serial_logger.py`: ротация `esp32_serial_logger.log` (5 МБ, 3 архива).

**Проверка:** `pytest` → 31/31. `lint_docs.ps1` → exit 0.

**Следующий шаг:** `git push origin main` (5+ коммитов), `CHANGELOG` — обновлён, `AI_NOTES` — этот раздел.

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