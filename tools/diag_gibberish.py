# -*- coding: utf-8 -*-
# tools\diag_gibberish.py
# v1 (2026-12-03): ищет источник несуществующих слов вида "dimatorzak"
#   и определяет глубину порчи кириллицы в исходниках проекта.
# Ничего не изменяет. Пишет отчёт в logs\gibberish_report.txt

import os
import re

BASE = r"C:\XiaoZhi-PC"
OUT = os.path.join(BASE, "logs", "gibberish_report.txt")

# --- что ищем ---
NEEDLES = [
    "диматорзак", "dimatorzak",
    "диматор", "иматор", "маторзак", "диматорз",
]

# --- признак испорченной кириллицы: Р/С + архаичная буква или типографский знак ---
MOJI = re.compile("[\u0420\u0421][\u0400-\u040f\u2018-\u201f\u2122\u0402\u0406\u040b]")

ROOTS = [os.path.join(BASE, "logs"), os.path.join(BASE, "workspace"), BASE]
SKIP_DIRS = {"venv", ".git", "build", "managed_components", ".pytest_cache",
             "__pycache__", "backups", "xiaozhi-esp32", "node_modules", ".vscode"}
EXTS = {".log", ".jsonl", ".json", ".md", ".txt", ".py", ".ps1", ".csv"}
MAX_MB = 20


def iter_files():
    seen = set()
    for root in ROOTS:
        if not os.path.isdir(root):
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
            for fn in filenames:
                ext = os.path.splitext(fn)[1].lower()
                if ext not in EXTS:
                    continue
                p = os.path.join(dirpath, fn)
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


def read(path):
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return ""


def try_cure(s, passes=3):
    """Пробует вылечить строку последовательными cp1251 -> utf-8."""
    out = [s]
    t = s
    for _ in range(passes):
        try:
            t = t.encode("cp1251").decode("utf-8")
        except Exception:
            break
        out.append(t)
    return out


def main():
    rep = []
    hit_total = 0
    moji_total = 0
    moji_files = []

    rep.append("=== 1. ПОИСК НЕСУЩЕСТВУЮЩИХ СЛОВ ===")
    for path in iter_files():
        text = read(path)
        if not text:
            continue
        low = text.lower()
        if any(n.lower() in low for n in NEEDLES):
            for lineno, line in enumerate(text.splitlines(), 1):
                if any(n.lower() in line.lower() for n in NEEDLES):
                    hit_total += 1
                    rec = "{}:{}  {}".format(path, lineno, line.strip()[:200])
                    rep.append(rec)
                    if hit_total <= 30:
                        print(rec)
    rep.append("совпадений: {}".format(hit_total))
    rep.append("")

    rep.append("=== 2. ПОРЧА КИРИЛЛИЦЫ ПО ФАЙЛАМ ===")
    for path in iter_files():
        text = read(path)
        if not text:
            continue
        bad = [(i, l) for i, l in enumerate(text.splitlines(), 1) if MOJI.search(l)]
        if bad:
            moji_total += len(bad)
            moji_files.append((len(bad), path))
            rep.append("{}  строк: {}".format(path, len(bad)))
    moji_files.sort(reverse=True)
    rep.append("Итого испорченных строк: {} в {} файлах".format(moji_total, len(moji_files)))
    rep.append("")

    rep.append("=== 3. ГЛУБИНА ПОРЧИ (примеры лечения) ===")
    top = [p for _, p in moji_files[:3]]
    for path in top:
        text = read(path)
        shown = 0
        for lineno, line in enumerate(text.splitlines(), 1):
            if not MOJI.search(line):
                continue
            variants = try_cure(line.strip())
            rep.append("--- {}:{}".format(path, lineno))
            for k, v in enumerate(variants):
                rep.append("   {}{}: {}".format("RAW" if k == 0 else "cure", k, v[:170]))
            shown += 1
            if shown >= 2:
                break
        rep.append("")

    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(rep))

    print("")
    print("ИТОГО:")
    print("  совпадений по словам:", hit_total)
    print("  испорченных строк:", moji_total)
    for cnt, p in moji_files[:10]:
        print("   ", cnt, p)
    print("report:", OUT)


if __name__ == "__main__":
    main()