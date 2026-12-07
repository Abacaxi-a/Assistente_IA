import time
from modulos.sst import OuvindoVozVad
from faster_whisper import WhisperModel

class Transcribe(OuvindoVozVad):
    def __init__(self, model_size: str = "small", fs: int = 16000):
        t0 = time.perf_counter()
        super().__init__(fs=fs)
        self.model = WhisperModel(model_size, device="cuda", compute_type="int8_float16")
        print(f"Carregado na GPU em {time.perf_counter() - t0:.2f}s")

    def execute(self) -> str:
        audio_1d = self.ouvir_ate_parar_silero()
        if audio_1d.size == 0:
            return ""

        t1 = time.perf_counter()
        segments, _ = self.model.transcribe(audio_1d, beam_size=3, language="pt", vad_filter=True)
        texto = " ".join(seg.text.strip() for seg in segments).strip()
        print(f"Transcrição ({time.perf_counter() - t1:.3f}s): {texto if texto else '[Nada detectado]'}")
        return texto