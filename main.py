"""Full Count: run with Python 3 and pico2d. All initial art is primitive drawing."""
import argparse
import math
import os
import random
import time
from pathlib import Path
import pico2d as p
from baseball import Game, contact, simulate_half

W, H = 1100, 760
ZONE = (455, 235, 645, 445)
NAMES = ['직구', '슬라이더', '체인지업']


class App:
    def __init__(self):
        font = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/malgun.ttf'
        if not font.exists():
            font = Path(__file__).parent / 'assets/font.ttf'
        if not font.exists():
            raise RuntimeError('한글 글꼴이 필요합니다. assets/font.ttf에 글꼴을 넣어 주세요.')
        self.fonts = {n: p.load_font(str(font), n) for n in (18, 23, 30, 52)}
        self.running = True
        self.screen = 'menu'
        self.innings = 1
        self.role = 'batter'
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

    def start(self, role):
        self.role = role
        self.game = Game(innings=self.innings)
        self.screen = 'game'
        self.pitch = None
        self.stage = 'ready'
        self.recent = []
        self.total_pitches = 0
        self.predict = -1
        self.message = '타격 준비! Space로 투구 시작' if role == 'batter' else '구종과 코스를 선택한 뒤 Space'
        self.wait_until = 0

    def player_half(self):
        # Player always controls HOME. Batting bottom or pitching top.
        return 1 if self.role == 'batter' else 0

    def pitch_start(self, now, accuracy=1.0):
        if self.role == 'batter':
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
        duration = [1.05, 1.28, 1.57][self.kind]
        self.pitch = dict(start=now, duration=duration, target=target, kind=self.kind, swing=False)
        self.stage = 'flight'
        self.total_pitches += 1
        self.message = '공을 보고 스윙하거나 기다리세요' if self.role == 'batter' else '투구 중'

    def finish(self, result, now):
        g = self.game
        before = (g.inning, g.half)
        msg = g.apply(result)
        self.pitch = None
        self.stage = 'ready'
        self.wait_until = now + 1.5
        self.message = msg
        if g.over:
            self.screen = 'result'
        elif before != (g.inning, g.half):
            self.message += '   3아웃, 공수 교대'

    def swing(self, now):
        ball = self.pitch
        if not ball or ball['swing']:
            return
        ball['swing'] = True
        error = abs(now - ball['start'] - ball['duration'])
        distance = math.dist(self.mouse, ball['target'])
        bonus = 1 if self.predict == -1 else (1.25 if (self.predict == 0) == (ball['kind'] == 0) else .8)
        self.finish(contact(error, distance, bonus), now)

    def update(self, now):
        if self.screen != 'game' or now < self.wait_until:
            return
        if self.game.half != self.player_half():
            runs = simulate_half(self.game)
            self.message = f'자동 공수 종료: {runs}점 득점. 내 차례 준비!'
            self.wait_until = now + 1.6
            if self.game.over:
                self.screen = 'result'
            return
        if self.pitch and now >= self.pitch['start'] + self.pitch['duration'] + .2:
            x, y = self.pitch['target']
            inside = ZONE[0] <= x <= ZONE[2] and ZONE[1] <= y <= ZONE[3]
            result = 'strike' if inside else 'ball'
            if self.role == 'pitcher':
                cell = (self.kind, int((x-385)//100), int((y-175)//110))
                repeated = self.recent.count(cell)
                swing_chance = .78 if inside else .25
                if random.random() < swing_chance:
                    error = abs(random.gauss(.095 - min(repeated, 3)*.016, .065))
                    result = contact(error, random.uniform(10, 90 - min(repeated,3)*12))
                self.recent = (self.recent + [cell])[-8:]
            self.finish(result, now)

    def action(self, now):
        if self.screen != 'game' or now < self.wait_until or self.game.half != self.player_half():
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
                if self.stage != 'gauge':
                    self.mouse = (e.x, H-e.y)
            elif e.type == p.SDL_MOUSEBUTTONDOWN and e.button == p.SDL_BUTTON_LEFT:
                if self.screen == 'menu':
                    if 260 <= H-e.y <= 360:
                        if 160 <= e.x <= 510: self.start('batter')
                        elif 590 <= e.x <= 940: self.start('pitcher')
                elif self.role == 'batter' and self.pitch:
                    self.swing(now)
            elif e.type == p.SDL_KEYDOWN:
                if e.key == p.SDLK_ESCAPE:
                    if self.screen == 'menu': self.running = False
                    else: self.screen = 'menu'
                elif self.screen == 'menu':
                    if e.key == p.SDLK_LEFT or e.key == p.SDLK_RIGHT:
                        choices = [1, 3, 6, 9]
                        step = -1 if e.key == p.SDLK_LEFT else 1
                        self.innings = choices[(choices.index(self.innings)+step) % 4]
                    elif e.key in (p.SDLK_b, p.SDLK_RETURN): self.start('batter')
                    elif e.key == p.SDLK_p: self.start('pitcher')
                elif self.screen == 'result':
                    if e.key == p.SDLK_RETURN: self.start(self.role)
                elif e.key == p.SDLK_SPACE: self.action(now)
                elif not self.pitch and self.stage == 'ready':
                    if self.role == 'pitcher' and e.key in (p.SDLK_1,p.SDLK_2,p.SDLK_3):
                        self.kind = e.key-p.SDLK_1
                    elif self.role == 'batter' and e.key in (p.SDLK_q,p.SDLK_w,p.SDLK_e):
                        self.predict = {p.SDLK_q:0,p.SDLK_w:1,p.SDLK_e:-1}[e.key]

    def txt(self, x,y,t,size=23,color=(240,245,230)):
        self.fonts[size].draw(x,y,t,color)

    def rect(self,x,y,w,h,c):
        p.draw_rectangle(x,y,x+w,y+h,*c,filled=True)

    def person(self,x,y,scale=1,bat=False):
        p.draw_circle(x,y+52*scale,int(13*scale),235,195,145,filled=True)
        self.rect(x-14*scale,y+5*scale,28*scale,34*scale,(235,240,230))
        for sign in (-1,1):
            p.draw_line(x+sign*8*scale,y+6*scale,x+sign*17*scale,y-25*scale,230,235,225)
        if bat:
            p.draw_line(x+10*scale,y+25*scale,x+55*scale,y+85*scale,230,180,100)
        else:
            p.draw_line(x-12*scale,y+30*scale,x+24*scale,y+43*scale,235,195,145)

    def draw(self, now):
        p.clear_canvas()
        self.rect(0,0,W,H,(15,44,36))
        if self.screen == 'menu':
            self.txt(355,610,'FULL COUNT',52)
            self.txt(290,550,'타자와 투수의 수 싸움, 풀카운트',30)
            self.txt(350,450,f'◀  경기 길이: {self.innings}이닝  ▶',30)
            self.txt(345,407,'방향키 ← →로 이닝 수 변경',23)
            self.rect(160,260,350,100,(26,105,71)); self.rect(590,260,350,100,(45,83,112))
            self.txt(235,305,'B  타자 선택',30);self.txt(665,305,'P  투수 선택',30)
            self.txt(210,180,'수비·주루 자동 처리 / 내 팀 HOME / 상대 AWAY',23)
            self.txt(260,125,'마우스로 선택 또는 B / P 키     ESC 종료',23)
        elif self.screen == 'result':
            away,home=self.game.scores
            title='무승부' if away==home else ('승리!' if home>away else '패배')
            self.txt(440,560,title,52)
            self.txt(320,435,f'AWAY  {away}    :    {home}  HOME',30)
            self.txt(310,345,f'{self.innings}이닝 종료 / 직접 투구 수 {self.total_pitches}',23)
            self.txt(300,240,'Enter 다시 시작     ESC 역할 선택',23)
        else:
            g=self.game
            self.rect(0,100,W,540,(31,104,62))
            # Perspective field drawn with flat 2D primitives.
            for yy in range(105,290):
                spread=(290-yy)*1.7+70
                p.draw_line(550-spread,yy,550+spread,yy,159,123,76)
            p.draw_line(550,140,80,600,240,235,210);p.draw_line(550,140,1020,600,240,235,210)
            p.draw_circle(550,535,38,170,135,86,filled=True)
            self.person(550,537,.7)
            self.person(385,195,1.7,True)
            self.rect(0,645,W,115,(10,28,25))
            self.txt(35,710,f'AWAY {g.scores[0]}     HOME {g.scores[1]}',30)
            self.txt(470,710,f'{g.inning}회 '+('초' if g.half==0 else '말')+f' / {g.innings}이닝',30)
            self.txt(35,665,f'BALL {g.balls}     STRIKE {g.strikes}     OUT {g.outs}',23)
            self.txt(800,710,'타자 모드' if self.role=='batter' else '투수 모드',30)
            for i,(x,y) in enumerate([(1005,665),(970,695),(935,665)]):
                p.draw_rectangle(x-9,y-9,x+9,y+9,250 if g.bases[i] else 110,200 if g.bases[i] else 130,70,filled=True)
            for i in range(4):
                x=ZONE[0]+i*(ZONE[2]-ZONE[0])/3;y=ZONE[1]+i*(ZONE[3]-ZONE[1])/3
                p.draw_line(x,ZONE[1],x,ZONE[3],210,220,195,160)
                p.draw_line(ZONE[0],y,ZONE[2],y,210,220,195,160)
            mx,my=self.mouse
            p.draw_circle(mx,my,19,255,206,67)
            p.draw_line(mx-26,my,mx+26,my,255,206,67);p.draw_line(mx,my-26,mx,my+26,255,206,67)
            if self.pitch:
                b=self.pitch;t=max(0,min(1.16,(now-b['start'])/b['duration']))
                x=550+(b['target'][0]-550)*t
                if b['kind']==1:x+=65*math.sin(math.pi*min(1,t))
                y=560+(b['target'][1]-560)*t
                p.draw_circle(x,y,int(4+10*t),255,250,230,filled=True)
            if self.stage=='gauge':
                self.rect(420,165,260,20,(45,51,40)); self.rect(540,165,20,20,(100,225,110))
                pos=550+math.sin((now-self.gauge_start)*3.5)*130
                self.rect(pos-3,160,6,30,(255,210,60))
            self.txt(25,68,self.message,23)
            if self.role=='batter':
                self.txt(25,30,'Space 투구 시작 / 스윙   마우스 조준   Q 직구 예상  W 변화구 예상  E 예측 없음',18)
                self.txt(760,600,'노림수: '+{0:'직구',1:'변화구',-1:'없음'}[self.predict],23)
            else:
                self.txt(25,30,'1 직구  2 슬라이더  3 체인지업    마우스 코스    Space 게이지 시작 / 정지',18)
                self.txt(780,600,'선택: '+NAMES[self.kind],23)
            self.txt(900,115,'ESC 메뉴',18)
        p.update_canvas()


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--smoke',action='store_true',help='Render menu and both modes, then exit')
    args=parser.parse_args()
    p.open_canvas(W,H)
    try:
        app=App()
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

