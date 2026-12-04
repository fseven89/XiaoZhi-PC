# -*- coding: utf-8 -*-
r"""
Этап 2 — правки ПРОШИВКИ. По умолчанию СУХОЙ ПРОГОН: только проверка якорей.

  1. custom_wake_word.cc — снять жёсткий потолок порога 0.45 (сейчас поднять нельзя)
  2. application.cc     — выставить ota_in_progress_ на время OTA (сейчас всегда false)
  3. порча комментариев (правило 3): 4 строки в lcd_display.cc, 1 в custom_wake_word.cc

Запуск:
    python tools\patch_stage2_firmware.py            # сухой прогон, ничего не меняет
    python tools\patch_stage2_firmware.py --apply    # применить (требует последующей сборки!)

ВНИМАНИЕ: после --apply прошивка расходится с залитой. По регламенту (QEMU-First) и
ограничению по памяти хоста сборку и OTA выполнять ТОЛЬКО после закрытия MemTest86.
Бэкапы: $env:TEMP\xiaozhi_pre_stage2_<ts>\
"""
import io
import os
import shutil
import sys
import tempfile
import time

BASE = r"C:\XiaoZhi-PC\xiaozhi-esp32\main"
APPLY = "--apply" in sys.argv
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage2_{TS}")

WAKE = os.path.join(BASE, "audio", "wake_words", "custom_wake_word.cc")
APP = os.path.join(BASE, "application.cc")
LCD = os.path.join(BASE, "display", "lcd_display.cc")

# ---------- 1. порог wake word ----------
OLD_CAP = """// v4.2: threshold raised 0.28 -> 0.45 (from ESP32 log: 1400 wake hits/25h, 85% false)
// Real activations came with prob 0.48-0.52; 0.45 keeps them, drops noise
if (threshold_ > 0.45f) {
threshold_ = 0.45f;
multinet_->set_det_threshold(multinet_model_data_, threshold_);
}"""
NEW_CAP = """// 2026-12-04: порог берётся из конфигурации БЕЗ потолка 0.45.
// Раньше значение выше 0.45 молча откатывалось, поэтому правило «поднять до 0.48» не работало.
if (threshold_ < 0.30f) {
    ESP_LOGW(TAG, "threshold %.2f слишком низкий, поднимаю до 0.30", threshold_);
    threshold_ = 0.30f;
}
ESP_LOGI(TAG, "Wake word threshold: %.2f, commands: %d", threshold_, (int)commands_.size());
multinet_->set_det_threshold(multinet_model_data_, threshold_);"""

# ---------- 2. флаг OTA ----------
OLD_OTA = """    std::string upgrade_url = url;
    std::string version_info = version.empty() ? "(Manual upgrade)" : version;"""
NEW_OTA = OLD_OTA + """
    // 2026-12-04: на время OTA выставляем флаг, иначе mcp_server.cc
    // (self.upgrade_firmware*) не видит второй запрос и запускает обновление повторно.
    struct OtaInProgressGuard {
        std::atomic<bool>* flag;
        explicit OtaInProgressGuard(std::atomic<bool>* f) : flag(f) { flag->store(true); }
        ~OtaInProgressGuard() { flag->store(false); }
    } ota_guard(&ota_in_progress_);"""

# ---------- 3. порча комментариев ----------
MOJIBAKE = [
    (LCD,
     "// ??????? ??????? ??????????? ???? ? ?????? ???????? + ????? ????? ???",
     "// Пересчёт спектра: цвет и амплитуда берутся из активного режима"),
    (LCD,
     "// ???????? ??????????? ??????, ????? ?? ??????????? Relic HUD",
     "// Скрываем эмодзи и логотип — в Relic HUD они не нужны"),
    (LCD,
     "// === JOHNNY SILVERHAND RELIC BIOCHIP HUD (??????? ???? y=24..102) ===",
     "// === JOHNNY SILVERHAND RELIC BIOCHIP HUD (зона y=24..102) ==="),
    (LCD,
     "// === ?????? ???? ?????? ?????? (y=106..236, ??????? ?????? + ??????? ????) ===",
     "// === Нижняя зона субтитров (y=106..236, рамка и текст) ==="),
    (WAKE,
     '// ????????? ??????? ???????????? ???????? ??? EN MultiNet6 ("?? ??????", "??????", "?????? ???????????")',
     '// Дополнительные фразы активации для EN MultiNet6 ("эй джонни", "джонни", "джонни сильверхенд")'),
]

EDITS = []
EDITS.append((WAKE, OLD_CAP, NEW_CAP, "1: порог без потолка 0.45"))
EDITS.append((APP, OLD_OTA, NEW_OTA, "2: флаг ota_in_progress_"))
for i, (path, old, new) in enumerate(MOJIBAKE, start=1):
    EDITS.append((path, old, new, f"3.{i}: восстановление комментария"))


def read(p):
    with io.open(p, encoding="utf-8", newline="") as f:
        return f.read()


print("РЕЖИМ:", "ПРИМЕНЕНИЕ (--apply)" if APPLY else "СУХОЙ ПРОГОН (ничего не меняется)")
print()
problems = []
for path, old, new, label in EDITS:
    text = read(path)
    nl = "\r\n" if "\r\n" in text else "\n"
    cnt = text.count(old.replace("\n", nl))
    state = "якорь найден" if cnt == 1 else f"ЯКОРЕЙ {cnt} (нужен 1)"
    print(f"[{(chr(10004) if cnt == 1 else chr(10007))}] {label:38} {os.path.basename(path):22} {state}")
    if cnt != 1:
        problems.append(label)

print()
if problems:
    print("ПРОБЛЕМЫ:", "; ".join(problems))
    print("Ничего не применено.")
    sys.exit(1)

if not APPLY:
    print("Все якоря на месте. Для применения запустите с ключом --apply.")
    print("Помните: после этого нужна сборка (только после MemTest86).")
    sys.exit(0)

os.makedirs(BKP_DIR, exist_ok=True)
for path in {p for p, _, _, _ in EDITS}:
    shutil.copy2(path, os.path.join(BKP_DIR, os.path.basename(path)))

for path, old, new, label in EDITS:
    text = read(path)
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace(old.replace("\n", nl), new.replace("\n", nl))
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    back = read(path)
    ok = new.replace("\n", nl) in back and old.replace("\n", nl) not in back
    print(f"[{'OK' if ok else 'FAIL'}] {label}")
print()
print("Бэкапы:", BKP_DIR)
print("ДАЛЬШЕ ПО РЕГЛАМЕНТУ: docker compose --profile firmware run --rm xiaozhi-idf-builder "
      "idf.py -D SDKCONFIG=/project/sdkconfig.docker build → simulate_esp32_qemu.ps1 → OTA")
