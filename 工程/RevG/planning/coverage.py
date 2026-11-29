"""Ideal map-based exercise. SI units. Known static planter, newly observed crate,
and one crossing pedestrian. Detector inputs are simulated. Grid A* + sweep lanes."""
import heapq,math,csv,json
from pathlib import Path
out=Path(__file__).parent
step=.25; dt=.1
radius=1.76 # conservative disc about central drive axle
planter=(10,5,13,8)
crate=(17,2.5,18,3.5)
def gap(x,y,rect):
    a,b,c,d=rect
    return math.hypot(max(a-x,0,x-c),max(b-y,0,y-d))-radius
def free(node,rects):
    x,y=(v*step for v in node)
    return 1.8<=x<=22.2 and 1.8<=y<=12.2 and min(gap(x,y,r) for r in rects)>.14
def astar(start,end,rects):
    queue=[(0,0,start)];parent={start:None};cost={start:0}
    while queue:
        _,g,n=heapq.heappop(queue)
        if g!=cost[n]:continue
        if n==end:
            path=[]
            while n!=start:path.append(n);n=parent[n]
            return path[::-1]
        for dx,dy in [(1,0),(-1,0),(0,1),(0,-1)]:
            m=(n[0]+dx,n[1]+dy)
            if not free(m,rects) or cost.get(m,1e9)<=g+1:continue
            cost[m]=g+1;parent[m]=n;heapq.heappush(queue,(g+1+abs(m[0]-end[0])+abs(m[1]-end[1]),g+1,m))
    raise ValueError(end)
n=(8,8);home=n;rects=[planter];seen=False; paused=False
route=[];t=0;yaw=0;events=[];closest=999;person_min=999
def record(x,y,mode):
    global t,closest
    closest=min(closest,gap(x,y,crate),gap(x,y,planter))
    route.append([round(t,2),x,y,yaw,mode]);t+=dt
# Lane-by-lane visits include intermediate waypoints so both sides of planter get swept.
for row,Y in enumerate(range(8,49,5)):
    xs=list(range(8,89,4));xs=xs if row%2==0 else xs[::-1]
    for X in xs:
        target=(X,Y)
        if not free(target,rects):continue
        path=astar(n,target,rects)
        while path:
            x,y=n[0]*step,n[1]*step
            if not seen and gap(x,y,crate)<2.7:
                rects.append(crate);seen=True;events.append(['replan',x,y])
                path=astar(n,target,rects) if free(target,rects) else [];continue
            if not paused and row==0 and x>=6:
                paused=True;events.append(['yield',x,y])
                # One person passes 0.54 m ahead of the body envelope.
                for i in range(51):
                    px,py=x+radius+.79,y+(i-25)*.04
                    clearance=math.hypot(px-x,py-y)-radius-.25
                    person_min=min(person_min,clearance);record(x,y,'yield')
            m=path.pop(0);ang=math.atan2(m[1]-n[1],m[0]-n[0])
            diff=(ang-yaw+math.pi)%(2*math.pi)-math.pi
            turns=math.ceil(abs(diff)/(.65*dt))
            for _ in range(turns):
                yaw+=diff/turns;record(x,y,'turn')
            for j in range(1,6):record(x+(m[0]-n[0])*step*j/5,y+(m[1]-n[1])*step*j/5,'sweep')
            n=m
assert seen and paused and closest>.13 and person_min>.50
with (out/'navigation.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['seconds','x_m','y_m','heading_rad','mode']);w.writerows(route)
(out/'navigation.json').write_text(json.dumps(dict(events=events,static_clearance=round(closest,2),pedestrian_clearance=round(person_min,2),time_s=round(t,1)),indent=2))
