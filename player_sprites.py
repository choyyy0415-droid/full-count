"""Fixed-foot sprite playback, following the lecture's clip_draw approach."""
from pathlib import Path

CELL = 128
WINDUP = .68
SWING_CONTACT = .10
BATTER_TIMES = (.025, .025, .025, .025, .10, .14, .17, .14)
PITCHER_TIMES = (.15, .20, .18, .15, .08, .18, .20, .15)
RELEASE_POINT = (530, 575)


def frame_at(elapsed, durations):
    """Play once and hold the final frame; never restart mid-swing."""
    if elapsed < 0:
        return 0
    for index, duration in enumerate(durations):
        if elapsed < duration - 1e-9:
            return index
        elapsed -= duration
    return len(durations)-1


class PlayerSprites:
    def __init__(self):
        import pico2d as p
        folder = Path(__file__).parent/'assets'/'players'/'v2'
        self.batter = p.load_image(str(folder/'batter_sheet.png'))
        self.pitcher = p.load_image(str(folder/'pitcher_sheet.png'))
        # Keep pixel edges sharp when enlarging the 128px clip cells.
        try:
            from sdl2 import SDL_SetTextureScaleMode, SDL_ScaleModeNearest
            for image in (self.batter,self.pitcher):
                SDL_SetTextureScaleMode(image.texture,SDL_ScaleModeNearest)
        except (ImportError,AttributeError):
            pass

    def draw_batter(self, frame, x=410, ground=180, width=360):
        # Extracted cells share one foot baseline at y=18 in 128px cells.
        self.batter.clip_draw(frame*CELL,0,CELL,CELL,x,
                              ground+(64-18)*width/CELL,width,width)

    def draw_pitcher(self, frame, x=550, ground=500, width=140):
        self.pitcher.clip_draw(frame*CELL,0,CELL,CELL,x,
                               ground+(64-18)*width/CELL,width,width)
