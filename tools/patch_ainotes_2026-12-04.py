# -*- coding: utf-8 -*-
r"""
Правка docs\AI_NOTES.md по замерам 2026-12-04.
Что исправляется:
  1) карта пинов (было: 13/14/15 названы I2S) -> значения из config.h;
  2) "PowerShell 5.1" -> 7.7.0 Core (замер $PSVersionTable);
  3) "secrets\.env" -> .env в корне проекта;
  4) состояние проекта на 04.12 вечер по фактам.
Бэкап: $env:TEMP\xiaozhi_pre_ainotes_<ts>\AI_NOTES.md
"""
import os
import shutil
import tempfile
import time

PATH = r"C:\XiaoZhi-PC\docs\AI_NOTES.md"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_ainotes_{TS}")

NEW = """# XiaoZhi-PC — рабочие заметки

Обновлено: 2026-12-04 (вечер). Факты сверены замерами, полная база: `docs/FACT_BASE_2026-12-04.md`.

## Что это за файл
Живой контекст проекта для AI-ассистента. Прикладывать в начале сессии.
Правило: решения, открытые вопросы и итоги этапов дописывать сюда с датой.

## Среда (замер 04.12.2026)
- Станция: Lenovo Legion 5 15ARH05H (Ryzen 7 4800H, 32 ГБ, RTX 2060), Windows 11 24H2
- Shell: **PowerShell 7.7.0 Core** (не 5.1 — проверено `$PSVersionTable`)
- Node v26.13.0 / npm 11.20.0 (`C:\\Program Files\\nodejs`), Python 3.15 (`C:\\Python315`), venv проекта
- BIOS: FSCN28WW (21.09.2023) — обновлять только после закрытия вопроса с памятью
- Железо: ESP32-S3 N16R8 COOLKIT_XZ_02, порт COM6
- Сеть: ПК 192.168.0.6, плата 192.168.0.11, Tailscale 100.64.117.56 (узел laptop-lr33e6js)

## Карта проекта
- Корень: `C:\\XiaoZhi-PC`; прошивка: `xiaozhi-esp32` (отдельный git-клон)
- Документация: `docs/AI_NOTES.md` (этот файл), `docs/FACT_BASE_2026-12-04.md`, `docs/OTA_SAFETY_NOTES.md`
- Проверки: `simulate_esp32_qemu.ps1` (свободная SRAM > 100 КБ), `pytest` (12 тестов), `sync_johnny.ps1` (слепок + рестарт моста)
- Секреты: `.env` в корне + зашифрованный `vault.dpapi` (DPAPI CurrentUser). Каталога `secrets\\` нет.
- Сервисы: HA `:8123` (Docker), Silero TTS `:8010` (Docker), OTA `:8090` (поток в `bridge_watchdog.py`), inbox `:8787`, Ollama `:11434`
- Облако: Cloudflare Worker `blue-pond-f7d4.justmiker.workers.dev` (Telegram-прокси + `/sbge-heartbeat`), ntfy.sh

## Пины (источник истины: `xiaozhi-esp32/main/boards/nologo/xingzhi-cube-1.54tft-wifi/config.h`)
- Дисплей ST7789 240×240: SDA=10, SCL=9, DC=8, CS=14, RST=18, BL=13
- Микрофон I2S (16 кГц): WS=4, SCK=5, DIN=6
- Динамик I2S (24 кГц): DOUT=7, BCLK=15, LRCK=16
- Кнопки: BOOT=0, VOL+=40, VOL-=39
- Заняты, не трогать: 19/20 (USB/COM6), 26..37 (Octal PSRAM/Flash), 21 (hold), 38 (датчик АКБ)
- Свободны: 1, 2, 3 (ADC1), 11, 12 (UART), 17, 41, 42, 47, 48
- Примечание: прежняя запись «13/14/15 — I2S» была ошибочной: это подсветка, CS дисплея и BCLK динамика.

## Конвенции
- `.py/.h/.cc/.md/.json` — UTF-8 без BOM; `.ps1` с кириллицей — UTF-8 с BOM
- Перед правкой рабочего файла — бэкап вне репозитория (`$env:TEMP`), правило 15
- До ~10 строк — однострочник; длиннее — файл-скрипт в `tools\\`; заметки — файлом
- Правка подтверждается только `git diff -w`

## Состояние проекта (04.12.2026, вечер)
- Контур поднят: 3 контейнера Up, пять логических синглтонов, мост `:8090` живой, heartbeat свежий
- Облачный каскад ИТ-СБГЭ работает: `ask_johnny_resilient` → `ВВОД №1 (Cloud DeepSeek)`, ~1 с
- Причина прежних 401: сейф `vault.dpapi` безусловно перекрывал `.env`; исправлено `setdefault`
- Тесты изолированы (`tests/conftest.py`), автобэкап сжат с 368 МБ до 8,2 МБ, `backups\\` = 5 архивов / 1,8 ГБ
- Коммит: `a18059d` (гигиена 04.12)
- HA: 108 сущностей, 25 `unavailable` (очиститель `zhimi_cpa4`, датчики `miaomiaoce_o2` — вне подсети 192.168.0.x)
- Плата: SRAM 125 779 Б free, АКБ 97, паник за сутки нет
- ОТКРЫТО: `/sbge-heartbeat` на Worker отдаёт 403 — секрет в `.env` не совпадает с панелью Cloudflare
- ОТКРЫТО: поведение автозапуска сервисов при зависании (окно / только сторож / без автозапуска) — решение не принято

## Диагностика ПК (отдельная линия)
- Симптомы: зависания и самопроизвольные перезагрузки
- Улики: WHEA-Logger 47 «Память, Corrected Machine Check» с 01.11.2026; bugcheck 04.12 в 13:07 и 14:06
- Тесты: Windows-тест памяти и Lenovo Diagnostics проходят, что счётчик WHEA не закрывает
- Сделано: AutoReboot=0, CrashDumpEnabled=2
- Главный подозреваемый: память 2×16 Kingston Fury KF3200C20S4/16G @3200
- Дальше: MemTest86 (4+ прохода), затем по одному модулю; после — BIOS

## Запрет до выяснения памяти
⚠️ Не собирать и не прошивать прошивку с этого ноутбука: ошибка памяти даст битый .bin.
"""


def main():
    if not os.path.exists(PATH):
        print("[FAIL] файл не найден:", PATH)
        return 1
    os.makedirs(BKP_DIR, exist_ok=True)
    dst = os.path.join(BKP_DIR, "AI_NOTES.md")
    shutil.copy2(PATH, dst)

    with open(PATH, "w", encoding="utf-8", newline="\n") as f:
        f.write(NEW)

    raw = open(PATH, "rb").read()
    bom = raw[:3] == b"\xef\xbb\xbf"
    text = raw.decode("utf-8")
    checks = {
        "BOM отсутствует": not bom,
        "пины из config.h": "SDA=10" in text and "CS=14" in text,
        "PowerShell 7.7.0": "7.7.0" in text,
        ".env в корне": "`.env` в корне" in text,
        "нет старой ошибки 5.1": "PowerShell 5.1" not in text,
        "нет манглинга": not any(m in text for m in ("вЂ", "РЎ", "Р В Р")),
    }
    for k, v in checks.items():
        print(("[OK] " if v else "[FAIL] ") + k)
    print("строк:", text.count("\n") + 1, "| байт:", len(raw))
    print("бэкап:", dst)
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
