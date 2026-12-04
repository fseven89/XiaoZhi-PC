# -*- coding: utf-8 -*-
r"""
Этап 1 (хост, без сборки прошивки):
  A. bridge_watchdog.py — путь Docker Desktop ищется через HKCU\...\Run + типовые места
  B. pc_agent.py — _redact_secrets: MCP_ENDPOINT -> XIAOZHI_MCP_ENDPOINT (+ DEEPSEEK_API_KEY)
  C. pc_agent.py — git_sync_project переписан без shell и без мёртвого ROADMAP.md
  D. pc_agent.py — capture_esp32_logs ставит pause_com6.flag, иначе порт занят логгером
Бэкапы: $env:TEMP\xiaozhi_pre_stage1_<ts>\
"""
import os
import shutil
import sys
import tempfile
import time

BASE = r"C:\XiaoZhi-PC"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage1_{TS}")
CHANGED = []


def read(p):
    with open(p, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(p, t):
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(t)


def patch(path, pairs, label):
    text = read(path)
    nl = "\r\n" if "\r\n" in text else "\n"
    orig = text
    for old, new in pairs:
        o, n = old.replace("\n", nl), new.replace("\n", nl)
        cnt = text.count(o)
        if cnt != 1:
            print(f"[FAIL] {label}: фрагмент встречается {cnt} раз (нужно 1)")
            return False
        text = text.replace(o, n)
    if text == orig:
        print(f"[SKIP] {label}: изменений нет")
        return True
    os.makedirs(BKP_DIR, exist_ok=True)
    dst = os.path.join(BKP_DIR, os.path.basename(path))
    shutil.copy2(path, dst)
    write(path, text)
    back = read(path)
    for _, new in pairs:
        if new.replace("\n", nl) not in back:
            print(f"[FAIL] {label}: после записи фрагмент не читается")
            shutil.copy2(dst, path)
            print(f"[ROLLBACK] {path} восстановлен из {dst}")
            return False
    bom = open(path, "rb").read(3) == b"\xef\xbb\xbf"
    print(f"[OK] {label}: BOM={bom}, бэкап={os.path.basename(dst)}")
    CHANGED.append(os.path.basename(path))
    return True


# ---------- A. bridge_watchdog.py ----------
HELPER = '''def _find_docker_desktop():
    """Путь к Docker Desktop: сначала HKCU\\\\...\\\\Run, затем типовые места установки."""
    candidates = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\\Microsoft\\Windows\\CurrentVersion\\Run") as key:
            value, _ = winreg.QueryValueEx(key, "Docker Desktop")
        value = str(value).strip()
        if value.startswith('"'):
            candidates.append(value[1:value.find('"', 1)])
        elif value:
            candidates.append(value.split(" --")[0].strip())
    except Exception:
        pass
    local = os.getenv("LOCALAPPDATA", "")
    if local:
        candidates.append(os.path.join(local, "Programs", "DockerDesktop", "Docker Desktop.exe"))
    candidates.append(os.path.join(os.getenv("ProgramFiles", r"C:\\Program Files"),
                                   "Docker", "Docker", "Docker Desktop.exe"))
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


def ensure_docker_containers():'''

ok_a = patch(
    os.path.join(BASE, "bridge_watchdog.py"),
    [
        ("def ensure_docker_containers():", HELPER),
        (
            '        desktop = os.path.join(os.getenv("ProgramFiles", r"C:\\Program Files"),\n'
            '                               "Docker", "Docker", "Docker Desktop.exe")\n'
            '        if not os.path.exists(desktop):\n'
            '            _log("Docker Desktop не найден:", desktop)\n'
            "            return",
            '        desktop = _find_docker_desktop()\n'
            "        if not desktop:\n"
            '            _log("Docker Desktop не найден: ни HKCU Run, ни стандартные пути")\n'
            "            return",
        ),
    ],
    "A: docker desktop path",
)

# ---------- B. _redact_secrets ----------
ok_b = patch(
    os.path.join(BASE, "pc_agent.py"),
    [(
        '    for var in ("LLM_API_KEY", "HA_TOKEN", "MCP_ENDPOINT", "PHONE_NTFY_TOPIC", "TELEGRAM_BOT_TOKEN"):',
        '    for var in ("LLM_API_KEY", "DEEPSEEK_API_KEY", "HA_TOKEN", "XIAOZHI_MCP_ENDPOINT",\n'
        '                "PHONE_NTFY_TOPIC", "TELEGRAM_BOT_TOKEN"):',
    )],
    "B: redact secrets keys",
)

# ---------- C. git_sync_project ----------
OLD_GIT = '''    safe_msg = re.sub(r"[\\"\\'\\`;$|&]", "", commit_message).strip() or "Voice auto-sync"
    cmd = f\'git -C "{BASE_DIR}" add .gitignore .env.example README.md ROADMAP.md Dockerfile docker-compose.yml mcp_pipe.py pc_agent.py; git -C "{BASE_DIR}" commit -m "{safe_msg}"; git -C "{BASE_DIR}" push -u origin main\'
    return run_safe_powershell(cmd)'''
NEW_GIT = '''    safe_msg = re.sub(r"[\\"\\'\\`;$|&]", "", commit_message).strip() or "Voice auto-sync"
    allowed = [".gitignore", ".env.example", "README.md", "docs/AI_NOTES.md",
               "Dockerfile", "docker-compose.yml", "mcp_pipe.py", "pc_agent.py",
               "bridge_watchdog.py", "sync_johnny.ps1", "redline_guard.py"]
    targets = [f for f in allowed if os.path.exists(os.path.join(BASE_DIR, f))]
    if not targets:
        return "Нечего добавлять: ни один разрешённый файл не найден."
    out = []
    try:
        def _git(*args):
            r = subprocess.run(["git", "-C", BASE_DIR, *args], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=90)
            tail = ((r.stdout or "") + (r.stderr or "")).strip()
            out.append("$ git " + " ".join(args) + chr(10) + tail[-400:])
            return r.returncode
        _git("add", *targets)
        _git("commit", "-m", safe_msg)
        code = _git("push", "-u", "origin", "main")
        # Ни один файл из списка не содержит секретов: .env в него не входит.
        res = "Git: файлов %d, push %s%s%s" % (len(targets), "OK" if code == 0 else "не прошёл",
                                               chr(10), chr(10).join(out))
    except Exception as e:
        res = f"Сбой git-синхронизации: {e}"
    _log_event("git_sync_project", {"files": len(targets)}, res[:400])
    return res'''
ok_c = patch(os.path.join(BASE, "pc_agent.py"), [(OLD_GIT, NEW_GIT)], "C: git_sync_project")

# ---------- D. capture_esp32_logs ----------
OLD_CAP = '''    log_path = os.path.join(LOGS_DIR, "esp32_serial.log")
    collected = []
    try:
        with serial.Serial(esp_port, 115200, timeout=1) as ser:'''
NEW_CAP = '''    log_path = os.path.join(LOGS_DIR, "esp32_serial.log")
    collected = []
    pause_flag = os.path.join(LOGS_DIR, "pause_com6.flag")
    import time as _t
    try:
        # COM6 держит esp32_serial_logger.py эксклюзивно: просим его освободить порт.
        os.makedirs(LOGS_DIR, exist_ok=True)
        with open(pause_flag, "w", encoding="utf-8") as pf:
            pf.write("pause")
        _t.sleep(3)  # логгер проверяет флаг каждые 2 секунды
        with serial.Serial(esp_port, 115200, timeout=1) as ser:'''
OLD_CAP_TAIL = '''    except Exception as e:
        res = f"Ошибка чтения {esp_port}: {str(e)}"
    _log_event("capture_esp32_logs", {"port": esp_port}, res)'''
NEW_CAP_TAIL = '''    except Exception as e:
        res = f"Ошибка чтения {esp_port}: {str(e)}"
    finally:
        try:
            if os.path.exists(pause_flag):
                os.remove(pause_flag)
        except Exception:
            pass
    _log_event("capture_esp32_logs", {"port": esp_port}, res)'''
ok_d = patch(
    os.path.join(BASE, "pc_agent.py"),
    [(OLD_CAP, NEW_CAP), (OLD_CAP_TAIL, NEW_CAP_TAIL)],
    "D: capture_esp32_logs pause flag",
)

print()
allok = ok_a and ok_b and ok_c and ok_d
print("ИТОГ:", "все правки применены" if allok else "ЕСТЬ ОШИБКИ")
print("Файлы:", ", ".join(sorted(set(CHANGED))) or "нет")
print("Бэкапы:", BKP_DIR)
sys.exit(0 if allok else 1)
