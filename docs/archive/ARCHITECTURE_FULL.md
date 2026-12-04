# XiaoZhi-PC — ПОЛНАЯ АРХИТЕКТУРА ПРОЕКТА
**Обновлено:** __2026-11-30 12:18:14__
**Версия:** v4.2 (Phase 3.1 — custom wake word в сборке)
**Автор:** Курчицикий М.С (fseven89) | **Лицензия:** MIT

---

## 📑 Содержание

- [Часть 1: Обзор и топология](#часть-1-обзор-и-топология)
  - 1.1. Три контура
  - 1.2. Полная диаграмма связей
  - 1.3. Матрица "кто с кем говорит"
  - 1.4. Ключевые IP и порты
- [Часть 2: ПК-узел](#часть-2-пк-узел)
  - 2.1. Иерархия процессов
  - 2.2. Python-модули (12 файлов)
  - 2.3. 39 MCP-tools по категориям
  - 2.4. Docker-контейнеры
- [Часть 3: Облако и данные](#часть-3-облако-и-данные)
  - 3.1. Облачные компоненты
  - 3.2. Потоки данных (5 сценариев)
  - 3.3. Три уровня защиты
  - 3.4. Storage (что где лежит)
  - 3.5. Управляющие скрипты
  - 3.6. Не реализовано (пробелы)

---

## Часть 1: Обзор и топология

### 1.1. Три контура

Проект **XiaoZhi-PC** ("Энграмма Джонни Сильверхенда") — гибридный ассистент, состоящий из трёх физических контуров:
┌─────────────────────────────────────────────────────────────────────┐
│ КОНТУР 1: ESP32-S3 ТЕРМИНАЛ (колонка на столе) │
│ COOLKIT_XZ_02 / N16R8 / ST7789 240×240 / COM6 │
│ Голос, HUD Relic, wake word, BLE-радар, OTA-клиент │
│ Стек: ESP-IDF v6.0.3 / FreeRTOS / LVGL 9.5 / ESP-SR MultiNet6 │
│ Активная прошивка: 2.6.0 (build от 28.11.2026) │
└──────────────────────┬──────────────────────────────────────────────┘
│ Wi-Fi 2.4 ГГц (WPA2-PSK)
│ WSS (api.xiaozhi.me) + MQTT (api.tenclass.net)
│ OTA (HTTP GET :8090)
▼
┌─────────────────────────────────────────────────────────────────────┐
│ КОНТУР 2: ОБЛАКО (24/7, не требует ПК) │
│ • api.xiaozhi.me (LLM + MCP-шлюз) │
│ • Cloudflare Worker blue-pond-f7d4 (Telegram-прокси + heartbeat) │
│ • Telegram Bot @Xiaohzi_PC_bridge_bot │
│ • ntfy.sh (push fallback) │
│ • ProxyAPI.ru (DeepSeek + GPT-4o-mini) │
└──────────────────────┬──────────────────────────────────────────────┘
│ Wi-Fi / интернет
▼
┌─────────────────────────────────────────────────────────────────────┐
│ КОНТУР 3: ПК-УЗЕЛ (C:\XiaoZhi-PC, ноутбук) │
│ 9 Python-процессов + 3 Docker-контейнера │
│ • MCP-сервер (39+ tools) — pc_agent.py │
│ • Ollama :11434 (локальный LLM) │
│ • Silero T2026-11-30 12:18:14 :8010 (Docker) │
│ • Home Assistant :8123 (Docker) │
│ • OTA-сервер :8090 (thread в watchdog) │
│ • ИТ-СБГЭ (DeepSeek → GPT-4o → Ollama → UPS) │
└─────────────────────────────────────────────────────────────────────┘

### 1.2. Полная диаграмма связей (Mermaid)

```mermaid
flowchart TB
    subgraph USER["👤 Пользователь"]
        VOICE["Голос<br/>«Джонни, проверь ПК»"]
        PHONE["Poco F7<br/>Telegram / ntfy"]
        BROWSER["Браузер<br/>:8787 (Inbox)"]
    end

    subgraph ESP32["🔊 КОНТУР 1: ESP32-S3 Терминал"]
        direction TB
        MIC["Микрофон I2S<br/>GPIO 4/5/6"]
        AFE["AFE Audio Engine<br/>VAD + MultiNet6"]
        WAKE["Custom Wake Word<br/>«Джонни» / «Эй, Джонни»<br/>порог 0.45"]
        STATE["Device StateMachine<br/>idle ↔ listening ↔ speaking<br/>+ upgrading"]
        MCP32["MCP Server (15 tools)<br/>self.get_device_status<br/>self.upgrade_firmware_local<br/>self.screen.*, self.ble.*<br/>self.hud.*, self.system.*"]
        HUD["Relic HUD v4.1<br/>LVGL 9.5 / lv_layer_top()<br/>портрет + батарея + эквалайзер"]
        SPK["Динамик I2S<br/>GPIO 7/15/16 (24 кГц)"]
        OTA_CLI["OTA Client<br/>esp_ota_write<br/>rollback при 3 boot fails"]
        BLE["BLE Radar (NimBLE)<br/>one-shot scan 1500ms"]
        
        MIC --> AFE --> WAKE --> STATE
        STATE --> MCP32
        MCP32 --> HUD
        STATE --> SPK
        MCP32 --> OTA_CLI
        MCP32 --> BLE
    end

    subgraph CLOUD["☁️ КОНТУР 2: Облако 24/7"]
        direction TB
        LLM["api.xiaozhi.me<br/>LLM (DeepSeek/GPT-4o)<br/>+ MCP Gateway"]
        CF["Cloudflare Worker<br/>blue-pond-f7d4<br/>Telegram proxy<br/>/sbge-heartbeat<br/>Cron 1 min"]
        TG["Telegram Bot<br/>@Xiaohzi_PC_bridge_bot"]
        NTFY["ntfy.sh<br/>push fallback"]
        PROXY["ProxyAPI.ru<br/>DeepSeek + GPT-4o-mini"]
        MQTT["api.tenclass.net:8883<br/>MQTT broker"]
        
        LLM <--> PROXY
        LLM <--> CF
        CF <--> TG
        CF --> NTFY
    end

    subgraph PC["💻 КОНТУР 3: ПК-Узел C:\XiaoZhi-PC"]
        direction TB
        WD["bridge_watchdog.py<br/>v9 file-lock<br/>+ OTA :8090 thread<br/>+ auto-heal Ollama<br/>+ heartbeat CF"]
        PIPE["mcp_pipe.py<br/>WSS ↔ stdio мост"]
        AGENT["pc_agent.py<br/>39+ MCP-tools"]
        RL["redline_guard.py<br/>DLP + 4-значный код<br/>USERPROFILE"]
        DPAPI["dpapi_vault.py<br/>Windows DPAPI"]
        SBGE["failover_power_grid.py<br/>ИТ-СБГЭ: 4 уровня"]
        SLE["self_learning_engine.py<br/>lessons_learned.json"]
        ANALYTICS["system_analytics.py"]
        VISION["vision_inbox.py<br/>multimodal (GPT-4o)"]
        INBOX["ntfy_inbox_listener.py<br/>TG + ntfy + :8787"]
        LOGGER["esp32_serial_logger.py<br/>COM6 → esp32_live.log"]
        
        OLLAMA["Ollama :11434<br/>johnny-local"]
        SILERO["Silero T2026-11-30 12:18:14 :8010<br/>Docker"]
        HA["Home Assistant :8123<br/>Docker"]
        OTA_SRV["HTTP :8090<br/>build/xiaozhi.bin"]
        
        WD --> PIPE
        WD --> LOGGER
        WD --> INBOX
        WD --> OTA_SRV
        WD --> OLLAMA
        PIPE <--> AGENT
        AGENT --> RL
        AGENT --> DPAPI
        AGENT --> SBGE
        AGENT --> SLE
        AGENT --> ANALYTICS
        AGENT --> VISION
        AGENT --> SILERO
        AGENT --> HA
        SBGE --> OLLAMA
    end

    %% Связи между контурами
    ESP32 -.WSS.-> LLM
    ESP32 -.MQTT.-> MQTT
    PIPE -.WSS.-> LLM
    OTA_CLI -.HTTP GET :8090.-> OTA_SRV
    WD -.heartbeat.-> CF
    INBOX <--> TG
    INBOX <--> NTFY
    AGENT --> TG
    AGENT --> NTFY
    VISION --> PROXY
    SBGE --> PROXY
    
    %% Пользователь
    VOICE --> MIC
    PHONE <--> TG
    PHONE <--> NTFY
    BROWSER <--> INBOX
1.3. Матрица «кто с кем говорит»
Источник → Цель	Протокол	Что передаётся	Порт/IP
ESP32 → api.xiaozhi.me	WSS (TLS)	Голос Opus, MCP-запросы, JSON-события	443
ESP32 → api.tenclass.net	MQTT (TLS)	Fallback-протокол	8883
ESP32 → ПК :8090	HTTP GET	xiaozhi.bin (2.79 МБ) при OTA	192.168.0.6:8090
mcp_pipe.py ↔ api.xiaozhi.me	WSS	MCP JSON-RPC (stdio ↔ wss)	443
pc_agent.py → Telegram	HTTPS через CF	sendMessage/sendPhoto/sendDocument	443
pc_agent.py → ntfy.sh	HTTPS	push (fallback)	443
pc_agent.py → ProxyAPI.ru	HTTPS	chat/completions (DeepSeek/GPT-4o)	443
pc_agent.py → Ollama	HTTP	/api/chat (johnny-local)	127.0.0.1:11434
pc_agent.py → Silero	HTTP	/tts (WAV)	127.0.0.1:8010
pc_agent.py → Home Assistant	HTTP REST	/api/states, /api/services/*	127.0.0.1:8123
bridge_watchdog → Cloudflare	HTTPS POST	/sbge-heartbeat + X-SBGE-Token	443
ntfy_inbox_listener → ntfy.sh	HTTPS	subscribe _in topic	443
ntfy_inbox_listener → Telegram	HTTPS через CF	getUpdates (long poll 40с)	443
Пользователь → ПК :8787	HTTP	Веб-форма для upload в inbox	192.168.0.6:8787
1.4. Ключевые IP и порты (на 30.11.2026)
Устройство / сервис	IP / порт	Как найти / фиксирован?
ПК (ноутбук)	192.168.0.6	DHCP, захардкожен в self.upgrade_firmware_local
ESP32-S3	192.168.0.11 (hostname Xiaozhi-AC94)	DHCP, меняется
Роутер	192.168.0.1	Шлюз, RT-GPON (Ростелеком)
WiFi SSID	RT-GPON-CCFE (2.4 ГГц, WPA2)	BSSID 78:81:02:3a:cc:fe
ESP32 MAC	30:ed:a0:c6:ac:94	mDNS: Xiaozhi-AC94.local
OTA-сервер	ПК :8090	thread в bridge_watchdog.py
HA	127.0.0.1:8123 (Docker)	проброшен в WSL2
Silero T2026-11-30 12:18:14	127.0.0.1:8010 (Docker)	только localhost
Ollama	127.0.0.1:11434	локально
Inbox	0.0.0.0:8787	доступен из LAN
COM6	USB-UART 921600	прямая прошивка
⚠️ Важно: IP 192.168.0.6 (ПК) захардкожен в mcp_server.cc:self.upgrade_firmware_local. Если сменится — сломается OTA. Рекомендация: DHCP reservation в роутере для MAC ноутбука.

→ Продолжение в Part 2: ПК-узел детально
