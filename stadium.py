"""Shared ground geometry for the stadium and home-run flight."""
import math

HOME = (550, 185)
FENCE_RX, FENCE_RY = 480, 405
INFIELD_SCALE = .82


def infield_point(point):
    """Keep home plate fixed while bringing the diamond toward the batter."""
    return (HOME[0]+(point[0]-HOME[0])*INFIELD_SCALE,
            HOME[1]+(point[1]-HOME[1])*INFIELD_SCALE)


BASES = [HOME, infield_point((735,350)), infield_point((550,515)),
         infield_point((365,350)), HOME]
MOUND = infield_point((550,350))


def arc(scale=1, steps=48):
    return [(HOME[0] + FENCE_RX * scale * math.cos(math.radians(a)),
             HOME[1] + FENCE_RY * scale * math.sin(math.radians(a)))
            for a in (45 + 90 * i / steps for i in range(steps + 1))]


def fence_distance(point):
    """Normalized distance: below one is grass, above one is beyond the wall."""
    return math.hypot((point[0]-HOME[0])/FENCE_RX,
                      (point[1]-HOME[1])/FENCE_RY)


def home_run_target(direction):
    dx, dy = direction * .85, 1
    length = math.hypot(dx/FENCE_RX, dy/FENCE_RY)
    return HOME[0] + dx/length*1.04, HOME[1] + dy/length*1.04


def inside_field(point, limit=.93):
    radius = fence_distance(point)
    scale = min(1,limit/max(.001,radius))
    return (HOME[0]+(point[0]-HOME[0])*scale,
            HOME[1]+(point[1]-HOME[1])*scale)
