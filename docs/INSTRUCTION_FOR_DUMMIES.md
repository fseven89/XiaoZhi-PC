# Инструкция для чайников: как устроен «Джонни»

> Статус: ✅ канон-вход · Обновлено: 2026-12-15

**Проект:** XiaoZhi-PC — гибридный голосовой ассистент «Энграмма Джонни Сильверхенда». **Автор:** Курчицикий М.С (fseven89).
**Назначение:** точка входа «для чайников» — термины, ориентация в трёх контурах и карта «что читать дальше». Подробности **не дублируются**, а берутся из канона (см. §3).

> ⚠️ Нумерация не сплошная: разделы 6–11 удалены 15.12.2026 как дубли канона (были: контуры, железо, сервисы, секреты, OTA, диагностика, проблемы, файлы — всё это в `ARCHITECTURE`/`FILES_INDEX`/`RUNBOOK`/`AI_NOTES`). История — `git log docs/INSTRUCTION_FOR_DUMMIES.md`.

---

## 0. Словарик терминов (что такое docker, cloudflare и всё остальное)

| Термин | Простыми словами |
|---|---|
| **Docker** | «Коробки» для программ. Каждая программа (Home Assistant, TTS) живёт в своей коробке и не мешает другим. Запускается через Docker Desktop. |
| **Docker Desktop** | Программа на ноуте, которая запускает и следит за этими коробками (контейнерами). |
| **Контейнер** | Запущенная «коробка» с программой. Смотреть: `docker ps`. |
| **Cloudflare Worker** | Крошечная программа в облаке. У нас: «пульс» состояния ноутбука. ⚠️ Домен `*.workers.dev` в РФ заблокирован — Telegram переехал на релей Netlify (см. `netlify/README.md`). |
| **ntfy** | Бесплатный сервис push-уведомлений. Телефон пишет в топик — ноут получает. У нас: входящие с телефона и тревоги. |
| **Telegram Bot** | Бот, через которого можно слать Джонни файлы и команды. |
| **OTA (Over-The-Air)** | Обновление прошивки колонки по воздуху (по Wi-Fi), без кабеля. |
| **QEMU** | Виртуальный ESP32 на ноуте. Чтобы не сжечь настоящую колонку, прошивки сначала проверяют там. |
| **WSS (WebSocket Secure)** | Защищённый «телефонный канал» между облаком и ноутом: обе стороны говорят в любой момент, без переподключений. |
| **MCP (Model Context Protocol)** | Протокол, по которому «мозг» в облаке вызывает «руки» на ноуте. Каждый инструмент — розетка с подписью. |
| **Тул (инструмент)** | Функция на ноуте, которую Джонни может вызвать: скриншот, батарея, файл. Их **45** (`@mcp.tool()` в `pc_agent.py`). |
| **Wake word** | Слово активации («Джонни!»). Колонка слушает его локально, не гоняя звук в облако. |
| **ASR / TTS / LLM** | Три кита облака: распознаёт речь, озвучивает текст, «думает». |
| **Ollama** | Программа для запуска ИИ-моделей ЛОКАЛЬНО. У нас — резервный мозг `johnny-tuned`. |
| **SRAM / PSRAM / Flash** | Три вида памяти ESP32: рабочая (дефицит ~125 КБ) / буферы (8 МБ) / прошивка (16 МБ). |
| **COM6** | «Кабель» между колонкой и ноутом по USB. Логи колонки пишутся в этот порт. |
| **Сторож (watchdog)** | Фоновый процесс `bridge_watchdog.py`: следит, чтобы всё живое оставалось живым, и шлёт пульс в облако. |
| **СБГЭ (каскад питания)** | План «Б» при проблемах с ИИ: Ввод №1 → АВР → Ввод №2 → ДГУ Ollama. |
| **Ввод №1 / №2** | Облачные входы ИИ: **№1 Cloudflare (бесплатный)**, **№2 ProxyAPI gpt-4o-mini (платный)**. |
| **DPAPI / vault.dpapi** | Зашифрованное хранилище секретов Windows, привязанное к твоей учётке. На другом ПК не откроется. |
| **.env** | Текстовый файл со всеми паролями и токенами проекта. НИКОГДА не коммитится в git. |
| **pytest** | Автопроверка кода. Перед каждым коммитом: сейчас **31/31** зелёных. |
| **WHEA** | Аппаратная ошибка ноутбука. У нас — нестабильность памяти Kingston: из-за неё сборка и прошивка заблокированы. |

---

## 1. Что это такое (в двух предложениях)

Настольная колонка с экраном и голосом, в которой живёт цифровая копия Джонни Сильверхенда. Ты говоришь с ней голосом — думает и говорит она в облаке, а «руки» (файлы, умный дом, телефон, диагностика ПК) выполняет твой ноутбук. Выключишь ноут — колонка продолжит отвечать, но управлять ПК не сможет.

---

## 2. Три контура — кто есть кто

Система из трёх частей, как у человека: **голова в облаке**, **тело на столе**, **руки на ноуте**.

| Контур | Аналогия | Что это | Где живёт |
|---|---|---|---|
| **1. Терминал** | Тело / лицо | Колонка ESP32-S3 с экраном, микрофоном и динамиком | На столе, USB к ноуту (COM6) |
| **2. Облако** | Мозг | Серверы xiaozhi.me: распознавание (ASR), мышление (LLM), озвучка (TTS) | В интернете, всегда |
| **3. ПК-узел** | Руки | Ноут с агентом: 45 инструментов — файлы, умный дом, телефон, диагностика | На ноуте, пока включён |

Полный круг голосового запроса, режимы разговора и точки отказа — `ARCHITECTURE.md` (§1, §5).

---

## 3. Куда читать дальше (карта канона)

| Вопрос | Документ |
|---|---|
| Кто за что отвечает, порты, потоки, точки отказа, инварианты | `ARCHITECTURE.md` |
| Состав и назначение каждого файла | `FILES_INDEX.md` |
| Железо, пины (источник истины) | `HARDWARE_PASSPORT.md` + `xiaozhi-esp32/main/boards/nologo/xingzhi-cube-1.54tft-wifi/config.h` |
| Правила работы (что можно и нельзя) | `DEV_RULES.md` |
| Живые проблемы, решения, итоги сессий | `AI_NOTES.md`, `ROADMAP.md` |
| Что делать, когда сломалось | `RUNBOOK.md` (перезапуск, откат, диагностика) |
| Прошивка: структура, сборка, OTA-безопасность | `ARCHITECTURE.md` §3/§5, `OTA_SAFETY_NOTES.md` |
| Живые цифры (тулы, версии, WHEA) | `FACTS_GENERATED.md` |
| Telegram-релей и облачные обходы | `netlify/README.md` |

**Диагностика в одну строку:**
```powershell
.\tools\preflight_johnny.ps1      # ~20 с, код 0 = контур готов
docker ps                         # 3 контейнера должны быть Up
Get-Content C:\XiaoZhi-PC\logs\esp32_live.log -Tail 30
```
Полная карта «симптом → журнал» — `RUNBOOK.md` и `ARCHITECTURE.md` §7.

---

## 4. Если совсем коротко (для того, кто торопится)

- **Джонни** = колонка (лицо) + облако (мозг) + ноут (руки).
- Говоришь голосом → облако думает → ноут выполняет → колонка отвечает.
- Всё держит **сторож** (`bridge_watchdog.py`).
- Секреты — только в `.env` и `vault.dpapi`, никогда в логах; `.env` главнее сейфа.
- Перед прошивкой — QEMU и закрытый MemTest86 (**сейчас сборка/прошивка заблокированы** до замены RAM).
- Сломалось? `RUNBOOK.md` + журналы в `logs/`.

---

*Собрано по фактам из `ARCHITECTURE.md`, `HARDWARE_PASSPORT.md`, `README.md`. При расхождении главнее канон и прямые замеры.*

---
## 12. Структурно-диаграммная схема (архитектура + потоки)

### 12.1. Три контура (общая схема)

```mermaid
flowchart TB
    subgraph USER["👤 Пользователь"]
        VOICE["Голос<br/>«Джонни, проверь ПК»"]
        PHONE["Телефон<br/>Telegram / ntfy"]
        BROWSER["Браузер<br/>:8787 (Inbox)"]
    end

    subgraph ESP32["🔊 КОНТУР 1: ESP32-S3 Терминал"]
        MIC["Микрофон I2S<br/>GPIO 4/5/6"]
        AFE["AFE Audio Engine<br/>VAD + MultiNet6"]
        WAKE["Wake Word<br/>«Эй, Джонни»<br/>порог 0.45"]
        STATE["Device StateMachine<br/>idle ↔ listening ↔ speaking"]
        MCP32["MCP Server (15 tools)<br/>self.upgrade_firmware_local<br/>self.screen.*, self.ble.*"]
        HUD["Relic HUD<br/>LVGL 9.5 / lv_layer_top()"]
        SPK["Динамик I2S<br/>GPIO 7/15/16 (24 кГц)"]
        OTA_CLI["OTA Client<br/>esp_ota_write<br/>rollback при 3 boot fails"]
        MIC --> AFE --> WAKE --> STATE
        STATE --> MCP32
        MCP32 --> HUD
        STATE --> SPK
        MCP32 --> OTA_CLI
    end

    subgraph CLOUD["☁️ КОНТУР 2: Облако 24/7"]
        LLM["api.xiaozhi.me<br/>LLM (DeepSeek/GPT-4o)<br/>+ MCP Gateway"]
        CF["Cloudflare Worker<br/>blue-pond-f7d4<br/>Telegram proxy + heartbeat"]
        TG["Telegram Bot<br/>@Xiaohzi_PC_bridge_bot"]
        NTFY["ntfy.sh<br/>push fallback"]
        PROXY["ProxyAPI.ru<br/>DeepSeek + GPT-4o-mini"]
        LLM <--> PROXY
        LLM <--> CF
        CF <--> TG
        CF --> NTFY
    end

    subgraph PC["💻 КОНТУР 3: ПК-Узел C:\XiaoZhi-PC"]
        WD["bridge_watchdog.py<br/>мютекс v10 + OTA :8090<br/>+ auto-heal Ollama"]
        PIPE["mcp_pipe.py<br/>WSS ↔ stdio мост"]
        AGENT["pc_agent.py<br/>45 MCP-tools"]
        RL["redline_guard.py<br/>DLP + 4-значный код"]
        SBGE["failover_power_grid.py<br/>ИТ-СБГЭ: 4 уровня"]
        INBOX["ntfy_inbox_listener.py<br/>TG + ntfy + :8787"]
        LOGGER["esp32_serial_logger.py<br/>COM6 → esp32_live.log"]
        OLLAMA["Ollama :11434<br/>johnny-tuned"]
        SILERO["Silero TTS :8010<br/>Docker"]
        HA["Home Assistant :8123<br/>Docker"]
        OTA_SRV["HTTP :8090<br/>build/xiaozhi.bin"]
        WD --> PIPE
        WD --> LOGGER
        WD --> INBOX
        WD --> OTA_SRV
        WD --> OLLAMA
        PIPE <--> AGENT
        AGENT --> RL
        AGENT --> SBGE
        AGENT --> SILERO
        AGENT --> HA
        SBGE --> OLLAMA
    end

    ESP32 -.WSS.-> LLM
    PIPE -.WSS.-> LLM
    OTA_CLI -.HTTP GET :8090.-> OTA_SRV
    WD -.heartbeat.-> CF
    INBOX <--> TG
    INBOX <--> NTFY
    AGENT --> TG
    AGENT --> NTFY
    VOICE --> MIC
    PHONE <--> TG
    PHONE <--> NTFY
    BROWSER <--> INBOX
```


### 12.2. «Кто с кем говорит» (порты, протоколы)

Полная таблица портов и протоколов — `ARCHITECTURE.md` §4. Кратко: голос ESP32 → `api.xiaozhi.me:443` (WSS) · OTA → ПК `:8090` · агент → Telegram (релей Netlify) / ntfy / ProxyAPI / Ollama `:11434` / Silero `:8010` / HA `:8123` · пульс в облако → `443`.

### 12.3. «Что где лежит» (схема папок)

Дерево файлов и назначение каждого — `FILES_INDEX.md`. Размеры и ротации журналов — `ARCHITECTURE.md` §7.

### 12.4. «Что происходит, когда я говорю» (поток данных)

```mermaid
sequenceDiagram
    participant U as 👤 Пользователь
    participant E as 🔊 ESP32-S3
    participant C as ☁️ api.xiaozhi.me
    participant P as 💻 ПК (mcp_pipe)
    participant A as 🤖 pc_agent

    U->>E: «Джонни, проверь ПК»
    E->>E: Wake Word (MultiNet6, порог 0.45)
    E->>C: WSS: голос Opus
    C->>C: ASR → LLM → MCP-вызов
    C->>P: WSS: MCP JSON-RPC
    P->>A: stdio: MCP JSON-RPC
    A->>A: get_pc_telemetry()
    A-->>P: stdout: результат
    P-->>C: WSS: результат
    C-->>E: WSS: ответ (TTS)
    E->>U: динамик: «CPU 11%, RAM 51%...»
```

### 12.5. «Что происходит, когда ПК выключен» (fallback)

```mermaid
flowchart LR
    U["👤 Пользователь"] --> E["🔊 ESP32-S3"]
    E --> C["☁️ api.xiaozhi.me"]
    C -->|"ПК офлайн"| C2["LLM отвечает сам<br/>(без MCP-тулов)"]
    C2 --> E2["🔊 ESP32-S3 (TTS)"]
    E2 --> U2["👤 Пользователь"]
    style C2 fill:#ffcccc
    style E2 fill:#ffcccc
```

**Важно:** если ПК выключен — голосовой контур работает (облако), но инструменты (файлы, HA, Docker) — недоступны. Fallback :8091 (локальный сервер) — каркас, полный цикл не реализован.

### 12.6. «Что происходит при OTA» (обновление прошивки)

```mermaid
sequenceDiagram
    participant U as 👤 Пользователь
    participant E as 🔊 ESP32-S3
    participant P as 💻 ПК (:8090)
    participant F as 📦 build/xiaozhi.bin

    U->>E: «Джонни, обнови прошивку»
    E->>E: self.upgrade_firmware_local (URL хардкод)
    E->>P: HTTP GET /xiaozhi.bin
    P->>F: читает файл (2.79 МБ)
    F-->>P: блоки 4 КБ
    P-->>E: xiaozhi.bin
    E->>E: esp_ota_write → ota_1
    E->>E: перезагрузка
    Note over E: rollback при 3 boot fails
```

**Важно:** SHA-256 не сверяется в `ota.cc` (P1.3 — сервер готов, прошивка — нет). `ota_in_progress_` — мёртвый (P1.1).

---

**Схема актуальна** на **11.12.2026**. **Источники:** `ARCHITECTURE.md`, `FACTS_GENERATED.md`, `HARDWARE_PASSPORT.md`.


## 13. Git и коммиты (как сохранять изменения)

**Что такое Git:** система контроля версий. Каждое изменение (коммит) — это снимок проекта. Если что-то сломалось — можно откатиться.

**Что такое коммит:** сохранение изменений в истории Git. Каждый коммит имеет сообщение (что сделано) и хеш (уникальный ID, например `418efaf`).

**Как сделать коммит:**

```powershell
# 1. Посмотреть, что изменилось
git -C C:\XiaoZhi-PC status --short

# 2. Добавить файлы в staged (подготовить к коммиту)
git -C C:\XiaoZhi-PC add <файл>

# 3. Сделать коммит
git -C C:\XiaoZhi-PC commit -m "docs: что сделано"

# 4. Отправить на GitHub (push)
git -C C:\XiaoZhi-PC push origin main
```

**Что такое pre-commit:** хук, который запускается ПЕРЕД коммитом. У нас он проверяет:
- **секреты** (`.env`, `vault.dpapi`, `secrets.yaml` — блокирует коммит).
- **`ruff`** (критичные ошибки: `F821` undefined name, `E9` syntax error).
- **`pytest`** (31/31 — блокирует коммит, если тесты упали).

**Что такое git diff:** показывает, что изменилось. Всегда проверяй перед коммитом (правило 4).

```powershell
git -C C:\XiaoZhi-PC diff -w -- <файл>
```

**Что такое git push:** отправка коммитов на GitHub. Без push — коммиты только локально.

**Правила:**
1. **Всегда** проверяй `git diff` перед коммитом (правило 4).
2. **Всегда** делай `pytest` 31/31 (правило 20).
3. **Всегда** бэкап перед правкой (правило 24).
4. **Не коммить** секреты (правило 6).
