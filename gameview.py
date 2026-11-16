"""Pixel stadium, live-ball camera and shared scoreboard."""
import math
import pico2d as p
import pixelart as art
from fieldplay import BASES, HOME, FIELDERS, lerp
from player_sprites import (PlayerSprites, frame_at, BATTER_TIMES,
                            PITCHER_TIMES, WINDUP, RELEASE_POINT)


def hud(app):
    g=app.game
    art.panel(18,650,1064,92)
    app.txt(40,709,f'AWAY  {g.scores[0]}     HOME  {g.scores[1]}',30)
    app.txt(480,709,f'{g.inning}회 '+('초' if g.half==0 else '말')+f' / {g.innings} 이닝',23)
    app.txt(40,672,f'B {g.balls}    S {g.strikes}    OUT {g.outs}',23)
    app.txt(815,711,'타자 모드' if app.role=='batter' else '투수 모드',23,art.MINT)
    for i,(x,y) in enumerate([(1005,673),(980,695),(955,673)]):
        art.polygon([(x,y-7),(x+8,y),(x,y+7),(x-8,y)],art.GOLD if g.bases[i] else (72,91,101))


def footer(app,message,help_text):
    art.rect(0,0,1100,99,art.INK)
    art.rect(20,94,1060,2,(65,103,106))
    app.txt(25,65,message,23)
    app.txt(25,27,help_text,18,(173,195,195))


def field_screen(app,now):
    f=app.field
    art.overhead()
    elapsed=f.elapsed(now)
    for pos in FIELDERS:
        if pos==f.fielder:continue
        art.player(*pos,2,'away')
    movement=(elapsed-f.FLIGHT)/max(.1,f.pickup_at-f.FLIGHT)
    fielder=lerp(f.fielder,f.landing,movement)
    art.player(*fielder,2,'away','run' if 0<movement<1 else 'idle',now)
    art.player(550,157,2,'away')
    for pos,selected in f.runners(now):
        running=elapsed<f.SETTLE or f.race in ('running','returning')
        art.player(*pos,2,'home','run' if running else 'idle',now,selected)
    if elapsed<f.FLIGHT:
        t=elapsed/f.FLIGHT
        x,y=lerp(HOME,f.landing,t)
        art.rect(x-4,y-2,8,3,(23,67,49))
        art.ball(x,y+math.sin(t*math.pi)*100,5)
    elif f.run_started is not None:
        t=(now-f.run_started)/f.throw_duration
        target=BASES[f.lead+1]
        x,y=lerp(f.landing,target,t)
        art.player(*target,2,'away')
        art.ball(x,y+max(0,math.sin(min(1,t)*math.pi)*30),4)
    elif f.result=='out' and elapsed>=f.pickup_at:
        t=(elapsed-f.pickup_at)/.6
        art.player(*BASES[1],2,'away')
        art.ball(*lerp(f.landing,BASES[1],t),4)
    else:
        art.ball(fielder[0]+12,fielder[1]+20,4)
    title={'single':'BASE HIT','double':'DOUBLE','homer':'HOME RUN','out':'GROUND OUT'}[f.result]
    art.panel(28,552,260,64)
    app.txt(47,577,title,30,art.GOLD)
    app.txt(30,515,app.feedback if app.role=='batter' else 'BALL IN PLAY',18)
    msg='공과 수비수의 움직임을 확인하세요'
    help_text='자동 주루 진행 중 / ESC 메뉴'
    if f.can_advance(now):
        remain=max(0,f.DECISION_END-elapsed)
        msg=f'선택 주자: {f.lead}루  |  추가 진루?  {remain:.1f}초'
        help_text='R 추가 진루   /   기다리면 현재 베이스 유지   /   ESC 메뉴'
        art.rect(340,116,420*remain/(f.DECISION_END-f.SETTLE),6,art.GOLD)
    elif f.race=='running':
        msg='송구와 승부! R 진루 중 / F 귀루'
        help_text='F를 누르면 현재 베이스로 돌아갑니다. 공이 먼저 도착하면 아웃!'
    elif f.race in ('safe','out','returned','returning'):
        msg={'safe':'SAFE! 추가 진루 성공','out':'OUT! 송구가 먼저 도착했습니다',
             'returned':'귀루 완료!','returning':'주자가 돌아가는 중입니다'}[f.race]
    elif f.result=='homer':msg='HOME RUN! 모든 주자가 홈으로 들어옵니다'
    footer(app,msg,help_text)


def pitch_screen(app,now):
    art.pitch_field()
    if app.sprites is None:
        app.sprites=PlayerSprites()
    pitcher_frame=0
    if app.pitcher_started is not None:
        t=now-app.pitcher_started
        if t<sum(PITCHER_TIMES):pitcher_frame=frame_at(t,PITCHER_TIMES)
    batter_frame=0
    if app.swing_started is not None and now<app.swing_until:
        batter_frame=frame_at(now-app.swing_started,BATTER_TIMES)
    app.sprites.draw_pitcher(pitcher_frame)
    app.sprites.draw_batter(batter_frame)
    left,bottom,right,top=455,235,645,445
    for i in range(4):
        x=left+i*(right-left)/3;y=bottom+i*(top-bottom)/3
        p.draw_line(x,bottom,x,top,158,186,161)
        p.draw_line(left,y,right,y,158,186,161)
    mx,my=app.mouse
    p.draw_rectangle(mx-13,my-13,mx+13,my+13,*art.GOLD)
    p.draw_line(mx-22,my,mx+22,my,*art.GOLD)
    p.draw_line(mx,my-22,mx,my+22,*art.GOLD)
    if app.pitch:
        b=app.pitch
        flight_time=now-b['start']-WINDUP
        if flight_time>=0:
            t=max(0,min(1.16,flight_time/(b['duration']-WINDUP)))
            x=RELEASE_POINT[0]+(b['target'][0]-RELEASE_POINT[0])*t
            if b['kind']==1:x+=65*math.sin(math.pi*min(1,t))
            y=RELEASE_POINT[1]+(b['target'][1]-RELEASE_POINT[1])*t
            art.ball(x,y,4+9*t)
    if app.swing_started is not None and .10<=now-app.swing_started<.23:
        art.spark(mx,my,(now-app.swing_started-.10)/.13)
    if app.stage=='gauge':
        art.panel(400,125,300,32)
        art.rect(537,129,26,24,art.MINT)
        pos=550+math.sin((now-app.gauge_start)*3.5)*140
        art.rect(pos-4,122,8,38,art.GOLD)
    if app.role=='batter':
        text='노림수: '+{0:'직구',1:'변화구',-1:'없음'}[app.predict]
        help_text='Space 투구 / 스윙   마우스 조준   Q 직구 예상   W 변화구 예상   E 예측 해제'
    else:
        text='선택: '+['직구','슬라이더','체인지업'][app.kind]
        help_text='1 직구  2 슬라이더  3 체인지업   마우스 코스   Space 게이지 시작 / 정지'
    art.panel(805,551,260,62)
    app.txt(822,578,text,23,art.GOLD)
    app.txt(920,115,'ESC 메뉴',18)
    footer(app,app.message,help_text)


def draw(app,now):
    p.clear_canvas()
    art.rect(0,0,1100,760,art.INK)
    if app.screen=='menu':
        art.pitch_field()
        art.panel(150,118,800,520,(16,33,47))
        app.txt(310,562,'FULL COUNT',52,art.CREAM)
        app.txt(310,509,'픽셀 야구 · 투타와 주루의 승부',23,art.MINT)
        app.txt(337,435,f'◀   {app.innings} 이닝 경기   ▶',30)
        app.txt(337,394,'← → 이닝 선택 / HOME 팀 플레이',18)
        art.panel(182,260,328,92,(37,101,80))
        art.panel(590,260,328,92,(38,76,107))
        app.txt(235,303,'B  타자 선택',30)
        app.txt(640,303,'P  투수 선택',30)
        app.txt(245,207,'타격 후 구장 화면 / R 추가 진루 / F 귀루',23)
        app.txt(295,159,'클릭 또는 B / P 시작     ESC 종료',18)
        app.txt(350,60,'M 효과음: '+('OFF' if app.effects.muted else 'ON'),18)
        art.player(110,125,5,'home','bat',now)
        art.player(980,125,5,'away','windup',now)
    elif app.screen=='result':
        art.overhead()
        art.panel(240,200,620,370)
        away,home=app.game.scores
        title='DRAW' if away==home else ('YOU WIN' if home>away else 'GAME OVER')
        app.txt(340,483,title,52,art.GOLD)
        app.txt(330,389,f'AWAY {away}   :   {home} HOME',30)
        app.txt(350,320,f'{app.innings} 이닝 경기 종료',23)
        app.txt(297,255,'Enter 다시 시작 / ESC 역할 선택',23)
    else:
        if app.field and now>=app.field.started:field_screen(app,now)
        else:pitch_screen(app,now)
        hud(app)
    p.update_canvas()
