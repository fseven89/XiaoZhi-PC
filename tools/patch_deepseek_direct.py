# patch_deepseek_direct.py — перевести облачный LLM с proxyapi.ru на прямой DeepSeek API
# Проблема: URL proxyapi зашит жёстко в 3 файлах; правка .env не действовала.
# Решение: читать LLM_BASE_URL из .env (фолбэк = старый proxyapi, если переменная пуста).
# Регламент: бэкап -> правка -> перечитать -> подтвердить -> напечатать изменения.
# Запуск: C:\XiaoZhi-PC\venv\Scripts\python.exe C:\XiaoZhi-PC\tools\patch_deepseek_direct.py

import datetime
import os
import shutil

BASE = r"C:\XiaoZhi-PC"

# Старые зашитые URL (для замены)
OLD_FAILOVER = 'cloud_url = "https://" + "api.proxyapi" + ".ru/v1/chat/completions"'
NEW_FAILOVER = 'cloud_url = os.getenv("LLM_BASE_URL", "").strip() or "https://api.proxyapi.ru/v1/chat/completions"'

OLD_AGENT = 'url = "https://" + "api.proxyapi" + ".ru/v1/chat/completions"'
NEW_AGENT = 'url = os.getenv("LLM_BASE_URL", "").strip() or "https://api.proxyapi.ru/v1/chat/completions"'

OLD_VISION = 'url = "https://" + "api.proxyapi" + ".ru/v1/chat/completions"'
NEW_VISION = 'url = os.getenv("LLM_BASE_URL", "").strip() or "https://api.proxyapi.ru/v1/chat/completions"'

FILES = {
    "failover_power_grid.py": [(OLD_FAILOVER, NEW_FAILOVER), ('"model": "deepseek/deepseek-chat",', '"model": os.getenv("LLM_MODEL", "deepseek-flash").strip(),')],
    "pc_agent.py": [(OLD_AGENT, NEW_AGENT), ('for model_name in ["deepseek/deepseek-chat", "openai/gpt-4o-mini"]:', 'for model_name in [os.getenv("LLM_MODEL", "deepseek-flash").strip(), "openai/gpt-4o-mini"]:')],
    "vision_inbox.py": [(OLD_VISION, NEW_VISION)],
}

def main():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bakdir = os.path.join(BASE, "backups", f"deepseek_direct_{ts}")
    os.makedirs(bakdir, exist_ok=True)

    total = 0
    for fn, repls in FILES.items():
        path = os.path.join(BASE, fn)
        if not os.path.exists(path):
            print(f"ПРОПУСК (нет файла): {fn}")
            continue
        shutil.copy2(path, os.path.join(bakdir, fn))
        with open(path, "r", encoding="utf-8", newline="") as f:
            content = f.read()
        changed = False
        for old, new in repls:
            cnt = content.count(old)
            if cnt == 0:
                print(f"  НЕТ ВХОЖДЕНИЯ в {fn}: {old[:50]}...")
                continue
            content = content.replace(old, new)
            print(f"  ЗАМЕНЕНО {cnt} шт в {fn}")
            total += cnt
            changed = True
        if changed:
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            # подтверждение
            with open(path, "r", encoding="utf-8", newline="") as f:
                check = f.read()
            assert OLD_AGENT not in check and OLD_FAILOVER not in check, f"ОШИБКА: старая строка осталась в {fn}"
            print(f"  ПОДТВЕРЖДЕНО: {fn} обновлён")

    print(f"\nИТОГО замен: {total}. Бэкапы: {bakdir}")
    print("Следующий шаг: pytest + sync_johnny.ps1 (после замены RAM).")

if __name__ == "__main__":
    main()
