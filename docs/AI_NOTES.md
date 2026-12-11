# XiaoZhi-PC — заметка для ИИ-ассистента (читать первой)

> Статус: 🟡 живой · Обновлено: 2026-12-10

Обновлено: 2026-12-04 23:30. Этот файл прикладывается в начале каждой сессии. Правду о состоянии дают **замеры**, а не документы и не отчёты ИИ.

## 1. Что за проект (в одном абзаце)

Гибридный голосовой ассистент «энграмма Джонни Сильверхенда»: терминал ESP32-S3 (колонка на столе) ↔ облако `api.xiaozhi.me` (ASR/LLM/TTS) ↔ ПК-узел `C:\XiaoZhi-PC` (MCP-агент с 40 инструментами, сторож, Docker, Ollama). Плюс облачный сторож в Cloudflare Worker: пульс ПК и тревоги в ntfy, когда ПК выключен.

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
| Летопись изменений | `CHANGELOG.md` |
| Порядок чтения и архив | `README.md` (в этой папке) |

## 3b. Карта ФАЙЛОВ проекта (что за что отвечает, где копать)

| Файл/папка | Что это | Когда копать |
|---|---|---|
| `pc_agent.py` | Ядро ПК-агента: 40 MCP-тулов, redline, бэкапы, Telegram/ntfy | логика агента, тулы, безопасность |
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

**Работает:** ПК-агент (40 тулов), сторож и мост, OTA-сервер :8090, Silero TTS :8010, Home Assistant :8123 (108 сущностей, 25 недоступны), inbox :8787, Ollama :11434, Telegram через Worker, ntfy, Tailscale; облачный каскад на Вводе №1 (DeepSeek); тревоги доходят на телефон.

**Не работает / открыто:** хост нестабилен (28 событий WHEA «memory, corrected», 26 баг-чеков, неожиданные выключения) — **MemTest86 не выполнен**; плата теряла USB трижды (в журнале логгера 1 181 неудачное открытие COM6); `johnny-local` галлюцинирует; гараж офлайн; 25 сущностей HA недоступны; прошивка ждёт применения трёх правок.

## 5. Ловушки, которые уже ломали сессии (не наступать)

1. **`.env` против `vault.dpapi`.** Сейф раньше перекрывал `.env`, правка ключа молча не доезжала. Сейчас `.env` читается первым с `override=True`, сейф только дополняет. **Если правите секрет — процесс надо перезапустить.**
2. **Два чека на PowerShell.** Сессия ИИ работает в PowerShell 7.7.0, а `pc_agent.run_safe_powershell` вызывает `powershell.exe` — это Windows PowerShell 5.1. Оба утверждения верны каждое в своём контексте.
3. **Порог wake word ограничен сверху 0.45** в `custom_wake_word.cc` — «поднять до 0.48» не сработает без правки кода (патч в `tools/patch_stage2_firmware.py`).
4. **`ota_in_progress_` объявлен, но не выставляется** — защита от двойного OTA мёртвая; `docs/OTA_SAFETY_NOTES.md` описывает то, чего в коде нет.
5. **QEMU читает `sdkconfig`, сборка — `sdkconfig.docker`** (различие в AFE wake word). Симуляция проверяет не то, что прошивается.
6. **В `workspace` лежит второй клон прошивки** (13 067 файлов) — он не собирается и не раздаётся OTA, но замедляет поиск и бэкапы.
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


## ✅ Итог 11.12.2026 — ревизия документации (6 патчей + 1 повтор)

**Исправлено (только .md, код не тронут):**
- `HARDWARE_PASSPORT.md`: GPIO 21 — «свободен» → «hold + проверить `power_manager.h`».
- `ROADMAP.md`: P0.2 — «⏳ ждёт» → «✅ частично (остаток: `esp32_serial_logger.log` 7.1 МБ не ротируется)».
- `ROADMAP.md`: P1.3 — «✅ сделано» → «✅ сервер готов, ⏳ `ota.cc` не сверяет SHA-256».
- `ARCHITECTURE.md`: порты — сноска «замер 20:00 = закрыты, после 20:03 = LISTEN, замер 11.12 = все LISTEN».
- `FACT_BASE_2026-12-04.md`: число тулов 42/16/15, MemTest86 (Kingston нестабильна), `build_johnny_fw.ps1` (рабочий скрипт), порты после 20:03.
- `AI_NOTES.md`: добавлен открытый вопрос «два каскада ИИ».
- `INSTRUCTION_FOR_DUMMIES.md`: pytest 31/31, 42 инструмента, wake word (патч применён), MemTest86 (Kingston нестабильна), WHEA 28.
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