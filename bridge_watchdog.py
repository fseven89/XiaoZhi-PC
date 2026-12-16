# === pythonw stderr redirect (v8: + ротация P0.2) ===
# P2.16: логгер определён ДО первых использований — _log вызывается уже в блоке
# перенаправления pythonw ниже (модульный уровень), поэтому определение живёт здесь.
import contextlib as _log_ctx
import logging as _log_mod
import logging.handlers as _log_handlers
import os as _log_os
import sys as _sys_pw

WD_LOG = r"C:\XiaoZhi-PC\logs\bridge_watchdog.log"
_wd_logger = _log_mod.getLogger("bridge_watchdog")
_wd_logger.setLevel(_log_mod.INFO)
with _log_ctx.suppress(Exception):
    _log_os.makedirs(_log_os.path.dirname(WD_LOG), exist_ok=True)
    _wd_handler = _log_handlers.RotatingFileHandler(WD_LOG, maxBytes=1000000, backupCount=3, encoding="utf-8")
    _wd_handler.setFormatter(_log_mod.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _wd_logger.addHandler(_wd_handler)


def _log(*parts):
    """Единственный канал вывода сторожа: logs/bridge_watchdog.log."""
    # suppress: падение логгера не должно ронять сторож
    with _log_ctx.suppress(Exception):
        _wd_logger.info(" ".join(str(p) for p in parts))

if _sys_pw.executable.lower().endswith("pythonw.exe"):
    try:
        _pw_log_path = r"C:\XiaoZhi-PC\logs\pythonw_diag.log"
        # P0.2: ротация перед открытием (хранится 3 архива по 2 МБ)
        try:
            import os as _pw_os
            if _pw_os.path.exists(_pw_log_path) and _pw_os.path.getsize(_pw_log_path) > 2 * 1024 * 1024:
                for _i in range(2, 0, -1):
                    _src = f"{_pw_log_path}.{_i}"
                    if _pw_os.path.exists(_src):
                        _pw_os.replace(_src, f"{_pw_log_path}.{_i + 1}")
                _pw_os.replace(_pw_log_path, f"{_pw_log_path}.1")
        except Exception as e:
            _log("<module>: подавлена ошибка", repr(e))
        _log_pw = open(_pw_log_path, "a", encoding="utf-8", buffering=1)
        _sys_pw.stdout = _log_pw
        _sys_pw.stderr = _log_pw
        print("=== pythonw start, pid=" + str(__import__("os").getpid()) + " ===")
    except Exception as e:
        _log("<module>: подавлена ошибка", repr(e))
# === END pythonw redirect ===

# === XIAOZHI ARMOR: NAMED MUTEX v10 (08.12: заменён file-lock на именованный мютекс Windows) ===
# Причина: file-lock v9 давал ложные «stale lock» (wmic удалён из 24H2, PowerShell-проверка ненадёжна)
# → два сторожа одновременно. Именованный мютекс атомарен на уровне ОС и не зависит от PID-проверок.
import ctypes as _ct
import os as _os
import time as _time
from pathlib import Path as _Path

_MY_PID = _os.getpid()
_GUARD_LOG = _Path(r"C:\XiaoZhi-PC\logs\watchdog_guard.log")
_GUARD_LOG.parent.mkdir(parents=True, exist_ok=True)

# Именованный мютекс: Local\ — в рамках сессии пользователя.
# 08.12: Global\ требует привилегию SeCreateGlobalPrivilege (у обычного процесса её нет →
# CreateMutexW возвращает NULL с ошибкой 5, проверка 183 не срабатывает → дубли).
_KERNEL32 = _ct.windll.kernel32
_MUTEX = _KERNEL32.CreateMutexW(None, False, "Local\\XiaoZhi_Johnny_Watchdog_Mutex")
if not _MUTEX or _KERNEL32.GetLastError() == 183:  # NULL = отказ; 183 = уже существует
    try:
        with open(_GUARD_LOG, "a", encoding="utf-8") as _gf:
            _gf.write("[pid=" + str(_MY_PID) + " t=" + str(int(_time.time())) + "] DENIED: named mutex exists\n")
    except Exception as e:
        _log("<module>: подавлена ошибка", repr(e))
    _os._exit(0)
try:
    with open(_GUARD_LOG, "a", encoding="utf-8") as _gf:
        _gf.write("[pid=" + str(_MY_PID) + " t=" + str(int(_time.time())) + "] ACQUIRED: named mutex\n")
except Exception as e:
    _log("<module>: подавлена ошибка", repr(e))
# === END NAMED MUTEX ===

def _glog(msg):
    try:
        with open(_GUARD_LOG, "a", encoding="utf-8") as f:
            f.write("[pid=" + str(_MY_PID) + " t=" + str(int(_time.time())) + "] " + str(msg) + "\n")
    except Exception as e:
        _log("_glog: подавлена ошибка", repr(e))
# === END FILE-LOCK v9 (удалён 08.12: заменён именованным мютексом v10 выше) ===

# Copyright (c) 2026 Курчицикий М.С (fseven89). All rights reserved.
import datetime
import os
import shutil
import subprocess
import sys
import time

BASE_DIR = r"C:\XiaoZhi-PC"
PYTHON_EXE = os.path.join(BASE_DIR, "venv", "Scripts", "python.exe")  # v7: python.exe + CREATE_NO_WINDOW
PIPE_SCRIPT = os.path.join(BASE_DIR, "mcp_pipe.py")
SERIAL_SCRIPT = os.path.join(BASE_DIR, "esp32_serial_logger.py")
INBOX_SCRIPT = os.path.join(BASE_DIR, "ntfy_inbox_listener.py")
LOCAL_VOICE_SCRIPT = os.path.join(BASE_DIR, "local_voice_server.py")  # СБГЭ вариант A: локальный голосовой сервер :8091

# [v9 mutex удалён 11.12.2026: дублировал v10 Local\\XiaoZhi_Johnny_Watchdog_Mutex]


def ensure_ollama_running():
    """Проверяет доступность локального сервера Ollama (11434) и поднимает его при падении."""
    try:
        import urllib.request
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as resp:
            if resp.status == 200:
                return
    except Exception as e:
        _log("ensure_ollama_running: подавлена ошибка", repr(e))

    ollama_bin = shutil.which("ollama")
    if not ollama_bin:
        local_app = os.getenv("LOCALAPPDATA", "")
        candidate = os.path.join(local_app, "Programs", "Ollama", "ollama.exe")
        if os.path.exists(candidate):
            ollama_bin = candidate

    if ollama_bin:
        try:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            subprocess.Popen(
                [ollama_bin, "serve"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags
            )
        except Exception as e:
            _log("ensure_ollama_running: подавлена ошибка", repr(e))


def send_cloud_heartbeat():
    try:
        import requests
        from dotenv import load_dotenv
        load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
        beat_url = os.getenv("CLOUD_HEARTBEAT_URL", "").strip()
        vps_url = os.getenv("CLOUD_VPS_URL", "").strip().rstrip("/")
        if not beat_url and not vps_url:
            return
        secret = os.getenv("CLOUD_HEARTBEAT_SECRET", "").strip()
        if not secret:
            _log("Пульс: CLOUD_HEARTBEAT_SECRET не задан")
            return
        if beat_url:
            # P3.27: пульс в релей Netlify (/beat); проверку и тревогу делает функция по расписанию
            resp = requests.post(beat_url,
                                 headers={"X-Heartbeat-Token": secret}, timeout=10)
        else:
            resp = requests.post(f"{vps_url}/sbge-heartbeat",
                                 headers={"X-SBGE-Token": secret}, timeout=10)
        if resp.status_code != 200:
            _log("Пульс не принят облаком:", resp.status_code, resp.text[:80])
    except Exception as e:
        _log("Пульс не ушёл:", repr(e))


# === СБГЭ МОНИТОРИНГ: проверка живости xiaozhi.me ===
CLOUD_DOWN_THRESHOLD = 3  # после 3 подряд неудачных проверок — тревога
_cloud_fail_count = 0
_cloud_down_alerted = False

def check_xiaozhi_cloud():
    """Проверяет доступность api.xiaozhi.me. При падении — будит Ollama и шлёт тревогу."""
    global _cloud_fail_count, _cloud_down_alerted
    import urllib.error
    import urllib.request
    try:
        # TCP+TLS до api.xiaozhi.me: любой HTTP-ответ (включая 404) = сервер жив
        with urllib.request.urlopen("https://api.xiaozhi.me", timeout=5):
            pass
    except urllib.error.HTTPError:
        # 4xx/5xx — сервер ответил, значит жив (HTTPError перехватывается ПЕРЕД Exception)
        pass
    except Exception:
        # сетевая ошибка / таймаут — сервер не ответил
        _cloud_fail_count += 1
        _log(f"xiaozhi.me недоступен ({_cloud_fail_count}/{CLOUD_DOWN_THRESHOLD})")
        if _cloud_fail_count >= CLOUD_DOWN_THRESHOLD and not _cloud_down_alerted:
            _log("КРИТИЧНО: xiaozhi.me не отвечает — перехожу на локальный контур")
            ensure_ollama_running()
            _send_cloud_down_alert()
            _cloud_down_alerted = True
        return False
    else:
        if _cloud_fail_count > 0:
            _log("xiaozhi.me снова доступен")
        _cloud_fail_count = 0
        _cloud_down_alerted = False
        return True


def _send_cloud_down_alert():
    """Шлёт тревогу на телефон: облако легло, Джонни на локальном."""
    try:
        sys.path.insert(0, BASE_DIR)
        import pc_agent
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pc_agent.phone_send_ntfy(
            f"[{ts}] ⚠️ xiaozhi.me НЕ ОТВЕЧАЕТ. Джонни переключён на локальный контур (Ollama johnny-tuned).",
            attach_screenshot=False
        )
    except Exception as e:
        _log("Не удалось отправить тревогу:", repr(e))


def notify_startup():
    try:
        sys.path.insert(0, BASE_DIR)
        import pc_agent
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pc_agent.phone_send_ntfy(
            f"[{ts}] Мост Джонни (Watchdog + Ollama Auto-Heal + Vision Inbox) активен.",
            attach_screenshot=False
        )
    except Exception as e:
        _log("notify_startup: подавлена ошибка", repr(e))


try:
    from dotenv import load_dotenv
    sys.path.insert(0, BASE_DIR)
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
    from core import dpapi_vault as _dpapi_vault
    _dpapi_vault.load_dpapi_into_environ()  # setdefault: сейф заполняет только пропущенное
except Exception as e:
    _log("notify_startup: подавлена ошибка", repr(e))


def _ota_bin_sha256(bin_dir):
    """P1.3: SHA-256 текущего xiaozhi.bin (кэш в памяти, инвалидация по mtime)."""
    global _OTA_SHA_CACHE
    bin_path = os.path.join(bin_dir, "xiaozhi.bin")
    try:
        mtime = os.path.getmtime(bin_path)
    except OSError:
        return None
    if _OTA_SHA_CACHE and _OTA_SHA_CACHE[0] == mtime:
        return _OTA_SHA_CACHE[1]
    import hashlib
    h = hashlib.sha256()
    with open(bin_path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    _OTA_SHA_CACHE = (mtime, h.hexdigest())
    return _OTA_SHA_CACHE[1]

_OTA_SHA_CACHE = None


def start_background_ota_server():
    """Запускает фоновый локальный HTTP-сервер OTA на порту 8090 с логированием в logs/ota_server.log.
    P1.3: на GET /xiaozhi.bin.sha256 отдаёт хеш собранного .bin — колонка сверяет его после скачивания."""
    import http.server
    import socketserver
    import threading
    bin_dir = os.path.join(BASE_DIR, "xiaozhi-esp32", "build")
    ota_log = os.path.join(BASE_DIR, "logs", "ota_server.log")

    class QuietOTAHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=bin_dir, **kwargs)
        def do_GET(self):
            # P1.3: эндпоинт хеша — колонка может сверить целостность скачанного .bin
            if self.path.lower() in ("/xiaozhi.bin.sha256", "/xiaozhi.sha256"):
                sha = _ota_bin_sha256(bin_dir)
                if sha is None:
                    self.send_error(404, "xiaozhi.bin not built")
                    return
                body = sha.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/plain")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if not self.path.lower().startswith("/xiaozhi.bin"):
                self.send_error(403, "Only xiaozhi.bin allowed")
                return
            super().do_GET()
        def log_message(self, fmt, *args):
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            try:
                with open(ota_log, "a", encoding="utf-8") as lf:
                    lf.write(f"[{ts}] {self.client_address[0]} - {fmt % args}\n")
            except Exception as e:
                _log("log_message: подавлена ошибка", repr(e))

    class ReusableServer(socketserver.ThreadingTCPServer):
        allow_reuse_address = True

    def _run():
        try:
            srv = ReusableServer(("0.0.0.0", 8090), QuietOTAHandler)
            srv.serve_forever()
        except Exception as e:
            try:
                with open(ota_log, "a", encoding="utf-8") as lf:
                    lf.write(f"[ERR] OTA server bind failed: {e}\n")
            except Exception as e:
                _log("_run: подавлена ошибка", repr(e))

    t = threading.Thread(target=_run, daemon=True)
    t.start()


# ===================== v2 (2026-12-03): наблюдаемость и автоподнятие =====================

WD_LOG = os.path.join(BASE_DIR, "logs", "bridge_watchdog.log")
HEARTBEAT_PATH = os.path.join(BASE_DIR, "logs", "mcp_pipe.heartbeat")
DOCKER_CONTAINERS = ["xiaozhi-silero-tts", "xiaozhi-homeassistant", "xiaozhi-docker-sandbox"]
HEARTBEAT_STALE = 180
HEARTBEAT_GRACE = 300
DOCKER_CHECK_EVERY = 20

# _wd_logger и _log определены в начале файла (P2.16) — их вызывают уже в блоке pythonw-редиректа.


def heartbeat_is_stale(pipe_proc, pipe_started_at):
    """True, если труба жива, но heartbeat не обновлялся дольше HEARTBEAT_STALE."""
    if pipe_proc is None or pipe_started_at is None:
        return False
    if pipe_proc.poll() is not None:
        return False
    age = time.time() - pipe_started_at
    try:
        with open(HEARTBEAT_PATH, encoding="utf-8") as f:
            ts = int(f.read().strip())
    except Exception:
        return age > HEARTBEAT_GRACE
    if ts < pipe_started_at - 5:
        return age > HEARTBEAT_GRACE
    return (time.time() - ts) > HEARTBEAT_STALE


def _find_docker_desktop():
    """Путь к Docker Desktop: сначала HKCU\\...\\Run, затем типовые места установки."""
    candidates = []
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Run") as key:
            value, _ = winreg.QueryValueEx(key, "Docker Desktop")
        value = str(value).strip()
        if value.startswith('"'):
            candidates.append(value[1:value.find('"', 1)])
        elif value:
            candidates.append(value.split(" --")[0].strip())
    except Exception as e:
        _log("_find_docker_desktop: подавлена ошибка", repr(e))
    local = os.getenv("LOCALAPPDATA", "")
    if local:
        candidates.append(os.path.join(local, "Programs", "DockerDesktop", "Docker Desktop.exe"))
    candidates.append(os.path.join(os.getenv("PROGRAMFILES", r"C:\Program Files"),
                                   "Docker", "Docker", "Docker Desktop.exe"))
    for path in candidates:
        if path and os.path.exists(path):
            return path
    return None


DOCKER_LAUNCH_COOLDOWN = 600   # секунд между попытками поднять Docker Desktop
DOCKER_LAUNCH_TS = os.path.join(BASE_DIR, "logs", "docker_launch.ts")


def _docker_desktop_running():
    """True, если процессы Docker Desktop уже запущены (тогда его не надо поднимать заново)."""
    for image in ("Docker Desktop.exe", "com.docker.backend.exe"):
        try:
            r = subprocess.run(["tasklist", "/FI", "IMAGENAME eq " + image, "/NH"],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15, check=False)
            if image.lower() in (r.stdout or "").lower():
                return True
        except Exception as e:
            _log("_docker_desktop_running: подавлена ошибка", repr(e))
            continue
    return False


def _docker_launch_allowed():
    """Не чаще одной попытки запуска в DOCKER_LAUNCH_COOLDOWN секунд."""
    try:
        if os.path.exists(DOCKER_LAUNCH_TS):
            last = float(open(DOCKER_LAUNCH_TS, encoding="utf-8").read().strip() or 0)
            if time.time() - last < DOCKER_LAUNCH_COOLDOWN:
                return False
    except Exception as e:
        _log("_docker_launch_allowed: подавлена ошибка", repr(e))
    return True


def _mark_docker_launch():
    try:
        with open(DOCKER_LAUNCH_TS, "w", encoding="utf-8") as f:
            f.write(str(time.time()))
    except Exception as e:
        _log("_mark_docker_launch: подавлена ошибка", repr(e))


def ensure_docker_containers():
    """Docker Desktop при необходимости + все контейнеры проекта."""
    try:
        probe = subprocess.run(["docker", "info"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45, check=False)
    except Exception as e:
        _log("Docker недоступен:", repr(e))
        return
    if probe.returncode != 0:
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
                probe = subprocess.run(["docker", "info"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45, check=False)
            except Exception as e:
                _log("ensure_docker_containers: подавлена ошибка", repr(e))
                continue
            if probe.returncode == 0:
                break
        if probe.returncode != 0:
            _log("Docker Desktop не поднялся за 150 секунд")
            return
    for name in DOCKER_CONTAINERS:
        try:
            r = subprocess.run(["docker", "start", name], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90, check=False)
        except Exception as e:
            _log("Контейнер", name, "- ошибка:", repr(e))
            continue
        if r.returncode == 0:
            _log("Контейнер запущен:", name)
        else:
            _log("Контейнер не запустился:", name, (r.stderr or "").strip()[:200])
# =============================== конец блока v2 =========================================


def ensure_local_voice_server():
    """Проверяет доступность локального голосового сервера (:8091) и поднимает его при падении."""
    try:
        import urllib.request
        with urllib.request.urlopen("http://localhost:8091/status", timeout=2) as resp:
            if resp.status == 200:
                return
    except Exception as e:
        _log("ensure_local_voice_server: подавлена ошибка", repr(e))
    
    if os.path.exists(LOCAL_VOICE_SCRIPT):
        try:
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            subprocess.Popen(
                [PYTHON_EXE, LOCAL_VOICE_SCRIPT],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=creation_flags,
                cwd=BASE_DIR
            )
            _log("Локальный голосовой сервер запущен (:8091)")
        except Exception as e:
            _log("Не удалось запустить локальный голосовой сервер:", repr(e))


def main():
    ensure_ollama_running()
    ensure_local_voice_server()  # СБГЭ вариант A: локальный голосовой сервер
    start_background_ota_server()
    ensure_docker_containers()
    notify_startup()
    proc_pipe = None
    proc_serial = None
    proc_inbox = None
    pipe_started_at = None
    loop_count = 0
    while True:
        loop_count += 1
        ensure_ollama_running()
        ensure_local_voice_server()  # СБГЭ вариант A: держим локальный сервер живым
        check_xiaozhi_cloud()  # СБГЭ: мониторинг облака
        if heartbeat_is_stale(proc_pipe, pipe_started_at):
            _log("Труба жива, но зависла (heartbeat устарел) - перезапускаю")
            try:
                proc_pipe.terminate()
                proc_pipe.wait(timeout=5)
            except Exception:
                try:
                    proc_pipe.kill()
                except Exception as e:
                    _log("main: подавлена ошибка", repr(e))
            proc_pipe = None
            pipe_started_at = None
        if proc_pipe is None or proc_pipe.poll() is not None:
            proc_pipe = subprocess.Popen([PYTHON_EXE, PIPE_SCRIPT], creationflags=0x08000000, cwd=BASE_DIR)
            pipe_started_at = time.time()
            _log("Труба запущена, pid =", proc_pipe.pid)
        if proc_serial is None or proc_serial.poll() is not None:
            proc_serial = subprocess.Popen([PYTHON_EXE, SERIAL_SCRIPT], creationflags=0x08000000, cwd=BASE_DIR)
        if proc_inbox is None or proc_inbox.poll() is not None:
            proc_inbox = subprocess.Popen([PYTHON_EXE, INBOX_SCRIPT], creationflags=0x08000000, cwd=BASE_DIR)
        send_cloud_heartbeat()
        if loop_count % DOCKER_CHECK_EVERY == 0:
            ensure_docker_containers()
        time.sleep(15)


if __name__ == "__main__":
    main()