# tools\build_review_bundle.py
# Собирает обзорный пакет workspace\REVIEW_BUNDLE.md для внешнего анализа.
# Документы, код, состояние, разведка по ключевым настройкам. Секреты маскируются.
# Рабочие файлы не изменяются.

import datetime
import os
import re
import subprocess
import sys

BASE = r"C:\XiaoZhi-PC"
OUT = os.path.join(BASE, "workspace", "REVIEW_BUNDLE.md")

DOCS = ["README.md", "AI_ONBOARDING.md", "DEV_RULES.md", "HARDWARE_PASSPORT.md",
        "ARCHITECTURE.md", "ARCHITECTURE_FULL.md", "PROJECT_STATE.md",
        "SESSION_NOTES_v4_2.md", "MODERNIZATION_ROADMAP_V4.md", "ROADMAP_V5.md",
        "NEXT_SESSION_PLAN.md", "CHANGELOG_V4_2.md", "AUDIT_2026-12-03.md",
        "AUDIT_FULL_2026-12-03.md"]

CODE_FULL = ["mcp_pipe.py", "bridge_watchdog.py", "redline_guard.py", "dpapi_vault.py",
             "self_learning_engine.py", "system_analytics.py", "failover_power_grid.py",
             "cloud_sentinel.py", "vision_inbox.py", "esp32_serial_logger.py"]

CODE_HEAD = [("pc_agent.py", 140), ("ntfy_inbox_listener.py", 60)]
SCRIPTS = ["sync_johnny.ps1", "simulate_esp32_qemu.ps1"]

STATE_HEAD = [("workspace\\MASTER_CONTEXT.md", 80),
              ("workspace\\lessons_learned.json", 60),
              ("logs\\ups_task_buffer.json", 40),
              ("ha-config\\configuration.yaml", 120)]

JSONL_TAIL = ["logs\\ai_decisions_audit.jsonl", "logs\\sbge_failover_audit.jsonl",
              "logs\\johnny_audit.jsonl"]

RECON = [("bridge_watchdog.py", r"8090|firmware|OTA|OLLAMA|DOCKER_CONTAINERS|heartbeat"),
         ("mcp_pipe.py", r"wss://|endpoint|heartbeat|timeout"),
         ("sync_johnny.ps1", r"idf|build|firmware|8090")]

TOOL_RE = re.compile(r"^\s*def ([a-z_][a-z0-9_]*)\(", re.MULTILINE)

MASK_PATTERNS = [
    (re.compile(r"(?i)(token|api[_-]?key|secret|password|passwd|bearer|authorization|chat[_-]?id|topic)\s*[:=]\s*\S+"), r"\1=***"),
    (re.compile(r"https?://[a-z0-9.-]*ngrok[a-z0-9./-]*"), "https://***.ngrok***"),
    (re.compile(r"ntfy\.sh/[A-Za-z0-9_-]{4,}"), "ntfy.sh/***"),
    (re.compile(r"\b[A-Fa-f0-9]{32,}\b"), "***HEX***"),
    (re.compile(r"\b[A-Za-z0-9+/]{40,}={0,2}\b"), "***B64***"),
]

STAT = {"masked": 0}


def mask(text):
    for rx, rep in MASK_PATTERNS:
        text, n = rx.subn(rep, text)
        STAT["masked"] += n
    return text


def read(path, head=None, tail=None):
    full = os.path.join(BASE, path)
    if not os.path.exists(full):
        return "[нет файла: %s]" % path
    with open(full, "r", encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    total = len(lines)
    if head and total > head:
        lines = lines[:head] + ["... (обрезано, всего строк: %d)" % total]
    if tail and total > tail:
        lines = ["... (показаны последние %d строк из %d)" % (tail, total)] + lines[-tail:]
    return "\n".join(lines)


def section(title, body):
    return "\n\n## %s\n\n```\n%s\n```\n" % (title, body)


def main():
    out = ["# ОБЗОРНЫЙ ПАКЕТ ПРОЕКТА XIAOZHI-PC", "",
           "Сформирован: %s" % datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
           "Назначение: внешний анализ без доступа к машине. Секреты маскированы.", ""]

    for p in DOCS:
        out.append(section("ДОКУМЕНТ: " + p, mask(read(p))))
    for p in CODE_FULL:
        out.append(section("КОД (полностью): " + p, mask(read(p))))
    for p, n in CODE_HEAD:
        out.append(section("КОД (первые %d строк): %s" % (n, p), mask(read(p, head=n))))
    for p in SCRIPTS:
        out.append(section("СКРИПТ: " + p, mask(read(p))))

    try:
        with open(os.path.join(BASE, "pc_agent.py"), "r", encoding="utf-8", errors="replace") as f:
            src = f.read()
        tools = sorted(set(TOOL_RE.findall(src)))
        out.append(section("ИНСТРУМЕНТЫ pc_agent.py (%d)" % len(tools), "\n".join(tools)))
    except OSError as e:
        out.append(section("ИНСТРУМЕНТЫ pc_agent.py", "ошибка чтения: %r" % e))

    for p in JSONL_TAIL:
        out.append(section("ЖУРНАЛ (последние 15 строк): " + p, mask(read(p, tail=15))))
    for p, n in STATE_HEAD:
        out.append(section("СОСТОЯНИЕ (первые %d строк): %s" % (n, p), mask(read(p, head=n))))

    for p, rx in RECON:
        full = os.path.join(BASE, p)
        if not os.path.exists(full):
            continue
        hits = []
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            for i, line in enumerate(f, 1):
                if re.search(rx, line):
                    hits.append("%5d: %s" % (i, line.rstrip()[:150]))
        out.append(section("РАЗВЕДКА: %s (%s)" % (p, rx), mask("\n".join(hits[:60]))))

    env = ["--- установленные пакеты (pip freeze) ---"]
    try:
        r = subprocess.run([os.path.join(BASE, "venv", "Scripts", "python.exe"), "-m", "pip", "freeze"],
                           capture_output=True, text=True, timeout=180, check=False)
        env.append(r.stdout.strip() or r.stderr.strip())
    except Exception as e:
        env.append("ошибка: %r" % e)

    env += ["", "--- docker ps -a ---"]
    try:
        r = subprocess.run(["docker", "ps", "-a", "--format", "{{.Names}}\t{{.Status}}\t{{.Image}}"],
                           capture_output=True, text=True, timeout=90, check=False)
        env.append((r.stdout or r.stderr).strip())
    except Exception as e:
        env.append("ошибка: %r" % e)

    env += ["", "--- задача автозапуска ---"]
    try:
        ps = ("$t=Get-ScheduledTask -TaskName 'XiaoZhi-MCP-Bridge'; "
              "$t.Actions|Format-List Execute,Arguments,WorkingDirectory; "
              "$t.Principal|Format-List UserId,RunLevel,LogonType; 'State: '+$t.State")
        r = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                           capture_output=True, text=True, timeout=120, check=False)
        env.append((r.stdout or r.stderr).strip())
    except Exception as e:
        env.append("ошибка: %r" % e)

    out.append(section("ОКРУЖЕНИЕ И КОНФИГУРАЦИЯ", mask("\n".join(env))))

    text = "\n".join(out)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)

    print("пакет:", OUT)
    print("строк:", text.count("\n") + 1)
    print("байт:", len(text.encode("utf-8")))
    print("замаскировано фрагментов:", STAT["masked"])
    return 0


if __name__ == "__main__":
    sys.exit(main())