"""Full Count: pico2d pixel baseball with live-ball baserunning."""
import argparse
import math
import os
import random
import time
import ctypes
from pathlib import Path
import pico2d as p
from baseball import Game, contact
from fieldplay import FieldPlay
from audiofx import Effects
from player_sprites import WINDUP, SWING_CONTACT, BATTER_TIMES
from gameplay import DIFFICULTIES, swing_quality, shift_match_clock
from menu_layout import BUTTONS, INNING_CHOICES

W, H = 1100, 760
ZONE = (455, 235, 645, 445)


class App:
    def __init__(self, muted=False):
        font = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/malgun.ttf'
        if not font.exists():
            font = Path(__file__).parent / 'assets/font.ttf'
        if not font.exists():
            raise RuntimeError('한글 글꼴이 필요합니다. assets/font.ttf에 글꼴을 넣어 주세요.')
        self.fonts = {n: p.load_font(str(font), n) for n in (18, 23, 30, 52)}
        self.text_widths = {}
        self.running = True
        self.screen = 'menu'
        self.innings = 1
        self.role = 'batter'
        self.mode = 'batter'
        self.mouse = (550, 330)
        self.kind = 0
        self.predict = -1
        self.game = None
        self.pitch = None
        self.message = ''
        self.wait_until = 0
        self.stage = 'ready'
        self.recent = []
        self.total_pitches = 0
        self.field = None
        self.hit_direction = 0
        self.feedback = ''
        self.swing_until = 0
        self.effects = Effects(muted)
        self.sprites = None
        self.swing_started = None
        self.pitcher_started = None
        self.pending_swing = None
        self.difficulty_index = 0
        self.overlay_parent = 'menu'
        self.paused_at = None
        self.intro_started = None
        self.match_started = None
        self.banner_started = 0
        self.banner_until = 0
        self.banner_title = ''
        self.result_started = None
        self.contact_result = None
        self.hit_trajectory = None
        self.contact_point = None

    @property
    def difficulty(self):
        return DIFFICULTIES[self.difficulty_index]

    def start(self, role):
        self.mode=role
        self.role='pitcher' if role=='full' else role
        self.game = Game(innings=self.innings)
        self.screen = 'game'
        self.pitch = None
        self.stage = 'ready'
        self.recent = []
        self.total_pitches = 0
        self.predict = -1
        self.message = '타격 준비! Space로 투구 시작' if role == 'batter' else '구종과 코스를 선택한 뒤 Space'
        self.wait_until = 0
        self.field = None
        self.swing_until = 0
        self.feedback = ''
        self.hit_direction = 0
        self.swing_started = None
        self.pitcher_started = None
        self.pending_swing = None
        self.match_started = None
        self.intro_started = None
        self.banner_until = 0
        self.paused_at = None
        self.result_started = None
        self.contact_result = None
        self.hit_trajectory = None
        self.contact_point = None

    def begin(self, role, now):
        self.start(role)
        self.screen = 'intro'
        self.intro_started = now

    def open_overlay(self, screen, now):
        self.overlay_parent = self.screen
        self.paused_at = now
        self.screen = screen

    def close_overlay(self, now):
        if self.overlay_parent in ('game', 'intro'):
            shift_match_clock(self, now - self.paused_at)
        self.screen = self.overlay_parent
        self.paused_at = None

    def inning_banner(self, now):
        self.banner_started = now
        self.banner_until = now + 1.2
        self.banner_title = f'{self.game.inning}회 ' + ('초' if self.game.half == 0 else '말')

    def player_half(self):
        # Player always controls HOME. Batting bottom or pitching top.
        if self.mode=='full':return self.game.half
        return 1 if self.role == 'batter' else 0

    def controls_half(self):
        return self.game is not None and self.game.half==self.player_half()

    def pitch_start(self, now, accuracy=1.0):
        self.hit_trajectory = None
        if self.role=='batter' or not self.controls_half():
            self.kind = random.choices(range(3), [5, 3, 2] if self.game.strikes < 2 else [3, 4, 3])[0]
            if random.random() < .68:
                target = (random.uniform(465, 635), random.uniform(245, 435))
            else:
                target = (random.choice([420, 680]), random.uniform(210, 470))
        else:
            x, y = self.mouse
            err = 8 + (1 - accuracy) * 100
            target = (max(385, min(715, x + random.uniform(-err, err))),
                      max(175, min(510, y + random.uniform(-err, err))))
        duration = WINDUP + [1.05, 1.28, 1.57][self.kind] * self.difficulty.pitch_speed
        self.pitch = dict(start=now, duration=duration, target=target, kind=self.kind, swing=False)
        self.pitcher_started = now
        self.stage = 'flight'
        self.total_pitches += 1
        self.message = '공을 보고 스윙하거나 기다리세요' if self.role == 'batter' else '투구 중'

    def finish(self, result, now):
        if result in ('single', 'double', 'homer', 'out'):
            self.field = FieldPlay(self.game, result, now + .55, self.hit_direction,
                                   manual=self.role=='batter' and self.controls_half(),
                                   trajectory=self.hit_trajectory or ('line' if result=='double' else 'ground'))
            self.effects.play('hit')
            self.pitch = None
            self.stage = 'field'
            self.message = '타구를 확인하세요!'
            return
        self.apply_result(result, now)

    def apply_result(self, result, now, message=None, before=None):
        g = self.game
        before = before or (g.inning, g.half)
        msg = message if message is not None else g.apply(result)
        self.pitch = None
        self.stage = 'ready'
        self.wait_until = now + 1.5
        self.message = msg
        self.effects.play('score' if '홈런' in msg or '세이프' in msg else 'call')
        if g.over:
            self.screen = 'result'
            self.result_started = now
        elif before != (g.inning, g.half):
            if self.mode=='full':
                self.role='pitcher' if g.half==0 else 'batter'
                self.kind=0
                self.predict=-1
                self.swing_started=None
                self.pitcher_started=None
                self.contact_result=None
            self.message += '   3아웃, 공수 교대'
            self.inning_banner(now)

    def swing(self, now):
        ball = self.pitch
        if not ball or ball['swing']:
            return
        ball['swing'] = True
        contact_at = now + SWING_CONTACT
        error = abs(contact_at - ball['start'] - ball['duration'])
        distance = math.dist(self.mouse, ball['target'])
        bonus = 1 if self.predict == -1 else (1.25 if (self.predict == 0) == (ball['kind'] == 0) else .8)
        signed = contact_at - ball['start'] - ball['duration']
        self.hit_direction = max(-1, min(1, signed * 7 + (self.mouse[0]-ball['target'][0])/110))
        self.feedback = 'PERFECT' if error < .045 and distance < 25 else ('EARLY' if signed < 0 else 'LATE')
        self.swing_started = now
        self.contact_point = self.mouse
        self.swing_until = now + sum(BATTER_TIMES)
        result = swing_quality(error, distance, bonus, self.difficulty)
        under_ball = self.mouse[1] < ball['target'][1] - 12
        self.hit_trajectory = 'fly' if under_ball else ('line' if result == 'double' else 'ground')
        self.contact_result = result
        resolve_at = max(contact_at, ball['start'] + ball['duration'] + .10) if result == 'strike' else contact_at
        self.pending_swing = (resolve_at, result)

    def update(self, now):
        if self.screen == 'intro':
            if now - self.intro_started >= 2.2:
                self.screen = 'game'
                self.inning_banner(now)
            return
        if self.screen != 'game' or now < self.wait_until:
            return
        if self.match_started is None:
            self.match_started = now
        if self.pending_swing:
            contact_at, result = self.pending_swing
            if now >= contact_at:
                self.pending_swing = None
                self.finish(result, contact_at)
            return
        if self.field:
            self.field.update(now)
            if self.field.done(now):
                before = (self.game.inning, self.game.half)
                message = self.field.commit(self.game)
                self.field = None
                self.apply_result(None, now, message, before)
            return
        if self.game.half != self.player_half():
            if not self.pitch:
                self.pitch_start(now)
                self.message='AI 경기'
        ai_batter=not self.controls_half() or self.role=='pitcher'
        if self.pitch and now>=self.pitch['start']+self.pitch['duration']+(0 if ai_batter else .2):
            resolved_at=self.pitch['start']+self.pitch['duration'] if ai_batter else now
            x, y = self.pitch['target']
            inside = ZONE[0] <= x <= ZONE[2] and ZONE[1] <= y <= ZONE[3]
            result = 'strike' if inside else 'ball'
            if ai_batter:
                cell = (self.kind, int((x-385)//100), int((y-175)//110))
                repeated = self.recent.count(cell)
                swing_chance = .78 if inside else .25
                swung = False
                if random.random() < swing_chance:
                    swung = True
                    error = abs(random.gauss((.12 if self.difficulty.guide else .095)
                                             - min(repeated, 3)*.016, .065))
                    result = contact(error, random.uniform(10, 90 - min(repeated,3)*12))
                self.recent = (self.recent + [cell])[-8:]
                self.hit_direction = random.uniform(-.9, .9)
                self.contact_result = result if swung else None
                self.hit_trajectory = ('fly' if random.random() < .25 else
                                       ('line' if result == 'double' else 'ground')) if swung else None
                if swung:
                    self.swing_started = resolved_at-SWING_CONTACT
                    self.swing_until = self.swing_started + sum(BATTER_TIMES)
                    self.contact_point=self.pitch['target']
            self.finish(result,resolved_at)

    def action(self, now):
        if self.screen != 'game' or now < self.wait_until or self.game.half != self.player_half():
            return
        if self.field:
            return
        if self.role == 'batter':
            if self.pitch:
                self.swing(now)
            else:
                self.pitch_start(now)
        elif self.stage == 'ready':
            self.stage = 'gauge'
            self.gauge_start = now
            self.message = 'Space를 다시 눌러 중앙에서 멈추세요'
        elif self.stage == 'gauge':
            accuracy = 1 - abs(math.sin((now-self.gauge_start)*3.5))
            self.pitch_start(now, accuracy)

    def events(self, now):
        for e in p.get_events():
            if e.type == p.SDL_QUIT:
                self.running = False
            elif e.type == p.SDL_MOUSEMOTION:
                if self.screen=='menu' or (self.screen=='game' and self.stage!='gauge'):
                    self.mouse = (e.x, H-e.y)
            elif e.type == p.SDL_MOUSEBUTTONDOWN and e.button == p.SDL_BUTTON_LEFT:
                if self.screen == 'menu':
                    self.mouse=(e.x,H-e.y)
                    for button in BUTTONS:
                        if not button.contains(*self.mouse):continue
                        if button.action=='difficulty':self.difficulty_index=button.value
                        elif button.action=='innings':self.innings=button.value
                        elif button.action=='start':self.begin(button.value,now)
                        elif button.action=='help':self.open_overlay('help',now)
                        elif button.action=='sound':self.effects.muted=not self.effects.muted
                        break
                elif self.screen=='game' and self.controls_half() and self.role=='batter' and self.pitch:
                    self.swing(now)
            elif e.type == p.SDL_KEYDOWN:
                if e.key == p.SDLK_m:
                    self.effects.muted = not self.effects.muted
                elif self.screen in ('pause', 'help'):
                    if e.key in (p.SDLK_ESCAPE, p.SDLK_SPACE, p.SDLK_RETURN, p.SDLK_h):
                        self.close_overlay(now)
                    elif self.screen == 'pause' and e.key == p.SDLK_q:
                        self.screen = 'menu'
                        self.paused_at = None
                elif e.key == p.SDLK_ESCAPE:
                    if self.screen == 'menu': self.running = False
                    elif self.screen in ('game', 'intro'): self.open_overlay('pause', now)
                    else: self.screen = 'menu'
                elif e.key == p.SDLK_h and self.screen in ('menu', 'game'):
                    self.open_overlay('help', now)
                elif self.screen == 'menu':
                    if e.key == p.SDLK_LEFT or e.key == p.SDLK_RIGHT:
                        choices = INNING_CHOICES
                        step = -1 if e.key == p.SDLK_LEFT else 1
                        self.innings = choices[(choices.index(self.innings)+step) % 4]
                    elif e.key == p.SDLK_d: self.difficulty_index = (self.difficulty_index + 1) % len(DIFFICULTIES)
                    elif e.key==p.SDLK_RETURN:self.begin('full',now)
                    elif e.key==p.SDLK_b:self.begin('batter',now)
                    elif e.key == p.SDLK_p: self.begin('pitcher', now)
                elif self.screen == 'intro':
                    if e.key in (p.SDLK_SPACE, p.SDLK_RETURN):
                        self.screen = 'game'
                        self.inning_banner(now)
                elif self.screen == 'result':
                    if e.key == p.SDLK_RETURN: self.start(self.mode)
                elif self.field:
                    if e.key == p.SDLK_r: self.field.advance(now)
                    elif e.key == p.SDLK_f: self.field.retreat(now)
                elif e.key == p.SDLK_SPACE: self.action(now)
                elif self.controls_half() and not self.pitch and self.stage == 'ready':
                    if self.role == 'pitcher' and e.key in (p.SDLK_1,p.SDLK_2,p.SDLK_3):
                        self.kind = e.key-p.SDLK_1
                    elif self.role == 'batter' and e.key in (p.SDLK_q,p.SDLK_w,p.SDLK_e):
                        self.predict = {p.SDLK_q:0,p.SDLK_w:1,p.SDLK_e:-1}[e.key]

    def txt(self, x,y,t,size=23,color=(240,245,230)):
        self.fonts[size].draw(x,y,t,color)

    def center(self, x,y,t,size=23,color=(240,245,230)):
        from sdl2.sdlttf import TTF_SizeUTF8
        key=(size,t)
        if key not in self.text_widths:
            width,height=ctypes.c_int(),ctypes.c_int()
            TTF_SizeUTF8(self.fonts[size].font,t.encode('utf-8'),
                         ctypes.byref(width),ctypes.byref(height))
            self.text_widths[key]=width.value
        self.txt(x-self.text_widths[key]/2,y,t,size,color)

    def draw(self, now):
        from gameview import draw
        draw(self, now)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--smoke',action='store_true',help='Render menu and both modes, then exit')
    parser.add_argument('--mute',action='store_true',help='Disable sound effects')
    args=parser.parse_args()
    p.open_canvas(W,H)
    try:
        app=App(muted=args.mute)
        frames=0
        while app.running:
            now=time.monotonic()
            app.events(now)
            if args.smoke:
                if frames==10: app.start('batter')
                if frames==20: app.pitch_start(now)
                if frames==35: app.start('pitcher')
                if frames==45: app.action(now)
                if frames==55: app.action(now)
                if frames==90: app.screen='result'
                if frames>=100: break
            app.update(now)
            app.draw(now)
            frames+=1
            p.delay(.016)
    finally:
        p.close_canvas()


if __name__=='__main__':
    main()

