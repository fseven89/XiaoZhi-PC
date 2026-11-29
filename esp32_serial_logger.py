import os, time, datetime, serial

LOG_FILE = r"C:\XiaoZhi-PC\logs\esp32_live.log"
PAUSE_FLAG = r"C:\XiaoZhi-PC\logs\pause_com6.flag"
MAX_BYTES = 5 * 1024 * 1024  # Максимум 5 МБ

def trim_log():
    # v2: trim by lines (not by bytes) — сохраняет целые строки
    if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > MAX_BYTES:
        try:
            with open(LOG_FILE, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
            keep_n = max(100, MAX_BYTES // 2 // 80)  # ~80 байт на строку
            tail = lines[-keep_n:] if len(lines) > keep_n else lines
            with open(LOG_FILE, "w", encoding="utf-8") as f:
                f.write(f"\n=== [truncated at {datetime.datetime.now().isoformat(timespec='seconds')}] ===\n")
                f.writelines(tail)
        except Exception:
            pass

while True:
    if os.path.exists(PAUSE_FLAG):
        time.sleep(2)
        continue
    try:
        # v2: single pause check (outer loop)
        with serial.Serial("COM6", 115200, timeout=1) as ser:
            with open(LOG_FILE, "a", encoding="utf-8", errors="replace") as lf:
                lf.write(f"\n=== [{datetime.datetime.now().isoformat(timespec='seconds')}] Подключено к COM6 ===\n")
                lf.flush()
                while not os.path.exists(PAUSE_FLAG):
                    line = ser.readline().decode("utf-8", errors="replace").strip()
                    if line:
                        ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        lf.write(f"[{ts}] {line}\n")
                        lf.flush()
                        trim_log()
    except Exception:
        time.sleep(5)
