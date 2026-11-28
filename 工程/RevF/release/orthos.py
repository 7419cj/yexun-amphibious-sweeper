from pathlib import Path
import bpy as b,csv
from mathutils import Vector
p=Path(__file__).resolve().parent;sc=b.context.scene;cam=sc.camera
names={r['Part name'] for r in csv.DictReader((p/'parts_F.csv').open(encoding='utf-8-sig'))}
def shot(n,v,at,scale,w,h,alpha,sm):
 cam.location=Vector(at)+Vector(v);cam.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.film_transparent=alpha;sc.cycles.samples=sm;sc.render.filepath=str(p/(n+'.png'));b.ops.render.render(write_still=True)
def show(fn):
 for o in sc.objects:
  if o.type in ('FONT','MESH'):o.hide_render=not fn(o.name)
show(lambda n:n in names or n.startswith('Body mark'))
for n,v in [('side',(0,-5,0)),('front',(-5,0,0)),('top',(0,0,5))]:
 shot(n,v,(-.13,0,.645),2.69,780,780 if n=='top' else 445,True,12)
