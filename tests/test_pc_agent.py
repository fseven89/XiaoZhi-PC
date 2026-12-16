import os
import sys

sys.path.insert(0, r"C:\XiaoZhi-PC")
import pc_agent


def test_secret_redaction():
    os.environ["HA_TOKEN"] = "secret_token_999888777"
    masked = pc_agent._redact_secrets("Connecting with token secret_token_999888777 now")
    assert "secret_token_999888777" not in masked
    assert "[СКРЫТО]" in masked

def test_security_blocks_env():
    res = pc_agent.run_safe_powershell("Get-Content .env")
    assert ".env" in res and "LLM_API_KEY" not in res

def test_modes_switching():
    for m in ["combat", "companion", "entertainment"]:
        res = pc_agent.switch_assistant_mode(m)
        assert m in res.lower()
    pc_agent.switch_assistant_mode("companion")

def test_workspace_file_cycle():
    res_w = pc_agent.write_workspace_file("_pytest_tmp.txt", "hello johnny")
    assert "_pytest_tmp.txt" in res_w
    tmp_p = os.path.join(pc_agent.WORKSPACE_DIR, "_pytest_tmp.txt")
    assert os.path.exists(tmp_p)
    os.remove(tmp_p)

def test_phone_send_document_cyrillic_filename(monkeypatch):
    import pc_agent
    captured = {}
    class DummyResp:
        ok = True
        status_code = 200
        text = '{"ok": true}'
        def json(self): return {"ok": True}
    def fake_post(url, data=None, files=None, json=None, timeout=15):
        captured['files'] = files
        return DummyResp()
    def fake_put(url, data, headers, timeout):
        captured['ntfy_headers'] = headers
        return DummyResp()
    monkeypatch.setenv('TELEGRAM_BOT_TOKEN', '123:TEST')
    monkeypatch.setenv('TELEGRAM_ALLOWED_USER_ID', '99999')
    monkeypatch.setattr(pc_agent.requests, 'post', fake_post)
    res_tg = pc_agent.phone_send_document('Отчёт_Джонни.md', 'Привет мир')
    assert 'отправлен в Telegram' in res_tg
    assert captured['files']['document'][0] == 'Отчёт_Джонни.md'
    monkeypatch.delenv('TELEGRAM_BOT_TOKEN', raising=False)
    monkeypatch.setenv('PHONE_NTFY_TOPIC', 'test_topic_123')
    monkeypatch.setattr(pc_agent.requests, 'put', fake_put)
    res_ntfy = pc_agent.phone_send_document('Отчёт_Джонни.md', 'Привет мир')
    assert 'отправлен через резерв ntfy' in res_ntfy
    assert captured['ntfy_headers']['Filename'] == 'Otchyot_Dzhonni.md'
