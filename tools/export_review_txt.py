# -*- coding: utf-8 -*-
# tools\export_review_txt.py
# Выгружает файлы форматов .yaml/.jsonl/.ps1/.yml/.ini/.log/.json в копии .txt
# (для передачи на анализ) с маскировкой секретов. Источники не изменяются.

import datetime
import os
import re
import sys

BASE = r"C:\XiaoZhi-PC"
OUT_DIR = os.path.join(BASE, "workspace", "review_txt")

FULL = ["sync_johnny.ps1", "simulate_esp32_qemu.ps1", "ota_push_johnny.ps1",
        "restore_factory_fw.ps1", "docker-compose.yml", "docker-compose.cloud.yml",
        "pytest.ini", "state.json", ".gitignore", ".gitattributes", ".env.example",
        "ha-config\\configuration.yaml", "ha-config\\automations.yaml",
        "ha-config\\scripts.yaml", "ha-config\\scenes.yaml", "ha-config\\customize.yaml"]

HEAD = [("workspace\\lessons_learned.json", 120),
        ("logs\\ups_task_buffer.json", 60)]

TAIL = [("logs\\ai_decisions_audit.jsonl", 40),
        ("logs\\sbge_failover_audit.jsonl", 40),
        ("logs\\johnny_audit.jsonl", 40),
        ("logs\\ota_server.log", 60),
        ("logs\\pc_agent.err.log", 40)]

SDK_KEYS = ("CONFIG_IDF_TARGET", "CONFIG_ESPTOOLPY_FLASHSIZE", "CONFIG_ESPTOOLPY_FLASHMODE",
            "CONFIG_SPIRAM", "CONFIG_ESP32S3_SPIRAM", "CONFIG_PARTITION_TABLE",
            "CONFIG_USE_CUSTOM_WAKE_WORD", "CONFIG_CUSTOM_WAKE_WORD", "CONFIG_USE_AFE_WAKE_WORD",
            "CONFIG_SR_MN", "CONFIG_ESP_SYSTEM_MEMPROT", "CONFIG_LV_COLOR", "CONFIG_FREERTOS_HZ",
            "CONFIG_ESP_MAIN_TASK_STACK_SIZE")

MASK = [
    (re.compile(r"(?i)(token|api[_-]?key|secret|password|passwd|bearer|authorization|chat[_-]?id|topic|latitude|longitude)\s*[:=]\s*\S+"), r"\1=***"),
    (re.compile(r"https?://[a-z0-9.-]*ngrok[a-z0-9./-]*"), "https://***.ngrok***"),
    (re.compile(r"ntfy\.sh/[A-Za-z0-9_-]{4,}"), "ntfy.sh/***"),
    (re.compile(r"\bsk-[A-Za-z0-9]{16,}\b"), "sk-***"),
    (re.compile(r"\bghp_[A-Za-z0-9]{20,}\b"), "ghp_***"),
    (re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b"), "***TELEGRAM_TOKEN***"),
]

STAT = {"masked": 0}


def mask(text):
    for rx, rep in MASK:
        text, n = rx.subn(rep, text)
        STAT["masked"] += n
    return text


def write_txt(idx, src_rel, body):
    name = "%02d_%s.txt" % (idx, src_rel.replace("\\", "_").replace("/", "_").replace(".", "_"))
    dst = os.path.join(OUT_DIR, name)
    with open(dst, "w", encoding="utf-8", newline="\n") as f:
        f.write(body)
    size = os.path.getsize(dst)
    warn = "   ВНИМАНИЕ: больше 150 КБ" if size > 150000 else ""
    print("%-42s %8d -> %s%s" % (src_rel, size, name, warn))
    return size


def dump(rel, head=None, tail=None):
    full = os.path.join(BASE, rel)
    if not os.path.exists(full):
        return "[нет файла: %s]" % rel
    try:
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            lines = f.read().splitlines()
    except OSError as e:
        return "[ошибка чтения: %r]" % e
    total = len(lines)
    if head and total > head:
        lines = lines[:head] + ["... (обрезано, всего строк: %d)" % total]
    if tail and total > tail:
        lines = ["... (последние %d строк из %d)" % (tail, total)] + lines[-tail:]
    return "\n".join(lines)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    hdr = "# Экспорт для анализа | %s | источник: %s\n" % (
        datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), BASE)
    idx = 0
    total = 0

    for rel in FULL:
        idx += 1
        total += write_txt(idx, rel, mask(hdr + "# ФАЙЛ: %s\n\n%s\n" % (rel, dump(rel))))
    for rel, n in HEAD:
        idx += 1
        total += write_txt(idx, rel, mask(hdr + "# ФАЙЛ (первые %d строк): %s\n\n%s\n" % (n, rel, dump(rel, head=n))))
    for rel, n in TAIL:
        idx += 1
        total += write_txt(idx, rel, mask(hdr + "# ФАЙЛ (последние %d строк): %s\n\n%s\n" % (n, rel, dump(rel, tail=n))))

    for rel in ("xiaozhi-esp32\\sdkconfig.docker", "xiaozhi-esp32\\sdkconfig",
                "workspace\\xiaozhi-esp32\\sdkconfig.docker"):
        full = os.path.join(BASE, rel)
        if not os.path.exists(full):
            continue
        keep = []
        with open(full, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                s = line.strip()
                if s.startswith(SDK_KEYS) or re.match(r"^# CONFIG_(USE_CUSTOM_WAKE_WORD|USE_AFE_WAKE_WORD|SPIRAM|ESP32S3_SPIRAM)", s):
                    keep.append(s)
        idx += 1
        total += write_txt(idx, "sdkconfig_" + rel, mask(hdr + "# SDKCONFIG: %s\n\n%s\n" % (rel, "\n".join(keep))))

    print("")
    print("файлов: %d | байт: %d | замаскировано: %d" % (idx, total, STAT["masked"]))
    print("каталог:", OUT_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())