# -*- coding: utf-8 -*-
"""Тест faster-whisper base: генерация аудио (edge-tts) + замер загрузки и транскрипции."""
import asyncio, time, sys, os

OUT_DIR = r"C:\XiaoZhi-PC\logs"
AUDIO = os.path.join(OUT_DIR, "whisper_test.wav")

# 1. Аудио уже сгенерировано через Silero TTS (:8010)
print("=== 1. Тестовое аудио (Silero TTS) ===")
print(f"  Аудио: {AUDIO} ({os.path.getsize(AUDIO)} байт)")

# 2. Загрузка модели base (первый запуск скачает ~140 МБ с HuggingFace)
print("=== 2. Загрузка модели base (CPU, int8) ===")
t0 = time.time()
from faster_whisper import WhisperModel
model = WhisperModel("base", device="cpu", compute_type="int8")
print(f"  Модель загружена за {time.time()-t0:.1f} с")

# 3. Транскрипция
print("=== 3. Транскрипция ===")
t0 = time.time()
segments, info = model.transcribe(AUDIO, language="ru")
text_parts = []
for seg in segments:
    text_parts.append(seg.text)
    print(f"  [{seg.start:.1f}-{seg.end:.1f}] {seg.text}")
text = "".join(text_parts).strip()
elapsed = time.time() - t0
print(f"  Итог: «{text}» за {elapsed:.1f} с")
print(f"  Язык определён: {info.language} (вероятность {info.language_probability:.2f})")

# 4. Повторный прогон (модель уже в памяти)
print("=== 4. Повторная транскрипция (прогрев) ===")
t0 = time.time()
segments, _ = model.transcribe(AUDIO, language="ru")
text2 = "".join(s.text for s in segments).strip()
print(f"  Итог: «{text2}» за {time.time()-t0:.1f} с")

print("=== ГОТОВО ===")