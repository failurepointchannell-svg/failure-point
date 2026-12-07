"""Text-to-speech: ElevenLabs when ELEVENLABS_API_KEY is set, otherwise offline Kokoro.

Both return mono float32 audio at 24 kHz. Results are cached by text hash.
"""
import hashlib, json, os, urllib.request
import numpy as np
import soundfile as sf

SR = 24000
CACHE = os.environ.get("FP_TTS_CACHE", "/tmp/fp_tts_cache")
KOKORO_DIR = os.environ.get("KOKORO_DIR", "/tmp/kokoro")
KOKORO_VOICE = os.environ.get("KOKORO_VOICE", "af_heart")
KOKORO_SPEED = float(os.environ.get("KOKORO_SPEED", "1.15"))
ELEVEN_VOICE = os.environ.get("ELEVENLABS_VOICE_ID", "")
ELEVEN_MODEL = os.environ.get("ELEVENLABS_MODEL", "eleven_multilingual_v2")

_kokoro = None


def backend():
    return "elevenlabs" if os.environ.get("ELEVENLABS_API_KEY") and ELEVEN_VOICE else "kokoro"


def _eleven(text):
    req = urllib.request.Request(
        f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVEN_VOICE}?output_format=pcm_24000",
        data=json.dumps({"text": text, "model_id": ELEVEN_MODEL,
                         "voice_settings": {"stability": 0.45, "similarity_boost": 0.8, "speed": 1.08}}).encode(),
        headers={"xi-api-key": os.environ["ELEVENLABS_API_KEY"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        pcm = r.read()
    return np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0


def _kokoro_tts(text):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(f"{KOKORO_DIR}/kokoro-v1.0.onnx", f"{KOKORO_DIR}/voices-v1.0.bin")
    s, sr = _kokoro.create(text, voice=KOKORO_VOICE, speed=KOKORO_SPEED, lang="en-us")
    assert sr == SR
    return s.astype(np.float32)


def tts(text):
    b = backend()
    key = f"{b}|{ELEVEN_VOICE if b == 'elevenlabs' else KOKORO_VOICE}|{KOKORO_SPEED}|{text}"
    path = f"{CACHE}/{hashlib.md5(key.encode()).hexdigest()[:16]}.wav"
    os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(path):
        a = _eleven(text) if b == "elevenlabs" else _kokoro_tts(text)
        sf.write(path, a, SR)
    a, _ = sf.read(path, dtype="float32")
    return a
