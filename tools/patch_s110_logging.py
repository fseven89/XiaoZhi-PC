#!/usr/bin/env python3
"""P2.16 (M3): глухие `except: pass` → логируемые.

RUFF для S110/S112 указывает на строку `except` (проверено эмпирически), поэтому:
  * берём тело обработчика (первую непустую строку ниже),
  * при `pass` → добавляем `as e` в `except` и заменяем `pass` на вызов логгера,
  * при `continue` (S112) → вставляем лог перед `continue`,
  * имя функции берётся из объемлющего `def` — сообщение содержит источник.

Смысл не меняется (ошибка по-прежнему подавляется), но перестаёт быть невидимой.

Запуск:  venv\\Scripts\\python.exe tools\\patch_s110_logging.py [--apply]
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(r"C:\XiaoZhi-PC")
RUFF = str(ROOT / "venv" / "Scripts" / "ruff.exe")
EXCLUDES = "xiaozhi-esp32,venv,backups,archive"
APPLY = "--apply" in sys.argv

# Чем логировать в каждом файле (подставляются {func} и {e})
LOGGERS = {
    "bridge_watchdog.py": '_log("{func}: подавлена ошибка", repr(e))',
    "pc_agent.py": '_log_exception(e, "{func}")',
    "mcp_pipe.py": 'logger.debug("{func}: подавлено: %s", e)',
    "ntfy_inbox_listener.py": '_log_inbox(f"{func}: подавлено: {{e!r}}")',
    "esp32_serial_logger.py": '_log(f"{func}: подавлено: {{e!r}}")',
    # файлы без своего логгера — подкладываем модульный (см. ensure_logger)
    "self_learning_engine.py": 'log.debug("{func}: подавлено: %s", e)',
    "system_analytics.py": 'log.debug("{func}: подавлено: %s", e)',
    "failover_power_grid.py": 'log.debug("{func}: подавлено: %s", e)',
    "cloud_sentinel.py": 'log.debug("{func}: подавлено: %s", e)',
}
NEED_MODULE_LOGGER = {"self_learning_engine.py", "system_analytics.py", "failover_power_grid.py", "cloud_sentinel.py"}

DEF_RE = re.compile(r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)\s*\(")
EXC_RE = re.compile(r"^(\s*)except\b(.*?):(\s*#.*)?$")


def enclosing_func(lines: list[str], idx: int) -> str:
    for j in range(idx - 1, -1, -1):
        m = DEF_RE.match(lines[j])
        if m:
            return m.group(1)
    return "<module>"


def ruff_sites() -> list[dict]:
    proc = subprocess.run(
        [RUFF, "check", ".", "--exclude", EXCLUDES, "--select", "S110,S112",
         "--output-format", "json", "--no-cache"],
        cwd=ROOT, capture_output=True, text=True, check=False,
    )
    try:
        return json.loads(proc.stdout.strip() or "[]")
    except json.JSONDecodeError:
        print("не разобрал вывод ruff")
        return []


def indent_of(line: str) -> str:
    return line[: len(line) - len(line.lstrip())]


def add_as_e(line: str) -> str:
    """`except Exception:` → `except Exception as e:` (сохраняя CR и комментарий)."""
    m = EXC_RE.match(line.rstrip("\r\n"))
    if not m or " as " in m.group(2):
        return line
    eol = "\r" if line.endswith("\r") else ""
    target = m.group(2) if m.group(2).strip() else " Exception"
    return m.group(1) + "except" + target + " as e:" + (m.group(3) or "") + eol


def ensure_logger(lines: list[str], stem: str) -> None:
    """Добавляет `import logging` и `log = logging.getLogger(...)` после блока импортов."""
    text = "\n".join(lines)
    last_import = 0
    for i, line in enumerate(lines[:120]):
        if re.match(r"^(import|from)\s", line):
            last_import = i
    if "import logging" not in text:
        lines.insert(last_import + 1, "import logging")
        last_import += 1
    if not re.search(r"^log\s*=", text, re.MULTILINE):
        lines.insert(last_import + 1, "")
        lines.insert(last_import + 2, f'log = logging.getLogger("XiaoZhi-{stem}")')


def patch_file(path: Path, items: list[dict]) -> tuple[int, int]:
    text = path.read_bytes().decode("utf-8")
    tmpl = LOGGERS[path.name]
    lines = text.split("\n")
    patched = skipped = 0

    for d in sorted(items, key=lambda x: x["location"]["row"], reverse=True):
        row = d["location"]["row"]
        except_idx = row - 1
        if except_idx >= len(lines):
            skipped += 1
            continue
        if not lines[except_idx].strip().startswith("except"):
            skipped += 1
            continue
        # тело обработчика — первая непустая строка ниже
        body_idx = next((j for j in range(except_idx + 1, min(len(lines), except_idx + 4)) if lines[j].strip()), None)
        if body_idx is None:
            skipped += 1
            continue
        body = lines[body_idx].strip()
        indent = indent_of(lines[body_idx])
        func = enclosing_func(lines, except_idx)
        log_line = indent + tmpl.format(func=func)

        if body.startswith("pass"):
            lines[except_idx] = add_as_e(lines[except_idx])
            lines[body_idx] = log_line
            patched += 1
        elif body.startswith("continue"):
            lines[except_idx] = add_as_e(lines[except_idx])
            lines.insert(body_idx, log_line)
            patched += 1
        else:
            skipped += 1

    if patched:
        if path.name in NEED_MODULE_LOGGER:
            ensure_logger(lines, path.stem)  # вставка импорта — ПОСЛЕ правок, иначе строки разъезжаются
        if APPLY:
            path.write_bytes("\n".join(lines).encode("utf-8"))
    return patched, skipped


def main() -> int:
    sites = ruff_sites()
    by_file: dict[Path, list[dict]] = {}
    unhandled: dict[str, int] = {}
    for d in sites:
        path = Path(d["filename"])
        if not path.is_absolute():
            path = ROOT / path
        if path.name not in LOGGERS:
            unhandled[path.name] = unhandled.get(path.name, 0) + 1
            continue
        by_file.setdefault(path, []).append(d)

    total = 0
    for path, items in by_file.items():
        n, sk = patch_file(path, items)
        total += n
        print(f"  {path.relative_to(ROOT)}: правок {n}" + (f", не тронуто {sk}" if sk else ""))
    if unhandled:
        print("  (файлы без шаблона логгера — вручную):", ", ".join(f"{k}×{v}" for k, v in unhandled.items()))
    print(("ИЗМЕНЕНО" if APPLY else "будет изменено (--apply)") + f": {total} сайтов")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
