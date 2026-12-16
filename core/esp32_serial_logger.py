# esp32_serial_logger.py - v3 (2026-12-03)
# v3: 1) синглтон через именованный мютекс; 2) монопольное открытие порта (exclusive);
#     3) DTR/RTS при открытии не трогаем (dsrdtr/rtscts) - кандидат в причины сбросов борта;
#     4) свой журнал ошибок logs/esp32_serial_logger.log; 5) обрезка лога только при закрытом файле;
#     6) при занятом порте выходим, а не колотим открытие каждые 5 секунд.
import ctypes
import datetime
import os
import sys
import time

import serial

BASE_DIR = r"C:\XiaoZhi-PC"
LOG_FILE = os.path.join(BASE_DIR, "logs", "esp32_live.log")
LOGGER_LOG = os.path.join(BASE_DIR, "logs", "esp32_serial_logger.log")
PAUSE_FLAG = os.path.join(BASE_DIR, "logs", "pause_com6.flag")

PORT = "COM6"
BAUD = 115200
MAX_BYTES = 5 * 1024 * 1024
MUTEX_NAME = "Local\\XiaoZhi_SerialLogger_Lock"

def _rotate_serial_logger_log(max_bytes=5 * 1024 * 1024, keep=3):
    """Правило 18: ротация esp32_serial_logger.log (5 МБ, 3 архива)."""
    try:
        if os.path.exists(LOGGER_LOG) and os.path.getsize(LOGGER_LOG) >= max_bytes:
            for i in range(keep - 1, 0, -1):
                src = f"{LOGGER_LOG}.{i}"
                if os.path.exists(src):
                    os.replace(src, f"{LOGGER_LOG}.{i + 1}")
            oldest = f"{LOGGER_LOG}.{keep}"
            if os.path.exists(oldest):
                os.remove(oldest)
            os.replace(LOGGER_LOG, f"{LOGGER_LOG}.1")
    except Exception as e:
        _log(f"_rotate_serial_logger_log: подавлено: {e!r}")

def _log(msg):
    try:
        _rotate_serial_logger_log(MAX_BYTES, keep=3)   # ротация перед записью
        with open(LOGGER_LOG, "a", encoding="utf-8") as f:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write("[%s] pid=%d %s\n" % (ts, os.getpid(), msg))
    except Exception as e:
        _log(f"_log: подавлено: {e!r}")

def acquire_singleton():
    """Второй экземпляр выходит сразу: читатель COM6 должен быть один."""
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.CreateMutexW(None, False, MUTEX_NAME)
        if not handle:
            _log("CreateMutexW=0, продолжаю без синглтона")
            return True
        if kernel32.GetLastError() == 183:
            _log("дубль: другой экземпляр уже читает COM6 - выход")
            return False
        return True
    except Exception as e:
        _log("синглтон недоступен: " + repr(e))
        return True

def trim_log():
    """Обрезка только когда файл никто не держит открытым."""
    if os.path.exists(PAUSE_FLAG):
        return
    if not os.path.exists(LOG_FILE) or os.path.getsize(LOG_FILE) <= MAX_BYTES:
        return
    try:
        with open(LOG_FILE, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
        keep_n = max(100, MAX_BYTES // 2 // 80)
        tail = lines[-keep_n:] if len(lines) > keep_n else lines
        with open(LOG_FILE, "w", encoding="utf-8") as f:
            f.write("=== [truncated at %s] ===\n" % datetime.datetime.now().isoformat(timespec="seconds"))
            f.writelines(tail)
        _log("лог обрезан, оставлено строк: %d" % len(tail))
    except Exception as e:
        _log("trim_log: " + repr(e))

def open_port():
    ser = serial.Serial()
    ser.port = PORT
    ser.baudrate = BAUD
    ser.timeout = 1
    ser.dsrdtr = True   # DTR не выставляем
    ser.rtscts = True   # RTS не дёргаем
    try:
        ser.exclusive = True
        _log("exclusive=%r" % getattr(ser, "exclusive", "n/a"))
    except Exception as e:
        _log("exclusive не установлен: " + repr(e))
    ser.open()
    try:
        ser.dtr = False
        ser.rts = False
    except Exception as e:
        _log("dtr/rts init failed: " + repr(e))
    return ser

def main():
    if not acquire_singleton():
        sys.exit(0)
    _log("старт логгера v3, pyserial " + getattr(serial, "VERSION", "?"))
    while True:
        if os.path.exists(PAUSE_FLAG):
            time.sleep(2)
            continue
        trim_log()
        try:
            ser = open_port()
        except serial.SerialException as e:
            msg = str(e).lower()
            if "access is denied" in msg or "busy" in msg or "отказано" in msg:
                _log("порт занят, выход чтобы сторож разобрался: " + repr(e))
                sys.exit(2)
            _log("SerialException при открытии: " + repr(e))
            time.sleep(5)
            continue
        except Exception as e:
            _log("не удалось открыть порт: " + repr(e))
            time.sleep(5)
            continue
        try:
            with open(LOG_FILE, "a", encoding="utf-8", errors="replace") as lf:
                lf.write("\n=== [%s] Подключено к %s (pid=%d) ===\n" % (
                    datetime.datetime.now().isoformat(timespec="seconds"), PORT, os.getpid()))
                lf.flush()
                while not os.path.exists(PAUSE_FLAG):
                    raw = ser.readline()
                    if not raw:
                        continue
                    line = raw.decode("utf-8", errors="replace").strip()
                    if not line:
                        continue
                    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    lf.write("[%s] %s\n" % (ts, line))
                    lf.flush()
        except Exception as e:
            _log("обрыв чтения: " + repr(e))
        finally:
            try:
                ser.close()
            except Exception as e:
                _log(f"main: подавлено: {e!r}")
            _log("сессия COM6 закрыта")
        time.sleep(2)

if __name__ == "__main__":
    main()
