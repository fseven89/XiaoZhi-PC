#!/usr/bin/env python3
"""P2.17/структура: переносит библиотечные модули в пакет core/ и правит импорты.

Что делает:
  1) git mv <модуль>.py core/<модуль>.py  (история сохраняется);
  2) создаёт core/__init__.py с описанием пакета;
  3) переписывает импорты во всех .py проекта:
       import M as A        -> from core import M as A
       import M             -> from core import M
       from M import X      -> from core.M import X
  4) печатает, что изменено.

Запуск: venv\\Scripts\\python.exe tools\\move_to_core.py [--apply]
Без --apply — только показывает план.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\XiaoZhi-PC")
APPLY = "--apply" in sys.argv

MODULES = [
    "redline_guard",
    "self_learning_engine",
    "system_analytics",
    "failover_power_grid",
    "cloud_sentinel",
    "vision_inbox",
    "dpapi_vault",
    "esp32_serial_logger",
    "local_voice_server",
]

SKIP_DIRS = {"venv", "xiaozhi-esp32", "backups", "archive", "node_modules", ".git", ".netlify"}

INIT_TEXT = '''"""Библиотечные модули контура (структура: корень — только точки входа).

Импорт: `from core import <модуль>`. Точки входа остаются в корне:
pc_agent.py, mcp_pipe.py, bridge_watchdog.py, ntfy_inbox_listener.py.
"""
'''


def rewrite_imports(text: str) -> tuple[str, int]:
    n = 0
    for m in MODULES:
        pats = [
            (re.compile(rf"^(\s*)import {m} as (\w+)\s*$", re.MULTILINE), rf"\1from core import {m} as \2"),
            (re.compile(rf"^(\s*)import {m}\s*$", re.MULTILINE), rf"\1from core import {m}"),
            (re.compile(rf"^(\s*)from {m} import (.+)$", re.MULTILINE), rf"\1from core.{m} import \2"),
        ]
        for pat, rep in pats:
            text, k = pat.subn(rep, text)
            n += k
    return text, n


def main() -> int:
    core = ROOT / "core"
    moves = [m for m in MODULES if (ROOT / f"{m}.py").exists()]

    if APPLY:
        core.mkdir(exist_ok=True)
        (core / "__init__.py").write_bytes(INIT_TEXT.encode("utf-8"))
    print(f"в core/ переносится: {len(moves)} модулей")

    for m in moves:
        if APPLY:
            r = subprocess.run(["git", "mv", f"{m}.py", f"core/{m}.py"], cwd=ROOT, capture_output=True, text=True, check=False)
            status = "ok" if r.returncode == 0 else f"ОШИБКА: {r.stderr.strip()[:80]}"
        else:
            status = "(план)"
        print(f"  {m}.py -> core/{m}.py  {status}")

    total_files = total_hits = 0
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        text = path.read_bytes().decode("utf-8")
        new, hits = rewrite_imports(text)
        if hits:
            total_files += 1
            total_hits += hits
            if APPLY:
                path.write_bytes(new.encode("utf-8"))
            print(f"  импорты: {rel} — {hits}")

    print(("ИЗМЕНЕНО" if APPLY else "будет изменено (--apply)") + f": импортов {total_hits} в {total_files} файлах")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
