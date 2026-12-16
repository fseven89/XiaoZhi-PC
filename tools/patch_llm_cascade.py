"""patch_llm_cascade.py — каскад LLM: Cloudflare (бесплатный) -> ProxyAPI (платный).
Правит .env (LLM_BASE_URL/LLM_MODEL) и pc_agent.py (_call_gemini_proxy).
Бэкапы создаются автоматически в backups\\. Запуск: python tools\\patch_llm_cascade.py
"""
import os
import re
import shutil
import sys
from datetime import datetime

ROOT = r"C:\XiaoZhi-PC"
ENV = os.path.join(ROOT, ".env")
AGENT = os.path.join(ROOT, "pc_agent.py")
BACKUPS = os.path.join(ROOT, "backups")
ts = datetime.now().strftime("%Y%m%d_%H%M%S")

CF_URL = "https://api.cloudflare.com/client/v4/accounts/f6bd34d6591dc8d3d06bbc7b9ca2115f/ai/v1/chat/completions"
CF_MODEL = "@cf/meta/llama-3.1-8b-instruct"

# --- 1. Бэкапы ---
os.makedirs(BACKUPS, exist_ok=True)
shutil.copy2(ENV, os.path.join(BACKUPS, f".env.{ts}.bak"))
shutil.copy2(AGENT, os.path.join(BACKUPS, f"pc_agent.py.{ts}.bak"))
print(f"[OK] Бэкапы: .env.{ts}.bak, pc_agent.py.{ts}.bak")

# --- 2. .env: основной слот -> Cloudflare ---
with open(ENV, "r", encoding="utf-8") as f:
    env = f.read()

def set_kv(text, key, value):
    pat = re.compile(rf"^{key}=.*$", re.MULTILINE)
    if pat.search(text):
        return pat.sub(f"{key}={value}", text)
    return text + f"\n{key}={value}\n"

env = set_kv(env, "LLM_BASE_URL", CF_URL)
env = set_kv(env, "LLM_MODEL", CF_MODEL)
# LLM_API_KEY не трогаем — пользователь впишет CF-токен сам
with open(ENV, "w", encoding="utf-8") as f:
    f.write(env)
print("[OK] .env: LLM_BASE_URL -> Cloudflare, LLM_MODEL -> @cf/meta/llama-3.1-8b-instruct")
print("[!] LLM_API_KEY НЕ тронут — впиши свой Cloudflare API-токен в .env вручную.")

# --- 3. pc_agent.py: каскад Cloudflare -> ProxyAPI ---
with open(AGENT, "r", encoding="utf-8") as f:
    code = f.read()

old_block = '''    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        return "Ошибка: LLM_API_KEY не задан в .env."
    url = os.getenv("LLM_BASE_URL", "").strip() or "https://api.proxyapi.ru/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_err = "нет попыток"
    for model_name in [os.getenv("LLM_MODEL", "deepseek-flash").strip(), "openai/gpt-4o-mini"]:
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": temp
        }
        resp = requests.post(url, headers=headers, json=payload, timeout=60)
        if resp.ok:
            body = resp.json()
            answer = body["choices"][0]["message"]["content"].strip()
            _log_event("proxyapi_call", {"model": model_name, "usage": body.get("usage", {})},
                       f"prompt {len(user_prompt)} символов")
            _llm_cache_put(cache_key, answer)
            return answer
        last_err = f"{model_name}: {resp.status_code} {resp.text[:150]}"
    raise RuntimeError(f"ProxyAPI: {last_err}")'''

new_block = '''    # Каскад ИТ-СБГЭ: Ввод1 Cloudflare (бесплатно) -> АВР -> Ввод2 ProxyAPI (платно)
    inputs = [
        ("cloudflare", os.getenv("LLM_BASE_URL", "").strip(),
         os.getenv("LLM_API_KEY", "").strip(),
         [os.getenv("LLM_MODEL", "@cf/meta/llama-3.1-8b-instruct").strip()]),
        ("proxyapi", os.getenv("DEEPSEEK_BASE_URL", "").strip() or "https://api.proxyapi.ru/openai/v1/chat/completions",
         os.getenv("DEEPSEEK_API_KEY", "").strip(),
         [os.getenv("DEEPSEEK_MODEL", "gpt-4o-mini").strip()]),
    ]
    last_err = "нет попыток"
    for name, url, api_key, models in inputs:
        if not url or not api_key:
            last_err = f"{name}: URL/ключ не заданы"
            continue
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        for model_name in models:
            payload = {
                "model": model_name,
                "messages": [
                    {"role": "system", "content": sys_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": temp
            }
            try:
                resp = requests.post(url, headers=headers, json=payload, timeout=60)
            except Exception as e:
                last_err = f"{name}/{model_name}: {e}"
                continue
            if resp.ok:
                body = resp.json()
                answer = body["choices"][0]["message"]["content"].strip()
                _log_event("llm_cascade_call", {"input": name, "model": model_name,
                            "usage": body.get("usage", {})},
                           f"prompt {len(user_prompt)} символов")
                _llm_cache_put(cache_key, answer)
                return answer
            last_err = f"{name}/{model_name}: {resp.status_code} {resp.text[:150]}"
    raise RuntimeError(f"LLM-каскад: {last_err}")'''

if old_block not in code:
    print("[ОШИБКА] Исходный блок _call_gemini_proxy не найден — код уже изменён? Прервано.")
    sys.exit(1)

code = code.replace(old_block, new_block)
with open(AGENT, "w", encoding="utf-8") as f:
    f.write(code)
print("[OK] pc_agent.py: _call_gemini_proxy -> каскад Cloudflare -> ProxyAPI")

# --- 4. Верификация ---
with open(AGENT, "r", encoding="utf-8") as f:
    check = f.read()
assert "Каскад ИТ-СБГЭ" in check, "Каскад не применился!"
assert "cloudflare" in check and "proxyapi" in check
with open(ENV, "r", encoding="utf-8") as f:
    env_check = f.read()
assert CF_URL in env_check and CF_MODEL in env_check
print("[OK] Верификация: каскад в коде, Cloudflare в .env — подтверждено.")
print(f"[DONE] Бэкапы в backups\\ (*.{ts}.bak). Откат: скопируй обратно.")