# -*- coding: utf-8 -*-
"""Изоляция тестов от боевых путей проекта (2026-12-04).

Без этого test_workspace_file_cycle создавал автобэкап всего workspace (~368 МБ),
а test_modes_switching менял боевой state.json.
"""
import asyncio
import sys
from pathlib import Path

import pytest

# Корень репозитория (портативно: локально и в CI)
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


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
    monkeypatch.setattr(pc_agent, "_LLM_CACHE_FILE", str(tmp_path / "llm_cache.json"), raising=False)
