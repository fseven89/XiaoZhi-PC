# Copyright (c) 2026 Курчицикий М.С (fseven89). All rights reserved.
# Module: Triple Inbox Listener (Telegram Bot via Cloudflare Worker + Local Wi-Fi 8787 + ntfy.sh)

import os, time, json, datetime, threading, email, requests
from urllib.parse import urlparse, parse_qs
from http.server import HTTPServer, BaseHTTPRequestHandler
from dotenv import load_dotenv

BASE_DIR = r"C:\XiaoZhi-PC"
INBOX_DIR = os.path.join(BASE_DIR, "workspace", "inbox")
OWNER_FILE = os.path.join(BASE_DIR, "logs", "tg_owner_id.txt")
NTFY_SINCE_FILE = os.path.join(BASE_DIR, "logs", "ntfy_since.txt")
os.makedirs(INBOX_DIR, exist_ok=True)
load_dotenv(os.path.join(BASE_DIR, ".env"))

NTFY_TOPIC = os.getenv("PHONE_NTFY_TOPIC", "").strip()
TG_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
TG_API_BASE = os.getenv("TELEGRAM_API_BASE", "https://" + "api.telegram.org").strip().rstrip("/")

# P0.13: защита локального инбокса :8787 — токен (аудит 15.12.2026, M1) + лимит размера
INBOX_UPLOAD_TOKEN = os.getenv("INBOX_UPLOAD_TOKEN", "").strip()
INBOX_MAX_BYTES = 25 * 1024 * 1024


def _log_inbox(msg: str):
    """Гигиена ошибок: лог в logs/inbox_listener.log вместо голого pass."""
    try:
        with open(os.path.join(BASE_DIR, "logs", "inbox_listener.log"), "a", encoding="utf-8") as f:
            ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            f.write(f"[{ts}] {msg}\n")
    except Exception:
        pass


def _inbox_token_ok(path: str, headers) -> bool:
    """P0.13: если INBOX_UPLOAD_TOKEN задан — требуем его (?k=<token> или заголовок X-Inbox-Token)."""
    if not INBOX_UPLOAD_TOKEN:
        return True
    if (headers.get("X-Inbox-Token") or "").strip() == INBOX_UPLOAD_TOKEN:
        return True
    return parse_qs(urlparse(path).query).get("k", [""])[0] == INBOX_UPLOAD_TOKEN


HTML_PAGE = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>JOHNNY // INBOX 2077</title>
<style>
body{background:#0d0d12;color:#fcee0a;font-family:monospace;padding:20px;text-align:center}
.box{border:2px solid #ff003c;padding:20px;border-radius:8px;max-width:420px;margin:auto;background:#16161f}
input,button{width:100%;margin-top:15px;padding:12px;font-size:16px;border-radius:4px;border:none}
button{background:#fcee0a;color:#000;font-weight:bold;cursor:pointer}
.ok{color:#00ff9f;margin-top:15px}
</style></head><body><div class="box">
<h2>⚡ XIAOZHI // INBOX</h2>
<p>Скинь фото с камеры или файл напрямую в память Джонни</p>
<form method="POST" enctype="multipart/form-data">
<input type="file" name="file" accept="image/*,.txt,.md,.pdf,.log,.py" required>
<button type="submit">ОТПРАВИТЬ ДЖОННИ</button>
</form>STATUS_MSG</div></body></html>"""

class LocalUploadHandler(BaseHTTPRequestHandler):
    def _deny(self, code: int, msg: str):
        _log_inbox(f"отказ {code}: {self.client_address[0]} {self.path} — {msg}")
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write(f"{code} {msg}\n".encode("utf-8"))

    def do_GET(self):
        if not _inbox_token_ok(self.path, self.headers):
            self._deny(403, "Токен не принят")
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.replace("STATUS_MSG", "").encode("utf-8"))

    def do_POST(self):
        if not _inbox_token_ok(self.path, self.headers):
            self._deny(403, "Токен не принят")
            return
        ctype = self.headers.get("Content-Type", "")
        clen = int(self.headers.get("Content-Length", 0) or 0)
        if clen > INBOX_MAX_BYTES:
            self._deny(413, f"Файл слишком большой: {clen} > {INBOX_MAX_BYTES} байт")
            return
        body = self.rfile.read(clen)
        msg = ""
        if "multipart/form-data" in ctype:
            raw_msg = f"Content-Type: {ctype}\r\n\r\n".encode("utf-8") + body
            parsed = email.message_from_bytes(raw_msg)
            for part in parsed.walk():
                fname = part.get_filename()
                if fname:
                    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    safe_name = os.path.basename(fname)
                    save_path = os.path.join(INBOX_DIR, f"{ts}_{safe_name}")
                    with open(save_path, "wb") as f:
                        f.write(part.get_payload(decode=True))
                    msg = f'<div class="ok">✅ Принято: {safe_name}<br>Теперь скажи колонке: «Джонни, сделай анализ фото!»</div>'
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.replace("STATUS_MSG", msg).encode("utf-8"))

    def log_message(self, format, *args):
        pass

def get_allowed_user_id() -> int:
    env_id = os.getenv("TELEGRAM_ALLOWED_USER_ID", "").strip()
    if env_id.isdigit():
        return int(env_id)
    if os.path.exists(OWNER_FILE):
        try:
            val = open(OWNER_FILE, "r", encoding="utf-8").read().strip()
            if val.isdigit():
                return int(val)
        except Exception:
            pass
    return 0

def save_owner_id(uid: int):
    try:
        with open(OWNER_FILE, "w", encoding="utf-8") as f:
            f.write(str(uid))
    except Exception:
        pass

def tg_reply(chat_id: int, text: str):
    if not TG_TOKEN:
        return
    try:
        requests.post(f"{TG_API_BASE}/bot{TG_TOKEN}/sendMessage", json={"chat_id": chat_id, "text": text}, timeout=45)
    except Exception as e:
        _log_inbox("tg_reply failed: " + repr(e))

def tg_download_file(file_id: str, target_path: str) -> tuple:
    """Скачивает файл из Telegram через релей. Возвращает (ok, описание). Все шаги — в лог."""
    t0 = time.time()
    steps = {}
    for attempt in (1, 2):
        try:
            r_info = requests.get(f"{TG_API_BASE}/bot{TG_TOKEN}/getFile?file_id={file_id}", timeout=(10, 45))
            steps["getFile"] = r_info.status_code
            if not r_info.ok:
                _log_inbox(f"getFile HTTP {r_info.status_code} (попытка {attempt}): {r_info.text[:120]}")
                if attempt == 1:
                    time.sleep(1)
                    continue
                return False, f"getFile HTTP {r_info.status_code}: {r_info.text[:120]}"
            info = r_info.json().get("result", {})
            file_path = info.get("file_path", "")
            declared = info.get("file_size", 0)
            r_bin = requests.get(f"{TG_API_BASE}/file/bot{TG_TOKEN}/{file_path}", timeout=(10, 90))
            steps["download"] = r_bin.status_code
            if r_bin.ok:
                with open(target_path, "wb") as f:
                    f.write(r_bin.content)
                _log_inbox(f"скачан {os.path.basename(target_path)}: {len(r_bin.content)} байт (заявлено {declared}), {time.time()-t0:.1f} с, шаги {steps}")
                return True, "OK"
            _log_inbox(f"download HTTP {r_bin.status_code} (попытка {attempt}), {time.time()-t0:.1f} с, шаги {steps}")
            if attempt == 1:
                time.sleep(1)
                continue
            return False, f"download HTTP {r_bin.status_code}: {r_bin.text[:120]}"
        except Exception as e:
            _log_inbox(f"скачивание {type(e).__name__} (попытка {attempt}), {time.time()-t0:.1f} с, шаги {steps}: {str(e)[:160]}")
            if attempt == 1:
                time.sleep(1)
                continue
            return False, f"{type(e).__name__}: {str(e)[:160]}"
    return False, "неизвестная ошибка"

def telegram_loop():
    if not TG_TOKEN:
        return
    offset = 0
    while True:
        try:
            r = requests.get(f"{TG_API_BASE}/bot{TG_TOKEN}/getUpdates?timeout=20&offset={offset}", timeout=(10, 45))
            if not r.ok:
                _log_inbox(f"getUpdates HTTP {r.status_code}: {r.text[:120]}")
                time.sleep(5)
                continue
            for upd in r.json().get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("edited_message")
                if not msg:
                    continue
                sender_id = msg.get("from", {}).get("id", 0)
                chat_id = msg.get("chat", {}).get("id", 0)
                allowed_id = get_allowed_user_id()
                if allowed_id == 0 and sender_id:
                    save_owner_id(sender_id)
                    allowed_id = sender_id
                if sender_id != allowed_id:
                    continue

                _kind = "photo" if msg.get("photo") else ("document" if msg.get("document") else ("text" if msg.get("text") else "other"))
                _size = 0
                if msg.get("photo"):
                    _size = max((p.get("file_size", 0) for p in msg["photo"]), default=0)
                elif msg.get("document"):
                    _size = msg["document"].get("file_size", 0)
                _log_inbox(f"входящее: {_kind} от {sender_id}, {_size} байт")

                ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                if "photo" in msg and msg["photo"]:
                    best_photo = next(iter(reversed(msg["photo"])))
                    fname = f"{ts}_tg_photo.jpg"
                    fpath = os.path.join(INBOX_DIR, fname)
                    ok_dl, err_dl = tg_download_file(best_photo["file_id"], fpath)
                    if ok_dl:
                        tg_reply(chat_id, f"✅ Фото принято в inbox Джонни ({fname}). Скажи колонке: «Сделай анализ фото».")
                    else:
                        tg_reply(chat_id, f"❌ Ошибка загрузки фото: {err_dl}")
                elif "document" in msg:
                    doc = msg["document"]
                    orig = doc.get("file_name", "document.bin")
                    fname = f"{ts}_{orig}"
                    fpath = os.path.join(INBOX_DIR, fname)
                    ok_dl, err_dl = tg_download_file(doc["file_id"], fpath)
                    if ok_dl:
                        tg_reply(chat_id, f"✅ Файл принят в inbox Джонни ({fname}).")
                    else:
                        tg_reply(chat_id, f"❌ Ошибка загрузки файла: {err_dl}")
                elif "text" in msg:
                    txt = msg["text"]
                    if txt.strip() == "/start":
                        tg_reply(chat_id, "⚡ Johnny PC bridge на связи! Скидывай сюда фото (до 20 МБ), схемы или файлы для анализа.")
                    else:
                        fname = f"{ts}_tg_note.txt"
                        with open(os.path.join(INBOX_DIR, fname), "w", encoding="utf-8") as tf:
                            tf.write(txt)
                        tg_reply(chat_id, f"✅ Заметка сохранена в inbox ({fname}).")
        except Exception as e:
            _log_inbox(f"telegram_loop: {type(e).__name__}: {str(e)[:160]}")
            time.sleep(5)

def _ntfy_since() -> str:
    """Позиция в ленте ntfy (unix-время последнего сообщения) — чтобы подхватывать пропущенное."""
    try:
        with open(NTFY_SINCE_FILE, encoding="utf-8") as f:
            return f.read().strip() or "all"
    except Exception:
        return "all"

def _ntfy_set_since(value: str):
    try:
        with open(NTFY_SINCE_FILE, "w", encoding="utf-8") as f:
            f.write(str(value))
    except Exception:
        pass

def ntfy_loop():
    if not NTFY_TOPIC:
        _log_inbox("ntfy: PHONE_NTFY_TOPIC не задан — канал выключен")
        return
    in_topic = f"{NTFY_TOPIC}_in"
    stream_url = "https://" + "ntfy.sh" + f"/{in_topic}/json"
    while True:
        try:
            # since=<последнее> — переподключение не теряет сообщения (раньше терялись)
            with requests.get(stream_url, params={"since": _ntfy_since()}, stream=True, timeout=(10, 90)) as resp:
                if not resp.ok:
                    _log_inbox(f"ntfy HTTP {resp.status_code}: {resp.text[:120]}")
                    time.sleep(5)
                    continue
                for line in resp.iter_lines():
                    if not line:
                        continue
                    data = json.loads(line.decode("utf-8", errors="replace"))
                    if data.get("time"):
                        _ntfy_set_since(str(data["time"]))
                    if data.get("event") != "message":
                        continue
                    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
                    msg_text = data.get("message", "")
                    att = data.get("attachment")
                    if att and att.get("url"):
                        orig_name = att.get("name", f"file_{ts}.bin")
                        save_path = os.path.join(INBOX_DIR, f"{ts}_{orig_name}")
                        _log_inbox(f"ntfy входящее: файл {orig_name} ({att.get('size', '?')} байт) — качаю")
                        file_resp = requests.get(att["url"], timeout=(10, 90))
                        if file_resp.ok:
                            with open(save_path, "wb") as f:
                                f.write(file_resp.content)
                            _log_inbox(f"ntfy сохранён: {os.path.basename(save_path)} ({len(file_resp.content)} байт)")
                        else:
                            _log_inbox(f"ntfy: вложение HTTP {file_resp.status_code}")
                    elif msg_text:
                        save_path = os.path.join(INBOX_DIR, f"{ts}_note.txt")
                        with open(save_path, "w", encoding="utf-8") as f:
                            f.write(msg_text)
                        _log_inbox(f"ntfy сохранена заметка ({len(msg_text)} симв.): {msg_text[:60]}")
        except Exception as e:
            _log_inbox(f"ntfy_loop: {type(e).__name__}: {str(e)[:160]}")
            time.sleep(5)

if __name__ == "__main__":
    if not INBOX_UPLOAD_TOKEN:
        print("[!] P0.13: INBOX_UPLOAD_TOKEN не задан — инбокс :8787 открыт всей сети")
        _log_inbox("ПРЕДУПРЕЖДЕНИЕ: INBOX_UPLOAD_TOKEN не задан — инбокс :8787 открыт всей сети")
    threading.Thread(target=telegram_loop, daemon=True).start()
    threading.Thread(target=ntfy_loop, daemon=True).start()
    HTTPServer(("0.0.0.0", 8787), LocalUploadHandler).serve_forever()