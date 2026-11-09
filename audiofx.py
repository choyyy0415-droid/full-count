"""Small original synthesized effects; audio failure never prevents play."""
from pathlib import Path
import pico2d as p


class Effects:
    def __init__(self, muted=False):
        self.muted = muted
        self.sounds = {}
        if muted:
            return
        for name in ('hit', 'call', 'score'):
            try:
                self.sounds[name] = p.load_wav(str(Path(__file__).parent/'assets'/'sfx'/(name+'.wav')))
            except Exception:
                pass

    def play(self, name):
        if not self.muted and name in self.sounds:
            try:
                self.sounds[name].play()
            except Exception:
                pass
