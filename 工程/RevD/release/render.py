"""Blender 4.3: all engineering objects read from the STL export of the same CAD solids."""
from pathlib import Path
import bpy as b, math, os, struct
from mathutils import Vector
p=Path(__file__).parent
b.ops.wm.read_factory_settings(use_empty=True);sc=b.context.scene
sc.render.engine='CYCLES';sc.cycles.samples=36;sc.cycles.use_denoising=False
sc.render.threads_mode='FIXED';sc.render.threads=12;sc.render.resolution_percentage=100
sc.world=b.data.worlds.new('Studio');sc.world.use_nodes=True
nodes=sc.world.node_tree.nodes;links=sc.world.node_tree.links
env=nodes.new('ShaderNodeTexEnvironment');env.image=b.data.images.load('/usr/share/blender/datafiles/studiolights/world/studio.exr')
links.new(env.outputs['Color'],nodes.get('Background').inputs[0]);nodes.get('Background').inputs[1].default_value=.34
sc.view_settings.view_transform='AgX'
def color(c):return tuple(((int(c[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))
def material(name,c,metal=0,rough=.4,grain=False):
 m=b.data.materials.new(name);m.use_nodes=True;n=m.node_tree.nodes;links=m.node_tree.links;bs=n['Principled BSDF']
 m.diffuse_color=(*color(c),1);bs.inputs['Base Color'].default_value=m.diffuse_color;bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 if grain:
  tc=n.new('ShaderNodeTexCoord');mul=n.new('ShaderNodeVectorMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=(7,500,1400)
  noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3.;noise.inputs['Detail'].default_value=2.5
  links.new(tc.outputs['Object'],mul.inputs[0]);links.new(mul.outputs[0],noise.inputs['Vector'])
  bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.115;bump.inputs['Distance'].default_value=.00009;links.new(noise.outputs['Fac'],bump.inputs['Height']);links.new(bump.outputs[0],bs.inputs['Normal'])
  bs.inputs['Anisotropic'].default_value=.35
 return m
def mesh(n,f,mat):
 data=f.read_bytes();verts=[];faces=[];idx={}
 for vx in struct.iter_unpack('<12fH',data[84:]):
  tri=[]
  for i in (3,6,9):
   pt=tuple(round(x*.001,7) for x in vx[i:i+3])
   if pt not in idx:idx[pt]=len(verts);verts.append(pt)
   tri.append(idx[pt])
  faces.append(tri)
 me=b.data.meshes.new(n);me.from_pydata(verts,[],faces);me.update()
 # Smooth tessellated curved faces; mark physical edges sharp.
 me.set_sharp_from_angle(angle=math.radians(33))
 for face in me.polygons:face.use_smooth=True
 ob=b.data.objects.new(n,me);sc.collection.objects.link(ob);ob.data.materials.append(mat)
 return ob
mats={};objs={}
def factory(code):
 if code not in mats:
  spec={'829995':('Satin mineral green aluminium','77978d',.65,.29,True),'aeb8b6':('Brushed metal fittings','b4bbb9',.83,.27,True),
  '37494b':('Graphite enamel','304342',.55,.26,True),'52605c':('Graphite service cover','465954',.53,.28,True),'202629':('EPDM and tyre rubber','202524',0,.67,False),'4b5957':('Wheel face','52605b',.7,.28,True),'27343a':('Dark anodised fittings','333d3e',.42,.36,False),'efa950':('Amber markers','dba250',.35,.32,False)}
  mats[code]=material(*(spec.get(code,(code,code,.22,.36,False))))
 return mats[code]
for f in sorted((p/'stl').glob('*.stl')):
 idx,n=f.stem.split('_',1);name,group,code=n.rsplit('_',2)
 objs[name]=mesh(name,f,factory(code))
parts=list(objs)
section=mesh('illustration / lower shell',p/'pontoon_section.stl',factory('829995'));section.hide_render=True
def decal(name,txt,loc,size,spc):
 b.ops.object.text_add(location=loc,rotation=(math.pi/2,0,0));o=b.context.object;o.name=name;o.data.body=txt;o.data.size=size;o.data.space_character=spc
 o.data.materials.append(material(name,'e9e1c9',.08,.4));return o
typ=[decal('Float ID','Y E X U N',(-.68,-1.2084,.679),.11,1.1),decal('Service wordmark','AMPHIBIOUS   /   SURFACE CARE',(-.675,-1.2085,.646),.023,1.1)]
b.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001));floor=b.context.object;floor.name='Studio floor';floor.data.materials.append(material('Warm grey seamless','d0cbbb',0,.61))
def light(name,pos,focus,energy,sx,sy):
 b.ops.object.light_add(type='AREA',location=pos);o=b.context.object;o.name=name;o.data.energy=energy;o.data.shape='RECTANGLE';o.data.size=sx;o.data.size_y=sy;o.rotation_euler=(Vector(focus)-o.location).to_track_quat('-Z','Y').to_euler()
light('Broad left softbox',(-3,-4.5,5),(0,0,.5),625,4.6,2.8)
light('Deck strip',(1,2.8,4.6),(0,0,.7),790,4.8,1.5)
light('Rim behind',(3.2,-.2,2.4),(0,0,.8),360,1.4,2.5)
b.ops.object.camera_add();cam=b.context.object;sc.camera=cam;cam.data.type='ORTHO';cam.data.clip_start=.005
def pick(names,ground=False,branding=False):
 for n,o in objs.items():o.hide_render=n not in names;o.location=(0,0,0)
 for a in typ:a.hide_render=not branding
 section.hide_render=True;floor.hide_render=not ground
def snap(name,vec,focus,scale,w,h,alpha=True):
 cam.location=Vector(focus)+Vector(vec);cam.rotation_euler=(-Vector(vec)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 sc.render.resolution_x=w;sc.render.resolution_y=h;sc.render.film_transparent=alpha;sc.render.filepath=str(p/(name+'.png'))
 b.ops.render.render(write_still=True)
def run(name):return name in os.environ.get('VIEWS','hero,reverse,cut,nav,float,hatch,bin,power,side,front,top,dock').split(',')
if run('hero'):
 pick(parts,True,True);snap('hero',(-3.6,-4.45,2.45),(-.11,0,.58),3.72,1770,1100,False)
 # Pack the studio environment so the material scene opens offline.
 b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=str(p/'Yexun_Studio.blend'),compress=True)
if run('reverse'):
 pick(parts,True,False);snap('reverse',(3.6,4.5,2.65),(-.12,0,.55),3.85,1450,900,False)
if run('cut'):
 omit=('formed_float','perimeter_epdm','service_screw','hatch_','sensor_lead','outboard_sonar','sensor_gland','transverse_bulkhead','leak_probe','cowl','rear_service_cover','amber_lower','scanner','nav_','cam_barrel','cam_window','board_standoff','board_screw','gnss','stop_bezel','emergency_stop','rear_pull_handle','front_lamp','lid_grip','vehicle_fixed_bin_cover','brush_cap','floating_front_deck','segmented_rubber_bumper','deck_amber','guard_visibility')
 pick([n for n in parts if not any(s in n for s in omit)])
 snap('cut',(-3.3,-4,2.7),(-.07,0,.54),2.87,1050,680)
if run('nav'):
 names=[n for n in parts if n.startswith(('nav_','cam_barrel','cam_window','board_stand','board_screw','gnss')) and not n.startswith('nav_mount')]
 pick(names)
 for n in names:
  if n.startswith('nav_lid_screw'):objs[n].location.z=.112
  if n in ['nav_cover','gnss_antenna','gnss_pigtail']:objs[n].location.z=.065
  if n=='nav_gasket':objs[n].location.z=.03
 snap('nav',(-.40,-.52,.34),(.520,0,1.276),.354,950,790)
if run('float'):
 sel=[n for n in parts if n.startswith(('transverse_bulkhead_-1','hatch_gasket_-1','hatch_lid_-1','service_screw_-1','sensor_','outboard_sonar','leak_probe_-1','float_crossarm_-1','hull_load_spreader_-1','welded_upright_-1','chassis_shelf_-1')) and not n.endswith('_1') or n in ('sensor_gland_-1','sensor_lead_-1')]
 sel=[n for n in sel if not n.startswith(('hatch','service_screw')) and not n.startswith(('sensor_gland_1','sensor_lead_1','outboard_sonar_bezel_1','outboard_sonar_seal_1','outboard_sonar_body_1','outboard_sonar_face_1'))]
 pick(sel);section.hide_render=False
 snap('float',(1.5,-4.9,2.2),(-.13,-.88,.53),2.56,1380,500)
if run('hatch'):
 nms=[n for n in parts if n.startswith(('hatch_lid_-1_-53','hatch_gasket_-1_-53','service_screw_-1_-53_'))];pick(nms)
 for n in nms:
  if n.startswith('service_screw'):objs[n].location.z=.065
  if n.startswith('hatch_lid'):objs[n].location.z=.033
 snap('hatch',(-.34,-.46,.42),(-.053,-.988,.887),.21,700,535)
if run('bin'):
 pick([f.stem.split('_',1)[1].rsplit('_',2)[0] for f in (p/'stl').glob('*_bin_*.stl') if f.stem.rsplit('_',2)[1]=='bin'])
 # Fitted lower grille seen through the serviced opening, side grille withdrawn vertically.
 objs['gill_screen_5mm'].location.z=.325
 snap('bin',(2.4,3.1,3.1),(.6,0,.67),1.52,990,720)
for n,v in [('side',(0,-5.,0)),('front',(-5.,0,0)),('top',(0,0,5.))]:
 if run(n):
  pick(parts)
  snap(n,v,(-.135,0,.64),2.62,1050,1050 if n=='top' else 550)

if run('power'):
 names=[n for n in parts if n.startswith('power_') and not n.startswith(('power_shelf','power_feed'))]
 pick(names)
 for n in names:
  if n.startswith('power_cover_screw'):objs[n].location.z=.143
  elif n=='power_cover':objs[n].location.z=.092
  elif n=='power_seal':objs[n].location.z=.043
 snap('power',(-.38,.75,.55),(-.026,.463,.750),.50,1100,790)
if run('dock'):
 for f in sorted((p/'dockstl').glob('*.stl')):
  n,code=f.stem.rsplit('_',1);objs['station/'+n]=mesh('station/'+n,f,factory(code))
 pick(list(objs),True,True);snap('dock',(3.0,-6.5,3.35),(.88,0,.54),5.4,1320,765,False)
 names=[n for n in objs if n.startswith('station/')]+[f.stem.split('_',1)[1].rsplit('_',2)[0] for f in (p/'stl').glob('*_bin_*.stl') if f.stem.rsplit('_',2)[1]=='bin']
 pick(names)
 for n in names:
  if not n.startswith('station/'):
   objs[n].data.materials.clear();objs[n].data.materials.append(factory('efa950'))
 def detail(n):snap(n,(.42,-5,1.60),(1.76,0,.64),3.78,730,365)
 detail('load')
 for n in names:
  if not n.startswith('station/'):objs[n].location.x+=1.05
 for n in ['station/pull_carriage-1','station/pull_carriage1','station/clearable_catch-1','station/clearable_catch1']:
  if n in objs:objs[n].location.x+=1.05
 b.context.view_layer.update();detail('pull')
 from mathutils import Matrix
 M=Matrix.Translation((1.962,0,.805))@Matrix.Rotation(math.radians(120),4,'Y')@Matrix.Translation((-1.962,0,-.805))
 for n in names:
  if not n.startswith('station/') or n.startswith(tuple('station/'+s for s in ['cradle_track','rotary_cheek','cradle_front_tie','cradle_back_tie','cradle_stud_seat'])):objs[n].matrix_world=M@objs[n].matrix_world
  if n.startswith(('station/pull_carriage','station/clearable_catch')):objs[n].location.x=0
 detail('dump')
