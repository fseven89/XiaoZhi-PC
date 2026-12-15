# -*- coding: utf-8 -*-
"""P0.12: редакция секретов в аудит-логе (находка аудита 15.12.2026, H1).

Сэмплы собираются из частей намеренно: чтобы сканер секретов (tools/audit_project.ps1)
не принимал сам тест-файл за утечку.
"""
import pc_agent

FAKE_SK = "sk-" + "abcdefghijklmnop" + "123456"
FAKE_JWT = "eyJhbGciOiJIUzI1NiJ9." + "eyJ1c2VySWQiOjF9" + ".tVr9WI3zHyQ3"
FAKE_BOT = "bot" + "1234567890" + ":AAF-abcdefghijklmnopqrstuvwxyz"
FAKE_CF = "cfut_" + "abcdefghijklmnop" + "1234"


def test_redact_masks_env_values(monkeypatch):
    monkeypatch.setenv("HA_TOKEN", "abcdef1234567890abcdef")
    out = pc_agent._redact_secrets("токен: abcdef1234567890abcdef конец")
    assert "abcdef1234567890abcdef" not in out
    assert "[СКРЫТО]" in out


def test_redact_masks_patterns():
    raw = " ".join([FAKE_SK, FAKE_JWT, FAKE_BOT, FAKE_CF])
    out = pc_agent._redact_secrets(raw)
    assert FAKE_SK not in out
    assert FAKE_JWT not in out
    assert FAKE_BOT not in out
    assert FAKE_CF not in out
    assert "[СКРЫТО" in out


def test_redact_obj_recursive():
    obj = {
        "command": "curl -H 'Authorization: Bearer " + FAKE_JWT + "'",
        "backup": "backup_20261215.zip",
        "nested": [FAKE_SK, 5, None],
    }
    out = pc_agent._redact_obj(obj)
    assert FAKE_JWT not in out["command"]
    assert out["backup"] == "backup_20261215.zip"      # не секрет — не портим
    assert FAKE_SK not in out["nested"][0]
    assert out["nested"][1] == 5 and out["nested"][2] is None


def test_log_event_writes_redacted_args(tmp_path, monkeypatch):
    audit = tmp_path / "audit.jsonl"
    monkeypatch.setattr(pc_agent, "AUDIT_FILE", str(audit), raising=False)
    monkeypatch.setattr(pc_agent, "_rotate_if_big", lambda *_a, **_k: None, raising=False)
    pc_agent._log_event("run_safe_powershell", {"command": "echo " + FAKE_SK}, "ok")
    written = audit.read_text(encoding="utf-8")
    assert FAKE_SK not in written
    assert "[СКРЫТО]" in written
