"""Initial-load L-strip tank configuration. Translate both tail cradles to lower bolt row."""
from pathlib import Path
import json
import cadquery as cq
D=Path(__file__).resolve().parent
source=D.parent/'车端/三工况整车STEP/水面_整车配置.step'
base=cq.Assembly.importStep(str(source))
parts={}
changed=set()
for name,node in base.traverse():
    if node.obj is None or name in ('starboard','port'):continue
    shape=node.toCompound()
    if '_W0' in name:
        shape=shape.translate((0,0,-8))
        changed.add(name)
    parts[name]=shape
for name,y in [('L_port',109),('L_starboard',-149)]:
    parts[name]=cq.Solid.makeBox(153,40,45,cq.Vector(-94,y,32))
    changed.add(name)
def nearby(a,b):
    return all(min(getattr(a,k+'max'),getattr(b,k+'max'))-max(getattr(a,k+'min'),getattr(b,k+'min'))>1e-6 for k in 'xyz')
clashes=[]
for a in sorted(changed):
    for b in parts:
        if a==b or a in changed and b in changed and a>b:continue
        if nearby(parts[a].BoundingBox(),parts[b].BoundingBox()):
            volume=parts[a].intersect(parts[b]).Volume()
            if volume>1e-4:clashes.append((a,b,round(volume,5)))
assert not clashes,clashes
ass=cq.Assembly(name='Initial_load_tank_vehicle')
for name,shape in parts.items():ass.add(shape,name=name)
f=D/'初装水槽整车_L条低桨.step';ass.save(str(f))
check=cq.importers.importStep(str(f)).val()
assert check.isValid()
(D/'初装水槽整车_安装核对.json').write_text(json.dumps({'实体数':len(check.Solids()),'L条X_mm':[-94,59],'桨中心Z_mm':29,'变更件':sorted(changed),'变更件与全车正体积干涉':clashes},ensure_ascii=False,indent=2))
