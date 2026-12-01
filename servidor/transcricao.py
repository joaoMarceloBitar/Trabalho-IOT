import numpy as np
from faster_whisper import WhisperModel

modelo = None

def carregar(nome_modelo):
    global modelo
    modelo = WhisperModel(nome_modelo, device="cpu", compute_type="int8")

def transcrever(audio):
    amostras = np.frombuffer(audio, dtype=np.int16).astype(np.float32) / 32768
    segmentos, _ = modelo.transcribe(amostras, language="pt", vad_filter=True)
    return " ".join(segmento.text.strip() for segmento in segmentos).strip()
