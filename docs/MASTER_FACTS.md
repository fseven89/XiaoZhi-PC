# MASTER_FACTS — единый источник фактов

> Статус: 🟡 живой · Обновлено: 2026-12-12
> Назначение: единая таблица «факт → значение → источник → где используется». Все документы ссылаются на неё, не дублируют.

| Факт | Значение | Источник | Где используется |
|---|---|---|---|
| Тулов ПК | 45 | `pc_agent.py` (замер 12.12) | README, ARCHITECTURE, KNOWLEDGE_BASE, INSTRUCTION, PROJECT_FILES_GUIDE |
| Модель Ollama | `johnny-tuned` | `failover_power_grid.py` (замер 12.12) | ARCHITECTURE, DEV_RULES, KNOWLEDGE_BASE, INSTRUCTION |
| WHEA 47 | 4 за 10.12–12.12 (последнее 12.12 10:01); за 48ч — 3 | `Get-WinEvent` (замер 12.12 21:30) | README, docs/README, AI_NOTES, RMA v2 |
| Прошивка | 2.7.0 (12.12) | `HARDWARE_PASSPORT` (esptool) | README, ARCHITECTURE, KNOWLEDGE_BASE, OTA_SAFETY |