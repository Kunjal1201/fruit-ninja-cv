"""Short, non-blocking sound effects for Windows, macOS and Linux."""
import math
import shutil
import struct
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

RATE = 22050


def _write_tone(path, freq, duration):
    """Write a sine tone that fades out, to avoid clicks."""
    n = int(RATE * duration)
    samples = (
        int(12000 * (1 - i / n) * math.sin(2 * math.pi * freq * i / RATE))
        for i in range(n)
    )
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(RATE)
        f.writeframes(b"".join(struct.pack("<h", s) for s in samples))


class Sounds:
    def __init__(self):
        self.muted = False
        self._dir = tempfile.TemporaryDirectory()
        self._files = {}
        for name, freq, duration in (("slice", 1050, 0.09), ("bomb", 150, 0.6)):
            path = Path(self._dir.name) / f"{name}.wav"
            _write_tone(path, freq, duration)
            self._files[name] = str(path)

    def play(self, name):
        """Start a sound and return immediately so the game never freezes."""
        if self.muted:
            return
        path = self._files[name]
        try:
            if sys.platform == "win32":
                import winsound
                winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
            else:
                player = "afplay" if sys.platform == "darwin" else "aplay"
                if shutil.which(player):
                    subprocess.Popen([player, path], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
        except (OSError, RuntimeError) as e:
            print(f"Sound error: {e}")
