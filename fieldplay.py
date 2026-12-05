"""A batted-ball sequence and one optional extra-base race.

The Game is unchanged during animation. Its ordinary hit is committed exactly
once, followed by the optional runner's safe/out result. This is intentionally
arcade baseball: ordinary hits advance all runners by the awarded base count.
"""
from copy import deepcopy
import math
from dataclasses import dataclass
from fielder_sprites import glove_offset, throw_hand, facing
from stadium import (HOME, BASES, MOUND, infield_point, home_run_target,
                     fence_distance, inside_field)

FIELDERS = ([(330, 515), (550, 550), (770, 515)] +
            [infield_point(pos) for pos in ((395,380),(705,380),(480,460),(620,460))] +
            [MOUND])
DEFENDERS = FIELDERS + [(550, 151)]
OUTFIELDERS = (0,1,2)
INFIELDERS = (3,4,5,6,7)


def fielding_candidates(point):
    """Deep balls belong to the outfield; infielders only chase nearby balls."""
    nearest=min(math.dist(FIELDERS[i],point) for i in INFIELDERS)
    if point[1]>BASES[2][1]+35 or nearest>110:
        return OUTFIELDERS
    return INFIELDERS


def limited_move(home,target,distance):
    return lerp(home,target,min(1,distance/max(.001,math.dist(home,target))))


@dataclass(frozen=True)
class DefenderView:
    index: int
    position: tuple
    pose: str
    role: str
    direction: tuple = (0,-1)
    action: float = 0


@dataclass(frozen=True)
class ThrowLeg:
    thrower: int
    receiver: int
    release: float
    arrival: float
    origin: tuple
    target: tuple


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
    REACTION = .18
    FIELDER_SPEED = 180
    LINE_AIR_TIME = .52
    HOMER_FLIGHT = 2.4

    def __init__(self, game, result, now, direction=0, manual=True, trajectory='ground'):
        if result not in ('single', 'double', 'homer', 'out'):
            raise ValueError('Only fair batted balls have field sequences')
        self.result = result
        self.trajectory = 'fly' if result == 'homer' else trajectory
        if self.trajectory not in ('ground', 'line', 'fly'):
            raise ValueError('Unknown batted-ball trajectory')
        self.caught = False
        self.catch_at = None
        self.catch_point = None
        self.outs_before = game.outs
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
        if result == 'homer':
            self.landing = home_run_target(direction)
        else:
            self.landing = inside_field(self.landing)
        self.fielder_index=min(fielding_candidates(self.landing),
                               key=lambda i:math.dist(FIELDERS[i],self.landing))
        self.fielder = FIELDERS[self.fielder_index]
        self.chase_duration = math.dist(self.fielder, self.landing) / self.FIELDER_SPEED
        self.pickup_at = max(self.FLIGHT, self.REACTION + self.chase_duration) + .25
        self._plan_air_catch()
        self.run_started = None
        self.return_started = None
        self.return_progress = 0
        self.race = None
        self.committed = False
        self.run_duration = 2.0
        self.throw_duration = None
        self.throw_at = None
        if self.result!='homer' and self.catch_at is None:
            release,self.throw_at,_,_=self.throw_window()
            self.throw_duration=self.throw_at-release

    def flight_height(self, elapsed):
        t = max(0, min(1, elapsed / self.FLIGHT))
        if self.trajectory == 'fly':
            return math.sin(t * math.pi) * 100
        if self.trajectory == 'line' and elapsed < self.LINE_AIR_TIME:
            return 24 * max(0, 1 - elapsed / self.LINE_AIR_TIME) ** .25
        return abs(math.sin(t * math.pi * 3)) * 9 * (1 - t)

    def _plan_air_catch(self):
        """Find an airborne interception on a fixed clock, not the render FPS."""
        if self.result == 'homer' or self.trajectory == 'ground':
            return
        air_end = self.FLIGHT if self.trajectory == 'fly' else self.LINE_AIR_TIME
        for tick in range(math.ceil(self.REACTION * 120), math.ceil(air_end * 120)):
            elapsed = tick / 120
            if not 14 <= self.flight_height(elapsed) <= 32:
                continue
            point = lerp(HOME, self.landing, elapsed / self.FLIGHT)
            index = min(fielding_candidates(point), key=lambda i: math.dist(FIELDERS[i], point))
            distance = math.dist(FIELDERS[index], point)
            if distance <= self.FIELDER_SPEED * (elapsed - self.REACTION):
                self.fielder_index = index
                self.fielder = FIELDERS[index]
                self.catch_at = self.started + elapsed
                self.catch_point = point
                self.chase_duration = distance / self.FIELDER_SPEED
                self.pickup_at = elapsed
                return

    def cover_base(self):
        return min(4, self.lead + 1) if self.manual else (1 if self.result == 'out' else 2)

    @staticmethod
    def receiving_point(base):
        x, y = BASES[base]
        return x + 28, y + 8

    def defense_plan(self):
        bx,by=BASES[self.cover_base()]
        target=(bx+18,by+8)
        cover=min((i for i in (*INFIELDERS,8) if i!=self.fielder_index),
                  key=lambda i:math.dist(DEFENDERS[i],target))
        backup_target=inside_field((self.landing[0],self.landing[1]+60),.87)
        backup=min((i for i in OUTFIELDERS if i!=self.fielder_index),
                   key=lambda i:math.dist(DEFENDERS[i],backup_target))
        backup_target=limited_move(DEFENDERS[backup],backup_target,140)
        relay_target=lerp(target,self.landing,.45)
        relay_target=(relay_target[0],min(relay_target[1],BASES[2][1]+25))
        # Shortstop / second baseman cuts off outfield throws. Other outfielders
        # back up the hit, and never receive the throw back toward the diamond.
        relay_candidates=[i for i in (5,6) if i not in (cover,self.fielder_index)]
        if not relay_candidates:relay_candidates=[i for i in INFIELDERS if i not in (cover,self.fielder_index)]
        relay=min(relay_candidates,
                  key=lambda i:math.dist(DEFENDERS[i],relay_target))
        relay_target=limited_move(DEFENDERS[relay],relay_target,80)
        return cover,target,backup,backup_target,relay,relay_target

    def throw_window(self):
        """Release and arrival times share the same clock as the runner verdict."""
        if self.result == 'homer' or self.catch_at is not None:
            return None
        # Defense runs on its own clock from pickup, regardless of runner input.
        _,cover,_,_,_,relay=self.defense_plan()
        first_target=relay if self.fielder_index in OUTFIELDERS else cover
        last_origin=relay if self.fielder_index in OUTFIELDERS else self.landing
        offset=glove_offset((first_target[0]-self.landing[0],first_target[1]-self.landing[1]))
        origin=(self.landing[0]+offset[0],self.landing[1])
        receive_offset=glove_offset((last_origin[0]-cover[0],last_origin[1]-cover[1]))
        visible_target=(cover[0]+receive_offset[0],cover[1])
        release = self.started+self.pickup_at+.25
        target = self.receiving_point(self.cover_base())
        if self.fielder_index in OUTFIELDERS:
            distance=math.dist(self.landing,relay)+math.dist(relay,target)
            arrival=release+.65+distance/150
        else:
            arrival=release+.35+math.dist(self.landing,target)/450
        return release, arrival, origin, visible_target

    def throw_legs(self):
        window=self.throw_window()
        if window is None:return ()
        release,arrival,origin,target=window
        cover,cover_pos,_,_,relay,relay_pos=self.defense_plan()
        if self.fielder_index not in OUTFIELDERS:
            return (ThrowLeg(self.fielder_index,cover,release,arrival,origin,target),)
        dx,_=glove_offset((self.landing[0]-relay_pos[0],self.landing[1]-relay_pos[1]))
        relay_glove=(relay_pos[0]+dx,relay_pos[1])
        dx,_=glove_offset((cover_pos[0]-relay_pos[0],cover_pos[1]-relay_pos[1]))
        relay_release=(relay_pos[0]+dx,relay_pos[1])
        d1=math.dist(origin,relay_glove);d2=math.dist(relay_release,target)
        flight=max(.02,arrival-release-.22)
        caught=release+flight*d1/max(.001,d1+d2)
        return (ThrowLeg(self.fielder_index,relay,release,caught,origin,relay_glove),
                ThrowLeg(relay,cover,caught+.22,arrival,relay_release,target))

    def defenders(self, now):
        """Chase, cover, throw and recover without teleporting fielders to bases."""
        elapsed = self.elapsed(now)
        cover,target,backup,backup_target,relay,relay_target=self.defense_plan()
        window = self.throw_window()
        legs=self.throw_legs()
        out_target=relay_target if len(legs)==2 else target
        incoming=relay_target if len(legs)==2 else self.landing
        views = []
        for index, home in enumerate(DEFENDERS):
            pos, pose, role = home, 'idle', ''
            direction=(HOME[0]-home[0],HOME[1]-home[1])
            action=0
            if self.result != 'homer':
                if index == self.fielder_index:
                    t = (elapsed - .18) / max(.01, self.chase_duration)
                    pos = lerp(home, self.catch_point or self.landing, t)
                    endpoint=self.catch_point or self.landing
                    direction=(endpoint[0]-home[0],endpoint[1]-home[1]) if 0<t<1 else (out_target[0]-pos[0],out_target[1]-pos[1])
                    pose = 'run' if 0 < t < 1 else 'idle'
                    if elapsed>=self.pickup_at:pose='hold'
                    if self.catch_at is not None and now>=self.catch_at:direction=(0,-1)
                    role = '타구 추적' if elapsed < self.pickup_at else '포구'
                    if self.pickup_at - .2 <= elapsed <= self.pickup_at + .25:
                        pose = 'catch'
                    if window and window[0] - .18 <= now < window[0] + .25:
                        pose, role = 'throw', '송구'
                        action=(now-window[0]+.18)/.43
                elif index == cover and self.catch_at is None:
                    duration = math.dist(home, target) / 200
                    t = (elapsed - .18) / max(.01, duration)
                    pos = lerp(home, target, t)
                    direction=(target[0]-home[0],target[1]-home[1]) if 0<t<1 else (incoming[0]-target[0],incoming[1]-target[1])
                    pose = 'run' if 0 < t < 1 else 'ready'
                    if window and window[1]-.16<=now<window[1]+.25:pose='catch'
                    elif window and now>=window[1]:pose='hold'
                    role = '베이스 커버'
                elif index == backup and self.catch_at is None:
                    t = (elapsed - .4) / max(.01, math.dist(home, backup_target) / 145)
                    pos = lerp(home, backup_target, t)
                    direction=(backup_target[0]-home[0],backup_target[1]-home[1])
                    pose = 'run' if 0 < t < 1 else 'idle'
                    role = '백업'
                elif index == relay and self.catch_at is None and self.fielder_index in OUTFIELDERS:
                    t=(elapsed-.3)/max(.01,math.dist(home,relay_target)/170)
                    pos=lerp(home,relay_target,t)
                    direction=(relay_target[0]-home[0],relay_target[1]-home[1]) if 0<t<1 else (self.landing[0]-pos[0],self.landing[1]-pos[1])
                    pose='run' if 0<t<1 else 'ready'
                    role='중계 대기'
                    if len(legs)==2:
                        received=legs[0].arrival;sent=legs[1].release
                        if received-.16<=now<sent-.18:
                            pose,role='catch','중계 포구'
                        elif sent-.18<=now<sent+.25:
                            direction=(target[0]-pos[0],target[1]-pos[1])
                            pose,role='throw','중계 송구'
                            action=(now-sent+.18)/.43
                if window and now > window[1] + .25:
                    direction=(home[0]-pos[0],home[1]-pos[1])
                    pos = lerp(pos, home, (now - window[1] - .25) / 1.2)
                    if now < window[1] + 1.45 and pos != home:
                        pose = 'run'
            views.append(DefenderView(index, pos, pose, role,direction,action))
        return views

    def ball_position(self, now):
        """A single ball travels from the hit, to the glove, to the receiving base."""
        elapsed = self.elapsed(now)
        if self.result == 'homer':
            x,y = lerp(HOME,self.landing,elapsed/self.HOMER_FLIGHT)
            t = min(1,elapsed/self.HOMER_FLIGHT)
            # Keep the high ball visible below the scoreboard in this camera.
            height = min(105*math.sin(math.pi*t),max(0,638-y))
            return x,y,height
        if self.catch_at is not None and now >= self.catch_at:
            return self.catch_point[0]+10,self.catch_point[1],20
        if elapsed < self.FLIGHT:
            t = elapsed / self.FLIGHT
            x, y = lerp(HOME, self.landing, t)
            return x, y, self.flight_height(elapsed)
        if elapsed < self.pickup_at:
            return *self.landing, 4
        legs=self.throw_legs()
        release, arrival, origin, target = self.throw_window()
        if now < release:
            if now>=release-.18:
                view=self.defenders(now)[self.fielder_index]
                hx,hy=throw_hand((now-release+.18)/.43)
                if facing(view.direction)=='left':hx=23-hx
                return view.position[0]+(hx-12)*2,view.position[1],hy*2
            return origin[0], origin[1], 20
        for i,leg in enumerate(legs):
            if leg.release<=now<leg.arrival:
                t=(now-leg.release)/(leg.arrival-leg.release)
                x,y=lerp(leg.origin,leg.target,t)
                return x,y,32*(1-t)+20*t+math.sin(t*math.pi)*38
            if i+1<len(legs) and leg.arrival<=now<legs[i+1].release:
                next_leg=legs[i+1]
                if now<next_leg.release-.18:return *leg.target,20
                view=self.defenders(now)[next_leg.thrower]
                hx,hy=throw_hand((now-next_leg.release+.18)/.43)
                if facing(view.direction)=='left':hx=23-hx
                hand=(view.position[0]+(hx-12)*2,view.position[1],hy*2)
                turn=min(1,(now-(next_leg.release-.18))/.03)
                return tuple(a+(b-a)*turn for a,b in zip((*leg.target,20),hand))
        receiver = next(view for view in self.defenders(now) if view.role == '베이스 커버')
        dx,height=glove_offset(receiver.direction)
        return receiver.position[0]+dx,receiver.position[1],height

    def over_fence(self, now):
        return (self.result == 'homer' and
                fence_distance(self.ball_position(now)[:2]) >= 1)

    def elapsed(self, now):
        return max(0, now - self.started)

    def decision_deadline(self):
        arrival=self.throw_window()[1] if self.throw_window() else self.started+self.SETTLE
        return max(self.started+self.SETTLE+.8,
                   min(self.started+self.DECISION_END,arrival+.35))

    def can_advance(self, now):
        self.update(now)
        return (self.manual and self.SETTLE <= self.elapsed(now) and now<self.decision_deadline()
                and self.run_started is None)

    def advance(self, now):
        if not self.can_advance(now):
            return False
        self.run_started = now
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
        end = min(now,self.run_started+self.run_duration) if self.race=='out' else now
        return max(0, min(1, (end - self.run_started) / self.run_duration))

    def update(self, now):
        if self.catch_at is not None and now >= self.catch_at and not self.caught:
            self.caught = True
            self.result = 'out'
            self.steps = 0
            self.manual = False
            self.lead = None
            self.preview_bases = [False] * 3 if self.outs_before == 2 else list(self.original)
        if self.race == 'running':
            runner_arrival = self.run_started + self.run_duration
            # A ball waiting at the base does not retire a runner halfway there.
            # Allow a retreat until the runner reaches that base.
            if now >= runner_arrival:
                self.race = 'safe' if runner_arrival <= self.throw_at else 'out'
        elif self.race == 'returning' and self.progress(now) <= 0:
            self.race = 'returned'

    def done(self, now):
        self.update(now)
        if self.catch_at is not None:
            return self.caught and now >= self.catch_at + .9
        if self.run_started is None:
            if self.manual:
                return now>=self.decision_deadline()
            window=self.throw_window()
            return now>=max(self.started+self.SETTLE+.6,window[1]+.35 if window else 0)
        if self.race in ('safe', 'out'):
            resolved = self.run_started+self.run_duration
            return now >= max(resolved+1.0,self.throw_at+.15)
        if self.race == 'returned':
            returned=self.return_started+self.return_progress*self.run_duration+.8
            return now>=max(returned,self.throw_at+.15)
        return False

    def commit(self, game):
        if self.committed:
            raise RuntimeError('A field play may only be committed once')
        if self.run_started is not None and self.race not in ('safe', 'out', 'returned'):
            raise RuntimeError('The runner race is not finished')
        if self.catch_at is not None and not self.caught:
            raise RuntimeError('The airborne catch is not finished')
        self.committed = True
        message = game.apply(self.result)
        if self.caught:
            return '뜬공 아웃!' if self.trajectory == 'fly' else '직선타 아웃!'
        if self.race in ('safe', 'out'):
            game.bases[self.lead - 1] = False
            if self.race == 'safe':
                if self.lead == 3:
                    game.score()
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
        if self.caught:
            return [(BASES[i],False) for i in origins if i > 0]
        runners = []
        for origin in origins:
            destination = min(4, origin + self.steps)
            if self.result == 'out':
                destination = 1 if origin == 0 else origin
            progress = origin + (destination-origin) * t
            if self.catch_at is not None and origin > 0:
                progress = origin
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
