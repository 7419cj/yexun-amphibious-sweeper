"""Wet-shaft machining trial, screw clearance, tension travel and wheel-load screen."""
import csv
import json
import math
from pathlib import Path
import cadquery as cq
from driveline import DEST,WHEEL_X,WHEEL_Z,MOTOR_Z,components,ground,coll,union,X,Y,Z,block,fixed_parts

def hex_y(x,y,z,across,thick):
    return cq.Workplane('XZ',origin=(x,y+thick,z)).polygon(6,across/(.5*math.sqrt(3))).extrude(thick).val()
def hex_z(x,y,z,across,thick):
    return cq.Workplane('XY',origin=(x,y,z)).polygon(6,across/(.5*math.sqrt(3))).extrude(thick).val()
def bolts():
    g={}
    for x,top,l in ((-77,53,35),(-52,43,25)):
        g[f'M3_{x}']=union(Z(x,33.2,top-l,1.5,l),Z(x,33.2,top,2.75,3),
                    hex_z(x,33.2,19.3,5.5,2.4).rotate((x,33.2,0),(x,33.2,1),30),Z(x,33.2,21.7,2.9,.5))
    for x in (-90.9,-63.1):
        z=MOTOR_Z-4.6
        g[f'M2p5_slide_{x}']=union(Y(x,33.2,z,1.25,10),Y(x,43.2,z,2.25,2.5),hex_y(x,34.15,z,5,2),
                            Y(x,36.15,z,2.7,.45))
    for x in (54,79):
        g[f'M2p5_tail_{x}']=union(Y(x,28.2,32,1.25,16),Y(x,25.7,32,2.25,2.5),hex_y(x,41.1,32,5,2),
                            Y(x,40.7,32,2.6,.4))
    return g
def main():
    p,r=components();parts={**p,**r,**fixed_parts()}
    machined=r['G06_wet_axle']
    # Nominal D-depth must be transferred from the real #34 shaft.
    for ya,yb in ((55,63.1),(49.15,54.2)):
        machined=machined.cut(block(WHEEL_X+.995,WHEEL_X+1.6,ya,yb,WHEEL_Z-1.6,WHEEL_Z+1.6))
    cq.exporters.export(machined,str(DEST/'湿轴D端_按样件复量.step'))
    results=[]
    for n,q in bolts().items():
        for k,b in parts.items():
            v=coll(q,b)
            if v>.005:results.append([n,k,round(v,4)])
    # At the ends of the slot, check all moving high parts with stationary items.
    for dz in (-2.75,2.75):
        moving=['L02_motor_slide','G01_motor_25mm','G02_motor_D3_shaft','G03_16T_pulley']
        for n in moving:
            q=parts[n].translate((0,0,dz))
            for k,b in parts.items():
                if k in moving or k=='G05_172_2GT_belt':continue
                v=coll(q,b)
                if v>.005:results.append([n+str(dz),k,round(v,4)])
    print(results,flush=True)
    (DEST/'紧固件及极限位置.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
    assert not results
    # Rigid supports plus outboard overhang. Units N, mm, MPa.
    L=64.5-25.23;a=25.23-10.61;I=math.pi*3**4/64;E=193000
    with (DEST/'悬臂湿轴单轮载荷.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['假设单轮垂向力N','内轴承反力N','外轴承反力N','外轴承截面名义弯曲应力MPa','轮中心弹性挠度mm'])
        for F in (1,3,6,10):
            w.writerow([F,round(-F*L/a,3),round(F*(1+L/a),3),round(F*L*1.5/I,3),round(F*L**2*(L+a)/(3*E*I),3)])
if __name__=='__main__':main()
