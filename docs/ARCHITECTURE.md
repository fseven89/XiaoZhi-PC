# Полная архитектура XiaoZhi-PC — карта ответственности

> Статус: ✅ канон · Обновлено: 2026-12-15

**Версия документа:** 2026-12-04 (первая редакция), дополнено 15.12.2026 (впитана суть `archive/KNOWLEDGE_BASE.md`).
**Метод:** только измерения и чтение исходников. Все числа имеют источник; числа из отчётов ИИ не использованы.
**Спутники:** `archive/FACT_BASE_2026-12-04.md` (факт-база замеров 04.12), `archive/AUDIT_2026-12-04.md` (аудит и оценки), `archive/KNOWLEDGE_BASE.md` (суть/цели/решения), `AI_NOTES.md` (живой контекст); живые цифры — `FACTS_GENERATED.md`.

---

## 1. Три контура

| Контур | Что это | Ключевое |
|---|---|---|
| **1. Терминал** | ESP32-S3 N16R8, плата COOLKIT_XZ_02, профиль `nologo/xingzhi-cube-1.54tft-wifi` | ST7789 240×240, I2S Simplex, COM6, прошивка ESP-IDF v6.0.3, 15 MCP-инструментов |
| **2. Облако** | `api.xiaozhi.me` (ASR+LLM+TTS), Telegram-бот, ntfy.sh, Cloudflare Worker `blue-pond-f7d4` + KV + cron | Живёт без ПК; сторож пульса и тревоги |
| **3. ПК-узел** | `C:\XiaoZhi-PC`: сторож, мост MCP, агент (45 тулов), Ollama, Docker (HA, TTS) | Даёт агенту руки: файлы, ОС, дом, телефон |

Поток данных по кругу: голос → ASR/LLM в облаке → облако вызывает инструменты по MCP через `mcp_pipe` → агент на ПК исполняет → результат обратно в облако → TTS → динамик терминала.

**Зачем каждый контур (впитано из `KNOWLEDGE_BASE`):**

| Контур | Зачем | Что даёт |
|---|---|---|
| Терминал (ESP32-S3) | Голосовой вход/выход, HUD, кнопки, BLE-радар | «Джонни» живёт на столе, просыпается по слову |
| Облако (xiaozhi.me) | ASR + LLM + TTS без локальных моделей | Думает и говорит даже без ПК |
| ПК-узел | Инструменты: умный дом, файлы, Docker, СБГЭ, фото | Колонка умеет делать дела на ПК |
| Cloudflare Worker | Пульс + тревоги 24/7 без ПК | Тревога «потеря дома» приходит на телефон |
| Tailscale | Приватный доступ к ПК с телефона | Внешний доступ без открытия портов |

Ценность проекта — не в коде (~2,6 тыс. строк Python), а в **связке трёх контуров** и дисциплине эксплуатации (регламент, диффы, бэкапы, каскад отказов). Понимать проект = понимать стыки.

---

## 2. ПК-узел: кто за что отвечает

| Файл | Ответственность | Ключевые константы | При сбое |
|---|---|---|---|
| `bridge_watchdog.py` | Супервизор: держит мост, логгер и инбокс; OTA-сервер :8090; автоподъём Docker и Ollama; пульс в облако | цикл 15 с, heartbeat 4 с, stale 180 с, docker каждые 5 мин | Перезапускает трубу; если Docker не поднялся — пишет в `logs/bridge_watchdog.log` |
| `mcp_pipe.py` | Труба WSS↔stdio: JSON-RPC облака в агент и обратно, health-пинг, реконнект | реконнект 5 с, ws.send 20 с, ping 30/15 с | Переподключение; heartbeat прекращается → облако шлёт тревогу |
| `pc_agent.py` | 45 MCP-инструментов: ОС, Docker, HA, файлы, телефон, ИИ-каскад, аналитика, зрение | `BASE_DIR`, whitelist PowerShell, `_create_auto_backup` (хранит 5 архивов) | Инструмент возвращает текст ошибки; запись в `logs/johnny_audit.jsonl` |
| `redline_guard.py` | Точка невозврата (12 критических путей, 7 деструктивных шаблонов) + DLP (5 шаблонов секретов) | TTL кода 90 с | Блокирует команду, выдаёт 4-значный код |
| `dpapi_vault.py` | Шифрование секретов в `vault.dpapi` (DPAPI CurrentUser) | 17 ключей | `.env` главнее сейфа; сейф только дополняет пропущенное |
| `failover_power_grid.py` | ИТ-СБГЭ: Ввод1 DeepSeek → АВР → Ввод2 GPT-4o-mini → буфер ИБП → ДГУ Ollama | таймауты 25/25/180 с, `keep_alive=24h` | Пишет `logs/sbge_failover_audit.jsonl` и `ups_task_buffer.json` |
| `self_learning_engine.py` | Рефлексия: разбор аудита и диалогов → `workspace/lessons_learned.json` | 4 шаблона советов, лимит 30 правил | Пишет уроки; при дублях ID коллизии (дефект) |
| `system_analytics.py` | Сводный дашборд по журналам | — | Отчёт в чат/на телефон |
| `ntfy_inbox_listener.py` | Три канала приёма: Telegram long-poll, ntfy-стрим, HTTP :8787 | offset-цикл 40 с | Файлы падают в `workspace/inbox` |
| `vision_inbox.py` | Мультимодальный разбор фото (gpt-4o-mini) и файлов (каскад) | — | Пишет `workspace/last_*_analysis.md` |
| `esp32_serial_logger.py` | Непрерывный лог COM6 → `logs/esp32_live.log` | exclusive, пауза через `logs/pause_com6.flag`, обрезка 5 МБ | При занятом порте выходит (сторож поднимет) |
| `cloud_sentinel.py` | Локальный аналог облачного сторожа на :8765 | таймаут 90 с | **Не развёрнут** |
| `local_voice_server.py` | Локальный голосовой fallback :8091 (whisper base STT → СБГЭ → Silero TTS) | поднимает `bridge_watchdog.py` | Работает (`/status`); **прошивка с fallback не собрана** (P1) |
| `sync_johnny.ps1` | Единая синхронизация: pytest → рестарт сторожа → контроль синглтонов → слепок | измерено 30,7 с | При падении pytest синхронизация останавливается |
| `simulate_esp32_qemu.ps1` | Виртуальный стенд: сборка в `build_qemu` + QEMU 12 с | берёт `sdkconfig`, PSRAM OCT→QUAD | `[OK / ВЫПОЛНЕНО]` или `[FAIL]` |
| `ota_push_johnny.ps1` | Сборка `xiaozhi.bin` + проверка OTA-сервера | `ninja -C build all` (**без `-D SDKCONFIG`** — расходится с правилом 2) | Подсказывает голосовую фразу |
| `restore_factory_fw.ps1` | Откат заводским дампом 16 МБ | пауза логгера 2 с, `write_flash 0x0` | **Стирает NVS вместе с Wi-Fi** |

---

## 3. Прошивка: 16 наших файлов

| Файл | Ответственность |
|---|---|
| `main/application.cc` | Главный цикл, состояния устройства, протокол, OTA-вход, уведомления, подсказка wake word |
| `main/application.h` | Интерфейс + `ota_in_progress_` (**выставляется в 2.7.0** (application.cc:1334)) |
| `main/mcp_server.cc` | MCP-сервер платы: 2 протокола, пагинация 8000 Б, каталог тулов, OTA-инструменты |
| `main/display/lcd_display.cc` | Relic HUD: рамка 232×78, портрет, 9 столбиков, субтитры, тема |
| `main/display/johnny_portrait.h` | Битовая карта портрета 64×64 RGB565 (8192 байта), логики нет |
| `main/audio/audio_service.cc` | Аудиотракт: вход/выход/Opus, drop-oldest во всех очередях, энергосбережение кодеков |
| `main/audio/wake_words/custom_wake_word.cc` | MultiNet-активация, 6 фраз, **порог из конфига, потолок снят в 2.7.0** |
| `boards/.../xingzhi-cube-1.54tft-wifi.cc` | Плата: пины, дисплей, кнопки, адаптивная яркость, BootGuard |
| `boards/.../johnny_hud.h` | 3 тула HUD + палитры режимов + BootGuard NVS |
| `boards/.../johnny_ble_radar.h` | BLE-радар (по вызову, 1500 мс) |
| `boards/.../power_manager.h`, `config.json`, `config.h` | Батарея (GPIO38, порог 20%), сборка платы |
| `boards/common/power_save_timer.h` | `SetTimeout` (наш фикс) |
| `main/CMakeLists.txt`, `sdkconfig.defaults.esp32s3`, `components/*` | Состав сборки и параметры |

Источник истины по пинам — `boards/nologo/xingzhi-cube-1.54tft-wifi/config.h`.
Источник истины по конфигурации сборки — `sdkconfig.docker` (сборка только через `docker compose --profile firmware run --rm xiaozhi-idf-builder idf.py -D SDKCONFIG=/project/sdkconfig.docker build`).

---

## 4. Сервисы, порты, адреса (замер 04.12.2026)

| Порт | Сервис | Кто поднимает | Состояние |
|---|---|---|---|
| 8090 | OTA-сервер (`build/xiaozhi.bin`) | `bridge_watchdog.py` (поток) | работает |
| 8091 | Локальный голосовой fallback (`local_voice_server.py`) | `bridge_watchdog.py` (автоподъём) | работает (`/status`); прошивка с fallback не собрана (P1) |
| 8010 | Silero TTS v4_ru (Docker) | Docker Desktop | работает, WAV 82 КБ за 2,5 с |
| 8123 | Home Assistant (Docker, 2026.11.2) | Docker Desktop | работает, 108 сущностей, 25 недоступны |
| 8787 | Wi-Fi upload / Vision inbox | `ntfy_inbox_listener.py` | работает |
| 11434 | Ollama (`johnny-tuned`, `llama3.1:8b`) | `bridge_watchdog.py` при необходимости | работает |
| 8765 | `cloud_sentinel.py` | — | не развёрнут |

> ⚠️ **Замер 04.12 20:00:** порты были закрыты (контур не поднят). **После 20:03** (подъём контура) — все LISTEN. `FACT_BASE` фиксирует момент **до** подъёма (20:00), `ARCHITECTURE` — **после** (20:03). **Замер 11.12:** 8090, 8010, 8787, 11434 — LISTEN, 8123 — LISTEN (несколько соединений).

Внешние: **Telegram — через релей `https://johnny-tg-relay.netlify.app`** (Netlify Function, `netlify/`); Worker `blue-pond-f7d4.justmiker.workers.dev` **недоступен** (домен `*.workers.dev` заблокирован по SNI; роль Telegram-прокси снята 15.12, остался только пульс — замена в P3.27); `ntfy.sh`, `api.xiaozhi.me` (WSS), `api.proxyapi.ru` (каскад), Tailscale (узел `laptop-lr33e6js`).

Проверено: прямой `api.telegram.org` недоступен — Telegram идёт через релей Netlify (`netlify/`), Worker-домен заблокирован.

---

## 5. Потоки и их точки отказа

1. **Голосовой запрос.** Микрофон → AFE/MultiNet (активация) → WSS в `api.xiaozhi.me` → LLM → MCP-вызов по трубе → `pc_agent` → ответ → TTS облака → динамик.
   Точки отказа: активация не сработала; труба отвалилась (лечится реконнектом 5 с); инструмент заблокирован whitelist; инструмент дольше серверного таймаута.
2. **OTA.** Голос «обнови прошивку» → `self.upgrade_firmware_local` (URL хардкод) → `Application::UpgradeFirmware` (принудительный idle 500 мс) → `Ota::Upgrade` (GET :8090, блоки 4 КБ) → `set_boot_partition` → перезагрузка.
   Точки отказа: `speaking → upgrading` запрещён таблицей переходов (обойдено force-idle); хеш не сверяется (⏳ P1.3, только сервер); `ota_in_progress_` выставляется в 2.7.0.
3. **Тревога при потере дома.** Сторож POST `/sbge-heartbeat` (секрет из `.env`) → KV `last_ping` → cron каждую минуту → при возрасте > 2 мин `status=OFFLINE` + ntfy. При возврате — пуш «ВВОД ВОССТАНОВЛЕН». Проверено живьём 04.12.
4. **Фото с телефона.** Poco → Telegram/ntfy/HTTP :8787 → `workspace/inbox` → голосом «сделай анализ фото» → `analyze_latest_inbox_item` → gpt-4o-mini → ответ.
5. **Пуш на телефон.** `phone_send_ntfy` (основной канал Telegram — через релей Netlify, резерв ntfy), DLP-фильтр на исходящий текст.
6. **ИТ-СБГЭ.** DeepSeek → АВР → GPT-4o-mini → буфер ИБП → ДГУ Ollama; журнал `sbge_failover_audit.jsonl`.

---

## 6. Инварианты (то, что нельзя нарушать)

1. Прошивка собирается только с `-D SDKCONFIG=/project/sdkconfig.docker`.
2. Перед OTA — QEMU; допуск: нет паник и свободная SRAM > 100 КБ.
3. Правка подтверждается только `git diff -w`.
4. Секреты не покидают ПК: `.env`, `vault.dpapi`, `ha-config`, `firmware-backup`, `vpn-config`.
5. Один фоновый процесс одного типа (пять логических синглтонов).
6. Автобэкапы: ≤ 5 архивов, без клона прошивки, менеджеров компонентов и сборок.
7. `.env` главнее сейфа (иначе смена секрета молча не доедет до процессов).
8. URL, IP и латиницу голосом не произносить.
9. Не трогать пины 38, 21, 19/20, 26..37.
10. Отчёты ИИ — черновик-гипотеза, а не доказательство.
11. Не вызывать `nimble_port_deinit()` (нет `ble_sm_deinit` в IDF 6.0.3).
12. Сборка и прошивка — только при закрытом MemTest86 (нестабильность памяти хоста).

---

## 7. Карта журналов: где искать причину

| Журнал | Кто пишет | Что искать |
|---|---|---|
| `logs/esp32_live.log` | `esp32_serial_logger.py` | SRAM, АКБ, `State: X -> Y`, `Abort speaking`, `Custom wake word detected ... prob=`, `Ota:` |
| `logs/esp32_serial_logger.log` | тот же | `SerialException при открытии` (плата отсутствует), `ClearCommError` (сброс/USB) |
| `logs/bridge_watchdog.log` | сторож | запуск контейнеров, рестарт трубы, `Пульс не принят облаком: NNN` |
| `logs/mcp_pipe.log` / `pc_agent.err.log` | труба / агент | подключения, ошибки дочернего процесса |
| `logs/johnny_audit.jsonl` | агент | кто какой инструмент вызвал и что тот вернул |
| `logs/ai_decisions_audit.jsonl` | агент | ИИ-решения: модель, время, токены (66 записей, 39,5 с в среднем) |
| `logs/sbge_failover_audit.jsonl` | СБГЭ | `NORMAL_RUN` / `AVR_FAILOVER_OK` / `DGU_ACTIVE_OK` |
| `logs/watchdog_guard.log`, `watchdog.lock` | сторож | кто владеет локом |
| `logs/gibberish_report.txt` | `tools/diag_gibberish.py` | порча кириллицы |
| `logs/ota_server.log` | OTA-сервер | кто и когда скачивал `xiaozhi.bin` |

## 8. Источники истины

| Вопрос | Отвечает |
|---|---|
| Пины | `boards/nologo/xingzhi-cube-1.54tft-wifi/config.h` |
| Конфигурация сборки | `sdkconfig.docker` |
| Разметка флеша | `partitions/v2/16m.csv` (полностью заполняет 16 МБ) |
| Состав тулов ПК | `pc_agent.py` (45 декораторов `@mcp.tool()`) |
| Состав тулов платы | `mcp_server.cc` + `johnny_hud.h` (зарегистрировано 15) |
| Состояние облака | `GET /sbge-status` с токеном |
| Актуальные факты проекта | `FACTS_GENERATED.md` (авто); снимок 04.12 — `archive/FACT_BASE_2026-12-04.md` |
| Правила работы | `DEV_RULES.md` |

---

## 9. Ключевые решения (почему так, а не иначе)

> Впитано из `archive/KNOWLEDGE_BASE.md` (15.12.2026).

1. **QEMU-first.** Правка прошивки → сборка → `simulate_esp32_qemu.ps1` → только потом OTA. Причина: история битых `.bin`; виртуальный ESP32 ловит паники до железа.
2. **Один источник конфигурации сборки.** `sdkconfig.docker` для prod, `sdkconfig` для QEMU. Причина: конфигурации различаются (AFE wake word) — QEMU проверяет не то, что прошивается. Осознанный компромисс: симуляция ≠ прошивка на 100%.
3. **Секреты: `.env` главнее `vault.dpapi`.** Причина: инцидент 04.12 — сейф перекрывал `.env`, ключи не доезжали (401, молчащий пульс). Сейчас `.env` грузится с `override=True`, сейф дополняет.
4. **Каскад СБГЭ (АВР).** Ввод №1 DeepSeek → Ввод №2 GPT-4o-mini → ИБП-буфер → ДГУ Ollama. Причина: облако может упасть/подорожать; локальная модель — последний резерв.
5. **Труба MCP — исходящее wss-соединение к облаку.** Причина: колонка и ПК сами ходят наружу, поэтому сеть колонки не важна (дом/работа/точка доступа телефона). Условие одно: ноут включён и онлайн.
6. **Отчёты ИИ — гипотеза, не доказательство.** Причина: галлюцинации с числами (МБ↔ГБ). Источник фактов — только прямые замеры.
7. **Бэкапы вне репозитория** (`%TEMP%` или `backups\` с ротацией). Причина: `git add -A` втягивал `*.bak` в коммит (6342 мусорные строки).


## Раскладка репозитория (пересмотр 16.12.2026)

| Слой | Где | Что там | Чем проверяется |
|---|---|---|---|
| Точки входа | корень | `pc_agent.py` (MCP-тулы), `mcp_pipe.py` (труба к облаку), `bridge_watchdog.py` (сторож), `ntfy_inbox_listener.py` (инбокс) | `tools/preflight_johnny.ps1` (синглтоны) |
| Библиотека | `core/` | 9 модулей: `redline_guard`, `self_learning_engine`, `system_analytics`, `failover_power_grid`, `cloud_sentinel`, `vision_inbox`, `dpapi_vault`, `esp32_serial_logger`, `local_voice_server` | ruff + pytest |
| Инструменты | `tools/` | постоянные: аудит, доки, патчеры, ротации | `tools/gen_project_map.ps1 -Check` |
| Одноразовое | `tools/archive/` | 14 патч-скриптов 04–06.12 (история git сохранена) | — |
| Документы | корень + `docs/` | канон (README, DEV_RULES, ARCHITECTURE, HARDWARE_PASSPORT, ROADMAP, CHANGELOG); `docs/PROJECT_MAP.md` — генерируется | `tools/docs_check.ps1` |
| Данные | `logs/`, `backups/`, `workspace/` | журналы, бэкапы (330 файлов, 70 МБ — нужна политика), артефакты | — |

**Правило импорта:** из корня, тестов и внутри `core/` — `from core import <модуль>` (абсолютный путь работает и при запуске скриптом, и при импорте).

**Гейт структуры:** `tools/gen_project_map.ps1 -Check` (в CI) валит сборку, если появился сирота, мусор вне `backups/`, дубликат по хэшу или `.py` без упоминания в документации.
