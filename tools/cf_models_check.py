# -*- coding: utf-8 -*-
"""Проверка Ввода №1 (Cloudflare Workers AI): жива ли настроенная модель + живые кандидаты.

Запуск: venv\\Scripts\\python.exe tools\\cf_models_check.py
Зачем: провайдер снимает модели (HTTP 410 Gone), каскад тогда молча уходит на платный резерв.
Код возврата: 0 — модель жива; 1 — модель отказала (нужно переключить `LLM_MODEL`).
"""
import os
import sys
import pathlib
import requests
from dotenv import load_dotenv

ROOT = pathlib.Path(r"C:\XiaoZhi-PC")
load_dotenv(ROOT / ".env", override=True)

url = os.getenv("LLM_BASE_URL", "").strip()
key = os.getenv("LLM_API_KEY", "").strip()
acc = url.split("/accounts/")[1].split("/")[0] if "/accounts/" in url else ""
print("account:", acc[:8] + "..." if acc else "НЕТ", "| url/key:", bool(url), bool(key))

h = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
base = f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1"

r = requests.get(base + "/models", headers=h, timeout=30)
print("GET /models ->", r.status_code)
cands = []
if r.ok:
    data = r.json()
    items = data.get("data") or data.get("result") or []
    ids = [str(m.get("id") or m.get("name")) for m in items if isinstance(m, dict)]
    print("всего моделей:", len(ids))
    kw = ("llama-3", "llama-4", "qwen", "mistral", "gemma", "deepseek", "instruct")
    cands = [i for i in ids if any(k in i.lower() for k in kw)]
    print("кандидатов:", len(cands))
    for i in cands[:20]:
        print("   -", i)

print("\n=== проба chat completions ===")
probe = ["@cf/meta/llama-3.1-8b-instruct-fast", "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
         "@cf/meta/llama-3.1-8b-instruct", "@cf/qwen/qwen2.5-coder-32b-instruct"]
for m in (cands[:4] if cands else probe):
    try:
        rr = requests.post(base + "/chat/completions", headers=h,
                           json={"model": m, "messages": [{"role": "user", "content": "скажи ок"}], "max_tokens": 5},
                           timeout=45)
        body = rr.text[:120].replace("\n", " ")
        print(f"  {m}: HTTP {rr.status_code} {body}")
    except Exception as e:
        print(f"  {m}: ERR {str(e)[:90]}")

cfg = os.getenv("LLM_MODEL", "").strip()
print("\n=== вердикт по настроенной модели ===")
ok = False
if cfg:
    try:
        rr = requests.post(base + "/chat/completions", headers=h,
                           json={"model": cfg, "messages": [{"role": "user", "content": "ок"}], "max_tokens": 3},
                           timeout=45)
        ok = rr.status_code == 200
        print(f"  {cfg}: HTTP {rr.status_code}")
    except Exception as e:
        print(f"  {cfg}: ERR {str(e)[:90]}")
print("ВЕРДИКТ:", "ОК" if ok else "ПРОБЛЕМА — переключить LLM_MODEL в .env")
sys.exit(0 if ok else 1)
