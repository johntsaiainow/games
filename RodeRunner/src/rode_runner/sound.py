"""Programmatic retro 8-bit sound synthesizer with safe headless fallback."""

from __future__ import annotations

import array
import io
import math
import random
import wave

import pygame


SAMPLE_RATE = 22050


def _synth_wav_bytes(
    notes: list[tuple[float, float, float, str]],
    volume: float = 0.25,
) -> bytes:
    """Synthesize a list of (start_freq, end_freq, duration_sec, waveform) into WAV bytes."""
    samples = array.array("h")
    rng = random.Random(1337)

    for f_start, f_end, dur, waveform in notes:
        total = max(1, int(SAMPLE_RATE * dur))
        phase = 0.0
        for i in range(total):
            t = i / total
            freq = f_start + (f_end - f_start) * t
            phase += freq / SAMPLE_RATE

            # Smooth attack/decay envelope to avoid clicks
            env = 1.0
            if t < 0.05:
                env = t / 0.05
            elif t > 0.75:
                env = max(0.0, (1.0 - t) / 0.25)

            if waveform == "square":
                raw = 1.0 if (phase % 1.0) < 0.5 else -1.0
            elif waveform == "tri":
                p = phase % 1.0
                raw = 4.0 * abs(p - 0.5) - 1.0
            elif waveform == "noise":
                raw = rng.uniform(-1.0, 1.0)
            else:
                raw = math.sin(phase * math.tau)

            val = int(max(-32767, min(32767, raw * env * volume * 32767)))
            samples.append(val)

    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(samples.tobytes())
    return buf.getvalue()


class SoundBank:
    """Manages synthesized arcade sound effects and mute toggle."""

    def __init__(self) -> None:
        self.muted: bool = False
        self.available: bool = False
        self._sounds: dict[str, pygame.mixer.Sound] = {}

        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            self._build_sounds()
            self.available = True
        except pygame.error:
            self.available = False

    def _build_sounds(self) -> None:
        specs: dict[str, tuple[list[tuple[float, float, float, str]], float]] = {
            "dig": ([(920.0, 220.0, 0.14, "square")], 0.20),
            "gold": (
                [(587.3, 587.3, 0.06, "square"), (880.0, 880.0, 0.12, "square")],
                0.22,
            ),
            "trap": ([(220.0, 110.0, 0.12, "tri"), (140.0, 90.0, 0.10, "noise")], 0.24),
            "crush": ([(180.0, 60.0, 0.18, "noise"), (120.0, 55.0, 0.14, "square")], 0.26),
            "exit_reveal": (
                [
                    (440.0, 440.0, 0.07, "square"),
                    (554.4, 554.4, 0.07, "square"),
                    (659.3, 659.3, 0.07, "square"),
                    (880.0, 880.0, 0.18, "square"),
                ],
                0.22,
            ),
            "level_clear": (
                [
                    (523.3, 523.3, 0.08, "square"),
                    (659.3, 659.3, 0.08, "square"),
                    (784.0, 784.0, 0.08, "square"),
                    (1046.5, 1046.5, 0.16, "square"),
                    (784.0, 784.0, 0.08, "square"),
                    (1046.5, 1046.5, 0.24, "square"),
                ],
                0.22,
            ),
            "death": (
                [
                    (493.9, 349.2, 0.14, "saw" if False else "square"),
                    (349.2, 196.0, 0.18, "square"),
                    (196.0, 98.0, 0.26, "tri"),
                ],
                0.24,
            ),
            "menu": ([(660.0, 720.0, 0.045, "tri")], 0.18),
        }

        for name, (notes, vol) in specs.items():
            wav_bytes = _synth_wav_bytes(notes, volume=vol)
            self._sounds[name] = pygame.mixer.Sound(file=io.BytesIO(wav_bytes))

    def play(self, name: str) -> None:
        """Play a sound effect by name if audio is enabled and unmuted."""
        if self.muted or not self.available:
            return
        snd = self._sounds.get(name)
        if snd is not None:
            snd.play()

    def toggle_mute(self) -> bool:
        """Toggle mute state and return new muted status."""
        self.muted = not self.muted
        return self.muted
