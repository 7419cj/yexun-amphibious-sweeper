from pathlib import Path
import cadquery as cq
p=Path(__file__).parent;out=p/'interfaces';out.mkdir(exist_ok=True)
a=cq.Assembly.load(str(p/'Sweeper.step'))
items={k.rsplit('/',1)[-1]:v.obj for k,v in a.objects.items() if isinstance(v.obj,cq.Shape)}
# Definition of sheet coordinates: the largest exterior lying in the chosen plane, translated to XY.
for n in ['hatch_lid_-1_-53','hatch_gasket_-1_-53','gill_screen_5mm','power_mounting_plate']:
 sh=items[n]
 if n=='gill_screen_5mm':sh=sh.rotate((0,0,0),(1,0,0),90)
 face=max((f for f in sh.Faces() if f.geomType()=='PLANE' and f.normalAt().z>.999),key=lambda f:f.Area())
 bbox=face.BoundingBox()
 delta=(-(bbox.xmin+bbox.xmax)/2,-(bbox.ymin+bbox.ymax)/2,-bbox.zmax)
 w=cq.Compound.makeCompound([wire.translate(delta) for wire in face.Wires()])
 cq.exporters.export(w,str(out/(n+'.dxf')))
for sub,prefix in [('nav_module',('nav_','gnss','cam_barrel','cam_window','board_')),('power_box',('power_','pack_','battery_48V','sealed_pack_enclosure','tray_'))]:
 assembly=cq.Assembly(name=sub)
 for n,sh in items.items():
  if n.startswith(prefix):assembly.add(sh,name=n)
 assembly.save(str(out/(sub+'.step')))
