"""Pixel stadium, live-ball camera and shared scoreboard."""
import math
import pico2d as p
import pixelart as art
from player_sprites import (PlayerSprites, frame_at, BATTER_TIMES,
                            PITCHER_TIMES, WINDUP, RELEASE_POINT, SWING_CONTACT)


def hud(app):
    g=app.game
    art.panel(18,650,1064,92)
    app.txt(40,709,f'AWAY  {g.scores[0]}     HOME  {g.scores[1]}',30)
    app.txt(480,709,f'{g.inning}회 '+('초' if g.half==0 else '말')+f' / {g.innings} 이닝',23)
    outs=g.outs+int(app.field is not None and app.field.caught)
    app.txt(40,672,f'B {g.balls}    S {g.strikes}    OUT {outs}',23)
    app.txt(815,711,'타자 모드' if app.role=='batter' else '투수 모드',23,art.MINT)
    app.txt(480,672,app.difficulty.name + (' / 타격 가이드 ON' if app.difficulty.guide else ' / 직접 타격'),18)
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
    if f.result!='homer':app.center(550,627,'FULL COUNT PARK',18,(177,206,186))
    actors=[]
    for view in f.defenders(now):
        actors.append((view.position[1], 'away', view.position, view.pose, False))
    for pos,selected in f.runners(now):
        running=elapsed<f.SETTLE or f.race in ('running','returning')
        actors.append((pos[1], 'home', pos, 'run' if running else 'idle', selected))
    # Back-to-front drawing keeps the near player visible at a receiving base.
    for _,team,pos,pose,selected in sorted(actors,key=lambda item:item[0],reverse=True):
        art.player(*pos,2,team,pose,now,selected)
    ball=f.ball_position(now)
    if ball:
        x,y,height=ball
        if f.result=='homer':
            for age in (.24,.18,.12,.06):
                tx,ty,tz=f.ball_position(max(f.started,now-age))
                art.rect(tx-2,ty+tz-2,4,4,art.GOLD)
            if elapsed>=f.HOMER_FLIGHT:
                radius=10+int(elapsed*8)%8
                p.draw_rectangle(int(x-radius),int(y-7),int(x+radius),int(y+7),*art.GOLD)
        art.rect(x-4,y-2,8,3,(23,67,49))
        if f.result=='homer':art.rect(x-9,y+height-9,18,18,art.INK)
        art.ball(x,y+height,7 if f.result=='homer' else (5 if elapsed<f.FLIGHT else 4))
    title={'single':'BASE HIT','double':'DOUBLE','homer':'HOME RUN','out':'GROUND OUT'}[f.result]
    if f.trajectory == 'fly' and f.result != 'homer' and elapsed<f.FLIGHT:title='FLY BALL'
    elif f.trajectory == 'line' and f.catch_at is not None:title='LINE DRIVE'
    if f.caught:title='FLY OUT' if f.trajectory=='fly' else 'LINE OUT'
    if f.result=='homer':
        title='HOME RUN!' if f.over_fence(now) else 'DEEP FLY...'
        art.panel(365,104,370,60)
        app.center(550,133,title,30,art.GOLD)
        if f.over_fence(now):
            art.panel(810,310,260,80)
            app.center(940,359,'담장을 넘겼습니다!',23,art.GOLD)
            app.center(940,330,'관중석 착지' if elapsed>=f.HOMER_FLIGHT else '담장 밖으로!',18)
    else:
        art.panel(28,340,260,64)
        app.txt(47,365,title,30,art.GOLD)
        art.panel(28,220,260,95)
        app.txt(45,286,app.feedback if app.role=='batter' else 'BALL IN PLAY',18)
    msg='공과 수비수의 움직임을 확인하세요'
    help_text='자동 주루 진행 중 / ESC 일시정지 / H 조작법'
    if f.can_advance(now):
        remain=max(0,f.DECISION_END-elapsed)
        msg=f'선택 주자: {f.lead}루  |  추가 진루?  {remain:.1f}초'
        help_text='R 추가 진루   /   기다리면 베이스 유지   /   F 귀루   /   ESC 일시정지'
        art.rect(340,116,420*remain/(f.DECISION_END-f.SETTLE),6,art.GOLD)
        margin=f.extra_base_margin()
        app.txt(45,243,'진루 여유 있음' if margin>.1 else '송구 주의! 귀루 준비',18,
                art.MINT if margin>.1 else art.GOLD)
    elif f.race=='running':
        msg='송구와 승부! R 진루 중 / F 귀루'
        help_text='F를 누르면 현재 베이스로 돌아갑니다. 공이 먼저 도착하면 아웃!'
    elif f.race in ('safe','out','returned','returning'):
        msg={'safe':'SAFE! 추가 진루 성공','out':'OUT! 송구가 먼저 도착했습니다',
             'returned':'귀루 완료!','returning':'주자가 돌아가는 중입니다'}[f.race]
    elif f.result=='homer':
        msg='HOME RUN! 모든 주자가 홈으로 들어옵니다' if f.over_fence(now) else '멀리 뻗는 타구! 담장을 향해 날아갑니다'
    if f.caught:
        msg='뜬공 아웃! 바운드 전에 잡았습니다' if f.trajectory=='fly' else '직선타 아웃! 바운드 전에 잡았습니다'
        help_text='타자 아웃 / 기존 주자는 베이스 유지 / ESC 일시정지'
    elif f.catch_at is not None:
        msg='공중 타구! 바운드 전에 잡히면 아웃입니다'
    if f.run_started is not None:
        art.panel(820,180,245,120)
        for y,label,value,color in ((259,'주자',f.progress(now),art.MINT),
                                    (215,'송구',max(0,min(1,(now-f.run_started)/f.throw_duration)),art.GOLD)):
            app.txt(836,y,label,18,color)
            art.rect(887,y-2,155,7,(43,62,71))
            art.rect(887,y-2,155*value,7,color)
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
        if app.role=='batter' and app.difficulty.guide and not b['swing']:
            tx,ty=b['target']
            p.draw_rectangle(tx-21,ty-21,tx+21,ty+21,*art.MINT)
            p.draw_rectangle(tx-25,ty-25,tx+25,ty+25,83,154,128)
            release=b['start']+WINDUP
            input_at=b['start']+b['duration']-SWING_CONTACT
            progress=max(0,min(1.13,(now-release)/max(.1,input_at-release)))
            left,width=360,360
            art.panel(345,104,395,65)
            art.rect(left,113,width,12,(34,57,69))
            tolerance=min(.26,.1*app.difficulty.timing/(input_at-release))
            art.rect(left+width*(1-tolerance),111,width*tolerance,16,art.MINT)
            art.rect(left+width*min(1,progress)-3,107,6,24,art.GOLD)
            app.txt(372,143,'초록 구간에서 Space!',18,art.MINT)
        flight_time=now-b['start']-WINDUP
        if flight_time>=0:
            t=max(0,min(1.16,flight_time/(b['duration']-WINDUP)))
            x=RELEASE_POINT[0]+(b['target'][0]-RELEASE_POINT[0])*t
            if b['kind']==1:x+=65*math.sin(math.pi*min(1,t))
            y=RELEASE_POINT[1]+(b['target'][1]-RELEASE_POINT[1])*t
            art.ball(x,y,4+9*t)
    if app.contact_result not in (None,'strike') and app.swing_started is not None and SWING_CONTACT<=now-app.swing_started<SWING_CONTACT+.13:
        art.spark(mx,my,(now-app.swing_started-SWING_CONTACT)/.13)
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
    app.txt(820,115,'ESC 일시정지 / H 도움말',18)
    footer(app,app.message,help_text)


def intro_screen(app,now):
    art.pitch_field()
    art.panel(125,155,850,450,(16,33,47))
    if app.sprites is None:app.sprites=PlayerSprites()
    app.sprites.draw_batter(0,x=300,ground=195,width=260)
    app.sprites.draw_pitcher(0,x=800,ground=195,width=260)
    app.center(550,540,'FULL COUNT',52,art.CREAM)
    app.center(550,466,'HOME  vs  AWAY',23,art.MINT)
    app.center(550,375,'VS',52,art.GOLD)
    role='타자' if app.role=='batter' else '투수'
    app.center(550,303,f'{app.innings}이닝 경기 / {role} / {app.difficulty.name}',23)
    app.center(550,237,'SPACE로 바로 시작',18)
    t=max(0,min(1,(now-app.intro_started)/2.2))
    art.rect(280,173,540*t,5,art.MINT)


def game_screen(app,now):
    if app.field and now>=app.field.started:field_screen(app,now)
    else:pitch_screen(app,now)
    hud(app)
    if now<app.banner_until:
        art.panel(330,307,440,133)
        app.center(550,382,app.banner_title,30,art.GOLD)
        role='공격 시작' if app.game.half==1 else '수비 시작'
        app.center(550,337,role,23,art.MINT)


def overlay_screen(app,now):
    if app.overlay_parent=='game':game_screen(app,app.paused_at)
    elif app.overlay_parent=='intro':intro_screen(app,app.paused_at)
    else:art.pitch_field()
    if app.screen=='pause':
        art.panel(225,230,650,310,(16,33,47))
        app.center(550,457,'PAUSED',52,art.CREAM)
        app.center(550,370,'Space / ESC   경기 계속',30,art.MINT)
        app.center(550,306,'Q   역할 선택으로 돌아가기',23)
        app.center(550,260,'공과 주자의 시간도 함께 멈춥니다',18)
    else:
        art.panel(95,128,910,505,(16,33,47))
        app.center(550,556,'HOW TO PLAY',52,art.CREAM)
        rows=[('타자','마우스 조준 / Space 투구 시작, 다시 Space 스윙'),
              ('타격 가이드','쉬움: 초록 도착 지점을 조준하고 타이밍 바 확인'),
              ('노림수','Q 직구 예상 / W 변화구 예상 / E 예측 해제'),
              ('투수','1·2·3 구종 / 마우스 코스 / Space 게이지 시작·정지'),
              ('주루','안타 후 R 추가 진루 / 달리는 도중 F 귀루'),
              ('공통','D 난이도 선택(메뉴) / M 음소거 / ESC 일시정지')]
        for i,(label,value) in enumerate(rows):
            y=480-i*45
            app.txt(127,y,label,23,art.MINT)
            app.txt(285,y,value,18)
        app.center(550,168,'H / Space / ESC   돌아가기',23,art.GOLD)


def result_screen(app,now):
    art.overhead()
    art.panel(75,150,950,470,(16,33,47))
    g=app.game;away,home=g.scores
    title='DRAW' if away==home else ('YOU WIN' if home>away else 'GAME OVER')
    app.center(550,548,title,52,art.GOLD)
    app.center(550,480,f'AWAY {away}     :     {home} HOME',30)
    innings=g.innings;cell=540/max(innings,3)
    start=255
    app.txt(112,421,'TEAM',18,art.MINT)
    for i in range(innings):app.txt(start+i*cell,421,str(i+1),18,art.MINT)
    for x,label in ((830,'R'),(886,'H'),(944,'HR')):app.txt(x,421,label,18,art.GOLD)
    for team,y,name in ((0,375,'AWAY'),(1,329,'HOME')):
        app.txt(112,y,name,23)
        for i,runs in enumerate(g.inning_scores[team]):app.txt(start+i*cell,y,str(runs),23)
        for x,value in ((830,g.scores[team]),(886,g.hits[team]),(944,g.home_runs[team])):
            app.txt(x,y,str(value),23)
    p.draw_line(105,402,990,402,62,85,94)
    app.center(550,290,'R 득점    H 안타    HR 홈런',18)
    app.center(550,246,f'{innings}이닝 종료 / {app.difficulty.name} / 총 {app.total_pitches}구 조작',23,art.MINT)
    app.center(550,193,'Enter 다시 경기 / ESC 역할 선택',23)


def draw(app,now):
    p.clear_canvas()
    art.rect(0,0,1100,760,art.INK)
    if app.screen=='menu':
        art.pitch_field()
        art.panel(150,118,800,520,(16,33,47))
        app.center(550,562,'FULL COUNT',52,art.CREAM)
        app.center(550,509,'픽셀 야구 · 투타와 주루의 승부',23,art.MINT)
        app.center(550,435,f'◀   {app.innings} 이닝 경기   ▶',30)
        app.center(550,394,'← → 이닝 선택 / HOME 팀 플레이',18)
        app.center(550,375,'D 난이도: '+app.difficulty.name+
                ('  /  도착 지점·타이밍 안내' if app.difficulty.guide else '  /  가이드 없이 직접 승부'),18,art.GOLD)
        art.panel(182,260,328,92,(37,101,80))
        art.panel(590,260,328,92,(38,76,107))
        app.center(346,303,'B  타자 선택',30)
        app.center(754,303,'P  투수 선택',30)
        app.center(550,207,'타격 후 구장 화면 / R 추가 진루 / F 귀루',23)
        app.center(550,159,'B / P 시작   H 조작법   ESC 종료',18)
        app.center(550,60,'M 효과음: '+('OFF' if app.effects.muted else 'ON'),18)
        art.player(110,125,5,'home','bat',now)
        art.player(980,125,5,'away','windup',now)
    elif app.screen=='intro':intro_screen(app,now)
    elif app.screen in ('pause','help'):overlay_screen(app,now)
    elif app.screen=='result':result_screen(app,now)
    else:
        game_screen(app,now)
    p.update_canvas()
