# -*- coding: utf-8 -*-
"""Тесты моста mcp_pipe.py (async-трубы облако <-> pc_agent). Этап 1 плана «Грамотность».

WebSocket и дочерний процесс замоканы фейками — реальная сеть не нужна.
"""
import asyncio

import pytest
import websockets

import mcp_pipe


@pytest.fixture(autouse=True)
def _isolate_heartbeat(tmp_path, monkeypatch):
    monkeypatch.setattr(mcp_pipe, "HEARTBEAT_PATH", str(tmp_path / "hb"))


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
    def __init__(self, incoming=None, send_exc=None):
        self._incoming = list(incoming or [])
        self._send_exc = send_exc
        self.sent = []
        self.closed = False
        self.pinged = False

    async def send(self, msg):
        if self._send_exc:
            raise self._send_exc
        self.sent.append(msg)

    def __aiter__(self):
        return self

    async def __anext__(self):
        if self._incoming:
            return self._incoming.pop(0)
        # Имитируем закрытие соединения после всех сообщений
        raise StopAsyncIteration

    async def ping(self):
        self.pinged = True

        async def _pong():
            return None

        return _pong()

    async def close(self):
        self.closed = True


# --- 1. stdout дочернего процесса -> ws.send, пустая строка = конец ---
@pytest.mark.asyncio
async def test_stdin_to_ws_forwards_lines():
    proc = FakeProc([b'{"tool":"x"}\n', b"second\n", b""])
    ws = FakeWS()
    await mcp_pipe.pipe_stdin_to_ws(proc, ws)
    assert ws.sent == ['{"tool":"x"}', "second"]


# --- 2. Мёртвое соединение (timeout 20с) -> выход без зависания ---
@pytest.mark.asyncio
async def test_stdin_to_ws_dead_connection_exits():
    proc = FakeProc([b"data\n", b"more\n"])
    ws = FakeWS(send_exc=asyncio.TimeoutError())
    await asyncio.wait_for(mcp_pipe.pipe_stdin_to_ws(proc, ws), timeout=2)
    # вышли после первого же таймаута, вторую строку не отправили
    assert ws.sent == []


# --- 3. Команды из облака -> stdin дочернего процесса ---
@pytest.mark.asyncio
async def test_ws_to_stdout_writes_to_child():
    proc = FakeProc()
    ws = FakeWS(incoming=["cmd1", b"cmd2-bytes"])
    await mcp_pipe.pipe_ws_to_stdout(proc, ws)
    assert proc.stdin.written == [b"cmd1\n", b"cmd2-bytes\n"]


# --- 4. health_loop: неудачный ping -> close и выход ---
@pytest.mark.asyncio
async def test_health_loop_closes_on_ping_failure(monkeypatch):
    async def fast_sleep(_):
        return None

    monkeypatch.setattr(mcp_pipe.asyncio, "sleep", fast_sleep)

    class DeadWS(FakeWS):
        async def ping(self):
            raise OSError("socket gone")

    ws = DeadWS()
    await asyncio.wait_for(mcp_pipe.health_loop(ws), timeout=2)
    assert ws.closed is True


# --- 5. heartbeat: пишется число-метка времени ---
def test_touch_heartbeat_writes_timestamp():
    mcp_pipe._touch_heartbeat()
    val = open(mcp_pipe.HEARTBEAT_PATH, encoding="utf-8").read().strip()
    assert val.isdigit()