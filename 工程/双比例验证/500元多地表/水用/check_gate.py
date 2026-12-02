"""Evaluate a tape-hinged PET leaf door, allowing the sheet to swing aft."""
import math
from pathlib import Path
import numpy as np
from skimmer import pieces,csvout

parts=pieces()[0]
d={n:q for n,q,_ in parts}
film=d["Flexible_gate"]
axis=(-154.83,0,73.20)
def angle_pose(a):
    return film.rotate(axis,(axis[0],1,axis[2]),-a)
rows=[]
for a in (0,5,10,15,20,25,30):
    q=angle_pose(a)
    volume=max(q.intersect(d[n]).Volume() for n in ("Basket","Carrier","Lip"))
    assert volume<.015,(a,volume)
    rows.append({"后摆角度deg":a,"挡返片对三个邻件最大重叠mm3":round(volume,5),
                 "底边后摆量参考mm":round(20*math.sin(math.radians(a)),3)})
csvout("挡片开度扫掠.csv",rows)
assert angle_pose(-4).intersect(d["Basket"]).Volume()>.02

for v in (.1,.149):
    wet_h=62-53.2
    area=wet_h*(70.8-4*.5)*1e-6
    dynamic=.5*1000*v*v*area*(73.2-(53.2+wet_h/2))*.001
    close=film.Volume()*1.38e-6*9.81*((73.2-film.Center().z)*.001)*math.sin(math.radians(15))
    print(v,'全动压迎面力矩mNm',round(dynamic*1000,4),'15°重力闭合矩mNm',round(close*1000,4))

# Basket and its bonded tape-hinged flap are extracted together, after stopping and parking the inlet.
cartridge=d['Basket'].fuse(d['Flexible_gate'])
others=[d[k] for k in ('Carrier','Lip','Port_float','Starboard_float','Pin_-1','Pin_1','Fixed_float_-1','Fixed_float_1')]
extract=[]
for dz in (0,.5,1,2,4,7,10,20,32,45):
    q=cartridge.translate((0,0,dz))
    worst=max(q.intersect(p).Volume() for p in others)
    extract.append({'上提行程mm':dz,'对其他水头件最大重叠mm3':round(worst,6)})
assert max(r['对其他水头件最大重叠mm3'] for r in extract)<.005,extract
csvout('带帘篮上提扫掠.csv',extract)
