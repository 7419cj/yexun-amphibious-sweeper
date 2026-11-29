"""Produce the released STEP, material mesh updates and part register from model.py's assembly."""
from pathlib import Path
import cadquery as cq,csv,math
p=Path(__file__).parent
from bodywork import outer_skin_volume
def box(x,y,z,l,w,h,r=0):
 s=cq.Workplane('XY').box(l,w,h)
 if r:s=s.edges('|Z').fillet(r)
 return s.val().translate((x,y,z))
def cylinder(x,y,z,r,h,d=(0,0,1)):
 a=cq.Vector(*d);return cq.Solid.makeCylinder(r,h,cq.Vector(x,y,z)-a*h/2,a)
a=cq.Assembly.load(str(p/'Sweeper.step'))
objs={n.rsplit('/',1)[-1]:o for n,o in a.objects.items() if isinstance(o.obj,cq.Shape)}
rows=list(csv.DictReader((p/'parts.csv').open(encoding='utf-8-sig')));names={r['Part name'] for r in rows}
changed={};metadata={}
env=outer_skin_volume()
inside=cq.Solid.makeSolid(min(env.shell([],-2.2).Shells(),key=lambda sh:sh.BoundingBox().ylen))
def setpart(n,sh,group,c):
 assert sh.isValid() and len(sh.Solids())>0,n
 changed[n]=sh;metadata[n]=(group,c)
for k in (-1,1):
 y=k*934
 plate=box(35,y,851,1342,246,38,32).cut(box(35,y,851,1282,186,50,18))
 plate=plate.intersect(inside.translate((0,0,-.07))).cut(env.translate((0,0,-8)))
 for xx in (-542,28,613):
  for ey in (-99,99):plate=plate.cut(cylinder(xx,y+ey,860,2.1,18))
 setpart(f'panel_landing_{k}',plate,'base','aeb8b6')
 for xx in (-520,-53,562):
  n=f'cell_cap_{k}_{xx}';sx=xx+12
  cap=objs[n].obj.cut(cylinder(sx,y,816,5.2,14));setpart(n,cap,'base','aeb8b6')
  gland=cylinder(sx,y,816.5,5,9).fuse(cylinder(sx,y,824,8,6)).cut(cylinder(sx,y,819.5,2.7,20))
  setpart(f'probe_feedthrough_{k}_{xx}',gland,'base','27343a')
  setpart(f'probe_tail_{k}_{xx}',cylinder(sx,y,(247+833)/2,2.5,833-247),'base','27343a')
ang=math.degrees(math.asin((621.58-8-409)/300))-90
def pose(s):return s.rotate((911,0,409),(911,1,409),ang)
for ey in (-175,175):
 cy=36+ey;flo=cylinder(939,cy,694,25,74,(0,1,0))
 saddle=box(925,cy,694,22,55,30,3).cut(flo)
 setpart(f'weir_side_float_{ey}',pose(flo),'bin','cd995a')
 setpart(f'float_saddle_{ey}',pose(saddle),'bin','434c46')
out=cq.Assembly(name='Yexun_integrated_body_F')
for n in [r['Part name'] for r in rows]+[n for n in changed if n not in names]:
 sh=changed.get(n) if n in changed else objs[n].obj
 if n in metadata:
  group,c=metadata[n];color=cq.Color(*[int(c[i:i+2],16)/255 for i in (0,2,4)])
 else:color=objs[n].color
 out.add(sh,name=n,color=color)
out.save(str(p/'Machine_F.step'))
for n,(g,c) in metadata.items():
 row=next((r for r in rows if r['Part name']==n),None)
 if row is None:
  row={'ID':len(rows),'Part name':n,'Visual group':g};rows.append(row)
 row.update({'Solids':len(changed[n].Solids()),'BRep valid':True,'Volume mm3':round(changed[n].Volume(),2)})
 path=p/'stl'/f'{int(row["ID"]):03d}_{n}_{g}_{c}.stl'
 cq.exporters.export(changed[n],str(path),tolerance=.32,angularTolerance=.13)
with (p/'parts_F.csv').open('w',encoding='utf-8-sig',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
print(len(rows),'parts',flush=True)
