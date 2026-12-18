import sys 
import time
import numpy as np
import subprocess
import threading
import sounddevice as sd
import customtkinter as ctk
from modulos.interface.animate_som import InlineAudioOrb

BG_MAIN = "#14171d"
BG_BUBBLE = "#1b202a"
BORDER_BUBBLE = "#94a3b8"
TEXT_PRIMARY = "#f8fafc"
EXIT_WORDS = {"sair", "encerrar", "tchau", "parar conversa"}
PLACEHOLDER = "DIGITE AQUI"

class UtilsUI:
    def _init_audio_meter(self, num_bars: int = 28, sensitivity: float = 12.0):
        self._meter_num_bars = num_bars
        self._meter_sensitivity = sensitivity
        self._audio_stream = None
        self._last_ui_push = 0.0

    def _mic_audio_callback(self, indata, frames, time_info, status):
        if status or not self._running:
            return
        if not self._mic_enabled or self._pipeline_lock.locked():
            return

        # Limita atualizações da UI a ~25-30 FPS para manter a interface fluida
        now = time.monotonic()
        if now - self._last_ui_push < 0.035:
            return
        self._last_ui_push = now

        samples = indata[:, 0] if indata.ndim > 1 else indata.flatten()
        if samples.size == 0:
            return

        # Divide o bloco de áudio em fatias para criar variação entre as barras radiais
        chunks = np.array_split(samples, self._meter_num_bars)
        levels = []
        for chunk in chunks:
            rms = float(np.sqrt(np.mean(np.square(chunk))))
            norm = min(1.0, max(0.08, rms * self._meter_sensitivity))
            levels.append(norm)

        if self._running:
            self.after(0, self.update_mic_levels, levels)

    def _start_mic_meter(self):
        if self._audio_stream is not None:
            return
        try:
            self._audio_stream = sd.InputStream(
                channels=1,
                samplerate=44100,
                blocksize=1024,
                callback=self._mic_audio_callback,
            )
            self._audio_stream.start()
        except Exception as exc:
            print(f"[Aviso] Não foi possível iniciar o medidor de microfone: {exc}")

    def _stop_mic_meter(self):
        if self._audio_stream is not None:
            try:
                self._audio_stream.stop()
                self._audio_stream.close()
            except Exception:
                pass
            self._audio_stream = None

    def _on_mic_orb_toggle(self, _orb: InlineAudioOrb, active: bool):
        self._mic_enabled = active
        if active and not self._pipeline_lock.locked():
            self.set_mic_listening(True)
        else:
            self.set_mic_listening(False)

    def set_mic_listening(self, listening: bool):
        self.mic_orb.set_playing(listening)

    def update_mic_levels(self, levels: list[float]):
        if self._mic_enabled and not self._pipeline_lock.locked():
            if not self.mic_orb.is_playing:
                self.mic_orb.set_playing(True)
            self.mic_orb.set_audio_levels(levels)

    def _on_close(self):
        self._running = False
        self._stop_mic_meter()
        self.destroy()

    def _clear_placeholder(self, _event):
        if self.input_box.get("1.0", "end").strip() == PLACEHOLDER:
            self.input_box.delete("1.0", "end")

    def _on_enter(self, event):
        if not (event.state & 0x1):  # Shift+Enter quebra linha; Enter envia
            self._send_from_box()
            return "break"
        return None

    def _set_active_orb(self, orb: InlineAudioOrb):
        if self.active_orb and self.active_orb is not orb:
            self.active_orb.set_playing(False)
        self.active_orb = orb

    def _add_bubble(self, text: str, from_user: bool) -> InlineAudioOrb | None:
        row = ctk.CTkFrame(self.chat_area, fg_color="transparent")
        row.pack(fill="x", pady=8)

        orb = None
        if not from_user:
            orb = InlineAudioOrb(row, on_play_start=self._set_active_orb, num_bars=28, size=58)
            orb.pack(side="left", padx=(4, 10))

        bubble = ctk.CTkFrame(
            row,
            fg_color=BG_BUBBLE,
            border_width=2,
            border_color=BORDER_BUBBLE,
            corner_radius=6,
        )
        side = "right" if from_user else "left"
        pad = (80, 4) if from_user else (0, 80)
        bubble.pack(side=side, padx=pad)

        prefix = "Eu" if from_user else "IA"
        lbl = ctk.CTkLabel(
            bubble,
            text=f"{prefix}: {text}",
            font=ctk.CTkFont(size=14),
            text_color=TEXT_PRIMARY,
            anchor="e" if from_user else "w",
            justify="right" if from_user else "left",
            wraplength=420,
        )
        lbl.pack(padx=16 if from_user else 14, pady=8)

        self.update_idletasks()
        self.chat_area._parent_canvas.yview_moveto(1.0)
        return orb

    def add_user_message(self, text: str):
        self._add_bubble(text, from_user=True)

    def add_ai_message(self, text: str, autoplay: bool = False):
        orb = self._add_bubble(text, from_user=False)
        if autoplay and orb:
            self._set_active_orb(orb)
            orb.set_playing(True)
        return orb

    def _tela_autorizacao(self, app, ia, comando):
        resp = None
        aguardando = ctk.BooleanVar(master=app, value=True)

        def autoriza(texto, janela):
            nonlocal resp
            resp = texto
            janela.destroy()
            aguardando.set(False)

        janela = ctk.CTkToplevel(app)
        janela.title("Tela Secundária")
        janela.geometry("350x200")

        label = ctk.CTkLabel(
            janela,
            text=f"A {ia} pediu permissão para executar o comando:\n{comando}",
            wraplength=310,
            justify="center",
        )
        label.pack(padx=20, pady=(20, 10))

        btn_confirmar = ctk.CTkButton(
            janela,
            text="Confirmar e Fechar",
            command=lambda: autoriza('s', janela),
        )
        btn_confirmar.pack(pady=15)

        btn_nega = ctk.CTkButton(
            janela,
            text="Negar",
            command=lambda: autoriza('n', janela),
        )
        btn_nega.pack(pady=15)

        janela.after(100, janela.lift)
        janela.grab_set()
        janela.protocol("WM_DELETE_WINDOW", lambda: autoriza(False, janela))

        app.wait_variable(aguardando)
        return resp
    
    def _kill_assistent(self):
        caminho = r"D:\Apps_dev\scripts\projeto_blue\IA_assistent\kill_assistent.py"
        subprocess.Popen([sys.executable, caminho])

    def _process_turn(self, user_text: str, from_voice: bool = False):
        if not self._pipeline_lock.acquire(blocking=False):
            return

        # Pausa visual do microfone enquanto a IA processa e fala
        self.after(0, self.set_mic_listening, False)

        try:
            self.after(0, self.add_user_message, user_text)

            texto_limpo = user_text.lower().strip(" .,!?")
            if texto_limpo in EXIT_WORDS:
                resposta_adeus = "Até mais!"
                self.som.execute(resposta_adeus)
                self.som.limpa_pasta_audios()
                self.after(0, self.add_ai_message, resposta_adeus, False)
                self._running = False
                self._stop_mic_meter()
                self.after(1000, self._kill_assistent)
                self.after(2000, self.destroy)
                return

            resposta = self.ia_local.perguntar_ia(user_text)
            self.som.execute(resposta)
            self.after(0, self.add_ai_message, resposta, False)
        finally:
            self._pipeline_lock.release()
            if self._running and self._mic_enabled:
                self.after(0, self.set_mic_listening, True)

    def _voice_loop(self):
        while self._running:
            if self._pipeline_lock.locked() or not self._mic_enabled:
                time.sleep(0.1)
                continue

            texto = self.transcribe.execute()
            if self._running and texto:
                self._process_turn(texto, from_voice=True)

    def _send_from_box(self):
        raw = self.input_box.get("1.0", "end").strip()
        if not raw or raw == PLACEHOLDER:
            return

        self.input_box.delete("1.0", "end")
        threading.Thread(target=self._process_turn, args=(raw, False), daemon=True).start()
