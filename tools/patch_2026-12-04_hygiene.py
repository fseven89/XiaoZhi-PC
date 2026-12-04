# -*- coding: utf-8 -*-
r"""
Гигиена 2026-12-04: три правки, каждая проверяется перечитыванием файла.
A. dpapi_vault.py: os.environ[k] = v  ->  setdefault(k, v)   (.env главнее сейфа)
C. tests/conftest.py: изоляция боевых путей в tmp_path       (тесты не пишут в прод)
B. pc_agent.py: is_mutating без "docker "/"git ", ротация 20 -> 5, обход без клонов
Бэкап: $env:TEMP\xiaozhi_pre_hygiene_<ts>\ (вне репозитория, правило 15).
"""
import os
import shutil
import sys
import tempfile
import time

BASE = r"C:\XiaoZhi-PC"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_hygiene_{TS}")

EDITS = []


def read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def detect_nl(text):
    return "\r\n" if "\r\n" in text else "\n"


def backup(path):
    os.makedirs(BKP_DIR, exist_ok=True)
    dst = os.path.join(BKP_DIR, os.path.basename(path))
    shutil.copy2(path, dst)
    return dst


def patch(path, pairs, label):
    """pairs: список (old, new) в LF-виде. Возвращает True при успехе."""
    text = read(path)
    nl = detect_nl(text)
    orig = text
    for old, new in pairs:
        o = old.replace("\n", nl)
        n = new.replace("\n", nl)
        if o not in text:
            print(f"[FAIL] {label}: не найден фрагмент:\n---\n{old}\n---")
            return False
        if text.count(o) != 1:
            print(f"[FAIL] {label}: фрагмент встречается {text.count(o)} раз, нужно 1")
            return False
        text = text.replace(o, n)
    if text == orig:
        print(f"[SKIP] {label}: изменений нет")
        return True
    dst = backup(path)
    write(path, text)
    # контрольная проверка
    again = read(path)
    for old, new in pairs:
        n = new.replace("\n", nl)
        if n not in again:
            print(f"[FAIL] {label}: после записи фрагмент не читается")
            shutil.copy2(dst, path)
            print(f"[ROLLBACK] {path} восстановлен из {dst}")
            return False
    bom = open(path, "rb").read(3) == b"\xef\xbb\xbf"
    print(f"[OK] {label}: {os.path.basename(path)} изменён, BOM={bom}, бэкап={dst}")
    EDITS.append(os.path.basename(path))
    return True


# ---------- A. dpapi_vault.py ----------
p_dpapi = os.path.join(BASE, "dpapi_vault.py")
ok_a = patch(
    p_dpapi,
    [(
        "    for k, v in secrets.items():\n        if v:\n            os.environ[k] = v",
        "    for k, v in secrets.items():\n        if v:\n            os.environ.setdefault(k, v)",
    )],
    "A: dpapi setdefault",
)

# ---------- B. pc_agent.py ----------
p_agent = os.path.join(BASE, "pc_agent.py")
ok_b = patch(
    p_agent,
    [
        (
            '"new-item", "del ", "rm ", "docker ", "git ", ">"]',
            '"new-item", "del ", "rm ", ">"]',
        ),
        (
            "    for old_bkp in all_bkp[:-20]:",
            "    for old_bkp in all_bkp[:-5]:",
        ),
        (
            "        for root, _, files in os.walk(WORKSPACE_DIR):\n            for file in files:",
            "        skip_dirs = {\"xiaozhi-esp32\", \"managed_components\", \"venv\", \"ha-config\", \"backups\", \"__pycache__\"}\n"
            "        for root, dirs, files in os.walk(WORKSPACE_DIR):\n"
            "            dirs[:] = [d for d in dirs if d not in skip_dirs and not d.startswith(\"build\")]\n"
            "            for file in files:",
        ),
    ],
    "B: pc_agent mutating/rotation/walk",
)

# ---------- C. tests/conftest.py ----------
p_conf = os.path.join(BASE, "tests", "conftest.py")
CONFTEST = '''# -*- coding: utf-8 -*-
"""Изоляция тестов от боевых путей проекта (2026-12-04).

Без этого test_workspace_file_cycle создавал автобэкап всего workspace (~368 МБ),
а test_modes_switching менял боевой state.json.
"""
import sys

import pytest

sys.path.insert(0, r"C:\\XiaoZhi-PC")


@pytest.fixture(autouse=True)
def _isolate_prod_paths(tmp_path, monkeypatch):
    import pc_agent

    ws = tmp_path / "workspace"
    bk = tmp_path / "backups"
    ws.mkdir()
    bk.mkdir()

    monkeypatch.setattr(pc_agent, "WORKSPACE_DIR", str(ws), raising=False)
    monkeypatch.setattr(pc_agent, "BACKUPS_DIR", str(bk), raising=False)
    monkeypatch.setattr(pc_agent, "STATE_FILE", str(tmp_path / "state.json"), raising=False)
    monkeypatch.setattr(pc_agent, "AUDIT_FILE", str(tmp_path / "johnny_audit.jsonl"), raising=False)
    monkeypatch.setattr(pc_agent, "AI_AUDIT_FILE", str(tmp_path / "ai_decisions_audit.jsonl"), raising=False)
'''

ok_c = True
if os.path.exists(p_conf):
    print(f"[SKIP] C: {p_conf} уже существует, не перезаписываю")
    ok_c = False
else:
    os.makedirs(os.path.dirname(p_conf), exist_ok=True)
    write(p_conf, CONFTEST)
    again = read(p_conf)
    bom = open(p_conf, "rb").read(3) == b"\xef\xbb\xbf"
    if "_isolate_prod_paths" in again and not bom:
        print(f"[OK] C: tests/conftest.py создан (BOM={bom})")
        EDITS.append("tests/conftest.py")
    else:
        print("[FAIL] C: conftest.py создан некорректно")
        ok_c = False

print()
print("ИТОГ:", "все правки применены" if (ok_a and ok_b and ok_c) else "ЕСТЬ ОШИБКИ")
print("Изменено:", ", ".join(EDITS) if EDITS else "ничего")
print("Бэкап (вне репозитория):", BKP_DIR)
sys.exit(0 if (ok_a and ok_b and ok_c) else 1)
