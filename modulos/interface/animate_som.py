import math
import random
import customtkinter as ctk


class InlineAudioOrb(ctk.CTkFrame):
    """Bolinha Play/Pause com barras radiais ao redor, pensada para ficar ao lado da fala da IA ou mic."""

    def __init__(self, master, on_play_start=None, on_toggle=None, num_bars=28, size=58, **kwargs):
        super().__init__(master, fg_color="transparent", width=size, height=size, **kwargs)
        self.on_play_start = on_play_start
        self.on_toggle = on_toggle
        self.num_bars = num_bars
        self.size = size
        self.is_playing = False
        self.levels = [0.10] * num_bars
        self._after_id = None
        self._external_stream_active = False

        self.canvas = ctk.CTkCanvas(
            self,
            width=size,
            height=size,
            bg="#14171d",
            highlightthickness=0,
        )
        self.canvas.pack()

        self.cx = size / 2
        self.cy = size / 2
        self.orb_radius = size * 0.23
        self.inner_gap = 2.5
        self.max_bar_len = size * 0.19

        self.canvas.bind("<Button-1>", self._handle_click)
        self._render_orb()

    def _handle_click(self, _event):
        next_state = not self.is_playing
        if next_state and callable(self.on_play_start):
            self.on_play_start(self)
        self.set_playing(next_state)
        if callable(self.on_toggle):
            self.on_toggle(self, self.is_playing)

    def set_playing(self, playing: bool):
        self.is_playing = playing
        if self.is_playing:
            # Só inicia animação sintética se não houver níveis vindos de áudio real
            if not self._external_stream_active and self._after_id is None:
                self._animate()
        else:
            if self._after_id is not None:
                self.after_cancel(self._after_id)
                self._after_id = None
            self.levels = [0.10] * self.num_bars
            self._render_orb()

    def set_audio_levels(self, levels: list[float]):
        if not levels or not self.is_playing:
            return

        self._external_stream_active = True
        if self._after_id is not None:
            self.after_cancel(self._after_id)
            self._after_id = None

        n_in = len(levels)
        resampled = []
        for i in range(self.num_bars):
            idx = min(n_in - 1, int(i * n_in / self.num_bars))
            val = max(0.08, min(1.0, float(levels[idx])))
            # Suavização para evitar tremulação excessiva entre frames
            smooth = self.levels[i] * 0.45 + val * 0.55
            resampled.append(max(0.10, min(1.0, smooth)))

        self.levels = resampled
        self._render_orb()

    def _animate(self):
        if not self.is_playing or self._external_stream_active:
            self._after_id = None
            return

        new_levels = []
        for i, prev in enumerate(self.levels):
            target = random.uniform(0.15, 1.0)
            wave = 0.5 + 0.5 * math.sin(i * 0.65 + random.uniform(-0.35, 0.35))
            blended = prev * 0.4 + (target * 0.65 + wave * 0.35) * 0.6
            new_levels.append(max(0.10, min(1.0, blended)))

        self.levels = new_levels
        self._render_orb()
        self._after_id = self.after(45, self._animate)

    def _render_orb(self):
        self.canvas.delete("all")
        r_start = self.orb_radius + self.inner_gap

        # Expansão sutil do núcleo conforme a média de energia das barras
        avg_level = sum(self.levels) / max(1, len(self.levels))
        dynamic_radius = self.orb_radius + (avg_level - 0.10) * (self.size * 0.045)

        for i in range(self.num_bars):
            angle = (2 * math.pi * i) / self.num_bars - (math.pi / 2)
            r_end = r_start + self.levels[i] * self.max_bar_len

            x1 = self.cx + r_start * math.cos(angle)
            y1 = self.cy + r_start * math.sin(angle)
            x2 = self.cx + r_end * math.cos(angle)
            y2 = self.cy + r_end * math.sin(angle)

            color = "#3b82f6" if self.is_playing else "#64748b"
            self.canvas.create_line(
                x1, y1, x2, y2,
                fill=color,
                width=2,
                capstyle="round",
            )

        orb_fill = "#2563eb" if self.is_playing else "#1e2430"
        orb_outline = "#93c5fd" if self.is_playing else "#cbd5e1"

        self.canvas.create_oval(
            self.cx - dynamic_radius,
            self.cy - dynamic_radius,
            self.cx + dynamic_radius,
            self.cy + dynamic_radius,
            fill=orb_fill,
            outline=orb_outline,
            width=2,
        )

        if not self.is_playing:
            w = self.orb_radius * 0.55
            h = self.orb_radius * 0.68
            ox = w * 0.18
            pts = [
                self.cx - w / 2 + ox, self.cy - h / 2,
                self.cx - w / 2 + ox, self.cy + h / 2,
                self.cx + w / 2 + ox, self.cy,
            ]
            self.canvas.create_polygon(pts, fill="#f8fafc", outline="#f8fafc")
        else:
            bw = self.orb_radius * 0.20
            bh = self.orb_radius * 0.65
            gap = self.orb_radius * 0.16
            self.canvas.create_rectangle(
                self.cx - gap - bw, self.cy - bh / 2,
                self.cx - gap, self.cy + bh / 2,
                fill="#f8fafc", outline=""
            )
            self.canvas.create_rectangle(
                self.cx + gap, self.cy - bh / 2,
                self.cx + gap + bw, self.cy + bh / 2,
                fill="#f8fafc", outline=""
            )