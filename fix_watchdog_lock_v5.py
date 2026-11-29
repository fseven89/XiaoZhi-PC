#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""v5: tasklist-guard — проверка через Get-CimInstance, что нет другого bridge_watchdog.py."""
import sys, zipfile, py_compile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"C:\XiaoZhi-PC")
TARGET = ROOT / "bridge_watchdog.py"
TS = datetime.now().strftime("%Y%m%d_%H%M%S")
BACKUP = ROOT / "backups" / f"pre_watchdog_v5_{TS}.zip"

with zipfile.ZipFile(BACKUP, "w", zipfile.ZIP_DEFLATED) as zf:
    zf.write(TARGET, arcname="bridge_watchdog.py")
print("[BACKUP] %s" % BACKUP.name)

content = TARGET.read_text(encoding="utf-8")

start = content.find("# === XIAOZHI ARMOR: KERNEL ATOMIC LOCK")
end = content.find("# === END KERNEL ATOMIC LOCK ===")
if start < 0 or end < 0:
    print("[FATAL] ARMOR block not found")
    sys.exit(1)
end += len("# === END KERNEL ATOMIC LOCK ===")

new_block = '''# === XIAOZHI ARMOR: SINGLE-INSTANCE GUARD (v5) ===
import os as _os, sys as _sys, subprocess as _sp
from pathlib import Path as _Path

_MY_PID = _os.getpid()
_LOCK_PATH = _Path(r"C:\\XiaoZhi-PC\\logs\\watchdog.lock")
_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)

def _other_watchdog_pids():
    """Все PID pythonw.exe с bridge_watchdog.py, кроме моего."""
    ps_cmd = (
        "Get-CimInstance Win32_Process -Filter \\"Name='pythonw.exe'\\" | "
        "Where-Object { $_.CommandLine -match 'bridge_watchdog.py' } | "
        "ForEach-Object { $_.ProcessId }"
    )
    try:
        r = _sp.run(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            capture_output=True, text=True, timeout=8,
            creationflags=0x08000000,
        )
        pids = [int(x) for x in r.stdout.split() if x.strip().isdigit()]
        return [p for p in pids if p != _MY_PID]
    except Exception:
        return []

_others = _other_watchdog_pids()
if _others:
    try:
        with open(_LOCK_PATH, "a", encoding="utf-8") as f:
            f.write("pid=%d exit: other=%s\\n" % (_MY_PID, _others))
    except Exception:
        pass
    _sys.exit(0)

try:
    _LOCK_PATH.write_text(str(_MY_PID), encoding="utf-8")
except Exception:
    pass
# === END KERNEL ATOMIC LOCK ==='''

TARGET.write_text(content[:start] + new_block + content[end:], encoding="utf-8")

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("[OK] syntax valid")
except py_compile.PyCompileError as e:
    print("[FATAL] %s" % e)
    with zipfile.ZipFile(BACKUP, "r") as zf:
        zf.extractall(ROOT)
    print("[ROLLBACK] OK")
    sys.exit(2)

print("[SUCCESS] bridge_watchdog.py: tasklist-guard v5")
print("[BACKUP] %s" % BACKUP)