#!/usr/bin/env python3
"""P2.15 (v2): добавляет явный check=False в вызовы subprocess.run без него.

Отличие от v1: позиции берутся ИЗ RUFF (`--select PLW1510 --output-format json`),
а аргумент дописывается В КОНЕЦ вызова (v1 вставлял первым → SyntaxError).

Запуск:  venv\\Scripts\\python.exe tools\\patch_ruff_plw1510.py [--apply]
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\XiaoZhi-PC")
RUFF = str(ROOT / "venv" / "Scripts" / "ruff.exe")
EXCLUDES = "xiaozhi-esp32,venv,backups,archive"
APPLY = "--apply" in sys.argv


def offset(text: str, row: int, col: int) -> int:
    """Смещение (row, col) — 1-based, как в ruff."""
    lines = text.split("\n")
    return sum(len(x) + 1 for x in lines[: row - 1]) + col - 1


def find_close_paren(text: str, open_paren: int) -> int:
    """Индекс закрывающей скобки вызова (учитывает строки и комментарии)."""
    depth = 0
    i = open_paren
    in_str: str | None = None
    while i < len(text):
        ch = text[i]
        if in_str:
            if ch == "\\":
                i += 2
                continue
            if ch == in_str:
                in_str = None
        elif ch == "#":
            nl = text.find("\n", i)
            i = len(text) if nl < 0 else nl
            continue
        elif ch in "\"'":
            in_str = ch
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def ruff_sites() -> list[dict]:
    proc = subprocess.run(
        [RUFF, "check", ".", "--exclude", EXCLUDES, "--select", "PLW1510",
         "--output-format", "json", "--no-cache"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    raw = proc.stdout.strip() or "[]"
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        print("не разобрал вывод ruff:", raw[:300])
        return []


def main() -> int:
    sites = ruff_sites()
    if not sites:
        print("PLW1510: сайтов не найдено — нечего править")
        return 0

    by_file: dict[Path, list[dict]] = {}
    for d in sites:
        path = Path(d["filename"])
        if not path.is_absolute():
            path = ROOT / path
        by_file.setdefault(path, []).append(d)

    total = 0
    for path, items in by_file.items():
        text = path.read_bytes().decode("utf-8")  # байт-точно: не ломаем CRLF
        # правим с конца, чтобы смещения не съезжали
        for d in sorted(items, key=lambda x: (x["location"]["row"], x["location"]["column"]), reverse=True):
            start = offset(text, d["location"]["row"], d["location"]["column"])
            open_paren = text.find("(", start)
            if open_paren < 0:
                continue
            close = find_close_paren(text, open_paren)
            if close < 0:
                continue
            args = text[open_paren + 1 : close]
            if "check=" in args:
                continue
            separator = " " if args.strip().endswith(",") or not args.strip() else ", "
            text = text[:close] + separator + "check=False" + text[close:]
            total += 1
        if APPLY:
            path.write_bytes(text.encode("utf-8"))
        print(f"  {path.relative_to(ROOT)}: правок {len(items)}")

    print(("ИЗМЕНЕНО" if APPLY else "будет изменено (--apply)") + f": {total} вызовов в {len(by_file)} файлах")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
