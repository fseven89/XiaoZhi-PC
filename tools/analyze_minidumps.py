# -*- coding: utf-8 -*-
"""Анализ минидампов Windows: код BSOD + suspect-драйверы. Только чтение."""
import re, sys, glob, os
from collections import Counter

def analyze(path):
    data = open(path, "rb").read()
    out = {"file": os.path.basename(path), "size": len(data)}
    # Сигнатура
    out["sig"] = data[:8].decode("ascii", "replace")
    # DUMP_HEADER64: BugCheckCode — пробуем несколько известных смещений
    import struct
    for off, name in [(0x38, "0x38"), (0x40, "0x40"), (0x3F8, "0x3F8")]:
        if off + 8 <= len(data):
            code = struct.unpack("<I", data[off:off+4])[0]
            if code in (0x0A, 0x1E, 0x3B, 0x50, 0xF7, 0xD1, 0x7F, 0x7E, 0xC5, 0x9F):
                out["bugcheck"] = hex(code) + " @" + name
                # Параметры
                if off + 40 <= len(data):
                    params = struct.unpack("<4Q", data[off+8:off+40])
                    out["params"] = [hex(p) for p in params]
                break
    # Имена драйверов (ASCII-строки *.sys)
    sysnames = re.findall(rb"[A-Za-z0-9_\-]{2,30}\.sys", data)
    cnt = Counter(s.decode() for s in sysnames)
    out["top_sys"] = cnt.most_common(15)
    # Ищем строки с упоминанием процессора/модуля
    return out

for p in sys.argv[1:]:
    for f in glob.glob(p):
        r = analyze(f)
        print("=" * 60)
        print(r["file"], f"({r['size']//1024} КБ)")
        print("сигнатура:", r["sig"])
        print("bugcheck:", r.get("bugcheck", "не найден на известных смещениях"))
        if "params" in r:
            print("параметры:", r["params"])
        print("топ .sys в дампе:")
        for name, n in r["top_sys"]:
            print(f"  {n:4d}x {name}")