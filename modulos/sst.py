import time
import torch
import queue
import numpy as np
import sounddevice as sd
from silero_vad import load_silero_vad

class OuvindoVozVad:
    def __init__(
        self,
        fs: int = 16000,
        chunk_samples: int = 512,
        limiar_fala: float = 0.5,
        silencio_fim_ms: float = 850.0,
        pre_roll_chunks: int = 8,
        timeout_inicial_s: float = 10.0,
    ):
        self.fs = fs
        self.vad_model = load_silero_vad()
        self.CHUNK_SAMPLES = chunk_samples
        self.CHUNK_MS = (self.CHUNK_SAMPLES / self.fs) * 1000.0  # ~32ms a 16kHz

        self.LIMIAR_FALA = limiar_fala
        self.SILENCIO_FIM_MS = silencio_fim_ms
        self.PRE_ROLL_CHUNKS = pre_roll_chunks
        self.TIMEOUT_INICIAL_S = timeout_inicial_s

    def ouvir_ate_parar_silero(
        self,
        fs: int | None = None,
        chunk_samples: int | None = None,
        limiar_fala: float | None = None,
        silencio_fim_ms: float | None = None,
        timeout_inicial_s: float | None = None,
        pre_roll_chunks: int | None = None,
    ) -> np.ndarray:
        """
        Escuta o microfone usando Silero VAD:
        - Aguarda você começar a falar (até `timeout_inicial_s`).
        - Grava enquanto você fala.
        - Para automaticamente quando acumula `silencio_fim_ms` após a fala iniciar.
        Retorna áudio 1D float32 em [-1.0, 1.0].
        """
        sample_rate = self.fs if fs is None else fs
        blocksize = self.CHUNK_SAMPLES if chunk_samples is None else chunk_samples
        limiar = self.LIMIAR_FALA if limiar_fala is None else limiar_fala
        silencio_alvo_ms = self.SILENCIO_FIM_MS if silencio_fim_ms is None else silencio_fim_ms
        timeout_s = self.TIMEOUT_INICIAL_S if timeout_inicial_s is None else timeout_inicial_s
        max_pre_roll = self.PRE_ROLL_CHUNKS if pre_roll_chunks is None else pre_roll_chunks

        chunk_ms = (blocksize / sample_rate) * 1000.0

        self.vad_model.reset_states()
        q: queue.Queue[np.ndarray] = queue.Queue()

        def callback(indata, frames, time_info, status):
            if status:
                print(f"\n[Aviso áudio]: {status}")
            q.put(indata[:, 0].copy())

        pre_roll: list[np.ndarray] = []
        frames_fala: list[np.ndarray] = []
        falou = False
        silencio_acumulado_ms = 0.0
        inicio = time.perf_counter()

        with sd.InputStream(
            samplerate=sample_rate,
            blocksize=blocksize,
            channels=1,
            dtype="float32",
            callback=callback,
        ):
            while True:
                try:
                    chunk = q.get(timeout=0.2)
                except queue.Empty:
                    if not falou and (time.perf_counter() - inicio) >= timeout_s:
                        return np.array([], dtype="float32")
                    continue

                tensor_chunk = torch.from_numpy(chunk)
                prob_fala = float(self.vad_model(tensor_chunk, sample_rate).item())
                eh_fala = prob_fala >= limiar

                if not falou:
                    pre_roll.append(chunk)
                    if len(pre_roll) > max_pre_roll:
                        pre_roll.pop(0)

                    if eh_fala:
                        falou = True
                        silencio_acumulado_ms = 0.0
                        frames_fala.extend(pre_roll)
                        pre_roll.clear()
                    elif (time.perf_counter() - inicio) >= timeout_s:
                        return np.array([], dtype="float32")
                else:
                    frames_fala.append(chunk)
                    if eh_fala:
                        silencio_acumulado_ms = 0.0
                    else:
                        silencio_acumulado_ms += chunk_ms
                        if silencio_acumulado_ms >= silencio_alvo_ms:
                            break

        if not frames_fala:
            return np.array([], dtype="float32")

        return np.concatenate(frames_fala, axis=0)