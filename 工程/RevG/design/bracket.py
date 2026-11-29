"""Millimetres in Rev F assembly coordinates. Camera looks along vehicle -X."""
from pathlib import Path
import json,cadquery as cq
p=Path(__file__).resolve().parent
def bx(x,y,z,l,w,h):return cq.Workplane().box(l,w,h).val().translate((x,y,z))
def cyl(x,y,z,r,h,axis=(0,0,1)):return cq.Solid.makeCylinder(r,h,(x,y,z),axis)
vendor=cq.importers.importStep(str(p/'OAK.stp')).val()
cam=vendor.translate((-44.5,6,21.2)).rotate((0,0,0),(1,0,0),90).rotate((0,0,0),(0,0,1),-90).translate((370.15,0,1300))
def bolt(x,y,z,length,axis=(0,0,1)):
 c=cq.Vector(x,y,z);v=cq.Vector(*axis)
 sh=cq.Solid.makeCylinder(2,length,c-v*length,v)
 cap=cq.Solid.makeCylinder(3.5,4,c,v)
 return sh.fuse(cap)
parts={'oak_pro_poe':cam};fits=[]
for k in (-1,1):
 tab=bx(371.65,k*37.5,1286.5,3,17,45)
 tab=tab.cut(cyl(368,k*37.5,1300,2.25,9,(1,0,0)))
 foot=bx(409.15,k*41.75,1265.5,78,25.5,3).cut(cyl(443,k*46,1260,2.25,12))
 parts['camera_foot_'+str(k)]=tab.fuse(foot).clean()
 # Camera rear bosses seat on the mounting faces.
 parts['oak_screw_'+str(k)]=bolt(373.15,k*37.5,1300,10,(1,0,0))
 parts['roof_screw_'+str(k)]=bolt(443,k*46,1267,25)
 fits.append(dict(side=k,bracket_intrusion_mm3=round(parts['camera_foot_'+str(k)].intersect(cam).Volume(),4)))
a=cq.Assembly(name='VisionHead')
for n,sh in parts.items():
 a.add(sh,name=n,color=cq.Color(*((.19,.25,.28) if n=='oak_pro_poe' else (.6,.64,.65))))
 cq.exporters.export(sh,str(p/(n+'.stl')),tolerance=.23,angularTolerance=.22)
a.save(str(p/'VisionHead.step'))
(p/'fit.json').write_text(json.dumps(fits));print(fits,flush=True)
base=p.parents[1]/'RevF/release/Machine_F.step'
if not base.exists():base=p.parent/'CAD_source'/'base'/'Machine_F.step'
if base.exists():
 machine=cq.Assembly.load(str(base));full=cq.Assembly(name='Yexun_G')
 for n,o in machine.objects.items():
  if not isinstance(o.obj,cq.Shape):continue
  name=n.rsplit('/',1)[-1]
  if name in ('nav_lid_screw_443_-46','nav_lid_screw_443_46'):continue
  full.add(o.obj,name=name,color=o.color)
 for n,o in a.objects.items():
  if isinstance(o.obj,cq.Shape):full.add(o.obj,name=n,color=o.color)
 full.save(str(p/'Machine_G.step'))
