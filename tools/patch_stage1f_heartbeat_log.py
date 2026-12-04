# -*- coding: utf-8 -*-
r"""
Этап 1, правка F: heartbeat в облако перестаёт молчать.
Сейчас исключения и не-200 ответы глушатся `except Exception: pass`,
из-за чего сбой пульса невидим в журнале. Добавляем логирование исхода.
Бэкап: $env:TEMP\xiaozhi_pre_stage1f_<ts>\bridge_watchdog.py
"""
import io, os, shutil, sys, tempfile, time

PATH = r"C:\XiaoZhi-PC\bridge_watchdog.py"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage1f_{TS}")

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
NL = "\r\n" if "\r\n" in text else "\n"

OLD = (
    '        secret = os.getenv("CLOUD_HEARTBEAT_SECRET", "johnny_sbge_2077").strip()' + NL +
    '        requests.post(f"{vps_url}/sbge-heartbeat", headers={"X-SBGE-Token": secret}, timeout=4)' + NL +
    "    except Exception:" + NL +
    "        pass"
)
NEW = (
    '        secret = os.getenv("CLOUD_HEARTBEAT_SECRET", "").strip()' + NL +
    "        if not secret:" + NL +
    '            _log("Пульс: CLOUD_HEARTBEAT_SECRET не задан")' + NL +
    "            return" + NL +
    '        resp = requests.post(f"{vps_url}/sbge-heartbeat",' + NL +
    '                             headers={"X-SBGE-Token": secret}, timeout=4)' + NL +
    "        if resp.status_code != 200:" + NL +
    '            _log("Пульс не принят облаком:", resp.status_code, resp.text[:80])' + NL +
    "    except Exception as e:" + NL +
    '        _log("Пульс не ушёл:", repr(e))'
)

if text.count(OLD) != 1:
    print("[FAIL] фрагмент найден %d раз" % text.count(OLD))
    sys.exit(1)

os.makedirs(BKP_DIR, exist_ok=True)
dst = os.path.join(BKP_DIR, "bridge_watchdog.py")
shutil.copy2(PATH, dst)

text = text.replace(OLD, NEW)
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

back = io.open(PATH, encoding="utf-8", newline="").read()
checks = {
    "исход логируется": 'Пульс не принят облаком' in back and 'Пульс не ушёл' in back,
    "fallback-секрет убран": 'johnny_sbge_2077' not in back,
    "BOM отсутствует": open(PATH, "rb").read(3) != b"\xef\xbb\xbf",
}
for k, v in checks.items():
    print(("[OK] " if v else "[FAIL] ") + k)
if not all(checks.values()):
    shutil.copy2(dst, PATH)
    print("[ROLLBACK]", dst)
    sys.exit(1)
import py_compile
py_compile.compile(PATH, doraise=True)
print("[OK] F: синтаксис чист, бэкап =", dst)
