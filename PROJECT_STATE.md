# XIAOZHI-PC — СОСТАВ ПРОЕКТА И ТЕКУЩЕЕ СОСТОЯНИЕ
Обновлено: 2026-12-03 | Версия: v4.3 | Автор: Курчицикий М.С (fseven89)

## 1. СУТЬ В ОДНОМ АБЗАЦЕ

XiaoZhi-PC — гибридный голосовой ассистент «энграмма Джонни Сильверхенда» из трёх контуров:
(1) аппаратный терминал на ESP32-S3 — микрофон/динамик/экран 1.54";
(2) вычислительный узел на ноутбуке Windows — MCP-сервер с ~39 инструментами, дающий ассистенту
    доступ к ОС, файлам, Docker и умному дому;
(3) облачный контур (Cloudflare Worker + Telegram + ntfy.sh) — сторожит связь 24/7 и шлёт
    тревоги на телефон, когда ПК выключен.
ИИ-ядро — каскад ИТ-СБГЭ: DeepSeek → GPT-4o-mini (через ProxyAPI) → Ollama johnny-local → буфер ИБП.

## 2. АППАРАТНЫЙ ТЕРМИНАЛ

| Параметр | Значение |
|---|---|
| Плата | OEM COOLKIT_XZ_02, профиль `nologo/xingzhi-cube-1.54tft-wifi` |
| MCU | ESP32-S3-WROOM-1 (N16R8): 16 МБ Flash, 8 МБ Octal PSRAM, ~512 КБ SRAM |
| Экран | 1.54" ST7789 240x240, SPI: MOSI=10, CLK=9, DC=8, CS=14, RST=18, BL=13 |
| Микрофон | I2S Simplex 16 кГц: WS=4, SCK=5, DIN=6 |
| Динамик | I2S Simplex 24 кГц: DOUT=7, BCLK=15, LRCK=16 |
| Кнопки | BOOT=0, VOL+=40, VOL-=39 |
| Порт | COM6 (115200 / 921600) |
| Заводской дамп | `firmware-backup/factory_16mb_backup.bin` (16 777 216 Б), откат — `restore_factory_fw.ps1` |
| Прошивка | `nologo/xingzhi-cube-1.54tft-wifi`, ESP-IDF v6.0.3, Custom Wake Word «ey johnny», порог 0.45 |

## 3. СОСТАВ ПК-УЗЛА (C:\XiaoZhi-PC)

### 3.1. Ядро агента
| Файл | Назначение |
|---|---|
| `pc_agent.py` | MCP-сервер, ~39 инструментов (телефон, HA, Docker, аналитика, код) |
| `bridge_watchdog.py` | Супервизор + постоянный OTA-сервер на :8090 (мьютекс `msvcrt.locking`) |
| `mcp_pipe.py` | Мост MCP ↔ ESP32 |
| `esp32_serial_logger.py` | 24/7 лог COM6 → `logs/esp32_live.log` (пауза через `pause_com6.flag`) |
| `ntfy_inbox_listener.py` | Приём фото/файлов с телефона (ntfy/Telegram/Wi-Fi :8787) |
| `vision_inbox.py` | Мультимодальный разбор фото и документов |
| `redline_guard.py` | Запрет деструктивных команд, DLP-фильтр утечки ключей |
| `dpapi_vault.py` | Шифрование секретов через Windows DPAPI → `vault.dpapi` |
| `failover_power_grid.py` | ИТ-СБГЭ: каскад DeepSeek → GPT-4o-mini → Ollama → буфер |
| `system_analytics.py` | Сводный дашборд (телеметрия ПК + SRAM колонки) |
| `self_learning_engine.py` | Цикл рефлексии → `workspace/lessons_learned.json` |
| `cloud_sentinel.py` | Пульс в Cloudflare Worker `/sbge-heartbeat` |

### 3.2. Инфраструктурные скрипты
`sync_johnny.ps1` (pytest + слепок `workspace/MASTER_CONTEXT.md`, флаг `-WithFirmware`), `simulate_esp32_qemu.ps1`, `ota_push_johnny.ps1`, `restore_factory_fw.ps1`.

### 3.3. Каталоги
| Каталог | Что внутри |
|---|---|
| `xiaozhi-esp32/` | Отдельный git-клон апстрима — исходники прошивки |
| `workspace/` | Рабочая папка агента: notes.md, MASTER_CONTEXT.md, сгенерированные отчёты |
| `backups/` | ZIP-бэкапы (⚠️ требует ротации, разросся до 11.3 ГБ) |
| `ha-config/` | Конфиг Home Assistant (🔒 секреты, не в git) |
| `firmware-backup/` | Заводской дамп 16 МБ (🔒 не в git) |
| `logs/` | `esp32_live.log`, `ota_server.log`, `johnny_audit.jsonl` |
| `services/silero_tts/` | Dockerfile локального TTS |
| `docs/` | Документация проекта |
| `tests/` | pytest-набор (норма 12/12) |
| `venv/` | Python-окружение |

## 4. СОСТАВ ПРОШИВКИ (xiaozhi-esp32/main)

| Файл | Назначение | Локальные правки |
|---|---|---|
| `application.cc/.h` | Главный цикл, состояния устройства, OTA + `ota_in_progress_` | +24 стр. |
| `mcp_server.cc` | MCP-инструменты на плате (15 шт.), sanitize URL, `self.upgrade_firmware_local` | +44 стр. |
| `display/lcd_display.cc` | Relic HUD (палитра Cyberpunk, спектр-анимация) | **+248 стр.** |
| `display/johnny_portrait.h` | Портрет Джонни на верхнем слое | новый |
| `audio/wake_words/custom_wake_word.cc` | Порог wake word 0.28 → 0.45 | +23 стр. |
| `audio/audio_service.cc` | Аудио I2S (использует `esp_audio_codec`/`esp_audio_effects`) | апстрим |
| `boards/nologo/xingzhi-cube-1.54tft-wifi/*` | Плата: пины, питание, HUD, BLE-радар | +74 стр. |
| `johnny_hud.h`, `johnny_ble_radar.h` | HUD-инструменты, BLE-сканирование | новые |

## 5. DOCKER (C:\XiaoZhi-PC\docker-compose.yml)

| Сервис | Образ | Профиль | Порт |
|---|---|---|---|
| `xiaozhi-sandbox` | `build: .` → 256 МБ | — | — |
| `xiaozhi-silero-tts` | `build: ./services/silero_tts` → 1.85 ГБ | — | 8010 |
| `homeassistant` | `ghcr.io/home-assistant/...:stable` → 3.57 ГБ | — | 8123 |
| `xiaozhi-idf-builder` | `espressif/idf:release-v6.0` → 12.8 ГБ | **firmware** | — |
| `xiaozhi-vpn-proxy` | `ghcr.io/sagernet/sing-box` | `vpn` | — |

Сборка прошивки — только через `xiaozhi-idf-builder`.

## 6. РЕПОЗИТОРИИ

| Путь | Что это | Remote |
|---|---|---|
| `C:\XiaoZhi-PC` | агентская часть (Python, docs, скрипты) | GitHub (свой) |
| `C:\XiaoZhi-PC\xiaozhi-esp32` | прошивка, shallow-клон апстрима | origin = upstream (пушить нельзя) |

## 7. СТАТУС НА 2026-12-03

**Работает:** аппарат (SRAM 84 КБ free / 33 КБ min, АКБ 96–98%, Wi-Fi 0 сбоев, MQTT RTT 174–190 мс),
Home Assistant (аквариум Mijia, пылесос Viomi), Silero TTS, OTA :8090, Telegram/ntfy.

**Сломано / требует внимания:**
- сборка прошивки: последний блокер `esp-hub75` закрыт, идёт досбор (519/611);
- облачный ИИ: `ProxyAPI` → HTTP 401 (ключ) и HTTP 404 (адрес) — с 30.11 обе ступени мертвы;
- `johnny-local` (Ollama) в экспертных задачах галлюцинирует — использовать только для диалога;
- MCP-таймаут 30 с рвёт `run_full_system_audit`, `manage_docker`, `write_workspace_file`;
- `backups/` 11.3 ГБ из-за автобэкапов без ротации (~660 МБ каждый);
- дубли процессов: 8x pc_agent.py, 7x ntfy, 7x mcp_pipe, 6x logger;
- 4 BSOD за 30.11–02.12 (`0x50`, `0x1E`, `0x135`), падение Defender и OpenSSH; MemTest86 не пройден;
- гараж (Sonoff) офлайн, автобэкапы HA ни разу не выполнялись;
- `lessons_learned.json`: ID коллизируют (`auto_31` x8), ~20 из 22 «уроков» — один и тот же текст.

## 2026-12-03 — Прошивка собрана и залита (v4.3 → build 0x2aa9e0)
- `xiaozhi.bin` 2 796 000 Б, app-партиция 0x3f0000, запас 32%.
- QEMU: `[OK / ВЫПОЛНЕНО]`, docker rc=0.
- OTA на 192.168.0.6:8090: <результат>.
- Сборка воспроизводима: два прогона дали идентичный размер.
- Решённые блокеры: урезанный `main/idf_component.yml`, непробрасываемый
  `SDKCONFIG`, CRLF-шум, `esp_audio_codec`, `esp_private/gdma.h`,
  `ble_gap_cancel`→`ble_gap_disc_cancel`, отсутствующий `PowerSaveTimer::SetTimeout`,
  NimBLE-дефект `ble_sm_deinit` (AUDIT D-01).
- Тег: `build-green-2026-12-03`.

## 2026-12-03 - P0: причина нестабильности хоста установлена замером
- Источник: 28 событий WHEA-Logger id 47. Текст: "Компонент: память. Источник ошибки: Corrected Machine Check".
  Это уровень платформы, не Windows => канал PCIe/драйверов закрыт, память подтверждена.
- Баг-чеки 06.06-30.11: 26 событий, 23 из них семейство "случайный адрес" (0xA x8, 0x1E x5, 0x50 x4, 0xD1 x2, 0x7F x2, 0x4A x1, 0x3B x1).
  Разнообразие кодов = порча данных, не один драйвер. Кластер 23-30.11: 10 событий.
- Планки: 2 x 16 ГБ Kingston KF3200C20S4/16G, обе на 3200 (Speed = ConfiguredClockSpeed), 2 слота, 32 ГБ всего.
- АКБ L19C4PC1: 70 170 / 80 000 мВт/ч = 87,7 %, 317 циклов => питание не при чём (замер).
- Диски: chkdsk 0 повреждённых секторов, ФС чиста. SMART через Win32 не читается (счётчики пустые) - "Healthy" это флаг, не измерение.
- DISM ScanHealth: хранилище компонентов подлежит восстановлению; sfc /verifyonly: нарушений нет.
  Починка (RestoreHealth + sfc /scannow) - только ПОСЛЕ проверки памяти.
- Тачпад: устройство в порядке ("Устройство HID на шине I2C", код 0) => причина программная (тумблер / режим отключения при мыши),
  не железо. Единственный проблемный девайс: Bluetooth HID, код 10 (0xC00000B9).
- Быстрая загрузка (HiberbootEnabled = 1); отключение требует прав администратора.
- Открыто: MemTest86 (4 прохода, затем по одной планке), стресс кэша если память чиста,
  разбор 5 минидампов, BIOS FSCN28WW от 21.09.2023 (не флешить до стабильности).