"""Replaceable electronics and battery pack bay, vehicle datum in mm."""
import csv,json
from pathlib import Path
import cadquery as cq
from cadquery import exporters,importers
OUT=Path(__file__).resolve().parent
def box(x0,x1,y0,y1,z0,z1):
    return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
def Z(x,y,z,r,h):
    return cq.Solid.makeCylinder(r,h,cq.Vector(x,y,z))
def groove(z0,z1):
    return box(-44,73,-36,36,z0,z1).cut(box(-41,70,-33,33,z0-.1,z1+.1))
def belt_slots(part,x):
    for y in (-38.5,38.5):
        lug=box(x-5,x+5,y-3.8,y+3.8,39,43)
        part=part.fuse(lug).cut(box(x-2.7,x+2.7,y-1,y+1,38.9,43.2))
    return part
parts={}
# Compressed face seal is continuous and separated from the six screw passages.
body=box(-43,72,-35,35,39,96).fuse(box(-50,79,-42,42,89,96))
body=body.cut(box(-40.6,69.6,-32.6,32.6,41.4,97)).cut(groove(94.85,96.1))
lid=box(-50,79,-42,42,96,99.2)
for x in (-46,14.5,75):
    for y in (-38.8,38.8):
        body=body.cut(Z(x,y,88,1.7,9))
        pocket=cq.Workplane('XY',origin=(x,y,88.9)).polygon(6,6.50).extrude(2.65).val()
        body=body.cut(pocket)
        lid=lid.cut(Z(x,y,95.8,1.7,4))
for x in (-28,36):
    body=belt_slots(body,x)
# Rear wall gland footprints. Conductor sealing system and bore are supplier dependent.
for y in (-17,17):
    bore=cq.Solid.makeCylinder(4.1,4,cq.Vector(69,y,57),cq.Vector(1,0,0))
    body=body.cut(bore)
# Dedicated battery pocket with open forward grip and space beyond cable end.
for args in [(-39,-36,-27.5,27.5),(-8.5,-6,-27.5,27.5),(-36,-8.5,-27.5,-25.5)]:
    body=body.fuse(box(*args,41.4,47))
# Shelves slide into top-open tray pocket; ledges stay well clear of component silhouettes.
for y0,y1 in ((-32.6,-27),(27,32.6)):
    body=body.fuse(box(-3,66,y0,y1,68,70))
tray=box(-3,66,-32.1,32.1,70,71.6)
for x in (0,57):
    for y in (-24,21):
        tray=tray.cut(box(x,x+2.5,y,y+5,69,73))
gasket=groove(94.85,96)
parts.update(D01_body=body.clean(),D02_lid=lid.clean(),D03_tray=tray.clean(),D04_gasket_compressed=gasket)
ref={'GNB_49x25x17':box(-35,-10,-24,25,42.4,59.4),
     'ESP32_55x29x13':box(0,55,-28,1,72,85),
     'TB6612_L_21x18':box(0,21,6,24,72,82),'TB6612_W_21x18':box(26,47,6,24,72,82),
     'UBEC_46x22x12':box(2,48,-29,-7,43,55),'INA219_26x20':box(2,28,4,24,43,53),
     'MOS_22x17':box(34,56,4,21,43,56)}
# Flexible straps, cables, glands, board variant-specific studs and protection board are outside geometry.
ass=cq.Assembly(name='dry_bay')
for name,shape in {**parts,**ref}.items():ass.add(shape,name=name)
ass.save(str(OUT/'干舱_托盘与元件包络.step'))
for name,shape in parts.items():
    if name!='D04_gasket_compressed':exporters.export(shape,str(OUT/(name+'.stl')))
fixed=list(parts.items())+list(ref.items())
clashes=[]
for i,(name,shape) in enumerate(fixed):
    for other,second in fixed[:i]:
        common=shape.intersect(second).Volume()
        if common>.005:clashes.append((name,other,round(common,4)))
stats={'制造件及包络回读实体数':len(importers.importStep(str(OUT/'干舱_托盘与元件包络.step')).val().Solids()),
       '设计内部正体积碰撞_mm3':clashes,'PETG满实体积_cm3':round(sum(q.Volume() for k,q in parts.items() if k!='D04_gasket_compressed')/1000,2),
       '未压密封圈矩形外长宽_mm':[117,72],'内长宽_mm':[111,66],'厚度_mm':1.5,'沟槽深_mm':1.15,'名义压缩_pct':23.33}
(OUT/'干舱几何回读.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
print(stats)
