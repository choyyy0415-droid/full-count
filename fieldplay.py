"""A batted-ball sequence and one optional extra-base race.

The Game is unchanged during animation. Its ordinary hit is committed exactly
once, followed by the optional runner's safe/out result. This is intentionally
arcade baseball: ordinary hits advance all runners by the awarded base count.
"""
from copy import deepcopy
import math

HOME = (550, 185)
BASES = [HOME, (735, 350), (550, 515), (365, 350), HOME]
FIELDERS = [(330, 530), (550, 595), (770, 530), (395, 380),
            (705, 380), (480, 460), (620, 460), (550, 350)]


def lerp(a, b, t):
    t = max(0, min(1, t))
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def base_position(progress):
    progress = max(0, min(4, progress))
    idx = min(3, int(progress))
    return lerp(BASES[idx], BASES[idx + 1], progress - idx)


class FieldPlay:
    FLIGHT = 1.25
    SETTLE = 2.8
    DECISION_END = 5.8

    def __init__(self, game, result, now, direction=0, manual=True):
        if result not in ('single', 'double', 'homer', 'out'):
            raise ValueError('Only fair batted balls have field sequences')
        self.result = result
        self.started = now
        self.steps = {'single': 1, 'double': 2, 'homer': 4, 'out': 0}[result]
        self.original = list(game.bases)
        preview = deepcopy(game)
        preview.apply(result)
        self.preview_bases = list(preview.bases)
        self.lead = next((i + 1 for i in (2, 1, 0) if preview.bases[i]), None)
        self.manual = manual and result in ('single', 'double') and self.lead is not None
        direction = max(-1, min(1, direction))
        reach = {'out': 130, 'single': 245, 'double': 330, 'homer': 425}[result]
        self.landing = (550 + direction * reach * .85, 185 + reach)
        self.fielder = min(FIELDERS, key=lambda pos: math.dist(pos, self.landing))
        self.pickup_at = self.FLIGHT + math.dist(self.fielder, self.landing) / 180 + .25
        self.run_started = None
        self.return_started = None
        self.return_progress = 0
        self.race = None
        self.committed = False
        self.run_duration = 2.0
        self.throw_duration = None
        self.throw_at = None

    def elapsed(self, now):
        return max(0, now - self.started)

    def can_advance(self, now):
        return (self.manual and self.SETTLE <= self.elapsed(now) < self.DECISION_END
                and self.run_started is None)

    def advance(self, now):
        if not self.can_advance(now):
            return False
        self.run_started = now
        distance = math.dist(self.landing, BASES[self.lead + 1])
        # Infield relay time makes long outfield hits safer than shallow ones.
        self.throw_duration = .65 + distance / 225
        self.throw_at = now + self.throw_duration
        self.race = 'running'
        return True

    def retreat(self, now):
        self.update(now)
        if self.race != 'running':
            return False
        self.return_progress = min(1, (now - self.run_started) / self.run_duration)
        self.return_started = now
        self.race = 'returning'
        return True

    def progress(self, now):
        if self.run_started is None:
            return 0
        if self.return_started is not None:
            return max(0, self.return_progress - (now - self.return_started) / self.run_duration)
        end = min(now, self.throw_at) if self.race == 'out' else now
        return max(0, min(1, (end - self.run_started) / self.run_duration))

    def update(self, now):
        if self.race == 'running':
            runner_arrival = self.run_started + self.run_duration
            # Compare scheduled arrivals, not frame sampling order.
            if now >= min(runner_arrival, self.throw_at):
                self.race = 'safe' if runner_arrival <= self.throw_at else 'out'
        elif self.race == 'returning' and self.progress(now) <= 0:
            self.race = 'returned'

    def done(self, now):
        self.update(now)
        if self.run_started is None:
            return self.elapsed(now) >= (self.DECISION_END if self.manual else self.SETTLE + .6)
        if self.race in ('safe', 'out'):
            resolved = min(self.run_started + self.run_duration, self.throw_at)
            return now >= resolved + 1.0
        if self.race == 'returned':
            return now >= self.return_started + self.return_progress * self.run_duration + .8
        return False

    def commit(self, game):
        if self.committed:
            raise RuntimeError('A field play may only be committed once')
        if self.run_started is not None and self.race not in ('safe', 'out', 'returned'):
            raise RuntimeError('The runner race is not finished')
        self.committed = True
        message = game.apply(self.result)
        if self.race in ('safe', 'out'):
            game.bases[self.lead - 1] = False
            if self.race == 'safe':
                if self.lead == 3:
                    game.scores[game.half] += 1
                else:
                    game.bases[self.lead] = True
                message += ' 추가 진루 세이프!'
            else:
                game.out()
                message += ' 추가 진루 아웃!'
        elif self.race == 'returned':
            message += ' 귀루 완료'
        return message

    def runners(self, now):
        t = min(1, self.elapsed(now) / self.SETTLE)
        origins = [0] + [i+1 for i, present in enumerate(self.original) if present]
        runners = []
        for origin in origins:
            destination = min(4, origin + self.steps)
            if self.result == 'out':
                destination = 1 if origin == 0 else origin
            progress = origin + (destination-origin) * t
            if self.result != 'out' and destination == 4 and t >= 1:
                continue
            if self.result == 'out' and origin == 0 and t >= 1:
                continue
            selected = destination == self.lead and self.result in ('single', 'double')
            if selected and t >= 1 and self.run_started is not None:
                progress += self.progress(now)
            if selected and self.race == 'out':
                continue
            if progress >= 4:
                continue
            runners.append((base_position(progress), selected and self.manual))
        return runners
