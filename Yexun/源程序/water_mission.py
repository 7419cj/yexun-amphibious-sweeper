"""Fenced-water coverage simulation: vessel +X points to the stern weir in SKIM mode.
No device I/O. Distances m, angles rad. Heading/position and obstacles must be valid
independently of the water-surface stereo estimate. Stop on unknown data.
"""
from dataclasses import dataclass
from heapq import heappush,heappop
from pathlib import Path
import json,math,csv
@dataclass(frozen=True)
class Fix:
    x:float;y:float;yaw:float;age:float
@dataclass(frozen=True)
class Health:
    near_valid:bool=True; position_valid:bool=True; leak:bool=False; perimeter_clear:bool=True
def wrap(x):return math.atan2(math.sin(x),math.cos(x))
def plan(start,goal,blocked):
    def valid(c):return 0<=c[0]<=19 and 0<=c[1]<=11 and c not in blocked
    if not valid(goal) or not valid(start):return []
    q=[(0,0,start)];parent={start:None};cost={start:0}
    while q:
        _,g,p=heappop(q)
        if p==goal:
            path=[]
            while p!=start:path.append(p);p=parent[p]
            return path[::-1]
        if g!=cost[p]:continue
        for dx,dy in [(1,0),(0,1),(-1,0),(0,-1)]:
            k=(p[0]+dx,p[1]+dy)
            if not valid(k) or g+1>=cost.get(k,1e9):continue
            cost[k]=g+1;parent[k]=p;heappush(q,(g+1+abs(k[0]-goal[0])+abs(k[1]-goal[1]),g+1,k))
    return []
def guide(f,h,target):
    values=(f.x,f.y,f.yaw,f.age,*target)
    if not all(map(math.isfinite,values)) or not 0<=f.age<=.5 or not (h.near_valid and h.position_valid and h.perimeter_clear) or h.leak:return 0.,0.,'HOLD'
    if not (0<=f.x<=19 and 0<=f.y<=11 and 0<=target[0]<=19 and 0<=target[1]<=11):return 0.,0.,'HOLD'
    dx,dy=target[0]-f.x,target[1]-f.y
    if math.hypot(dx,dy)<.10:return 0.,0.,'ARRIVED'
    # CAD -X bow to +X stern; yaw is bow heading. Opposed commands turn before reversing into the leaf patch.
    err=wrap(math.atan2(dy,dx)-math.pi-f.yaw)
    turn=max(-.48,min(.48,1.05*err))
    stern=.32*max(0.,math.cos(err)) if abs(err)<.48 else 0.
    return -stern-turn,-stern+turn,'SKIM'
def simulate():
    M=Path(__file__).resolve().parents[1];out=M/'工程验证'
    # Inflated keep-outs already include the footprint; test rectangle is the admissible centre polygon.
    mask={(x,y) for x in range(8,12) for y in range(4,8)}
    targets=[p for j,y in enumerate((2,5,8)) for p in (((2,y),(17,y)) if j%2==0 else ((17,y),(2,y)))]
    start=(2,2);f=Fix(2.,2.,math.pi,0.);last=start;rows=[];stops=0;time=0
    for end in targets:
        path=plan(last,end,mask)
        assert path or last==end
        for pt in path:
            for _ in range(600):
                degraded=180<=time<195;h=Health(near_valid=not degraded)
                l,r,state=guide(f,h,pt)
                if degraded:assert l==r==0;stops+=1
                rows.append((round(time*.1,1),round(f.x,3),round(f.y,3),round(f.yaw,3),round(l,3),round(r,3),state))
                time+=1
                if state=='ARRIVED':break
                v=(l+r)/2;w=(r-l)/1.14
                f=Fix(f.x+v*math.cos(f.yaw)*.1,f.y+v*math.sin(f.yaw)*.1,wrap(f.yaw+w*.1),0.)
                assert (round(f.x),round(f.y)) not in mask
            else:raise RuntimeError('waypoint convergence')
        last=end
    for bad in [Health(leak=True),Health(position_valid=False),Health(perimeter_clear=False)]:
        assert guide(f,bad,(1,1))==(0.,0.,'HOLD')
    assert guide(Fix(1,1,0,.9),Health(),(1,2))[2]=='HOLD' and stops==15
    with (out/'水面航迹.csv').open('w',newline='') as fp:
        w=csv.writer(fp);w.writerow(('s','x_m','y_m','bow_heading_rad','port_equivalent_m_s','starboard_equivalent_m_s','state'));w.writerows(rows)
    (out/'水面航迹.json').write_text(json.dumps(dict(samples=len(rows),hold_samples=stops,endpoint=[f.x,f.y],parameters='All new values are scenario assumptions. Kinematic differential plant, no waves, drift, wind, propeller curves or real sensors.'),indent=2))
if __name__=='__main__':simulate()
