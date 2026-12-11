# ADR 0001: Два каскада ИИ — свести в один или разделить

> Статус: 🟡 Proposed · Дата: 2026-12-11

## Контекст

В проекте XiaoZhi-PC есть **два независимых каскада** вызова ИИ:

1. **_call_gemini_proxy** (в pc_agent.py, строки ~880):
   - Cloudflare (LLM_BASE_URL / LLM_API_KEY / LLM_MODEL) → ProxyAPI (DEEPSEEK_BASE_URL / DEEPSEEK_API_KEY / DEEPSEEK_MODEL).
   - Вызывается из compare_ai_brains, delegate_deep_task, sk_coder_pro.

2. **ailover_power_grid.execute_with_avr** (в ailover_power_grid.py):
   - Ollama (johnny-tuned) → Ввод1 DeepSeek (LLM_API_KEY) → АВР → Ввод2 GPT-4o-mini → ДГУ Ollama.
   - Вызывается из sbge_query, sbge_telemetry, sk_johnny_resilient.

**Проблема:** два каскада используют **разные** ключи (LLM_API_KEY vs DEEPSEEK_API_KEY), **разные** модели (LLM_MODEL vs DEEPSEEK_MODEL), и **разные** порядки (Cloudflare первый vs Ollama первый). Это:
- путает (pc_agent вызывает свой каскад, ailover_power_grid — свой);
- удваивает расходы (если оба идут в облако);
- затрудняет диагностику (какой каскад сработал?).

## Решение (предлагаемое)

**Разделить по назначению, а не сводить в один:**

- **ailover_power_grid.execute_with_avr** — **только для голосового контура** (СБГЭ: Ollama → DeepSeek → GPT-4o-mini → Ollama). Это «гарантированное питание» для голоса, когда облако падает.
- **_call_gemini_proxy** — **только для MCP-тулов** (delegate_deep_task, sk_coder_pro, compare_ai_brains). Это «инструменты инженера», где важен прямой доступ к облаку.

**Обоснование:** голосовой контур и MCP-тулы — **разные сценарии**. Голос требует отказоустойчивости (СБГЭ), тулы — качества (DeepSeek/GPT-4o-mini). Сводить их в один каскад — значит, либо голос будет ждать Cloudflare, либо тулы будут уходить в Ollama, когда нужен DeepSeek.

## Последствия

**Положительные:**
- Чёткое разделение: голос → СБГЭ, тулы → _call_gemini_proxy.
- Расходы контролируемы: ailover_power_grid имеет prefer_local=True (экономия), _call_gemini_proxy — явный вызов облака.

**Отрицательные:**
- Два места, где нужно менять ключи (.env vs ailover_power_grid).
- Нужно документировать в AI_NOTES (раздел 7), какой каскад где используется.

**Альтернатива (отвергнута):**
- Свести в один каскад — значит, потерять либо отказоустойчивость голоса, либо качество тулов.

## Связанные файлы

- pc_agent.py — _call_gemini_proxy (строка ~880).
- ailover_power_grid.py — execute_with_avr.
- docs/AI_NOTES.md — раздел 7 (открытые вопросы).
- docs/ROADMAP.md — P2.11 (бенчмарк ИИ-моделей + роутинг задач).