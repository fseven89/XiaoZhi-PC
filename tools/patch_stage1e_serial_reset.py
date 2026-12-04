# -*- coding: utf-8 -*-
r"""
Этап 1, правка E: capture_esp32_logs не должна перезагружать плату.
Причина: serial.Serial(...) при открытии поднимает DTR/RTS -> ESP32-S3 сбрасывается.
Логгер это учитывает (dsrdtr/rtscts + dtr=False/rts=False), а захват — нет.
Бэкап: $env:TEMP\xiaozhi_pre_stage1e_<ts>\pc_agent.py
"""
import io, os, shutil, sys, tempfile, time

BASE = r"C:\XiaoZhi-PC"
PATH = os.path.join(BASE, "pc_agent.py")
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage1e_{TS}")

HELPER = '''def _open_serial_no_reset(port: str, baud: int = 115200):
    """Открывает порт, не дёргая DTR/RTS: иначе ESP32-S3 перезагружается при захвате."""
    ser = serial.Serial()
    ser.port = port
    ser.baudrate = baud
    ser.timeout = 1
    ser.dsrdtr = True   # DTR не выставляем
    ser.rtscts = True   # RTS не дёргаем
    ser.open()
    try:
        ser.dtr = False
        ser.rts = False
    except Exception:
        pass
    return ser


@mcp.tool()
def capture_esp32_logs(seconds: int = 10) -> str:'''

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()

NL = "\r\n" if "\r\n" in text else "\n"
OLD_DECOR = ('@mcp.tool()' + NL + 'def capture_esp32_logs(seconds: int = 10) -> str:')
HELPER = HELPER.replace("\n", NL)
OLD_OPEN = 'with serial.Serial(esp_port, 115200, timeout=1) as ser:'
NEW_OPEN = 'with _open_serial_no_reset(esp_port) as ser:'

problems = []
if text.count(OLD_DECOR) != 1:
    problems.append("декоратор capture_esp32_logs: %d совпадений" % text.count(OLD_DECOR))
if text.count(OLD_OPEN) != 1:
    problems.append("строка открытия порта: %d совпадений" % text.count(OLD_OPEN))
if problems:
    print("[FAIL] " + "; ".join(problems))
    sys.exit(1)

os.makedirs(BKP_DIR, exist_ok=True)
dst = os.path.join(BKP_DIR, "pc_agent.py")
shutil.copy2(PATH, dst)

text = text.replace(OLD_DECOR, HELPER)
text = text.replace(OLD_OPEN, NEW_OPEN)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

back = io.open(PATH, encoding="utf-8", newline="").read()
bom = open(PATH, "rb").read(3) == b"\xef\xbb\xbf"
checks = {
    "помощник добавлен": "def _open_serial_no_reset(" in back,
    "порт открывается без сброса": NEW_OPEN in back,
    "старое открытие убрано": OLD_OPEN not in back,
    "BOM отсутствует": not bom,
}
for k, v in checks.items():
    print(("[OK] " if v else "[FAIL] ") + k)
if not all(checks.values()):
    shutil.copy2(dst, PATH)
    print("[ROLLBACK] восстановлен из", dst)
    sys.exit(1)
import py_compile
py_compile.compile(PATH, doraise=True)
print("[OK] E: capture_esp32_logs больше не сбрасывает плату, синтаксис чист, бэкап =", dst)
