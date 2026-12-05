"""Small code-drawn players with time-based directional fielding poses."""
import math

SIZE = 24
ANCHOR = 12


def facing(direction):
    dx, dy = direction
    if abs(dx) > abs(dy) * .65:
        return 'left' if dx < 0 else 'right'
    return 'back' if dy > 0 else 'front'


def glove_offset(direction):
    return (-10 if facing(direction) == 'left' else 10), 20


def throw_hand(action):
    keys=((0,(16,10)),(.20,(6,18)),(.18/.43,(17,16)),(1,(19,11)))
    action=max(0,min(1,action))
    for (a,p),(b,q) in zip(keys,keys[1:]):
        if action<=b:
            t=(action-a)/(b-a)
            return tuple(round(x+(y-x)*t) for x,y in zip(p,q))
    return keys[-1][1]


def sprite(pose='idle', clock=0, direction=(0,-1), action=0):
    """Return bottom-up pixel rows. Feet stay anchored during every pose."""
    cells=[[' ']*SIZE for _ in range(SIZE)]
    def box(x,y,w,h,c):
        for yy in range(max(0,int(y)),min(SIZE,int(y+h))):
            for xx in range(max(0,int(x)),min(SIZE,int(x+w))):cells[yy][xx]=c
    def limb(a,b,c,width=2):
        n=max(abs(b[0]-a[0]),abs(b[1]-a[1]),1)
        for i in range(n+1):
            t=i/n
            box(round(a[0]+(b[0]-a[0])*t),round(a[1]+(b[1]-a[1])*t),width,width,c)
    side=facing(direction)
    phase=clock*math.tau*3
    stride=math.sin(phase) if pose=='run' else 0
    crouch=1 if pose=='catch' else 0
    bob=(int(math.cos(phase*2)>0) if pose=='run' else 0)-crouch
    # Pants bend at the knees instead of spreading both legs in unison.
    for sign in (-1,1):
        hip=(10+sign*2,7+bob)
        knee=(10+sign*2+round(sign*stride*2),4)
        foot=(10+sign*2+round(sign*stride*4),max(0,round(-sign*stride*2)))
        limb(hip,knee,'W',3);limb(knee,foot,'W',2)
        box(foot[0]-1,foot[1],4,2,'K')
    # Arms sit behind the jersey; the visible hand/glove is drawn last.
    left=(7,12+bob);right=(14,12+bob)
    hand=(16,9+bob)
    if pose=='run':
        limb(left,(5,9+round(stride*2)),'S')
        hand=(16,9-round(stride*2));limb(right,hand,'S')
    elif pose=='throw':
        u=max(0,min(1,action))
        hand=throw_hand(u)
        limb(left,(6,10),'S');limb(right,(13,17) if u<.42 else (17,14),'S')
        limb((13,17) if u<.42 else (17,14),hand,'S')
    else:
        hand=(16,10) if pose in ('catch','hold','ready') else (16,8)
        limb(left,(7,9+bob),'S');limb(right,hand,'S')
    box(8,7+bob,7,7,'J');box(8,7+bob,2,6,'D')
    box(8,7+bob,7,1,'K')
    if side=='back':
        box(11,10+bob,1,3,'W');box(10,12+bob,3,1,'W')
    else:
        box(11,9+bob,1,4,'W');box(13,11+bob,1,1,'T')
    # Cap, shaded face, ear and brim give a readable front/profile/back.
    box(9,14+bob,5,4,'S');box(9,14+bob,1,3,'A')
    if side=='back':box(9,15+bob,5,3,'K')
    elif side in ('left','right'):
        box(14,15+bob,1,2,'S');box(13,16+bob,1,1,'K')
    else:box(10,16+bob,1,1,'K');box(13,16+bob,1,1,'K')
    box(8,18+bob,7,2,'H');box(9,20+bob,5,1,'H')
    box(9,19+bob,2,1,'T');box(13,18+bob,4,1,'H')
    # A warm leather glove distinguishes the catching arm from the ball arm.
    if pose=='throw':
        box(5,9+bob,3,3,'G');box(6,10+bob,1,1,'L')
    else:
        box(hand[0]-1,hand[1]-1,3,3,'G');box(hand[0],hand[1],1,1,'L')
    if side=='left':cells=[list(reversed(row)) for row in cells]
    return cells
