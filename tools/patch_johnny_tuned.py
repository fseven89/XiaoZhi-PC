# patch_johnny_tuned.py — привязать настроенную модель johnny-tuned к проекту
# Заменяет имя модели "johnny-local" -> "johnny-tuned" в коде агента и каскада СБГЭ.
# Регламент: бэкап -> правка -> перечитать -> подтвердить -> напечатать изменения.
# ПРИМЕНЯТЬ ТОЛЬКО ПОСЛЕ ЗАМЕНЫ ПАМЯТИ (правка = рестарт контура).
# Запуск: C:\XiaoZhi-PC\venv\Scripts\python.exe C:\XiaoZhi-PC\tools\patch_johnny_tuned.py

import datetime
import os
import shutil

BASE = r"C:\XiaoZhi-PC"
FILES = ["failover_power_grid.py", "pc_agent.py", "bridge_watchdog.py"]
OLD = "johnny-local"
NEW = "johnny-tuned"

def main():
    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    bakdir = os.path.join(BASE, "backups", f"johnny_tuned_{ts}")
    os.makedirs(bakdir, exist_ok=True)

    total = 0
    for fn in FILES:
        path = os.path.join(BASE, fn)
        if not os.path.exists(path):
            print(f"ПРОПУСК (нет файла): {fn}")
            continue
        # бэкап
        shutil.copy2(path, os.path.join(bakdir, fn))
        with open(path, "r", encoding="utf-8", newline="") as f:
            content = f.read()
        cnt = content.count(OLD)
        if cnt == 0:
            print(f"НЕТ ВХОЖДЕНИЙ: {fn}")
            continue
        # правка
        new_content = content.replace(OLD, NEW)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(new_content)
        # перечитать + подтвердить
        with open(path, "r", encoding="utf-8", newline="") as f:
            check = f.read()
        assert OLD not in check, f"ОШИБКА: остались вхождения в {fn}"
        print(f"ЗАМЕНЕНО {cnt} шт в {fn}")
        total += cnt

    print(f"\nИТОГО замен: {total}. Бэкапы: {bakdir}")
    print("Следующий шаг: pytest + sync_johnny.ps1 (ТОЛЬКО после замены RAM).")

if __name__ == "__main__":
    main()
