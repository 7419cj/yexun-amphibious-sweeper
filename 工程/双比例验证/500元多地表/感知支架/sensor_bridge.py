"""Shared three-ToF bridge and detachable compass saddle. All lengths in global vehicle mm."""
from pathlib import Path
import json
import math
import cadquery as cq

ROOT=Path(__file__).resolve().parent
V=cq.Vector
sites={'front':(-137,0,180),'left':(-82,45,90),'right':(-82,-45,-90)}
pads=[(x,y) for x in (-46,75) for y in (-38.8,38.8)]

def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))

def vertical(x,y,z,r,length):
    return cq.Solid.makeCylinder(r,length,V(x,y,z))

def xybeam(a,b,width,z0,z1):
    length=math.dist(a,b)
    angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    return box(0,length,-width/2,width/2,z0,z1).rotate((0,0,0),(0,0,1),angle).translate((*a,0))

def join(items):
    return items[0].fuse(*items[1:]).clean()

def place(shape,key):
    x,y,yaw=sites[key]
    return shape.rotate((0,0,0),(0,0,1),yaw).translate((x,y,0))

def pocket():
    # In this frame +X is outward. The PCB's underside lands on a shelf.
    plate=box(-5.6,-3.4,-11.5,11.5,106.6,126.2)
    for side in (-1,1):
        lo,hi=sorted((side*6.15,side*9.95))
        plate=plate.cut(box(-6,-3,lo,hi,109.4,112.6))
    return join([plate,box(-5.6,1,-11.5,11.5,106.4,108.0),
                 box(-5.6,3.8,-11.5,11.5,126.2,128),
                 box(-5.6,3.8,-11.5,-10.1,107.8,126.3),
                 box(-5.6,3.8,10.1,11.5,107.8,126.3),
                 box(-5.65,-3.65,-4,4,102.2,106.7)])

def washer(s,x,y):
    if s=='bolt':
        return vertical(x,y,86.7,1.45,16).fuse(vertical(x,y,102.7,2.75,3))
    return vertical(x,y,102.2,3.5,.5).cut(vertical(x,y,102.1,1.55,.7))

def machine_pad(shape,xys):
    for x,y in xys:
        shape=shape.cut(vertical(x,y,98.9,1.7,8))
        shape=shape.cut(vertical(x,y,102.2,4.1,7))
    return shape.clean()

def build():
    front=[vertical(x,y,99.2,5.0,3.0) for x,y in pads[:2]]
    for s in (-1,1):
        a=(-46,38.8*s);b=(-82,40.5*s);c=(-132.3,0)
        front += [xybeam(a,b,3.4,99.2,103.7),xybeam(b,c,3.4,99.9,104.3),
                  xybeam(a,(-82,0),2.7,99.9,103.4)]
    front += [xybeam((-82,-40.5),(-82,40.5),3.1,99.9,104.0)]
    front += [place(pocket(),k) for k in sites]
    carrier=machine_pad(join(front),pads[:2])
    rear=[vertical(x,y,99.2,5,3) for x,y in pads[2:]]
    rear += [xybeam((75,-38.8),(75,38.8),4.1,99.2,102.9),
             box(62.2,77.8,-12.7,12.7,102.6,104.1),
             box(62.2,63.6,-12.7,12.7,104,106.5),
             box(62.2,77.8,-12.7,-11.2,104,106.5),
             box(62.2,77.8,11.2,12.7,104,106.5)]
    compass=machine_pad(join(rear),pads[2:])
    for y0,y1 in ((-10.7,-7.3),(7.3,10.7)):
        compass=compass.cut(box(66.6,69.9,y0,y1,102.5,104.2))
    parts={'S01_ToF_bridge':carrier,'S02_compass_saddle':compass.clean()}
    masses={k:s.Volume()*.00127 for k,s in parts.items()}
    for name in sites:
        pcb=box(-2.9,-1.3,-7.5,7.5,108,126)
        sensor=box(-1.3,0,-2.45,2.45,116.4,119.6)
        parts['S03_'+name+'_PCB_ref']=place(pcb,name)
        parts['S04_'+name+'_ToF_optical_ref']=place(sensor,name)
    parts['S05_compass_PCB_ref']=box(63.6,77.6,-8.5,8.5,104.1,105.7)
    for index,(x,y) in enumerate(pads,1):
        parts[f'S06_M3x16_ref_{index}']=washer('bolt',x,y)
        parts[f'S07_washer_ref_{index}']=washer('washer',x,y)
    return parts,masses

if __name__=='__main__':
    parts,masses=build()
    assembly=cq.Assembly(name='removable_perception')
    for name,shape in parts.items():
        assert shape.isValid() and len(shape.Solids())==1,name
        col='#367771' if name.startswith(('S01','S02')) else '#b9a27c'
        assembly.add(shape,name=name,color=cq.Color(col))
        if name.startswith(('S01','S02')):
            cq.exporters.export(shape,str(ROOT/(name+'.stl')))
    path=ROOT/'共用感知桥_含部件包络.step'
    assembly.export(str(path))
    imported=cq.importers.importStep(str(path)).solids().vals()
    assert len(imported)==17 and all(s.isValid() for s in imported)
    printed={}
    for name,m in masses.items():
        shape=parts[name]; cog=shape.Center();b=shape.BoundingBox()
        printed[name]={'满实体PETG_g':round(m,3),'重心XYZ_mm':[round(v,3) for v in cog.toTuple()],
                       '外廓_mm':[[round(getattr(b,a+s),3) for a in 'xyz'] for s in ('min','max')]}
    record={'STEP回读闭实体':len(imported),'印件':printed,'印件合计_g':round(sum(masses.values()),3),
            'PETG密度_g_cm3':1.27,'光心全局XYZ和水平朝向角':{k:[x,y,118,a] for k,(x,y,a) in sites.items()},
            '罗盘板中心XYZ_mm':[70.6,0,104.9],'名义盖孔XYZ':[[x,y,99.2] for x,y in pads]}
    (ROOT/'质量与坐标.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
    print(record)
