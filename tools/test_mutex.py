# -*- coding: utf-8 -*-
"""Тест мютекса: создаём два экземпляра в одном процессе, смотрим GetLastError."""
import ctypes, sys

k32 = ctypes.windll.kernel32

def try_mutex(name, initial_owner=False):
    h = k32.CreateMutexW(None, initial_owner, name)
    err = k32.GetLastError()
    print(f"  CreateMutexW('{name}', owner={initial_owner}) -> handle={h}, err={err}")
    return h, err

print("=== Тест 1: Local\\ без владельца ===")
h1, e1 = try_mutex("Local\\TestMutex_XZ_1", False)
h2, e2 = try_mutex("Local\\TestMutex_XZ_1", False)
print(f"  Первый: handle={h1} err={e1} (183=уже есть)")
print(f"  Второй: handle={h2} err={e2} (183=уже есть)")
print(f"  Вывод: {'МУТЕКС РАБОТАЕТ' if e2 == 183 else 'МУТЕКС НЕ РАБОТАЕТ'}")

print("=== Тест 2: Local\\ с владельцем True ===")
h3, e3 = try_mutex("Local\\TestMutex_XZ_2", True)
h4, e4 = try_mutex("Local\\TestMutex_XZ_2", True)
print(f"  Первый: handle={h3} err={e3}")
print(f"  Второй: handle={h4} err={e4}")
print(f"  Вывод: {'МУТЕКС РАБОТАЕТ' if e4 == 183 else 'МУТЕКС НЕ РАБОТАЕТ'}")

print("=== Тест 3: Global\\ без владельца ===")
h5, e5 = try_mutex("Global\\TestMutex_XZ_3", False)
h6, e6 = try_mutex("Global\\TestMutex_XZ_3", False)
print(f"  Первый: handle={h5} err={e5}")
print(f"  Второй: handle={h6} err={e6}")
print(f"  Вывод: {'МУТЕКС РАБОТАЕТ' if e6 == 183 else 'МУТЕКС НЕ РАБОТАЕТ (ожидаемо для Global без привилегии)'}")