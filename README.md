# XiaoZhi-PC: Энграмма «Джонни Сильверхенда»

> Статус: ✅ канон · Обновлено: 2026-12-10

**Автор:** Курчицикий М.С (`fseven89`) | **Лицензия:** MIT (`LICENSE`)
**Состояние на 2026-12-15.** Вся документация — в [`docs/`](docs/README.md) (указатель). Начинать с [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — карта ответственности (контуры, решения, инварианты); живой контекст — [`docs/AI_NOTES.md`](docs/AI_NOTES.md).

Гибридный голосовой ассистент из трёх контуров:

1. **Терминал** — ESP32-S3 N16R8, плата COOLKIT_XZ_02 (`nologo/xingzhi-cube-1.54tft-wifi`), экран 1.54" ST7789, порт COM6. Прошивка ESP-IDF v6.0.3, `nologo` Relic HUD, 15 MCP-инструментов на плате.
2. **Облако** — `api.xiaozhi.me` (ASR/LLM/TTS), Telegram-бот, ntfy.sh, Cloudflare Worker `blue-pond-f7d4` (пульс + тревоги, cron 1 мин).
3. **ПК-узел** — `C:\XiaoZhi-PC`: сторож, мост MCP, агент с 45 инструментами, Ollama, Docker (Home Assistant, Silero TTS).

## Быстрый старт

```powershell
.\tools\preflight_johnny.ps1           # предполётная проверка перед выходом (≈20 с, код 0 = готов)
.\sync_johnny.ps1                      # pytest + рестарт контура + слепок (измерено 30–33 с)
C:\XiaoZhi-PC\venv\Scripts\python.exe -m pytest -q    # тесты (31/31, ~5 с)
docker ps                             # 3 контейнера
Get-Content C:\XiaoZhi-PC\logs\esp32_live.log -Tail 30
```

Проверка облака (пульс и состояние):

```powershell
# ⚠️ ВНИМАНИЕ (15.12): домен *.workers.dev заблокирован — команда вернёт ошибку.
# Telegram переехал на релей johnny-tg-relay.netlify.app; тревога — P3.27 (Netlify+Blobs).
$s=(Select-String -Path C:\XiaoZhi-PC\.env -Pattern '^CLOUD_HEARTBEAT_SECRET\s*=\s*(.+)$').Matches.Groups[1].Value.Trim()
(Invoke-WebRequest -Uri 'https://blue-pond-f7d4.justmiker.workers.dev/sbge-status' -Headers @{'X-SBGE-Token'=$s}).Content
```

## Что работает (замер 04.12.2026)

Пять логических синглтонов; OTA-сервер :8090; Silero TTS :8010; Home Assistant :8123 (108 сущностей, 25 недоступны); inbox :8787; Ollama :11434 (`johnny-tuned`); облачный сторож ONLINE с пульсом < 1 с; тревоги доходят в ntfy; почта Telegram через Worker. Плата: SRAM ~125 КБ свободно, АКБ 97, паник за сутки нет.

## Что не работает / открыто

- **⚠️ Краши: диагноз — память Kingston Fury нестабильна (WHEA 47, Memory).** Замер 12.12 (21:30): 4 события WHEA 47 за 10.12–12.12 (10.12 20:50, 11.12 00:12, 11.12 10:35, 12.12 10:01); за последние 48ч — 3. MemTest86 (08.12, 9ч, 0) ловит только мёртвые ячейки, не маргинальную нестабильность. **Сборка и прошивка заблокированы до замены RAM.** RMA: `docs/RMA_EVIDENCE_2026-12-12_v2.md` (v1 — 📦 архив).
- **Голосовой fallback готов:** локальный сервер :8091 v1.1 (STT whisper base + СБГЭ + TTS Silero), `/voice-audio` протестирован end-to-end. Патч прошивки (fallback на :8091) в коде, сборка/OTA — после стабилизации хоста.
- Плата за сутки трижды теряла USB (в журнале логгера 1 181 неудачное открытие COM6).
- Облачный каскад работает, но локальная модель `johnny-tuned` в экспертных задачах галлюцинирует.
- Гараж (Sonoff) офлайн; очиститель и термогигрометр вне подсети.
- Прошивка: три защиты требуют правки (порог wake word, флаг OTA, сверка хеша) — патч готов, применение после памяти.

## Ключевые документы

| Документ | Назначение |
|---|---|
| [`docs/README.md`](docs/README.md) | Указатель: порядок чтения, статус каждого документа, архив |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Карта ответственности: контуры, модули, порты, потоки, точки отказа, инварианты |
| [`docs/archive/AUDIT_2026-12-04.md`](docs/archive/AUDIT_2026-12-04.md) | 📦 Архив: аудит 04.12 (состояние, дефекты, оценки, оптимизации) |
| [`docs/archive/FACT_BASE_2026-12-04.md`](docs/archive/FACT_BASE_2026-12-04.md) | 📦 Архив: факт-база замеров 04.12 (живые цифры → `docs/FACTS_GENERATED.md`) |
| [`docs/DEV_RULES.md`](docs/DEV_RULES.md) | Регламент работы |
| [`docs/HARDWARE_PASSPORT.md`](docs/HARDWARE_PASSPORT.md) | Железо и распиновка |
| [`docs/ROADMAP.md`](docs/ROADMAP.md) | Этапы и критерии приёмки |
| [`docs/CHANGELOG.md`](docs/CHANGELOG.md) | Летопись изменений с доказательствами |
| [`docs/AI_NOTES.md`](docs/AI_NOTES.md) | Заметка для новой сессии ИИ |
| [`docs/DOC_STANDARD.md`](docs/DOC_STANDARD.md) | Единый стандарт оформления документации |
| [`docs/AI_NOTES.md`](docs/AI_NOTES.md) §7.1 | Инженерное видение проекта (риски, приоритеты; перенесено из VISION_AI.md) |
| [`docs/NETWORK.md`](docs/NETWORK.md) | Карта сети: роутеры, Wi-Fi, DHCP-резервации, Tailscale |
| [`tools/preflight_johnny.ps1`](tools/preflight_johnny.ps1) | Предполётная проверка перед выходом из дома (ключ `-Fix` поднимает контур) |

## Инварианты

1. Прошивка собирается только через `docker compose --profile firmware run --rm xiaozhi-idf-builder idf.py -D SDKCONFIG=/project/sdkconfig.docker build`.
2. Перед OTA — QEMU (`simulate_esp32_qemu.ps1`), допуск: нет паник и свободная SRAM > 100 КБ.
3. Правка подтверждается только `git diff -w`; перед правкой — бэкап вне репозитория.
4. Секреты не покидают ПК: `.env`, `vault.dpapi`, `ha-config`, `firmware-backup`, `vpn-config`.
5. Один фоновый процесс одного типа (пять логических синглтонов).
6. `.env` главнее сейфа; URL и латиницу голосом не произносить; пины 38, 21, 19/20, 26..37 не трогать.
7. Отчёты ИИ — гипотеза, а не доказательство.
8. Сборка и прошивка — только после закрытого MemTest86 **и стабилизации хоста (нет свежих дампов)**.

## Архитектура и схема

- **[Структурно-диаграммная схема](docs/INSTRUCTION_FOR_DUMMIES.md#12-структурно-диаграммная-схема-архитектура--потоки)** — 3 контура, потоки, OTA, fallback (Mermaid).
