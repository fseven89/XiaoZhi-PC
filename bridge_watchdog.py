# === pythonw stderr redirect (v8: + ротация P0.2) ===
import sys as _sys_pw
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
        except Exception:
            pass
        _log_pw = open(_pw_log_path, "a", encoding="utf-8", buffering=1)
        _sys_pw.stdout = _log_pw
        _sys_pw.stderr = _log_pw
        print("=== pythonw start, pid=" + str(__import__("os").getpid()) + " ===")
    except Exception:
        pass
# === END pythonw redirect ===

# === XIAOZHI ARMOR: FILE-LOCK v9 (atomic + retry + fsync) ===
import os as _os, sys as _sys, time as _time, ctypes as _ct
from pathlib import Path as _Path

_MY_PID = _os.getpid()
_LOCK_PATH = _Path(r"C:\XiaoZhi-PC\logs\watchdog.lock")
_GUARD_LOG = _Path(r"C:\XiaoZhi-PC\logs\watchdog_guard.log")
_LOCK_PATH.parent.mkdir(parents=True, exist_ok=True)

def _glog(msg):
    try:
        with open(_GUARD_LOG, "a", encoding="utf-8") as f:
            f.write("[pid=" + str(_MY_PID) + " t=" + str(int(_time.time())) + "] " + str(msg) + "\n")
    except Exception:
        pass

def _pid_alive(pid):
    """P0.9: проверяем не только жив ли PID, но и что это именно bridge_watchdog.
    Проблема 06.12: PID переиспользован системой, _pid_alive считал чужой процесс живым сторожем."""
    if pid <= 0 or pid == _MY_PID:
        return False
    try:
        h = _ct.windll.kernel32.OpenProcess(0x1000, False, pid)
        if h:
            _ct.windll.kernel32.CloseHandle(h)
            # P0.9: проверяем командную строку процесса — должен быть bridge_watchdog
            try:
                import subprocess
                result = subprocess.run(
                    ["wmic", "process", "where", f"ProcessId={pid}", "get", "CommandLine", "/value"],
                    capture_output=True, text=True, timeout=5, encoding="utf-8", errors="replace"
                )
                cmdline = result.stdout.lower()
                if "bridge_watchdog" in cmdline or "pythonw" in cmdline:
                    return True
                # PID жив, но это не сторож — считаем лок устаревшим
                _glog("PID=" + str(pid) + " alive but NOT watchdog: " + cmdline[:100])
                return False
            except Exception:
                # wmic недоступен — fallback на старое поведение (проверяем только жив ли PID)
                return True
    except Exception:
        pass
    return False

def _read_pid_retry(path, max_wait_ms=500):
    """Read PID; retry if file is empty (being written right now)."""
    tries = max(1, max_wait_ms // 50)
    for _ in range(tries):
        try:
            s = path.read_text(encoding="utf-8").strip()
            if s:
                try:
                    return int(s)
                except ValueError:
                    return 0
        except FileNotFoundError:
            return 0
        except OSError:
            pass
        _time.sleep(0.05)
    return 0

def _try_acquire():
    """Try atomic create. Return True if we own lock."""
    for attempt in (1, 2, 3):
        try:
            fd = _os.open(str(_LOCK_PATH), _os.O_CREAT | _os.O_EXCL | _os.O_WRONLY)
            _os.write(fd, str(_MY_PID).encode())
            _os.fsync(fd)
            _os.close(fd)
            _glog("ACQUIRED on attempt " + str(attempt))
            return True
        except FileExistsError:
            old_pid = _read_pid_retry(_LOCK_PATH, 500)
            if _pid_alive(old_pid):
                _glog("DENIED: pid=" + str(old_pid) + " alive")
                return False
            # Stale — try to remove
            _glog("stale lock pid=" + str(old_pid) + " (attempt " + str(attempt) + "), removing")
            try:
                _LOCK_PATH.unlink()
            except OSError:
                pass
            _time.sleep(0.1)
        except OSError as e:
            _glog("O_EXCL failed: " + str(e))
            _time.sleep(0.1)
    _glog("FAILED 3 attempts")
    return False

if not _try_acquire():
    _os._exit(0)
# === END KERNEL ATOMIC LOCK ===

# Copyright (c) 2026 Курчицикий М.С (fseven89). All rights reserved.
import os, sys, time, subprocess, datetime, ctypes, shutil

BASE_DIR = r"C:\XiaoZhi-PC"
PYTHON_EXE = os.path.join(BASE_DIR, "venv", "Scripts", "python.exe")  # v7: python.exe + CREATE_NO_WINDOW
PIPE_SCRIPT = os.path.join(BASE_DIR, "mcp_pipe.py")
SERIAL_SCRIPT = os.path.join(BASE_DIR, "esp32_serial_logger.py")
INBOX_SCRIPT = os.path.join(BASE_DIR, "ntfy_inbox_listener.py")

mutex = ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\XiaoZhi_Johnny_Watchdog_Lock")
if ctypes.windll.kernel32.GetLastError() == 183:
    sys.exit(0)


def ensure_ollama_running():
    """Проверяет доступность локального сервера Ollama (11434) и поднимает его при падении."""
    try:
        import urllib.request
        with urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2) as resp:
            if resp.status == 200:
                return
    except Exception:
        pass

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
        except Exception:
            pass


def send_cloud_heartbeat():
    try:
        from dotenv import load_dotenv
        import requests
        load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
        vps_url = os.getenv("CLOUD_VPS_URL", "").strip().rstrip("/")
        if not vps_url:
            return
        secret = os.getenv("CLOUD_HEARTBEAT_SECRET", "").strip()
        if not secret:
            _log("Пульс: CLOUD_HEARTBEAT_SECRET не задан")
            return
        resp = requests.post(f"{vps_url}/sbge-heartbeat",
                             headers={"X-SBGE-Token": secret}, timeout=10)
        if resp.status_code != 200:
            _log("Пульс не принят облаком:", resp.status_code, resp.text[:80])
    except Exception as e:
        _log("Пульс не ушёл:", repr(e))


def notify_startup():
    try:
        sys.path.insert(0, BASE_DIR)
        import pc_agent
        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        pc_agent.phone_send_ntfy(
            f"[{ts}] Мост Джонни (Watchdog + Ollama Auto-Heal + Vision Inbox) активен.",
            attach_screenshot=False
        )
    except Exception:
        pass


try:
    from dotenv import load_dotenv
    sys.path.insert(0, BASE_DIR)
    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)
    import dpapi_vault as _dpapi_vault
    _dpapi_vault.load_dpapi_into_environ()  # setdefault: сейф заполняет только пропущенное
except Exception:
    pass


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
    import threading, http.server, socketserver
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
            except Exception:
                pass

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
            except Exception:
                pass

    t = threading.Thread(target=_run, daemon=True)
    t.start()


# ===================== v2 (2026-12-03): наблюдаемость и автоподнятие =====================
import logging
import logging.handlers

WD_LOG = os.path.join(BASE_DIR, "logs", "bridge_watchdog.log")
HEARTBEAT_PATH = os.path.join(BASE_DIR, "logs", "mcp_pipe.heartbeat")
DOCKER_CONTAINERS = ["xiaozhi-silero-tts", "xiaozhi-homeassistant", "xiaozhi-docker-sandbox"]
HEARTBEAT_STALE = 180
HEARTBEAT_GRACE = 300
DOCKER_CHECK_EVERY = 20

_wd_logger = logging.getLogger("bridge_watchdog")
_wd_logger.setLevel(logging.INFO)
try:
    os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)
    _wd_handler = logging.handlers.RotatingFileHandler(
        WD_LOG, maxBytes=1000000, backupCount=3, encoding="utf-8")
    _wd_handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _wd_logger.addHandler(_wd_handler)
except Exception:
    pass


def _log(*parts):
    """Единственный канал вывода сторожа: logs/bridge_watchdog.log."""
    try:
        _wd_logger.info(" ".join(str(p) for p in parts))
    except Exception:
        pass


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
    except Exception:
        pass
    local = os.getenv("LOCALAPPDATA", "")
    if local:
        candidates.append(os.path.join(local, "Programs", "DockerDesktop", "Docker Desktop.exe"))
    candidates.append(os.path.join(os.getenv("ProgramFiles", r"C:\Program Files"),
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
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=15)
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


def ensure_docker_containers():
    """Docker Desktop при необходимости + все контейнеры проекта."""
    try:
        probe = subprocess.run(["docker", "info"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45)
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
                probe = subprocess.run(["docker", "info"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45)
            except Exception:
                continue
            if probe.returncode == 0:
                break
        if probe.returncode != 0:
            _log("Docker Desktop не поднялся за 150 секунд")
            return
    for name in DOCKER_CONTAINERS:
        try:
            r = subprocess.run(["docker", "start", name], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=90)
        except Exception as e:
            _log("Контейнер", name, "- ошибка:", repr(e))
            continue
        if r.returncode == 0:
            _log("Контейнер запущен:", name)
        else:
            _log("Контейнер не запустился:", name, (r.stderr or "").strip()[:200])
# =============================== конец блока v2 =========================================


def main():
    ensure_ollama_running()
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
        if heartbeat_is_stale(proc_pipe, pipe_started_at):
            _log("Труба жива, но зависла (heartbeat устарел) - перезапускаю")
            try:
                proc_pipe.terminate()
                proc_pipe.wait(timeout=5)
            except Exception:
                try:
                    proc_pipe.kill()
                except Exception:
                    pass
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