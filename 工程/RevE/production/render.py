"""Run with the preceding material scene as input. Exchange revised solids at assembly coordinates."""
from pathlib import Path
import bpy as b,struct,math
from mathutils import Vector
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
sc.render.threads_mode='FIXED';sc.render.threads=5;sc.cycles.samples=15
mats={c:b.data.objects[n].data.materials[0] for c,n in [('52605c','rear_service_cover'),('37494b','front_cowl'),('aeb8b6','float_crossarm_1_550'),('27343a','wheel_screw_0_-1-1825')] if n in b.data.objects}
mats['27343a']=b.data.objects['vision_island'].data.materials[0]
for name in list(b.data.objects.keys()):
 if (name.startswith(('chassis_shelf','welded_upright','float_crossarm','hull_load_spreader')) and name.endswith('_-440')) or (name.startswith('transverse_bulkhead_') and name.endswith('-435')):
  b.data.objects.remove(b.data.objects[name],do_unlink=True)
for f in sorted((p/'stl').glob('*.stl')):
 idx,n=f.stem.split('_',1);name,group,c=n.rsplit('_',2)
 old=b.data.objects.get(name)
 if old:b.data.objects.remove(old,do_unlink=True)
 raw=f.read_bytes();coords=[];faces=[];look={}
 for q in struct.iter_unpack('<12fH',raw[84:]):
  face=[]
  for j in (3,6,9):
   pt=tuple(round(t*.001,7) for t in q[j:j+3])
   if pt not in look:look[pt]=len(coords);coords.append(pt)
   face.append(look[pt])
  faces.append(face)
 mesh=b.data.meshes.new(name);mesh.from_pydata(coords,[],faces);mesh.update();mesh.set_sharp_from_angle(angle=.54)
 for q in mesh.polygons:q.use_smooth=True
 ob=b.data.objects.new(name,mesh);sc.collection.objects.link(ob);ob.data.materials.append(mats[c])
def shot(n,v,focus,scale,w,h,alpha,samples):
 cam.location=Vector(v)+Vector(focus);cam.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.film_transparent=alpha;sc.cycles.samples=samples
 sc.render.filepath=str(p/(n+'.png'));b.ops.render.render(write_still=True)
def show(pred):
 for o in sc.objects:
  if o.type in ('MESH','FONT'):o.hide_render=not pred(o.name)
def allparts(n):return n not in ('illustration / lower shell','Studio floor')
shot('hero',(-3.3,-4.4,2.85),(-.10,0,.56),3.84,1536,960,False,23)
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(p/'Yexun_E.blend'),compress=True)
show(lambda n:n.startswith(('float_crossarm_-1','welded_upright_-1','hull_load_spreader_-1','gusset_-1','side_tie_-1','chassis_shelf_-1','aft_open_frame_-1','transverse_bulkhead_-1','lower_rear_rail-1','rear_rail_drop-1')) or n=='rail_0')
shot('frame',(3.5,-2.3,1.5),(.03,-.68,.53),2.1,1150,660,True,14)
show(lambda n:n.startswith(('float_crossarm','welded_upright','hull_load_spreader','gusset','chassis_shelf')) and '_-1_-390' in n)
shot('joint',(-2.1,-1.3,-.8),(-.390,-.565,.56),.64,780,690,True,14)
show(allparts)
for name,vec in [('side',(0,-5,0)),('front',(-5,0,0)),('top',(0,0,5))]:
 shot(name,vec,(-.135,0,.644),2.78,760,760 if name=='top' else 445,True,7)
