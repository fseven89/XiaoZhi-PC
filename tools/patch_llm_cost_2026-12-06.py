#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PATCH: оптимизация стоимости LLM-запросов (2026-12-06)
Автор патча: ассистент (Chatbox) для Курчицикого М.С (fseven89).

Что делает:
  1. pc_agent._call_gemini_proxy  -> дедуп-кэш по хэшу промпта (workspace/llm_cache.json, TTL 24ч)
                                    + логирование usage (tokens) в johnny_audit.jsonl
  2. pc_agent.compare_ai_brains   -> параметр use_cloud=False (по умолчанию облако НЕ дергаем)
  3. pc_agent.delegate_deep_task  -> параметр use_cloud=True; при False уходим в локальную Ollama
  4. pc_agent.run_full_system_audit -> параметр use_cloud=False, прокидывается ниже
  5. failover_power_grid.execute_with_avr -> параметр prefer_local=True (локальный генератор первым)

Безопасность: делает резервные копии в папку backups/ с отметкой времени.
Запуск:
  python tools\patch_llm_cost_2026-12-06.py            # сухой прогон (ничего не пишет)
  python tools\patch_llm_cost_2026-12-06.py --apply    # применить (с бэкапом)
"""
import os
import sys
import shutil
import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKUP_DIR = os.path.join(BASE_DIR, "backups")
STAMP = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
PY = os.path.join(BASE_DIR, "pc_agent.py")
FPG = os.path.join(BASE_DIR, "failover_power_grid.py")


# --------------------------------------------------------------------------
# 1. pc_agent.py : кэш-хелперы + новый _call_gemini_proxy
# --------------------------------------------------------------------------
OLD_CALL = '''def _call_gemini_proxy(sys_prompt: str, user_prompt: str, temp: float = 0.3) -> str:
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        return "Ошибка: LLM_API_KEY не задан в .env."
    url = "https://" + "api.proxyapi" + ".ru/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    for model_name in ["deepseek/deepseek-chat", "openai/gpt-4o-mini"]:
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
            return resp.json()["choices"][0]["message"]["content"].strip()
    raise RuntimeError(f"ProxyAPI ({resp.status_code}): {resp.text[:200]}")
'''

NEW_CALL = '''_LLM_CACHE_FILE = os.path.join(WORKSPACE_DIR, "llm_cache.json")
_LLM_CACHE_TTL = 86400  # 24 часа


def _llm_cache_key(sys_prompt: str, user_prompt: str, temp: float) -> str:
    import hashlib
    h = hashlib.sha256()
    h.update((sys_prompt or "").encode("utf-8"))
    h.update(b"\\x00")
    h.update((user_prompt or "").encode("utf-8"))
    h.update(b"\\x00")
    h.update(str(temp).encode("utf-8"))
    return h.hexdigest()[:32]


def _llm_cache_get(key: str):
    import json, time
    try:
        with open(_LLM_CACHE_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        rec = data.get(key)
        if rec and (time.time() - rec.get("ts", 0)) < _LLM_CACHE_TTL:
            return rec.get("answer")
    except Exception:
        pass
    return None


def _llm_cache_put(key: str, answer: str) -> None:
    import json, time
    try:
        data = {}
        if os.path.exists(_LLM_CACHE_FILE):
            with open(_LLM_CACHE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
        data[key] = {"ts": time.time(), "answer": answer}
        if len(data) > 200:
            for k in sorted(data, key=lambda x: data[x].get("ts", 0))[:-200]:
                del data[k]
        with open(_LLM_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def _call_gemini_proxy(sys_prompt: str, user_prompt: str, temp: float = 0.3) -> str:
    """Облачный вызов ProxyAPI (DeepSeek -> gpt-4o-mini) с дедуп-кэшем по хэшу промпта и логированием usage."""
    cache_key = _llm_cache_key(sys_prompt, user_prompt, temp)
    cached = _llm_cache_get(cache_key)
    if cached is not None:
        _log_event("proxyapi_cache_hit", {"key": cache_key}, "дедуп-кэш: облако не задействовано")
        return cached
    api_key = os.getenv("LLM_API_KEY", "").strip()
    if not api_key:
        return "Ошибка: LLM_API_KEY не задан в .env."
    url = "https://" + "api.proxyapi" + ".ru/v1/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_err = "нет попыток"
    for model_name in ["deepseek/deepseek-chat", "openai/gpt-4o-mini"]:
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
    raise RuntimeError(f"ProxyAPI: {last_err}")
'''

# 2. compare_ai_brains : use_cloud
OLD_CMP_SIG = '''def compare_ai_brains(task_prompt: str, send_to_phone: bool = False) -> str:
    """Прогоняет одну задачу через локальную Ollama (johnny-local) и облачный ProxyAPI (DeepSeek), сравнивает скорость и решения, сохраняя отчёт в workspace/ai_comparison.md."""
    import time
    nl = chr(10)
    t_loc = time.time()
    loc_ans = ask_local_ollama(task_prompt, "johnny-local")
    dt_loc = round(time.time() - t_loc, 2)

    t_cld = time.time()
    try:
        cld_ans = _call_gemini_proxy("Ты — технический эксперт. Ответь структурированно на русском языке.", task_prompt, 0.3)
    except Exception as e:
        cld_ans = f"Ошибка облака: {e}"
    dt_cld = round(time.time() - t_cld, 2)
    _log_ai_decision("proxyapi_cloud", "deepseek-chat", task_prompt, cld_ans, dt_cld, 0)
'''

NEW_CMP_SIG = '''def compare_ai_brains(task_prompt: str, send_to_phone: bool = False, use_cloud: bool = False) -> str:
    """Прогоняет задачу через локальную Ollama (johnny-local). Облачный ProxyAPI (DeepSeek) подключается только при use_cloud=True (экономия токенов по умолчанию)."""
    import time
    nl = chr(10)
    t_loc = time.time()
    loc_ans = ask_local_ollama(task_prompt, "johnny-local")
    dt_loc = round(time.time() - t_loc, 2)

    if use_cloud:
        t_cld = time.time()
        try:
            cld_ans = _call_gemini_proxy("Ты — технический эксперт. Ответь структурированно на русском языке.", task_prompt, 0.3)
        except Exception as e:
            cld_ans = f"Ошибка облака: {e}"
        dt_cld = round(time.time() - t_cld, 2)
        _log_ai_decision("proxyapi_cloud", "deepseek-chat", task_prompt, cld_ans, dt_cld, 0)
    else:
        cld_ans = "(облако отключено: use_cloud=False — экономия токенов)"
        dt_cld = 0.0
'''

# 3. delegate_deep_task : use_cloud
OLD_DELEG_SIG = 'def delegate_deep_task(goal: str, output_filename: str = "report.md", send_to_phone: bool = True) -> str:\n'
NEW_DELEG_SIG = 'def delegate_deep_task(goal: str, output_filename: str = "report.md", send_to_phone: bool = True, use_cloud: bool = True) -> str:\n'

OLD_DELEG_CALL = '''        report_text = _call_gemini_proxy(sys_prompt, f"ЗАДАЧА: {goal}" + nl + nl + "ДАННЫЕ ПРОЕКТА:" + nl + full_context, 0.1)
'''
NEW_DELEG_CALL = '''        full_prompt = f"ЗАДАЧА: {goal}" + nl + nl + "ДАННЫЕ ПРОЕКТА:" + nl + full_context
        if use_cloud:
            report_text = _call_gemini_proxy(sys_prompt, full_prompt, 0.1)
        else:
            report_text = ask_local_ollama(sys_prompt + nl + nl + full_prompt, "johnny-local")
'''

# 4. run_full_system_audit : use_cloud
OLD_AUDIT_SIG = 'def run_full_system_audit(send_to_phone: bool = True) -> str:\n'
NEW_AUDIT_SIG = 'def run_full_system_audit(send_to_phone: bool = True, use_cloud: bool = False) -> str:\n'

OLD_AUDIT_CALL = '''    cmp_res = compare_ai_brains(goal, send_to_phone=False)
    deep_res = delegate_deep_task(goal, output_filename="full_system_audit_v41.md", send_to_phone=send_to_phone)
'''
NEW_AUDIT_CALL = '''    cmp_res = compare_ai_brains(goal, send_to_phone=False, use_cloud=use_cloud)
    deep_res = delegate_deep_task(goal, output_filename="full_system_audit_v41.md", send_to_phone=send_to_phone, use_cloud=use_cloud)
'''

# 5. failover_power_grid.py : prefer_local
OLD_FPG = '''def execute_with_avr(prompt: str, sys_prompt: str = "Ты — точный технический ассистент проекта XiaoZhi-PC.") -> dict:
    """Каскадное выполнение задачи по схеме СБГЭ: ИБП (буфер) -> Ввод 1 -> АВР -> Ввод 2 -> ДГУ (Ollama)."""
    task_id = f"task_{int(time.time() * 1000)}"
    _save_ups_buffer(task_id, prompt, "UPS_BUFFERED")

    api_key = os.getenv("LLM_API_KEY", "").strip()
'''
NEW_FPG = '''def execute_with_avr(prompt: str, sys_prompt: str = "Ты — точный технический ассистент проекта XiaoZhi-PC.", prefer_local: bool = True) -> dict:
    """Каскад СБГЭ: [локальный генератор первым] -> Ввод 1 -> АВР -> Ввод 2 -> ДГУ.
    prefer_local=True (по умолчанию) экономит облачные токены: рутина идёт в локальную Ollama."""
    task_id = f"task_{int(time.time() * 1000)}"
    _save_ups_buffer(task_id, prompt, "UPS_BUFFERED")

    # --- ЛОКАЛЬНЫЙ ГЕНЕРАТОР ПЕРВЫМ (экономия облачных токенов) ---
    if prefer_local:
        t_loc = time.time()
        try:
            r0 = requests.post(
                "http://" + "127.0.0" + ".1:11434/api/chat",
                json={
                    "model": "johnny-local",
                    "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": prompt}],
                    "stream": False,
                    "keep_alive": "24h"
                },
                timeout=180
            )
            if r0.ok:
                ans0 = r0.json().get("message", {}).get("content", "").strip()
                ms0 = int((time.time() - t_loc) * 1000)
                _save_ups_buffer(task_id, prompt, "DONE_LOCAL_FIRST")
                _log_sbge("LOCAL_FIRST_OK", "GENERATOR_OLLAMA_LOCAL", "Выполнено локально (облако не задействовано)", ms0)
                return {"line": "ЛОКАЛЬНО / Ollama johnny-local (экономия)", "ms": ms0, "answer": ans0}
        except Exception as e0:
            _log_sbge("LOCAL_FIRST_FAIL", "FALLBACK_CLOUD", f"Локальный генератор недоступен: {str(e0)[:100]}", int((time.time() - t_loc) * 1000))

    api_key = os.getenv("LLM_API_KEY", "").strip()
'''

REPLACEMENTS = [
    ("pc_agent.py", "кэш-хелперы + _call_gemini_proxy с дедупом", PY, OLD_CALL, NEW_CALL),
    ("pc_agent.py", "compare_ai_brains: use_cloud=False", PY, OLD_CMP_SIG, NEW_CMP_SIG),
    ("pc_agent.py", "delegate_deep_task: сигнатура use_cloud", PY, OLD_DELEG_SIG, NEW_DELEG_SIG),
    ("pc_agent.py", "delegate_deep_task: локальный fallback", PY, OLD_DELEG_CALL, NEW_DELEG_CALL),
    ("pc_agent.py", "run_full_system_audit: сигнатура use_cloud", PY, OLD_AUDIT_SIG, NEW_AUDIT_SIG),
    ("pc_agent.py", "run_full_system_audit: прокид use_cloud", PY, OLD_AUDIT_CALL, NEW_AUDIT_CALL),
    ("failover_power_grid.py", "execute_with_avr: prefer_local=True", FPG, OLD_FPG, NEW_FPG),
]


def main():
    apply = "--apply" in sys.argv
    print("=== PATCH llm-cost 2026-12-06 ===")
    print("режим:", "APPLY (с бэкапом)" if apply else "DRY-RUN (только проверка)")

    contents = {}
    for fname, label, path, old, new in REPLACEMENTS:
        if path not in contents:
            with open(path, "r", encoding="utf-8") as f:
                contents[path] = f.read()

    ok = True
    for fname, label, path, old, new in REPLACEMENTS:
        cnt = contents[path].count(old)
        flag = "OK" if cnt == 1 else "!!"
        if cnt != 1:
            ok = False
        print(f"  [{flag}] {label}: найдено {cnt} совпадений")
        if cnt == 1 and apply:
            contents[path] = contents[path].replace(old, new, 1)

    if not ok:
        print("\nОСТАНОВ: не все фрагменты найдены по одному разу. Файлы не изменялись.")
        return 1

    if not apply:
        print("\nСухой прогон успешен: все 7 правок встанут корректно. Запусти с --apply.")
        return 0

    os.makedirs(BACKUP_DIR, exist_ok=True)
    for label, path in (("pc_agent.py", PY), ("failover_power_grid.py", FPG)):
        if path in contents:
            dst = os.path.join(BACKUP_DIR, f"{label}.{STAMP}.bak")
            shutil.copy2(path, dst)
            print(f"  бэкап: {os.path.basename(dst)}")
            with open(path, "w", encoding="utf-8", newline="\n") as f:
                f.write(contents[path])

    # верификация
    with open(PY, "r", encoding="utf-8") as f:
        py = f.read()
    with open(FPG, "r", encoding="utf-8") as f:
        fpg = f.read()
    checks = [
        ("_llm_cache_get определён", "_def _llm_cache_get" in py.replace("def _llm_cache_get", "_def _llm_cache_get")),
        ("дедуп-кэш вызывается", "_llm_cache_get(cache_key)" in py),
        ("compare_ai_brains use_cloud", "use_cloud: bool = False" in py),
        ("delegate use_cloud", "use_cloud: bool = True" in py),
        ("prefer_local в failover", "prefer_local: bool = True" in fpg),
    ]
    print("\n--- верификация ---")
    for name, cond in checks:
        print(f"  [{'OK' if cond else '!!'}] {name}")
    print("\nГотово. Перезапусти MCP-сервер, чтобы правки вступили в силу.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
