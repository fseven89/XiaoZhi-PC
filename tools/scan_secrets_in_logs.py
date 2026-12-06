# -*- coding: utf-8 -*-
r"""
Скан: есть ли секреты в журналах, отчётах и документах проекта.
Значения НЕ печатаются — только маска (первые 6 символов + длина) и место находки.
Только чтение. Ничего не изменяет.
"""
import os
import re

BASE = r"C:\XiaoZhi-PC"
PATTERNS = [
    ("JWT (MCP / HA-токен)", re.compile(r"eyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{6,}")),
    ("ключ OpenAI/DeepSeek (sk-)", re.compile(r"sk-[A-Za-z0-9_\-]{20,}")),
    ("токен GitHub", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}")),
    ("токен Telegram-бота", re.compile(r"\b\d{8,10}:[A-Za-z0-9_\-]{30,}\b")),
    ("приватный ключ", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("строка переменной секрета", re.compile(r"(?:LLM_API_KEY|DEEPSEEK_API_KEY|HA_TOKEN|TELEGRAM_BOT_TOKEN|CLOUD_HEARTBEAT_SECRET|PHONE_NTFY_TOPIC|XIAOZHI_MCP_ENDPOINT)\s*[=:]\s*(\S{12,})")),
]

DIRS = [os.path.join(BASE, "logs"), os.path.join(BASE, "workspace"), os.path.join(BASE, "docs"), BASE]
EXTS = {".log", ".jsonl", ".json", ".md", ".txt", ".ps1", ".py", ".csv", ".bak"}
SKIP_DIRS = {"venv", ".git", "build", "managed_components", "__pycache__", "xiaozhi-esp32", ".pytest_cache"}
MAX_MB = 25


def mask(s):
    return s[:6] + "…(" + str(len(s)) + " симв.)"


def files():
    seen = set()
    for root_dir in DIRS:
        if not os.path.isdir(root_dir):
            continue
        for dp, dn, fn in os.walk(root_dir):
            dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith(".")]
            for f in fn:
                if os.path.splitext(f)[1].lower() not in EXTS:
                    continue
                p = os.path.join(dp, f)
                rp = os.path.realpath(p)
                if rp in seen:
                    continue
                seen.add(rp)
                try:
                    if os.path.getsize(p) > MAX_MB * 1024 * 1024:
                        continue
                except OSError:
                    continue
                yield p


print("=== ПОИСК СЕКРЕТОВ В ЖУРНАЛАХ, ОТЧЁТАХ, ДОКУМЕНТАХ ===")
print("(значения маскируются; .env и vault.dpapi не читаются)\n")
total = 0
by_file = {}
for path in files():
    name = os.path.basename(path)
    if name in (".env", "vault.dpapi"):
        continue
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        continue
    for label, rx in PATTERNS:
        for m in rx.finditer(text):
            val = m.group(1) if m.groups() else m.group(0)
            if len(val) < 10:
                continue
            total += 1
            key = (path.replace(BASE + "\\", ""), label)
            by_file.setdefault(key, []).append(mask(val))

if not total:
    print("Находок нет: в журналах, отчётах и документах секретов не обнаружено.")
else:
    print("Находок: %d\n" % total)
    for (path, label), vals in sorted(by_file.items()):
        uniq = sorted(set(vals))
        print(f"  {path}  [{label}]  ×{len(vals)}")
        for u in uniq[:3]:
            print(f"      {u}")
print()
print("=== отдельно: незашифрованные копии .env ===")
for dp, dn, fn in os.walk(os.path.join(BASE, "backups")):
    for f in fn:
        if f.startswith(".env"):
            p = os.path.join(dp, f)
            print("  " + p.replace(BASE + "\\", "") + f"  ({os.path.getsize(p)} байт)")
print()
print("=== .env и сейф: только имена ключей (значения не читаю) ===")
if os.path.exists(os.path.join(BASE, ".env")):
    keys = [l.split("=", 1)[0].strip() for l in open(os.path.join(BASE, ".env"), encoding="utf-8")
            if "=" in l and not l.strip().startswith("#")]
    print("  .env: " + str(len(keys)) + " ключей — " + ", ".join(keys))
print("  vault.dpapi: " + ("есть" if os.path.exists(os.path.join(BASE, "vault.dpapi")) else "нет") + " (зашифрован DPAPI, расшифровка — только под вашей учётной записью)")
