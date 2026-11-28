from pathlib import Path
import bpy as b,math,struct,csv,os
from mathutils import Vector
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
refs={'37494b':'front_cowl','52605c':'rear_service_cover','aeb8b6':'float_crossarm_1_550','829995':'formed_float_shell_-1','27343a':'steering_yoke_0_-1-1','202629':'rubber_tire_0_-1','203d52':'camera_glass','526663':'brush_motor_0','efa950':'bin_rim','39474a':'bin'}
materials={c:b.data.objects[n].data.materials[0] for c,n in refs.items() if n in b.data.objects}
def material(c):
 if c in materials:return materials[c]
 m=b.data.materials.new('Material '+c);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*(int(c[i:i+2],16)/255 for i in [0,2,4]),1);bs.inputs['Roughness'].default_value=.4;materials[c]=m;return m
names={r['Part name'] for r in csv.DictReader((p/'parts_F.csv').open(encoding='utf-8-sig'))}
for o in list(sc.objects):
 if o.type in ('MESH','FONT') and o.name not in names and o.name!='Studio floor':b.data.objects.remove(o,do_unlink=True)
for f in sorted((p/'stl').glob('*.stl')):
 ident,n=f.stem.split('_',1);name,g,c=n.rsplit('_',2);old=b.data.objects.get(name)
 if old:b.data.objects.remove(old,do_unlink=True)
 v=[];face=[];seen={}
 for tri in struct.iter_unpack('<12fH',f.read_bytes()[84:]):
  ids=[]
  for off in (3,6,9):
   vv=tuple(round(x*.001,7) for x in tri[off:off+3])
   if vv not in seen:seen[vv]=len(v);v.append(vv)
   ids.append(seen[vv])
  face.append(ids)
 me=b.data.meshes.new(name);me.from_pydata(v,[],face);me.update();me.set_sharp_from_angle(angle=.59)
 for fce in me.polygons:fce.use_smooth=True
 o=b.data.objects.new(name,me);sc.collection.objects.link(o);o.data.materials.append(material(c))
for txt,x,z,size in [('Y E X U N',-.50,.65,.09),('AMPHIBIOUS   /   SURFACE CARE',-.496,.62,.020)]:
 b.ops.object.text_add(location=(x,-1.1304,z),rotation=(math.pi/2,0,0));o=b.context.object;o.name='Body mark '+txt;o.data.body=txt;o.data.size=size;o.data.materials.append(material('e9e4d5'))
def shot(n,v,at,scale,w,h,alpha,sm):
 cam.location=Vector(at)+Vector(v);cam.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.film_transparent=alpha;sc.cycles.samples=sm;sc.render.filepath=str(p/(n+'.png'));b.ops.render.render(write_still=True)
def show(fn):
 for o in sc.objects:
  if o.type in ('FONT','MESH'):o.hide_render=not fn(o.name)
if os.environ.get('PREVIEW'):
 shot('preview',(-3.5,-4.3,2.55),(-.115,0,.53),3.78,900,550,False,6)
else:
 shot('hero',(-3.5,-4.3,2.55),(-.115,0,.53),3.8,1536,960,False,28)
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(p/'Yexun_F.blend'),compress=True)
 pre=('internal_tank','cell_','sealed_cap','float_crossarm','welded_upright','gusset','side_tie','hull_load_spreader','chassis_shelf','rail_','lower_rear_rail','rear_rail_drop','bin','rubber_tire','steering_yoke','wheel_face','yoke_bridge','receiver_roller_track','incline_belt','belt_flight','conveyor_cheek','pickup_drum','roller_strip','side_disk','side_tuft','brush_motor','power_housing','power_cover','vehicle_fixed_bin_cover','pack_cover','guarded_water_thruster')
 show(lambda n:n.startswith(pre))
 shot('internal',(-3.5,-3.8,3.45),(-.08,0,.5),3.65,1040,740,True,13)
 show(lambda n:n.startswith(('internal_tank_-1','cell_','sealed_cap_bolt_-1','flush_service_panel_-1','deck_fastener_-1')) and not ('_1_' in n or n.endswith('_1')))
 for o in sc.objects:
  if o.name.startswith('flush_service_panel_-1'):o.location.z+=.22
  if o.name.startswith('deck_fastener_-1'):o.location.z+=.27
 shot('service',(2.4,-4.8,3.4),(-.04,-.925,.657),2.25,1070,650,True,14)
 for o in sc.objects:
  if o.name.startswith('flush_service_panel_-1'):o.location.z-=.22
  if o.name.startswith('deck_fastener_-1'):o.location.z-=.27
 show(lambda n:n in names or n.startswith('Body mark'))
 for n,v in [('side',(0,-5,0)),('front',(-5,0,0)),('top',(0,0,5))]:
  shot(n,v,(-.13,0,.645),2.69,780,780 if n=='top' else 445,True,8)
 rows=list(csv.DictReader((p/'parts_F.csv').open(encoding='utf-8-sig')))
 bins={row['Part name'] for row in rows if row['Visual group']=='bin'}
 show(lambda n:n in bins)
 b.data.objects['gill_screen_5mm'].location.z+=.45
 shot('bin',(2.9,3.3,2.4),(.59,0,.73),1.79,870,705,True,14)
 b.data.objects['gill_screen_5mm'].location.z=0
 # Reuse the established station and move this revision's bin along the same station axes.
 for f in sorted((Path('/workspace/RevC/dockstl')).glob('*.stl')):
  n,code=f.stem.rsplit('_',1)
  b.ops.wm.stl_import(filepath=str(f),global_scale=.001)
  obj=b.context.selected_objects[0];obj.name='Station/'+n;obj.data.materials.append(material(code))
 show(lambda n:n in bins or n.startswith('Station/'))
 for n in bins:
  o=b.data.objects[n];o.data.materials.clear();o.data.materials.append(material('efa950'))
 def station_stage(n):shot(n,(.42,-5,1.6),(1.76,0,.64),3.78,690,340,True,8)
 station_stage('load')
 for n in bins:b.data.objects[n].location.x+=1.05
 movers=[q for q in sc.objects if q.name.startswith(('Station/pull_carriage','Station/clearable_catch'))]
 for q in movers:q.location.x+=1.05
 b.context.view_layer.update();station_stage('pull')
 from mathutils import Matrix
 rot=Matrix.Translation((1.962,0,.805))@Matrix.Rotation(math.radians(120),4,'Y')@Matrix.Translation((-1.962,0,-.805))
 for obj in sc.objects:
  if obj.name in bins or obj.name.startswith(tuple('Station/'+s for s in ('cradle_track','rotary_cheek','cradle_front_tie','cradle_back_tie','cradle_stud_seat'))):obj.matrix_world=rot@obj.matrix_world
 for q in movers:q.location.x=0
 station_stage('dump')
