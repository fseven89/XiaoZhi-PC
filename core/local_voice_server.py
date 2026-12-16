# Copyright (c) 2026 Курчицикий М.С (fseven89). All rights reserved.
# Локальный голосовой сервер для резервного контура СБГЭ (вариант A)
# Принимает голосовой запрос → вызывает execute_with_avr → отдаёт ответ
# 08.12: добавлены STT (faster-whisper base) и TTS (Silero :8010) для fallback

import json
import os
import sys
import time

import uvicorn
from fastapi import FastAPI, File, Request, UploadFile
from fastapi.responses import JSONResponse, Response

sys.path.insert(0, r"C:\XiaoZhi-PC")
from dotenv import load_dotenv

load_dotenv(r"C:\XiaoZhi-PC\.env", override=True)

from core import failover_power_grid as fg

app = FastAPI(title="Johnny Local Voice Server", version="1.1")

# === STT: faster-whisper base (ленивая загрузка при первом запросе) ===
_whisper_model = None

def get_whisper():
    global _whisper_model
    if _whisper_model is None:
        from faster_whisper import WhisperModel
        _whisper_model = WhisperModel("base", device="cpu", compute_type="int8")
    return _whisper_model

def transcribe_audio(audio_bytes: bytes) -> str:
    """WAV-байты → текст (faster-whisper base)."""
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        f.write(audio_bytes)
        tmp_path = f.name
    try:
        model = get_whisper()
        segments, _info = model.transcribe(tmp_path, language="ru")
        return "".join(s.text for s in segments).strip()
    finally:
        os.unlink(tmp_path)

# === TTS: Silero :8010 ===
import urllib.request


def synthesize_speech(text: str) -> bytes:
    """Текст → WAV через Silero TTS (:8010)."""
    payload = json.dumps({"text": text, "speaker": "eugene", "sample_rate": 24000}).encode("utf-8")
    req = urllib.request.Request("http://127.0.0.1:8010/tts", data=payload,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read()

@app.post("/voice")
async def voice_query(request: Request):
    """Принимает голосовой запрос, вызывает каскад СБГЭ, возвращает ответ."""
    try:
        data = await request.json()
        prompt = data.get("text", "").strip()
        prefer_local = data.get("prefer_local", True)
        
        if not prompt:
            return JSONResponse({"error": "Пустой запрос"}, status_code=400)
        
        result = fg.execute_with_avr(prompt, prefer_local=prefer_local)
        return JSONResponse({
            "line": result["line"],
            "ms": result["ms"],
            "answer": result["answer"]
        })
    except Exception as e:
        return JSONResponse({"error": str(e)[:200]}, status_code=500)

@app.post("/voice-audio")
async def voice_audio(file: UploadFile = File(...)):
    """Голосовой fallback: WAV → STT → СБГЭ → TTS → WAV."""
    try:
        t0 = time.time()
        audio_bytes = await file.read()
        # 1. STT
        text = transcribe_audio(audio_bytes)
        stt_ms = int((time.time() - t0) * 1000)
        if not text:
            return JSONResponse({"error": "STT не распознал речь"}, status_code=400)
        # 2. СБГЭ
        result = fg.execute_with_avr(text, prefer_local=True)
        sbge_ms = int((time.time() - t0) * 1000) - stt_ms
        # 3. TTS
        wav = synthesize_speech(result["answer"])
        total_ms = int((time.time() - t0) * 1000)
        # 08.12: заголовки HTTP — только latin-1, кириллицу кодирую в URL-safe base64
        import base64
        return Response(content=wav, media_type="audio/wav", headers={
            "X-Johnny-Text-B64": base64.b64encode(text.encode("utf-8")).decode("ascii"),
            "X-Johnny-Line-B64": base64.b64encode(result["line"].encode("utf-8")).decode("ascii"),
            "X-Johnny-STT-Ms": str(stt_ms),
            "X-Johnny-SBGE-Ms": str(sbge_ms),
            "X-Johnny-Total-Ms": str(total_ms),
        })
    except Exception as e:
        return JSONResponse({"error": str(e)[:200]}, status_code=500)

@app.get("/status")
async def status():
    """Статус сервера и каскада СБГЭ."""
    try:
        telemetry = fg.get_sbge_telemetry()
        return JSONResponse({"status": "ok", "telemetry": telemetry})
    except Exception as e:
        return JSONResponse({"status": "error", "error": str(e)[:200]})

if __name__ == "__main__":
    print("Johnny Local Voice Server запущен на http://0.0.0.0:8091")
    uvicorn.run(app, host="0.0.0.0", port=8091)