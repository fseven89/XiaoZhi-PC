# -*- coding: utf-8 -*-
"""P0.13: авторизация локального инбокса :8787 (аудит 15.12.2026, M1)."""
import ntfy_inbox_listener as inbox


class FakeHeaders:
    def __init__(self, d=None):
        self._d = {k.lower(): v for k, v in (d or {}).items()}

    def get(self, key, default=None):
        return self._d.get(key.lower(), default)


def test_no_token_configured_allows(monkeypatch):
    monkeypatch.setattr(inbox, "INBOX_UPLOAD_TOKEN", "", raising=False)
    assert inbox._inbox_token_ok("/", FakeHeaders()) is True
    assert inbox._inbox_token_ok("/?k=что угодно", FakeHeaders()) is True


def test_token_via_header(monkeypatch):
    monkeypatch.setattr(inbox, "INBOX_UPLOAD_TOKEN", "sekret-123", raising=False)
    assert inbox._inbox_token_ok("/", FakeHeaders({"X-Inbox-Token": "sekret-123"})) is True
    assert inbox._inbox_token_ok("/", FakeHeaders({"X-Inbox-Token": "неверный"})) is False
    assert inbox._inbox_token_ok("/", FakeHeaders()) is False


def test_token_via_query(monkeypatch):
    monkeypatch.setattr(inbox, "INBOX_UPLOAD_TOKEN", "sekret-123", raising=False)
    assert inbox._inbox_token_ok("/?k=sekret-123", FakeHeaders()) is True
    assert inbox._inbox_token_ok("/upload?k=sekret-123", FakeHeaders()) is True
    assert inbox._inbox_token_ok("/?k=другой", FakeHeaders()) is False
    assert inbox._inbox_token_ok("/", FakeHeaders()) is False


def test_size_limit_constant():
    assert inbox.INBOX_MAX_BYTES == 25 * 1024 * 1024
