"""All data in millimetres and newton except where explicitly labelled."""
from dataclasses import dataclass
from math import cos, radians, sin
from pathlib import Path
import csv
import json

import numpy as np


@dataclass(frozen=True)
class Screen:
    factor: float
    slot_count_per_window: int
    slot_width: float
    slot_pitch: float
    thickness: float
    rail_depth: float
    rail_height: float
    pressure: float


FULL = Screen(1., 5, 5., 9., 3., 10., 10., 2000.)
MODEL = Screen(.1, 3, .8, 1.35, .30, 1.3, 1.0, 200.)
WINDOWS = (534.,621.,708.,795.,842.)
PAD_X = (500., 578., 665., 750.)
E = 70000.    # candidate aluminium, N/mm2
DENSITY = 2.68e-6   # kg/mm3


def slot_centres(d):
    offsets = [(j - (d.slot_count_per_window - 1)/2) * d.slot_pitch
               for j in range(d.slot_count_per_window)]
    return [x*d.factor + offset for x in WINDOWS for offset in offsets]


def pieces(d):
    """Non-overlapping rectangular stock. Coordinates in the release vehicle datum."""
    k = d.factor
    rear = 372.5*k
    front = rear-d.thickness
    def block(name, x0,x1,y0,y1,z0,z1):
        return name, (x0,x1,y0,y1,z0,z1)
    stubs = [block('edge-'+str(i), x0*k,x1*k,367.5*k,front,393*k,765*k)
             for i,(x0,x1) in enumerate(((487.5,493),(864,869.5)))]
    rails = []
    for j,z in enumerate((521.,637.)):
        low = z*k-d.rail_height/2
        high = z*k+d.rail_height/2
        rails.append(block(f'rail-{j}',496*k,863*k,front-d.rail_depth,front,low,high))
        for i,x in enumerate(PAD_X):
            rails.append(block(f'stop-{j}-{i}',(x-3)*k,(x+3)*k,rear,376*k,low,high))
    return [*stubs,*rails]


def beam(span, width, thick, pressure, tributary, elements):
    """Simply supported Euler-Bernoulli line, assembled consistent UDL vectors."""
    x = np.linspace(0,span,elements+1)
    return solve_beam(x, [0, len(x)-1], width, thick, pressure*tributary/1e6)


def solve_beam(x, supports, width, depth, q, unilateral=False):
    n = len(x)*2
    K = np.zeros((n,n))
    F = np.zeros(n)
    ei = E * width * depth**3/12
    matrices = []
    for j,h in enumerate(np.diff(x)):
        ke = ei/h**3 * np.array([[12,6*h,-12,6*h],[6*h,4*h*h,-6*h,2*h*h],
                          [-12,-6*h,12,-6*h],[6*h,2*h*h,-6*h,4*h*h]])
        fe = q*np.array([h/2,h*h/12,h/2,-h*h/12])
        ix = np.arange(2*j,2*j+4)
        K[np.ix_(ix,ix)] += ke
        F[ix] += fe
        matrices.append((ix,ke,fe))
    active=list(supports)
    for _ in range(10):
        free=sorted(set(range(n))-{2*j for j in active})
        u=np.zeros(n)
        u[free]=np.linalg.solve(K[np.ix_(free,free)],F[free])
        contact_force=(F-K@u)[[2*j for j in active]]
        if unilateral and min(contact_force)<-1e-9:
            active.pop(int(np.argmin(contact_force)))
            continue
        penetration=[j for j in supports if j not in active and u[2*j]>1e-8]
        if unilateral and penetration:
            active.append(max(penetration,key=lambda j:u[2*j]))
            continue
        break
    else:
        raise RuntimeError('unilateral contacts did not converge')
    moment = max(max(abs((ke @ u[ix]-fe)[1::2])) for ix,ke,fe in matrices)
    reactions = (K@u-F)[[2*s for s in supports]]
    assert abs(sum(reactions)+q*(x[-1]-x[0])) < 1e-5*max(1,abs(q*(x[-1]-x[0])))
    return {'应力_MPa':moment*6/width/depth**2, '挠度_mm':float(max(abs(u[::2]))),
            '支座反力_N':list(-reactions),'接触节点X_mm':[float(x[j]) for j in active]}


def case(d, mode, mesh=12):
    k=d.factor
    if mode=='A':
        xs=[(499+11*j)*k for j in range(33)]
        w=5*k; pitch=11*k; thickness=5*k
    else:
        xs=slot_centres(d)
        w=d.slot_width; pitch=d.slot_pitch; thickness=(5*k if mode=='B' else d.thickness)
    spans=[((c-21.5)*k, (c+21.5)*k) for c in WINDOWS]
    normal_width=sum(max(0,min(x+w/2,hi)-max(x-w/2,lo)) for x in xs for lo,hi in spans)
    length=348*k
    area=normal_width*(length-(2*d.rail_height if mode=='C' else 0))
    stock=382*372*k*k - len(xs)*w*length
    vol=stock*thickness
    if mode=='C':
        for _,(a,b,c,e,h,i) in pieces(d):
            vol+=(b-a)*(e-c)*(i-h)
    span = (116 if mode=='C' else 348)*k
    strip = beam(span,pitch-w,thickness,d.pressure,pitch,mesh)
    theoretical=5*(d.pressure*pitch/1e6)*span**4/(384*E*(pitch-w)*thickness**3/12)
    assert abs(strip['挠度_mm']/theoretical-1)<0.00001
    rail=None
    if mode=='C':
        marks=[496*k]+[v*k for v in PAD_X]+[863*k]
        nodes=np.concatenate([np.linspace(lo,hi,mesh,endpoint=False) for lo,hi in zip(marks,marks[1:])]+[[marks[-1]]])
        rail=solve_beam(nodes, [j*mesh for j in range(1,5)],d.rail_height,d.rail_depth,
                        d.pressure*116*k/1e6,unilateral=True)
    return {'方案':mode,'比例':('1:1' if k==1 else '1:10'),'槽数':len(xs),'槽宽_mm':w,
            '最小槽间筋宽_mm':pitch-w,'板厚_mm':thickness,'几何通孔面积_mm2':len(xs)*w*length,
            '直视净投影面积_mm2':round(area,4),'金属几何质量_kg':round(vol*DENSITY,6),
            '假设面压_Pa':d.pressure,'槽间窄筋_有限元':strip,'承托横条_单边接触':rail}


def ramp(mass, radius, speed):
    rows=[]
    for slope in (3,6,9):
        for wet_load in (1.,.7,.45):
            ang=radians(slope)
            load=mass*9.81*cos(ang)*wet_load
            needed=mass*9.81*sin(ang)+.045*load
            available=.25*load
            # Sensitivity defined as lost tyre normal load with no reliable uphill help.
            rows.append((slope,wet_load,needed,available,needed*radius/4,needed*speed,
                         available/needed))
    return rows


def main():
    out=Path(__file__).resolve().parent
    data={}
    for d,tag in ((FULL,'F'),(MODEL,'M')):
        rows=[case(d,mode) for mode in 'ABC']
        data[tag]=rows
        fine=case(d,'C',mesh=24)
        assert abs(rows[-1]['承托横条_单边接触']['挠度_mm']-fine['承托横条_单边接触']['挠度_mm'])<1e-5
    (out/'筛板仿真.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    with (out/'湿坡敏感性.csv').open('w',newline='',encoding='utf-8-sig') as fp:
        writer=csv.writer(fp)
        writer.writerow(['比例','质量kg','坡度deg','轮荷比例','牵引需求N','可用附着N',
                         '均分轮轴扭矩Nm','机械功率W','附着余量比'])
        for tag,m,r,v in [('F',575,.155,.25),('M',.520,.0155,.08)]:
            for row in ramp(m,r,v):
                writer.writerow([tag,m,*[round(x,7) for x in row]])
    for tag in data:
        for row in data[tag]:
            print(tag,row['方案'],row['直视净投影面积_mm2'],row['金属几何质量_kg'],
                  row['槽间窄筋_有限元'],row['承托横条_单边接触'])

if __name__=='__main__':
    main()
