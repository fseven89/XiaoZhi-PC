# -*- coding: utf-8 -*-
"""Тесты каскада СБГЭ (failover_power_grid.py). Этап 1 плана «Грамотность».

Все HTTP-вызовы замоканы — тесты не требуют сети, Ollama и облака.
"""
import json

import pytest

import failover_power_grid as fg


class FakeResp:
    def __init__(self, ok=True, payload=None, text="", status=200):
        self.ok = ok
        self._payload = payload or {}
        self.text = text
        self.status_code = status

    def json(self):
        return self._payload


@pytest.fixture(autouse=True)
def _isolate_paths(tmp_path, monkeypatch):
    """Буфер ИБП и аудит-лог — в tmp_path, чтобы не трогать боевые файлы."""
    monkeypatch.setattr(fg, "UPS_BUFFER_FILE", str(tmp_path / "ups_buffer.json"))
    monkeypatch.setattr(fg, "FAILOVER_LOG", str(tmp_path / "failover.jsonl"))
    monkeypatch.setenv("LLM_API_KEY", "test-key")


def _local_ok(url, **kw):
    assert "11434" in url
    return FakeResp(payload={"message": {"content": " ответ локально "}})


def _cloud_ok(url, **kw):
    body = kw["json"]
    model = body["model"]
    if model == "deepseek/deepseek-chat":
        return FakeResp(payload={"choices": [{"message": {"content": "deep"}}]})
    return FakeResp(payload={"choices": [{"message": {"content": "gpt"}}]})


def _boom(url, **kw):
    raise ConnectionError("нет сети")


# --- 1. Локальный генератор первым (экономия токенов) ---
def test_local_first_ok(monkeypatch):
    monkeypatch.setattr(fg.requests, "post", _local_ok)
    r = fg.execute_with_avr("привет", prefer_local=True)
    assert "ЛОКАЛЬНО" in r["line"]
    assert r["answer"] == "ответ локально"


def test_local_skipped_when_prefer_local_false(monkeypatch):
    calls = []

    def post(url, **kw):
        calls.append(url)
        return _cloud_ok(url, **kw)

    monkeypatch.setattr(fg.requests, "post", post)
    monkeypatch.setenv("LLM_API_KEY", "test_key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.proxyapi.ru/openai/v1/chat/completions")
    monkeypatch.setattr(fg.requests, "post", post)
    r = fg.execute_with_avr("привет", prefer_local=False)
    assert "ВВОД №1" in r["line"]
    assert not any("11434" in u for u in calls)


# --- 2. АВР: Ввод №1 упал -> Ввод №2 ---
def test_avr_failover_to_input2(monkeypatch):
    monkeypatch.setenv("LLM_MODEL", "deepseek/deepseek-chat")
    monkeypatch.setenv("LLM_API_KEY", "test_key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.proxyapi.ru/openai/v1/chat/completions")
    def post(url, **kw):
        if "11434" in url:
            raise ConnectionError("ollama down")
        if kw["json"]["model"] == "deepseek/deepseek-chat":
            raise ConnectionError("ввод 1 упал")
        return FakeResp(payload={"choices": [{"message": {"content": "gpt"}}]})

    monkeypatch.setattr(fg.requests, "post", post)
    monkeypatch.setenv("LLM_API_KEY", "test_key")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.proxyapi.ru/openai/v1/chat/completions")
    monkeypatch.setattr(fg.requests, "post", post)
    r = fg.execute_with_avr("привет", prefer_local=False)
    assert "ВВОД №2" in r["line"]
    assert r["answer"] == "gpt"


# --- 3. Полный блэкаут: все вводы и ДГУ легли ---
def test_total_blackout(monkeypatch):
    monkeypatch.setattr(fg.requests, "post", _boom)
    r = fg.execute_with_avr("привет", prefer_local=False)
    assert "АВАРИЯ" in r["line"]
    assert "Критический отказ" in r["answer"]


# --- 4. Буфер ИБП: не более 30 записей ---
def test_ups_buffer_capped_at_30():
    for i in range(35):
        fg._save_ups_buffer(f"task_{i}", "prompt", "UPS_BUFFERED")
    data = json.loads(open(fg.UPS_BUFFER_FILE, encoding="utf-8").read())
    assert len(data) == 30
    assert "task_34" in data  # свежие остались
    assert "task_4" not in data  # старые вытеснены


# --- 5. Аудит-лог пишется и не роняет вызов ---
def test_audit_log_written(tmp_path):
    monkey_local = _local_ok
    import failover_power_grid as m
    m.requests.post = monkey_local  # noqa - временная подмена внутри теста
    try:
        m.execute_with_avr("тест")
    finally:
        pass
    lines = open(fg.FAILOVER_LOG, encoding="utf-8").read().strip().splitlines()
    entry = json.loads(lines[-1])
    assert entry["event"] == "LOCAL_FIRST_OK"
    assert entry["active_line"] == "GENERATOR_OLLAMA_LOCAL"


# --- 6. Телеметрия не падает без сети ---
def test_telemetry_offline(monkeypatch):
    def get(url, **kw):
        raise ConnectionError("нет сети")

    monkeypatch.setattr(fg.requests, "get", get)
    text = fg.get_sbge_telemetry()
    assert "ОФЛАЙН" in text
    assert "Ключ активен" in text