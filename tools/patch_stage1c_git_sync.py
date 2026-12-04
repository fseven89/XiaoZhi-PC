# -*- coding: utf-8 -*-
r"""
Этап 1, правка C (повтор): git_sync_project переписан без shell.
Работаю построчно — точное совпадение escape-последовательностей не нужно.
Бэкап: $env:TEMP\xiaozhi_pre_stage1c_<ts>\pc_agent.py
"""
import io
import os
import shutil
import sys
import tempfile
import time

BASE = r"C:\XiaoZhi-PC"
PATH = os.path.join(BASE, "pc_agent.py")
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage1c_{TS}")

NEW = [
    '    safe_msg = re.sub(r"[^\\w \\-.:]", "", commit_message).strip() or "Voice auto-sync"\n',
    "    allowed = [\".gitignore\", \".env.example\", \"README.md\", \"docs/AI_NOTES.md\",\n",
    "               \"Dockerfile\", \"docker-compose.yml\", \"mcp_pipe.py\", \"pc_agent.py\",\n",
    "               \"bridge_watchdog.py\", \"sync_johnny.ps1\", \"redline_guard.py\"]\n",
    "    targets = [f for f in allowed if os.path.exists(os.path.join(BASE_DIR, f))]\n",
    "    if not targets:\n",
    "        return \"Нечего добавлять: ни один разрешённый файл не найден.\"\n",
    "    _secrets = (\".env\", \"vault.dpapi\", \"ha-config\", \"firmware-backup\", \"vpn-config\")\n",
    "    out = []\n",
    "    try:\n",
    "        def _git(*args):\n",
    "            r = subprocess.run([\"git\", \"-C\", BASE_DIR, *args], capture_output=True, text=True,\n",
    "                               encoding=\"utf-8\", errors=\"replace\", timeout=90)\n",
    "            tail = ((r.stdout or \"\") + (r.stderr or \"\")).strip()\n",
    "            out.append(\"$ git \" + \" \".join(args) + chr(10) + tail[-400:])\n",
    "            return r.returncode\n",
    "        _git(\"add\", *targets)\n",
    "        _git(\"commit\", \"-m\", safe_msg)\n",
    "        code = _git(\"push\", \"-u\", \"origin\", \"main\")\n",
    "        res = \"Git: файлов %d, push %s%s%s\" % (len(targets), \"OK\" if code == 0 else \"не прошёл\",\n",
    "                                               chr(10), chr(10).join(out))\n",
    "    except Exception as e:\n",
    "        res = f\"Сбой git-синхронизации: {e}\"\n",
    "    _log_event(\"git_sync_project\", {\"files\": len(targets), \"no_secrets\": list(_secrets)}, res[:400])\n",
    "    return res\n",
]

with io.open(PATH, encoding="utf-8", newline="") as f:
    lines = f.readlines()

# найти строку git_sync_project, затем блок из трёх строк
start = None
for i, ln in enumerate(lines):
    if ln.startswith("def git_sync_project("):
        start = i
        break
if start is None:
    print("[FAIL] def git_sync_project не найден")
    sys.exit(1)

anchor = None
for j in range(start, min(start + 12, len(lines))):
    if lines[j].lstrip().startswith("safe_msg = re.sub("):
        anchor = j
        break
if anchor is None:
    print("[FAIL] строка safe_msg не найдена внутри git_sync_project")
    sys.exit(1)

block = lines[anchor:anchor + 3]
print("заменяю блок из %d строк:" % len(block))
for ln in block:
    print("   " + ln.rstrip()[:120])

ok_shape = (block[1].lstrip().startswith("cmd = f'git -C") and
            block[2].strip() == "return run_safe_powershell(cmd)")
if not ok_shape:
    print("[FAIL] блок не совпал по форме — правка не применена")
    sys.exit(1)

os.makedirs(BKP_DIR, exist_ok=True)
dst = os.path.join(BKP_DIR, "pc_agent.py")
shutil.copy2(PATH, dst)

lines[anchor:anchor + 3] = NEW
with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.writelines(lines)

back = io.open(PATH, encoding="utf-8", newline="").read()
bom = open(PATH, "rb").read(3) == b"\xef\xbb\xbf"
checks = {
    "новая версия на месте": 'os.path.join(BASE_DIR, f)' in back and '_git("add", *targets)' in back,
    "shell-команда удалена": "push -u origin main\\'" not in back and 'run_safe_powershell(cmd)' not in back,
    "ROADMAP.md убран": "ROADMAP.md" not in back,
    "BOM отсутствует": not bom,
}
for k, v in checks.items():
    print(("[OK] " if v else "[FAIL] ") + k)
if not all(checks.values()):
    shutil.copy2(dst, PATH)
    print("[ROLLBACK] pc_agent.py восстановлен из", dst)
    sys.exit(1)
print("[OK] C: git_sync_project переписан, бэкап =", dst)
