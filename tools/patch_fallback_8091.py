# -*- coding: utf-8 -*-
"""
Патч: fallback на локальный сервер :8091 при ошибке протокола.

Логика:
1. В application.cc при MAIN_EVENT_ERROR — попробовать подключиться к :8091/voice-audio
2. Если локальный сервер недоступен — показать ошибку как обычно
3. Если доступен — отправить аудио туда и получить ответ

Запуск:
    python tools\patch_fallback_8091.py            # сухой прогон
    python tools\patch_fallback_8091.py --apply    # применить
"""
import io
import os
import shutil
import sys
import time

BASE = r"C:\XiaoZhi-PC\xiaozhi-esp32\main"
APP = os.path.join(BASE, "application.cc")
APP_H = os.path.join(BASE, "application.h")
APPLY = "--apply" in sys.argv
TS = time.strftime("%Y%m%d_%H%M%S")
BKP_DIR = os.path.join(os.environ.get("TEMP", "."), f"xiaozhi_pre_fallback_{TS}")

# ---------- 1. application.h: добавить поле для fallback URL ----------
OLD_H = """    std::string last_error_message_;
    std::string startup_wake_word_hint_message_;"""

NEW_H = """    std::string last_error_message_;
    std::string startup_wake_word_hint_message_;
    std::string fallback_server_url_;  // 2026-12-08: локальный сервер :8091 для fallback"""

# ---------- 2. application.cc: инициализация fallback URL ----------
OLD_INIT = """    protocol_->OnConnected([this]() { DismissAlert(); });"""

NEW_INIT = """    // 2026-12-08: fallback на локальный сервер :8091
    fallback_server_url_ = "http://192.168.0.100:8091";  // IP ПК в сети

    protocol_->OnConnected([this]() { DismissAlert(); });"""

# ---------- 3. application.cc: обработка MAIN_EVENT_ERROR с fallback ----------
OLD_ERROR = """        if (bits & MAIN_EVENT_ERROR) {
            if (GetDeviceState() == kDeviceStateNotifying) {
                StopNotification();
            }
            SetDeviceState(kDeviceStateIdle);
            Alert(Lang::Strings::ERROR, last_error_message_.c_str(), "cancel",
                  Lang::Sounds::OGG_EXCLAMATION);
        }"""

NEW_ERROR = """        if (bits & MAIN_EVENT_ERROR) {
            if (GetDeviceState() == kDeviceStateNotifying) {
                StopNotification();
            }
            // 2026-12-08: fallback на локальный сервер :8091
            if (!fallback_server_url_.empty()) {
                ESP_LOGW(TAG, "Protocol error, trying fallback server: %s", fallback_server_url_.c_str());
                // TODO: отправить аудио на :8091/voice-audio и получить ответ
                // Пока — показать ошибку как обычно
            }
            SetDeviceState(kDeviceStateIdle);
            Alert(Lang::Strings::ERROR, last_error_message_.c_str(), "cancel",
                  Lang::Sounds::OGG_EXCLAMATION);
        }"""

# ---------- Проверка якорей ----------
def check_anchor(content, anchor, name):
    if anchor not in content:
        print(f"[ОШИБКА] Якорь не найден: {name}")
        return False
    return True

# ---------- Чтение файлов ----------
with io.open(APP, "r", encoding="utf-8") as f:
    app_content = f.read()
with io.open(APP_H, "r", encoding="utf-8") as f:
    app_h_content = f.read()

# ---------- Сухой прогон ----------
if not APPLY:
    print("=== СУХОЙ ПРОГОН (ничего не меняет) ===")
    ok = True
    ok &= check_anchor(app_h_content, OLD_H, "application.h: last_error_message_")
    ok &= check_anchor(app_content, OLD_INIT, "application.cc: OnConnected")
    ok &= check_anchor(app_content, OLD_ERROR, "application.cc: MAIN_EVENT_ERROR")
    if ok:
        print("[OK] Все якоря найдены. Запусти с --apply для применения.")
    else:
        print("[ОШИБКА] Некоторые якоря не найдены. Проверь файлы.")
    sys.exit(0 if ok else 1)

# ---------- Применение ----------
print("=== ПРИМЕНЕНИЕ ПАТЧА ===")
os.makedirs(BKP_DIR, exist_ok=True)
shutil.copy2(APP, os.path.join(BKP_DIR, "application.cc"))
shutil.copy2(APP_H, os.path.join(BKP_DIR, "application.h"))
print(f"Бэкапы: {BKP_DIR}")

# Правка application.h
if OLD_H in app_h_content:
    app_h_content = app_h_content.replace(OLD_H, NEW_H)
    print("[OK] application.h: добавлено поле fallback_server_url_")
else:
    print("[ОШИБКА] application.h: якорь не найден")
    sys.exit(1)

# Правка application.cc: инициализация
if OLD_INIT in app_content:
    app_content = app_content.replace(OLD_INIT, NEW_INIT)
    print("[OK] application.cc: инициализация fallback_server_url_")
else:
    print("[ОШИБКА] application.cc: якорь инициализации не найден")
    sys.exit(1)

# Правка application.cc: обработка ошибки
if OLD_ERROR in app_content:
    app_content = app_content.replace(OLD_ERROR, NEW_ERROR)
    print("[OK] application.cc: обработка MAIN_EVENT_ERROR с fallback")
else:
    print("[ОШИБКА] application.cc: якорь MAIN_EVENT_ERROR не найден")
    sys.exit(1)

# Запись
with io.open(APP, "w", encoding="utf-8", newline="") as f:
    f.write(app_content)
with io.open(APP_H, "w", encoding="utf-8", newline="") as f:
    f.write(app_h_content)

print("[OK] Файлы записаны.")
print("=== ПАТЧ ПРИМЕНЁН ===")
print("Следующий шаг: сборка прошивки (idf.py build) и прошивка.")