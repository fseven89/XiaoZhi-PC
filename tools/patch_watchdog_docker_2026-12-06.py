# -*- coding: utf-8 -*-
r"""
Правка: сторож больше не «моргает» Docker Desktop.
Причина: при холодном старте WSL2 команда `docker info` не укладывается в 25 с,
сторож считает демон упавшим и запускает Docker Desktop заново — сегодня таких
запусков было 3 за 13 минут (12:38, 12:45, 12:51).
Что делаем:
  1) таймаут проверки 25 -> 45 с (холодный старт WSL медленный);
  2) если процессы Docker Desktop уже есть — не запускать повторно, а ждать;
  3) кулдаун: не более одной попытки запуска в 10 минут (logs/docker_launch.ts).
Бэкап: $env:TEMP\xiaozhi_pre_dockerfix_<ts>\bridge_watchdog.py
"""
import io
import os
import shutil
import sys
import tempfile
import time

PATH = r"C:\XiaoZhi-PC\bridge_watchdog.py"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_dockerfix_{TS}")

with io.open(PATH, encoding="utf-8", newline="") as f:
    text = f.read()
NL = "\r\n" if "\r\n" in text else "\n"


def n(s):
    return s.replace("\n", NL)


# --- 1. новые константы и помощники перед ensure_docker_containers ---
HELPERS = '''DOCKER_LAUNCH_COOLDOWN = 600   # секунд между попытками поднять Docker Desktop
DOCKER_LAUNCH_TS = os.path.join(BASE_DIR, "logs", "docker_launch.ts")


def _docker_desktop_running():
    """True, если процессы Docker Desktop уже запущены (тогда его не надо поднимать заново)."""
    for image in ("Docker Desktop.exe", "com.docker.backend.exe"):
        try:
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + image, "/NH"],
                               capture_output=True, text=True, timeout=15)
            if image.lower() in (r.stdout or "").lower():
                return True
        except Exception:
            continue
    return False


def _docker_launch_allowed():
    """Не чаще одной попытки запуска в DOCKER_LAUNCH_COOLDOWN секунд."""
    try:
        if os.path.exists(DOCKER_LAUNCH_TS):
            last = float(open(DOCKER_LAUNCH_TS, encoding="utf-8").read().strip() or 0)
            if time.time() - last < DOCKER_LAUNCH_COOLDOWN:
                return False
    except Exception:
        pass
    return True


def _mark_docker_launch():
    try:
        with open(DOCKER_LAUNCH_TS, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
    except Exception:
        pass


def ensure_docker_containers():'''

OLD_BLOCK = '''    if probe.returncode != 0:
        _log("Docker не отвечает - запускаю Docker Desktop")
        desktop = _find_docker_desktop()
        if not desktop:
            _log("Docker Desktop не найден: ни HKCU Run, ни стандартные пути")
            return
        try:
            subprocess.Popen([desktop], creationflags=0x08000000)
        except Exception as e:
            _log("Не удалось запустить Docker Desktop:", repr(e))
            return
        for _ in range(30):
            time.sleep(5)
            try:
                probe = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=25)
            except Exception:
                continue
            if probe.returncode == 0:
                break
        if probe.returncode != 0:
            _log("Docker Desktop не поднялся за 150 секунд")
            return'''

NEW_BLOCK = '''    if probe.returncode != 0:
        if _docker_desktop_running():
            _log("Docker не отвечает, но Docker Desktop уже запущен - жду готовности (не поднимаю повторно)")
        else:
            if not _docker_launch_allowed():
                _log("Docker не отвечает; попытка запуска была менее 10 минут назад - пропускаю цикл")
                return
            desktop = _find_docker_desktop()
            if not desktop:
                _log("Docker Desktop не найден: ни HKCU Run, ни стандартные пути")
                return
            _log("Docker не отвечает - запускаю Docker Desktop")
            try:
                subprocess.Popen([desktop], creationflags=0x08000000)
                _mark_docker_launch()
            except Exception as e:
                _log("Не удалось запустить Docker Desktop:", repr(e))
                return
        for _ in range(30):
            time.sleep(5)
            try:
                probe = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=45)
            except Exception:
                continue
            if probe.returncode == 0:
                break
        if probe.returncode != 0:
            _log("Docker Desktop не поднялся за 150 секунд")
            return'''

checks = [
    ("helpers", "def ensure_docker_containers():", HELPERS),
    ("block", OLD_BLOCK, NEW_BLOCK),
]
for label, old, new in checks:
    if text.count(n(old)) != 1:
        print(f"[FAIL] {label}: фрагмент встречается {text.count(n(old))} раз")
        sys.exit(1)

os.makedirs(BKP_DIR, exist_ok=True)
dst = os.path.join(BKP_DIR, "bridge_watchdog.py")
shutil.copy2(PATH, dst)

text = text.replace(n(OLD_BLOCK), n(NEW_BLOCK))
text = text.replace(n("def ensure_docker_containers():"), n(HELPERS))
# первый таймаут проверки тоже поднимаем
text = text.replace(n('probe = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=25)'),
                    n('probe = subprocess.run(["docker", "info"], capture_output=True, text=True, timeout=45)'))

with io.open(PATH, "w", encoding="utf-8", newline="") as f:
    f.write(text)

back = io.open(PATH, encoding="utf-8", newline="").read()
res = {
    "помощники добавлены": "_docker_desktop_running" in back and "_docker_launch_allowed" in back,
    "повторный запуск исключён": "уже запущен - жду готовности" in back,
    "кулдаун включён": "попытка запуска была менее 10 минут назад" in back,
    "таймаут 45 с": back.count("timeout=45") >= 2,
    "BOM отсутствует": open(PATH, "rb").read(3) != b"\xef\xbb\xbf",
}
for k, v in res.items():
    print(("[OK] " if v else "[FAIL] ") + k)
if not all(res.values()):
    shutil.copy2(dst, PATH)
    print("[ROLLBACK]", dst)
    sys.exit(1)

import py_compile
py_compile.compile(PATH, doraise=True)
print("[OK] синтаксис чист, бэкап =", dst)
