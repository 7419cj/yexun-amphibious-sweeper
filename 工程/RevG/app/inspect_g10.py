from pathlib import Path
import json,math
import cadquery as cq
p=Path(__file__).resolve().parents[1]/'design';a=cq.Assembly.load(str(p/'Machine_G10.step'))
o={n.rsplit('/',1)[-1]:q.obj for n,q in a.objects.items() if isinstance(q.obj,cq.Shape)}
bb={n:s.BoundingBox() for n,s in o.items()};dims=[round(max(getattr(b,k+'max') for b in bb.values())-min(getattr(b,k+'min') for b in bb.values()),2) for k in 'xyz']
def ray(n,pos,vec):
 length=250 if n=='down' else 1500
 line=cq.Solid.makeCylinder(.7,length,pos,vec);b=line.BoundingBox();hits=[]
 for m,a in bb.items():
  if all(getattr(a,k+'max')>getattr(b,k+'min') and getattr(b,k+'max')>getattr(a,k+'min') for k in 'xyz'):
   if line.intersect(o[m]).Volume()>.05:hits.append(m)
 return hits
angles=[180,-135,-90,-45,0,45,90,135];names=['front','front_left','left','rear_left','rear','rear_right','right','front_right']
rays={}
for n,de in zip(names,angles):
 v=(math.cos(math.radians(de)),math.sin(math.radians(de)),0)
 rays[n]=ray(n,(646+73*v[0],73*v[1],1323),v)
rays['up']=ray('up',(646,0,1354),(0,0,1));rays['down']=ray('down',(-1205,770,254.5),(0,0,-1))
res={'named_parts':len(o),'dimensions_mm':dims,'axis_ray_intersections':rays}
(p/'assembly_review.json').write_text(json.dumps(res,indent=2));print(res)
