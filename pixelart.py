"""Editable, code-drawn pixel art. No external images or fonts are bundled."""
import math
import pico2d as p
from stadium import HOME, BASES, MOUND, arc, infield_point

INK = (13, 25, 39)
CREAM = (246, 231, 190)
GOLD = (250, 190, 70)
MINT = (72, 204, 161)


def rect(x, y, w, h, color):
    p.draw_rectangle(int(x), int(y), int(x+w), int(y+h), *color, filled=True)


def panel(x, y, w, h, color=(23, 42, 58)):
    rect(x+5,y-5,w,h,(6,15,25))
    rect(x,y,w,h,(62,85,94))
    rect(x+3,y+3,w-6,h-6,color)


def polygon(points, color, step=4):
    """Scan-convert at a fixed pixel grid, keeping edges visibly pixelated."""
    lo,hi=int(min(y for x,y in points)),int(max(y for x,y in points))
    for y in range(lo,hi,step):
        xs=[]
        for (ax,ay),(bx,by) in zip(points,points[1:]+points[:1]):
            if min(ay,by)<=y<max(ay,by):
                xs.append(ax+(bx-ax)*(y-ay)/(by-ay))
        xs.sort()
        for a,b in zip(xs[::2],xs[1::2]):
            rect(int(a//step)*step,y,max(step,int((b-a)//step)*step),step,color)


def stands():
    rect(0,100,1100,545,(25,43,60))
    for row in range(4):
        y=602-row*18
        rect(32,y-4,1036,3,(52,73,86))
        for col in range(53):
            x=32+col*20+(row%2)*5
            color=[(224,171,94),(92,157,167),(198,110,98),(165,186,154)][(col*7+row*3)%4]
            rect(x,y,5,5,color)
    rect(25,520,1050,27,(23,61,68))
    for x in range(35,1060,64):rect(x,526,32,5,(75,115,112))


def pitch_field():
    stands()
    rect(0,100,1100,420,(47,119,84))
    # Broad mowing bands read as a stadium lawn rather than a tiled floor.
    for row,y in enumerate(range(100,520,42)):
        rect(0,y,1100,42,(47,119,84) if row%2 else (44,113,79))
    polygon([(170,100),(930,100),(630,495),(470,495)],(180,133,83))
    polygon([(208,100),(892,100),(613,495),(487,495)],(193,148,94))
    polygon([(505,478),(595,478),(580,510),(520,510)],(211,172,112))
    rect(539,491,22,5,CREAM)
    p.draw_line(550,140,48,515,*CREAM)
    p.draw_line(550,140,1052,515,*CREAM)
    polygon([(535,147),(565,147),(565,137),(550,126),(535,137)],CREAM)


def overhead():
    stands()
    # Bowl, warning track and mowing bands share the same curved boundary.
    polygon([HOME]+arc(1.23),(50,64,76))
    for row in range(5):
        for i,(x,y) in enumerate(arc(1.04+row*.038,56)):
            if y<640:
                rect(x-5,y,10,7,(84,102,114))
                if (i+row)%3:
                    rect(x-2,y+2,4,4,[(213,159,92),(116,173,181),(197,114,104)][(i+row)%3])
    polygon([(550,130)]+arc(1.035),(34,91,66))
    polygon([HOME]+arc(),(177,129,82))
    for band in range(12,0,-1):
        polygon([HOME]+arc(.94*band/12),
                (45,122,83) if band%2 else (39,112,76))
    fence=arc()
    polygon(fence+[(x,y-13) for x,y in reversed(fence)],(24,65,66))
    for a,b in zip(fence,fence[1:]):
        p.draw_line(int(a[0]),int(a[1]),int(b[0]),int(b[1]),*GOLD)
    for x,y in fence[::4]:rect(x-2,y-12,3,12,(65,115,108))
    for x,y in (fence[0],fence[-1]):
        rect(x-3,y-13,6,72,GOLD)
        for dy in range(5,58,10):rect(x-9,y+dy,18,2,GOLD)
        p.draw_line(*HOME,int(x),int(y),*CREAM)
    polygon([infield_point(pos) for pos in [(550,155),(765,350),(550,545),(335,350)]],(184,137,86))
    polygon([infield_point(pos) for pos in [(550,247),(665,350),(550,453),(435,350)]],(53,126,83))
    for a,b in zip(BASES,BASES[1:]):
        p.draw_line(int(a[0]),int(a[1]),int(b[0]),int(b[1]),220,198,155)
    for x,y in BASES[:4]:
        polygon([(x,y-9),(x+10,y),(x,y+9),(x-10,y)],CREAM)
    x,y=MOUND
    polygon([(x-24,y),(x,y+15),(x+24,y),(x,y-15)],(184,137,86))
    rect(x-11,y-2,22,5,CREAM)


SPRITE = [
 '    HHHHH    ',
 '   HHHHHHH   ',
 '   HHHHHHHH  ',
 '   SSSSSSK   ',
 '    SSSSS    ',
 '     SSS     ',
 '   JJJJJJJ   ',
 '  SJJJWJJJS  ',
 '  SJJJWJJJS  ',
 '   JJJWJJJ   ',
 '   JJJJJJJ   ',
 '   KKKKKKK   ',
 '   WWW WWW   ',
 '   WWW WWW   ',
 '   WWW WWW   ',
 '   KKK KKK   ',
]


def player(x,y,scale=3,team='home',pose='idle',clock=0,selected=False):
    """x/y is ground position. Animation changes limb cells on a fixed grid."""
    scale=max(1,int(scale))
    jersey=(242,226,185) if team=='home' else (71,151,185)
    cap=(199,76,67) if team=='home' else (25,49,81)
    colors={'H':cap,'S':(223,165,110),'K':INK,'J':jersey,'W':(231,228,211)}
    cells=[list(row) for row in SPRITE]
    phase=int(clock*11)%4
    if pose=='run':
        if phase in (1,3):
            for row in (13,14,15):cells[row]=list('  WWW   WWW  ' if row<15 else '  KKK   KKK  ')
        if phase==1:
            cells[8][1]='S';cells[9][10]='S'
        elif phase==3:
            cells[9][1]='S';cells[8][10]='S'
    if pose=='catch':
        for row in (7,8):
            cells[row][10]='S';cells[row][11]='G'
        colors['G']=(174,113,50)
    if pose in ('windup','throw'):
        for row in (3,4,5):cells[row][1]='S'
        for row in (6,7):cells[row][2]='J'
        cells[3][0]='S';cells[4][0]='S'
    x=int(x//scale)*scale-6*scale
    y=int(y//scale)*scale
    rect(x+2*scale,y-2*scale,9*scale,2*scale,(28,68,54))
    if selected:
        # A marker at the feet keeps the runner visible without a debug box.
        ring=[(x+6*scale+7*scale*math.cos(a*math.pi/6),
               y-scale+2.5*scale*math.sin(a*math.pi/6)) for a in range(12)]
        for a,b in zip(ring,ring[1:]+ring[:1]):
            p.draw_line(int(a[0]),int(a[1]),int(b[0]),int(b[1]),*GOLD)
        polygon([(x+3*scale,y+21*scale),(x+9*scale,y+21*scale),
                 (x+6*scale,y+18*scale)],GOLD,scale)
    for row,line in enumerate(cells):
        for col,char in enumerate(line):
            if char in colors:rect(x+col*scale,y+(15-row)*scale,scale,scale,colors[char])
    if pose in ('bat','swing'):
        if pose=='bat':
            for k in range(10):rect(x+(9+k//2)*scale,y+(9+k)*scale,2*scale,2*scale,(231,172,86))
        else:
            rect(x+8*scale,y+9*scale,15*scale,2*scale,(247,194,100))
            rect(x+10*scale,y+8*scale,3*scale,3*scale,(223,165,110))


def ball(x,y,size=5):
    size=max(3,int(size))
    rect(x-size,y-size,2*size,2*size,CREAM)
    rect(x-size+2,y+size-3,max(2,size//2),2,(204,86,69))


def field_player(x,y,team,pose,clock,direction=(0,-1),selected=False,action=0):
    from fielder_sprites import sprite, ANCHOR
    scale=2
    jersey=(239,224,190) if team=='home' else (79,148,177)
    colors={'J':jersey,'D':(196,177,145) if team=='home' else (47,104,133),
            'H':(166,56,51) if team=='home' else (29,53,77),
            'S':(225,172,122),'A':(184,127,88),'K':INK,
            'W':(224,226,210),'T':(245,211,158),'G':(151,91,46),'L':(215,161,84)}
    x=round(x/scale)*scale;y=round(y/scale)*scale
    rect(x-12,y-3,26,4,(25,67,49))
    if selected:
        for offset in (-1,0,1):
            rect(x-15+abs(offset)*3,y-4+offset*3,30-abs(offset)*6,1,GOLD)
        polygon([(x-5,y+49),(x+5,y+49),(x,y+44)],GOLD,2)
    for row,line in enumerate(sprite(pose,clock,direction,action)):
        for col,char in enumerate(line):
            if char in colors:rect(x+(col-ANCHOR)*scale,y+row*scale,scale,scale,colors[char])


def spark(x,y,t):
    for angle in range(0,360,45):
        r=16+28*t
        dx,dy=math.cos(math.radians(angle))*r,math.sin(math.radians(angle))*r
        rect(x+dx,y+dy,5,5,GOLD)
