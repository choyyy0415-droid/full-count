"""Small, shared difficulty settings for input, timing guidance and AI."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Difficulty:
    name: str
    timing: float
    aim: float
    pitch_speed: float
    guide: bool


DIFFICULTIES = (
    Difficulty('쉬움', timing=1.65, aim=1.25, pitch_speed=1.18, guide=True),
    Difficulty('보통', timing=1.0, aim=1.0, pitch_speed=1.0, guide=False),
)


def swing_quality(timing, distance, prediction_bonus, difficulty):
    from baseball import contact
    return contact(timing, distance / difficulty.aim,
                   prediction_bonus * difficulty.timing)


def shift_match_clock(app, delta):
    """Pause game time as well as rendering, including an in-flight throw."""
    for name in ('wait_until', 'swing_until', 'banner_until', 'banner_started',
                 'pitcher_started', 'swing_started', 'gauge_start',
                 'intro_started', 'match_started'):
        value = getattr(app, name, None)
        if value is not None:
            setattr(app, name, value + delta)
    if app.pitch:
        app.pitch['start'] += delta
    if app.pending_swing:
        at, result = app.pending_swing
        app.pending_swing = (at + delta, result)
    if app.field:
        for name in ('started', 'run_started', 'return_started', 'throw_at', 'catch_at'):
            value = getattr(app.field, name, None)
            if value is not None:
                setattr(app.field, name, value + delta)
