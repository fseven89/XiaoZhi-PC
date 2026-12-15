# -*- coding: utf-8 -*-
"""P1.5: +6 тестов покрытия (бэкап, порог wake word, Worker-трубы, sync, preflight, redline).

Изоляция от боевых путей — через conftest._isolate_prod_paths (autouse).
"""
import json
import os
import re
import subprocess
import sys

import pytest

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pc_agent
from redline_guard import RedLineGuard


# --- 1. Бэкап: создание + ротация (хранится не более 5) ---
def test_backup_create_and_rotation(tmp_path, monkeypatch):
    bk = tmp_path / "backups2"
    bk.mkdir()
    monkeypatch.setattr(pc_agent, "BACKUPS_DIR", str(bk))
    # Фиктивные файлы для архивации
    for name in ["pc_agent.py", "state.json", "README.md"]:
        (tmp_path / name).write_text("x", encoding="utf-8")
    # Создаём 7 бэкапов подряд
    names = []
    for i in range(7):
        names.append(pc_agent._create_auto_backup(f"t{i}"))
    zips = sorted(bk.glob("backup_*.zip"))
    # Ротация: осталось не более 5
    assert len(zips) <= 5, f"ротация не сработала: {len(zips)} архивов"
    # Последний бэкап существует и валиден
    import zipfile
    with zipfile.ZipFile(zips[-1]) as zf:
        assert zf.testzip() is None


# --- 2. Порог wake word: нижняя граница 0.30 (регрессия правила 04.12) ---
def test_wake_word_threshold_floor():
    path = ROOT / "xiaozhi-esp32" / "main" / "audio" / "wake_words" / "custom_wake_word.cc"
    if not path.exists():
        pytest.skip("xiaozhi-esp32 не в этом репозитории (клон отдельно)")
    src = path.read_text(encoding="utf-8")
    # Нижняя граница 0.30 присутствует
    assert "threshold_ < 0.30f" in src, "порог 0.30 не найден в custom_wake_word.cc"
    # Старый потолок 0.45 как КОД удалён (регрессия: молчаливый откат выше 0.45).
    # Упоминания 0.45 допустимы только в комментариях-объяснениях.
    code_lines = [l for l in src.splitlines() if not l.strip().startswith("//")]
    assert not any("0.45" in l for l in code_lines), "потолок 0.45 остался в коде (не в комментарии)"
    # Комментарий-объяснение на месте
    assert "БЕЗ потолка 0.45" in src


# --- 3. Worker-трубы: stdin->ws и ws->stdout (расширение test_mcp_pipe) ---
@pytest.mark.asyncio
async def test_pipe_handles_mixed_line_endings():
    """Труба не должна ломаться на CRLF и пустых строках."""
    import mcp_pipe

    class FakeStdout:
        def __init__(self, lines):
            self._lines = list(lines)

        async def readline(self):
            return self._lines.pop(0) if self._lines else b""

    class FakeStdin:
        def __init__(self):
            self.written = []

        def write(self, data):
            self.written.append(data)

        async def drain(self):
            pass

    class FakeProc:
        def __init__(self, out_lines=b""):
            self.stdout = FakeStdout(out_lines)
            self.stdin = FakeStdin()

    class FakeWS:
        def __init__(self, incoming=None):
            self._incoming = list(incoming or [])
            self.sent = []

        async def send(self, msg):
            self.sent.append(msg)

        def __aiter__(self):
            return self

        async def __anext__(self):
            if self._incoming:
                return self._incoming.pop(0)
            raise StopAsyncIteration

    # CRLF + пустые строки: пустая строка НЕ конец (конец = EOF), но strip() её отбрасывает
    proc = FakeProc([b'{"a":1}\r\n', b"\r\n", b"plain\n", b""])
    ws = FakeWS()
    await mcp_pipe.pipe_stdin_to_ws(proc, ws)
    # Пустые строки отбрасываются strip(); CRLF-хвосты обрезаны; EOF = конец
    assert ws.sent == ['{"a":1}', "plain"]

    # ws->stdout: команды с CRLF
    proc2 = FakeProc()
    ws2 = FakeWS(incoming=["cmd1\r\n", "cmd2"])
    await mcp_pipe.pipe_ws_to_stdout(proc2, ws2)
    assert proc2.stdin.written == [b"cmd1\r\n\n", b"cmd2\n"]


# --- 4. sync_johnny.ps1: синтаксис + обязательные шаги ---
def test_sync_johnny_syntax_and_steps():
    path = str(ROOT / "sync_johnny.ps1")
    # Синтаксис валиден
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"$null = [System.Management.Automation.Language.Parser]::ParseFile('{path}', [ref]$null, [ref]$null); 'OK'"],
        capture_output=True, text=True, timeout=30)
    assert "OK" in r.stdout, f"синтаксис sync_johnny.ps1 сломан: {r.stderr}"
    src = open(path, encoding="utf-8-sig").read()
    # Все 5 шагов на месте
    for step in ["[1/5]", "[2/5]", "[3/5]", "[4/5]", "[5/5]"]:
        assert step in src, f"шаг {step} отсутствует"
    # Ключевые действия: pytest, перезапуск моста, MASTER_CONTEXT, git
    assert "pytest" in src
    assert "MASTER_CONTEXT" in src
    assert "bridge_watchdog" in src


# --- 5. preflight_johnny.ps1: синтаксис + 9 разделов проверки ---
def test_preflight_syntax_and_sections():
    path = str(ROOT / "tools" / "preflight_johnny.ps1")
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         f"$null = [System.Management.Automation.Language.Parser]::ParseFile('{path}', [ref]$null, [ref]$null); 'OK'"],
        capture_output=True, text=True, timeout=30)
    assert "OK" in r.stdout, f"синтаксис preflight сломан: {r.stderr}"
    src = open(path, encoding="utf-8-sig").read()
    # 9 разделов: контур, порты, мост, облако, docker, плата, питание, бэкапы, автозапуск
    for section in ["Контур ПК", "Порты", "Мост", "Облако", "Docker", "Плата", "Питание", "Бэкапы", "Автозапуск"]:
        assert section in src, f"раздел '{section}' отсутствует в preflight"
    # Режим -Fix присутствует
    assert "-Fix" in src


# --- 6. Redline: DLP-блокировка секрета в команде + истечение кода ---
def test_redline_dlp_blocks_secret_in_command():
    guard = RedLineGuard()
    # Команда с секретом в аргументе → DLP_BLOCK (не POINT_OF_NO_RETURN)
    status, reason, code = guard.analyze_command(
        "echo ghp_1234567890abcdef1234567890abcdef1234")
    assert status == "DLP_BLOCK", f"ожидался DLP_BLOCK, получен {status}"
    assert code is None


def test_redline_confirmation_expires():
    guard = RedLineGuard(ttl_seconds=0)  # мгновенное истечение
    status, _, code = guard.analyze_command("Remove-Item C:\\Windows -Recurse")
    assert status == "POINT_OF_NO_RETURN"
    # Код сразу истёк → подтверждение невозможно
    assert guard.verify_confirmation(code) is None