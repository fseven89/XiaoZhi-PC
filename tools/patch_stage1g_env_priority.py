# -*- coding: utf-8 -*-
r"""
Этап 1, правка G: .env главнее сейфа (окончательно).
Причина: сейф накладывается РАНЬШЕ .env, поэтому при расхождении значений побеждал
старый секрет из vault.dpapi (наблюдалось как 403 на /sbge-heartbeat у сторожа,
при этом тот же .env из отдельного процесса давал 200).
Бэкапы: $env:TEMP\xiaozhi_pre_stage1g_<ts>\
"""
import io, os, shutil, sys, tempfile, time

AGENT = r"C:\XiaoZhi-PC\pc_agent.py"
WATCH = r"C:\XiaoZhi-PC\bridge_watchdog.py"
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(tempfile.gettempdir(), f"xiaozhi_pre_stage1g_{TS}")


def patch(path, pairs, label):
    with io.open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    for old, new in pairs:
        o, n = old.replace("\n", nl), new.replace("\n", nl)
        if text.count(o) != 1:
            print(f"[FAIL] {label}: фрагмент встречается {text.count(o)} раз")
            return False
        text = text.replace(o, n)
    os.makedirs(BKP_DIR, exist_ok=True)
    dst = os.path.join(BKP_DIR, os.path.basename(path))
    shutil.copy2(path, dst)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    back = io.open(path, encoding="utf-8", newline="").read()
    for _, new in pairs:
        if new.replace("\n", nl) not in back:
            print(f"[FAIL] {label}: после записи не читается")
            shutil.copy2(dst, path)
            return False
    print(f"[OK] {label}: бэкап {os.path.basename(dst)}")
    return True


# --- pc_agent.py: .env с override=True ДО наложения сейфа ---
ok1 = patch(AGENT, [(
    'import dpapi_vault as _dpapi_vault\n'
    '_dpapi_vault.load_dpapi_into_environ()\n'
    'load_dotenv(r"C:\\XiaoZhi-PC\\.env", override=False)',
    'load_dotenv(r"C:\\XiaoZhi-PC\\.env", override=True)\n'
    'import dpapi_vault as _dpapi_vault\n'
    '_dpapi_vault.load_dpapi_into_environ()  # setdefault: сейф заполняет только пропущенное',
)], "G1: pc_agent .env главнее сейфа")

# --- bridge_watchdog.py: то же перед наложением сейфа ---
ok2 = patch(WATCH, [(
    'try:\n'
    '    sys.path.insert(0, BASE_DIR)\n'
    '    import dpapi_vault as _dpapi_vault\n'
    '    _dpapi_vault.load_dpapi_into_environ()\n'
    'except Exception:\n'
    '    pass',
    'try:\n'
    '    from dotenv import load_dotenv\n'
    '    sys.path.insert(0, BASE_DIR)\n'
    '    load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)\n'
    '    import dpapi_vault as _dpapi_vault\n'
    '    _dpapi_vault.load_dpapi_into_environ()  # setdefault: сейф заполняет только пропущенное\n'
    'except Exception:\n'
    '    pass',
)], "G2: watchdog .env главнее сейфа")

# --- watchdog: пульс читает .env с override ---
ok3 = patch(WATCH, [(
    '        from dotenv import load_dotenv\n'
    '        import requests\n'
    '        load_dotenv(os.path.join(BASE_DIR, ".env"))',
    '        from dotenv import load_dotenv\n'
    '        import requests\n'
    '        load_dotenv(os.path.join(BASE_DIR, ".env"), override=True)',
)], "G3: пульс читает .env принудительно")

for p in (AGENT, WATCH):
    import py_compile
    py_compile.compile(p, doraise=True)
print("[OK] синтаксис обоих файлов чист")
print("ИТОГ:", "все правки применены" if (ok1 and ok2 and ok3) else "ЕСТЬ ОШИБКИ")
print("Бэкапы:", BKP_DIR)
sys.exit(0 if (ok1 and ok2 and ok3) else 1)
