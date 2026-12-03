# -*- coding: utf-8 -*-
# tools\fix_encoding.py
# v3 (2026-12-03): восстановление кириллицы, испорченной перекодировкой cp1251<->utf-8.
#
# История версий:
#   v1 останавливался на первом "чистом" слое - глубокие фрагменты не лечились.
#   v2 шёл до отказа преобразования, но падал на символе U+0098: это единственный
#      байт, не определённый в cp1251, а .NET (PowerShell) при декодировании
#      не падает, а отдаёт U+0098 - отсюда он и попадает в файлы.
#   v3 переводит символы в байты поштучно: диапазон U+0080-U+009F всегда даёт
#      свой номер байта (обратное к latin-1, откуда он пришёл), а посторонние
#      символы служат барьером, по которому фрагмент режется на части.
#
#   python fix_encoding.py <файл>           -- пробный прогон, ничего не пишет
#   python fix_encoding.py <файл> --apply   -- бэкап + запись (+ py_compile для .py)

import datetime
import os
import re
import shutil
import subprocess
import sys

BASE = r"C:\XiaoZhi-PC"
BACKUP_DIR = os.path.join(BASE, "backups")
MAX_PASSES = 8

# символы, которых в нормальном русском тексте практически не бывает
SUSPECT = set("\u0402\u0403\u0409\u040a\u040b\u040c\u040e\u040f"
              "\u0452\u0453\u0455\u0459\u045a\u045b\u045c\u045e\u045f"
              "\u201a\u2039\u203a\u2122\u00b5\u00a4\u00b6\u0408\u045f")
NON_ASCII_RUN = re.compile(r"[^\x00-\x7F]+")


def is_barrier(ch):
    """Символ не из cp1251 и не из C1 - лечить нельзя, только разделять."""
    try:
        ch.encode("cp1251")
        return False
    except UnicodeEncodeError:
        pass
    return not (0x80 <= ord(ch) <= 0x9F)


def to_bytes(fragment):
    """Символ -> байт. C1 (U+0080-U+009F) даёт свой номер байта. Иначе None."""
    out = bytearray()
    for ch in fragment:
        try:
            out.extend(ch.encode("cp1251"))
            continue
        except UnicodeEncodeError:
            pass
        code = ord(ch)
        if 0x80 <= code <= 0x9F:
            out.append(code)
            continue
        return None
    return bytes(out)


def cure(fragment, max_passes=MAX_PASSES):
    """Самый глубокий корректный результат или None."""
    cur = fragment
    best = None
    for _ in range(max_passes):
        raw = to_bytes(cur)
        if raw is None:
            break
        try:
            nxt = raw.decode("utf-8")
        except UnicodeDecodeError:
            break
        if nxt == cur:
            break
        cur = nxt
        best = cur
    return best


def cure_run(run):
    """Лечит участок, разрезая его по посторонним символам."""
    parts = []
    buf = []
    for ch in run:
        if is_barrier(ch):
            if buf:
                text = "".join(buf)
                parts.append(cure(text) or text)
                buf = []
            parts.append(ch)
        else:
            buf.append(ch)
    if buf:
        text = "".join(buf)
        parts.append(cure(text) or text)
    return "".join(parts)


def fix_line(line):
    return NON_ASCII_RUN.sub(lambda m: cure_run(m.group(0)), line)


def count_c1(text):
    return sum(1 for c in text if 0x80 <= ord(c) <= 0x9F)


def main():
    if len(sys.argv) < 2:
        print("usage: fix_encoding.py <file> [--apply]")
        return 1
    path = sys.argv[1]
    do_apply = "--apply" in sys.argv

    with open(path, "r", encoding="utf-8", errors="surrogateescape", newline="") as f:
        original = f.read()

    new_lines = []
    changed = []
    stubborn = []
    for i, line in enumerate(original.splitlines(keepends=True), 1):
        fixed = fix_line(line)
        if fixed != line:
            changed.append((i, line.rstrip("\r\n"), fixed.rstrip("\r\n")))
        else:
            for m in NON_ASCII_RUN.finditer(line):
                if set(m.group(0)) & SUSPECT:
                    stubborn.append((i, m.group(0)))
        new_lines.append(fixed)
    new_text = "".join(new_lines)

    print("файл:", path)
    print("строк изменено:", len(changed))
    print("символов C1 (U+0080-U+009F):", count_c1(original), "->", count_c1(new_text))
    for i, before, after in changed[:6]:
        print("  строка", i)
        print("    БЫЛО :", repr(before.strip()[:100]))
        print("    СТАЛО:", after.strip()[:100])
    if stubborn:
        print("НЕ ПОДДАЛОСЬ, фрагментов:", len(stubborn))
        for i, frag in stubborn[:5]:
            print("  строка", i, repr(frag[:70]))

    if not do_apply:
        print("")
        print("ПРОБНЫЙ ПРОГОН. Ничего не записано. Для записи добавь --apply")
        return 0

    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = os.path.join(BACKUP_DIR, os.path.basename(path) + "." + stamp + ".bak")
    shutil.copy2(path, backup)

    with open(path, "w", encoding="utf-8", errors="surrogateescape", newline="") as f:
        f.write(new_text)
    print("записано. бэкап:", backup)

    if path.lower().endswith(".py"):
        r = subprocess.run([sys.executable, "-m", "py_compile", path],
                           capture_output=True, text=True)
        if r.returncode != 0:
            shutil.copy2(backup, path)
            print("СИНТАКСИС СЛОМАН - файл восстановлен из бэкапа")
            print(r.stderr[:600])
            return 2
        print("синтаксис: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())