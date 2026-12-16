"""AI-бенчмарк: 3 задачи x 3 модели (замеры для docs/AI_BENCHMARK_2026-12-16.md).

Запуск: venv\\Scripts\\python.exe tools\\ai_benchmark.py
Секреты берутся из .env (не печатаются). Результат: workspace/ai_benchmark_<ГГГГ-ММ-ДД>.json
"""
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import requests
from dotenv import load_dotenv

load_dotenv(ROOT / ".env", override=True)

SYS = "Ты инженер. Отвечай кратко и по делу, без воды."

LOG_SAMPLE = "\n".join([  # noqa: FLY002 — пример лога, join читаемее f-строки
    "1: 10:00:01 INFO  Ввод №1: запрос к облаку ok",
    "2: 10:00:03 ERROR Ввод №1: HTTP 401 Unauthorized (ключ не принят)",
    "3: 10:00:03 WARN  АВР: переключаюсь на Ввод №2",
    "4: 10:00:05 INFO  Ввод №2: ответ получен",
    "5: 10:00:05 INFO  Итог: NORMAL_RUN",
])

TASKS = [
    {
        "id": 1, "kind": "код",
        "prompt": "Напиши функцию Python parse_json_safe(s: str) -> dict: парсит JSON, при ошибке возвращает {}. Только код, без пояснений.",
        "checks": [("def ", "объявление функции"), ("json.loads", "парсинг JSON"), ("except", "обработка ошибки")],
    },
    {
        "id": 2, "kind": "анализ",
        "prompt": "В логе ниже найди строку с ошибкой. Ответь одним предложением: номер строки и причина.\n\n" + LOG_SAMPLE,
        "checks": [("2", "номер строки"), ("401", "код ошибки / причина")],
    },
    {
        "id": 3, "kind": "диалог",
        "prompt": "Что такое WHEA 47? Ответь 2-3 предложениями.",
        "checks": [("WHEA", "термин"), ("памят", "верная причина (память)")],
    },
]


def providers():
    out = []
    cf_url = os.getenv("LLM_BASE_URL", "").strip()
    cf_key = os.getenv("LLM_API_KEY", "").strip()
    if cf_url and cf_key:
        out.append(("Cloudflare llama-3.3-70b", cf_url, cf_key, os.getenv("LLM_MODEL", "@cf/meta/llama-3.3-70b-instruct-fp8-fast").strip(), "free"))
    pa_url = os.getenv("DEEPSEEK_BASE_URL", "").strip()
    pa_key = os.getenv("DEEPSEEK_API_KEY", "").strip()
    if pa_url and pa_key:
        out.append(("ProxyAPI gpt-4o-mini", pa_url, pa_key, os.getenv("DEEPSEEK_MODEL", "gpt-4o-mini").strip(), "paid"))
    out.append(("Ollama johnny-tuned", "http://localhost:11434/v1/chat/completions", "", "johnny-tuned:latest", "local"))
    return out


def call(url, key, model, prompt, timeout=180):
    headers = {"Content-Type": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    payload = {
        "model": model,
        "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": prompt}],
        "temperature": 0.2,
    }
    t0 = time.perf_counter()
    r = requests.post(url, headers=headers, json=payload, timeout=timeout)
    dt = time.perf_counter() - t0
    r.raise_for_status()
    body = r.json()
    text = (body["choices"][0]["message"]["content"] or "").strip()
    return text, dt, body.get("usage") or {}


def score(task, text):
    low = text.lower()
    hits = [desc for needle, desc in task["checks"] if needle.lower() in low]
    return len(hits), len(task["checks"]), hits


def main():
    results = {"ts": datetime.now().strftime("%Y-%m-%d %H:%M"), "tasks": [], "matrix": []}
    for task in TASKS:
        results["tasks"].append({"id": task["id"], "kind": task["kind"], "prompt": task["prompt"]})

    print(f"Моделей: {len(providers())}, задач: {len(TASKS)}\n")
    for label, url, key, model, kind in providers():
        print(f"--- {label} ({model}) ---")
        for task in TASKS:
            row = {"model": label, "model_id": model, "kind": kind, "task": task["id"]}
            try:
                text, dt, usage = call(url, key, model, task["prompt"])
                hit, total, hits = score(task, text)
                row.update({"ok": True, "sec": round(dt, 2), "chars": len(text),
                            "tokens": (usage.get("total_tokens") or round(len(text) / 4)), "score": f"{hit}/{total}", "hits": hits,
                            "answer": text[:300]})
                print(f"  #{task['id']} {task['kind']}: {dt:.1f}s, {len(text)} симв, {hit}/{total}")
            except Exception as e:
                row.update({"ok": False, "error": str(e)[:160]})
                print(f"  #{task['id']} {task['kind']}: ОШИБКА {str(e)[:80]}")
            results["matrix"].append(row)
        print()

    out = ROOT / "workspace" / f"ai_benchmark_{datetime.now():%Y-%m-%d}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Сохранено: {out}")

    print("\n=== СВОДКА ===")
    print(f"{'Модель':<26}{'Код':>8}{'Анализ':>9}{'Диалог':>9}{'ср.с':>7}")
    by = {}
    for r in results["matrix"]:
        by.setdefault(r["model"], {})[r["task"]] = r
    for label, tasks in by.items():
        cells, secs = [], []
        for tid in (1, 2, 3):
            r = tasks.get(tid, {})
            cells.append(r.get("score", "—") if r.get("ok") else "err")
            if r.get("ok"):
                secs.append(r["sec"])
        avg = f"{sum(secs)/len(secs):.1f}" if secs else "—"
        print(f"{label:<26}{cells[0]:>8}{cells[1]:>9}{cells[2]:>9}{avg:>7}")


if __name__ == "__main__":
    main()
