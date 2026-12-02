"""Portable reference policy, metres / radians / seconds. Has no hardware I/O.
Sensor origin is the calibrated rotation centre plus each sensor's radial offset.
World frame is the marked rectangular test area, independent of CAD axes.
"""
from math import sin, cos, atan2, pi, sqrt, isfinite, floor, ceil
try:
    from math import hypot
except ImportError:
    def hypot(x,y):
        return sqrt(x*x+y*y)

try:
    from heapq import heappush, heappop
except ImportError:
    from uheapq import heappush, heappop

DIRECTIONS = (0, pi/2, -pi/2)
OFFSETS = (.055, .045, .045)
STEP = .05
HULL_RADIUS = .24
GUARD = .05
MAX_RANGE = 1.45


def angle(a):
    return atan2(sin(a), cos(a))


def wall_distance(p, a, size):
    d = []
    for x, dx, end in zip(p, (cos(a),sin(a)), size):
        if abs(dx) > 1e-7:
            d.append(((end if dx>0 else 0)-x)/dx)
    return min(d)


def locate(prior, heading, ranges, size, dt,old_beams=()):
    # Only two nonparallel walls constrain both coordinates. Score censored beams
    # as outliers, then prefer nearby poses within the physical travel bound.
    axes=[[],[]]
    valid=[]
    beams=list(old_beams)+[(z,off,heading+alpha) for z,off,alpha in zip(ranges,OFFSETS,DIRECTIONS)]
    for z, offset, a in beams:
        if z is None or not isfinite(z) or not .035<=z<=MAX_RANGE:
            continue
        d=z+offset
        valid.append((d,a))
        for k,c in enumerate((cos(a),sin(a))):
            if abs(c)>.15:
                axes[k].append((size[k] if c>0 else 0)-d*c)
    options=[]
    radius=.025+.16*min(dt,.5)
    for x in axes[0]:
        for y in axes[1]:
            p=(x,y)
            delta=hypot(x-prior[0],y-prior[1])
            if min(x,y,size[0]-x,size[1]-y)<0 or delta>radius:continue
            matched=set()
            errors=[]
            for d,a in valid:
                t=wall_distance(p,a,size)
                e=abs(t-d)
                if e<.024:
                    xp=x+t*cos(a)
                    matched.add(0 if min(abs(xp),abs(xp-size[0]))<1e-6 else 1)
                    errors.append(e)
            if len(matched)==2:
                options.append((-len(errors),sum(errors)+.5*delta,p))
    if not options: return None
    return min(options)[2]


def cell(p):return tuple(int(floor(i/STEP+.5)) for i in p)
def metric(c):return tuple(i*STEP for i in c)


def plan(start, goal, size, obstacles):
    """Cardinal grid A*. Obstacles are measured disks with uncertainty allowances."""
    start,goal=cell(start),cell(goal)
    def usable(c):
        x,y=metric(c)
        if min(x,y,size[0]-x,size[1]-y)<HULL_RADIUS+GUARD-1e-7:return False
        return all(hypot(x-a,y-b)>HULL_RADIUS+GUARD+r for a,b,r in obstacles)
    if not usable(goal) or not usable(start):return []
    q=[(0,0,start)]
    parent={start:None}
    cost={start:0}
    while q:
        f,g,p=heappop(q)
        if g!=cost[p]:continue
        if p==goal:
            path=[]
            while p!=start:
                path.append(metric(p));p=parent[p]
            path=list(reversed(path))
            return [q for i,q in enumerate(path) if i==len(path)-1 or
                    (path[i+1][0]-q[0])*(q[1]-(path[i-1] if i else metric(start))[1])!=
                    (path[i+1][1]-q[1])*(q[0]-(path[i-1] if i else metric(start))[0])]
        for a,b in ((1,0),(-1,0),(0,1),(0,-1)):
            n=(a+p[0],b+p[1])
            if g+1<cost.get(n,1000000) and usable(n):
                cost[n]=g+1;parent[n]=p
                heappush(q,(g+1+abs(n[0]-goal[0])+abs(n[1]-goal[1]),g+1,n))
    return []


class Controller:
    def __init__(self,size,launch,goals,known=(),fixture_diameter_bound=None):
        self.size=size
        self.pose=launch
        self.goals=list(goals)
        self.fixture_bound=fixture_diameter_bound
        self.known=list(known)
        self.path=[]
        self.latch=None
        self.last=None
        self.busy=0.
        self.replans=0
        self.last_good=None
        self.scan=[]
        self.scan_start=None
        self.last_heading=None
        self.travel_since_fix=0.
        self.previous_speed=0.
        self.progress_origin=None
        self.drive_time=0.
        self.no_tach_time=0.
        self.brush_was_on=False

    def tick(self,t,s):
        """Output (linear m/s, yaw rad/s, brush demand, state).
        Caller maps commands to either land or water propulsion, with independent
        stop watchdog. Reset a latched fault only by inspection and re-arming at launch.
        """
        def stop(state):
            self.previous_speed=0.
            self.brush_was_on=False
            return 0.,0.,False,state
        if self.latch:return stop(self.latch)
        if not isfinite(t) or (self.last is not None and t<=self.last):
            self.latch='CLOCK';return stop(self.latch)
        dt=.1 if self.last is None else t-self.last
        self.last=t
        if s['leak'] or s['bumper'] or s['estop'] or s['charging']:
            self.latch='INTERLOCK';return stop(self.latch)
        if s['mode'] not in ('land','water') or not s['drive_ready']:return stop('MODE_HOLD')
        if (dt>.3 or not isfinite(s['ts']) or not 0<=t-s['ts']<=.22
                or not isfinite(s['yaw']) or not s['compass_valid'] or len(s['ranges'])!=3):
            return stop('STALE')

        if s['mode']=='land':
            current=s['brush_a']
            threshold=s['jam_limit_a']
            if not all(isfinite(v) and v>=0 for v in (current,threshold)) or threshold<=0:
                return stop('CURRENT_INVALID')
            self.busy=self.busy+dt if current>threshold else 0.
            tach_age=s.get('brush_pulse_age')
            if tach_age is None or not isfinite(tach_age) or tach_age<0:
                return stop('TACH_INVALID')
            # One pulse/revolution. Timeout is a bench parameter for the loaded
            # brush and controller, with an allowance for starting from rest.
            self.no_tach_time=(self.no_tach_time+dt if self.brush_was_on and tach_age>.55 else 0.)
            if self.no_tach_time>=.70-1e-8:
                self.latch='NO_TACH';return stop(self.latch)
            if self.busy>=.30-1e-8:
                self.latch='JAM';return stop(self.latch)
        else:self.busy=0.;self.no_tach_time=0.
        yaw=s['yaw']
        distance=self.previous_speed*dt
        self.previous_speed=0.
        prior=(self.pose[0]+distance*cos(yaw),self.pose[1]+distance*sin(yaw))
        self.travel_since_fix+=abs(distance)
        # Compare short echoes with the last physically reachable pose even when
        # they block the only view of an end wall. The near echo itself is never
        # used as a wall observation for this safety decision.
        for z,off,alpha in zip(s['ranges'],OFFSETS,DIRECTIONS):
            if z is None or not isfinite(z) or not .035<=z<=MAX_RANGE:continue
            d=z+off;a=yaw+alpha
            # Near a corner the first optical return can come from either wall.
            # Include heading spread in the mapped-wall prediction before calling it a new hit.
            nearest_wall=min(wall_distance(prior,a+k,self.size) for k in (-.045,0,.045))
            if d+.09<nearest_wall:
                h=(prior[0]+d*cos(a),prior[1]+d*sin(a))
                if not any(hypot(h[0]-x,h[1]-y)<=r+.055 for x,y,r in self.known):
                    if self.fixture_bound is None:
                        self.latch='UNMAPPED_HIT'
                        return stop(self.latch)
                    self.known.append((h[0],h[1],self.fixture_bound+.025))
                    self.path=[]
                    return stop('REPLAN_HIT')
        front=s['ranges'][0]
        if front is None or not isfinite(front) or not .035<=front<=MAX_RANGE:
            return stop('RANGE_HOLD')
        p=locate(prior,yaw,s['ranges'],self.size,dt,self.scan)
        if p is None:
            self.pose=prior
            valid=[(z,off,yaw+a) for z,off,a in zip(s['ranges'],OFFSETS,DIRECTIONS)
                   if z is not None and isfinite(z) and .035<=z<=MAX_RANGE]
            if len(valid)<2:return stop('POSE_HOLD')
            if self.travel_since_fix>.09 or self.last_good is None or t-self.last_good>1.5:
                if self.scan_start is None:self.scan_start=t
                if t-self.scan_start>3.2:
                    self.latch='RELOCALIZE';return stop(self.latch)
                if min(z+off for z,off,a in valid)<HULL_RADIUS+GUARD:return stop('SCAN_BLOCKED')
                if self.last_heading is None or abs(angle(yaw-self.last_heading))>.14:
                    self.scan=(self.scan+valid)[-9:];self.last_heading=yaw
                return 0.,.8,False,'SCAN'
            p=prior
        else:
            self.scan=[];self.scan_start=None;self.last_heading=None
            self.travel_since_fix=0.;self.last_good=t
        self.pose=p
        if self.progress_origin is None or hypot(p[0]-self.progress_origin[0],p[1]-self.progress_origin[1])>.055:
            self.progress_origin=p;self.drive_time=0.
        if distance>0:self.drive_time+=dt
        if self.drive_time>2.4:
            self.latch='NO_PROGRESS';return stop(self.latch)
        if not self.goals:return stop('DONE')
        if front+OFFSETS[0]<HULL_RADIUS+.025:return stop('NEAR')
        target=self.goals[0]
        if hypot(p[0]-target[0],p[1]-target[1])<.026:
            self.goals.pop(0);self.path=[]
            return stop('WAYPOINT' if self.goals else 'DONE')
        while self.path and hypot(p[0]-self.path[0][0],p[1]-self.path[0][1])<.017:
            self.path.pop(0)
        if not self.path:
            self.path=plan(p,target,self.size,self.known);self.replans+=1
            if not self.path:return stop('NO_ROUTE')
        x,y=self.path[0];turn=angle(atan2(y-p[1],x-p[0])-yaw)
        rate=max(-1.2,min(1.2,2.8*turn))
        speed=(.09 if s['mode']=='land' else .065)*max(0.,cos(turn)) if abs(turn)<.45 else 0.
        self.previous_speed=speed
        self.brush_was_on=s['mode']=='land' and speed>0
        return speed,rate,self.brush_was_on,'DRIVE'

    def update_known_map(self,obstacles):
        # World-frame footprint from a measured map, never inferred from one short echo.
        self.known=list(obstacles);self.path=[]
