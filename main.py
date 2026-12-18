import threading
import customtkinter as ctk
from modulos.tts import Transcribe
from modulos.IA_local import LlamaIALocal
from modulos.IA_antigravity import JarvisAntigravity
from modulos.som import VoiceBox
from modulos.interface.utils import UtilsUI
from modulos.interface.animate_som import InlineAudioOrb

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

BG_MAIN = "#14171d"
BG_BUBBLE = "#1b202a"
BORDER_BUBBLE = "#94a3b8"
TEXT_PRIMARY = "#f8fafc"
EXIT_WORDS = {"sair", "encerrar", "tchau", "parar conversa"}
PLACEHOLDER = "DIGITE AQUI"

class ChatSketchApp(ctk.CTk, UtilsUI):
    def __init__(self, transcribe: Transcribe, ia_local: LlamaIALocal, som: VoiceBox):
        super().__init__()
        self.title("Chat IA com Áudio Inline")
        self.geometry("820x600")
        self.configure(fg_color=BG_MAIN)

        self.transcribe = transcribe
        self.ia_local = ia_local
        self.som = som

        self.active_orb: InlineAudioOrb | None = None
        self._pipeline_lock = threading.Lock()
        self._running = True
        self._mic_enabled = True

        self._init_audio_meter(num_bars=28, sensitivity=48.0)
        self._build_ui()
        self.set_mic_listening(self._mic_enabled)
        self._start_mic_meter()

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        threading.Thread(target=self._voice_loop, daemon=True).start()

    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.chat_area = ctk.CTkScrollableFrame(self, fg_color=BG_MAIN, corner_radius=0)
        self.chat_area.grid(row=0, column=0, padx=20, pady=(18, 10), sticky="nsew")

        bottom = ctk.CTkFrame(self, fg_color="transparent")
        bottom.grid(row=1, column=0, padx=20, pady=(4, 18), sticky="ew")
        bottom.grid_columnconfigure(0, weight=1)

        self.input_box = ctk.CTkTextbox(
            bottom,
            height=78,
            corner_radius=8,
            border_width=2,
            border_color="#475569",
            fg_color=BG_BUBBLE,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=14),
        )
        self.input_box.grid(row=0, column=0, padx=(0, 12), sticky="ew")
        self.input_box.insert("1.0", PLACEHOLDER)
        self.input_box.bind("<FocusIn>", self._clear_placeholder)
        self.input_box.bind("<Return>", self._on_enter)

        self.mic_orb = InlineAudioOrb(
            bottom,
            on_toggle=self._on_mic_orb_toggle,
            num_bars=28,
            size=64,
        )
        self.mic_orb.grid(row=0, column=1)

if __name__ == "__main__":
    app = ChatSketchApp(
        transcribe=Transcribe(model_size='large-v3-turbo'),
        ia_local=None,
        som=VoiceBox(),
    )
    app.ia_local = LlamaIALocal(app)
    app.mainloop()