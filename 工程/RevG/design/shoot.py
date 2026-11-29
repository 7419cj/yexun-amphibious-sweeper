from pathlib import Path
import bpy as b
from mathutils import Vector
p=Path(__file__).resolve().parents[1]/'assets'
s=b.context.scene;c=s.camera
s.render.film_transparent=True
v=Vector((-3.3,-4.5,2.7));c.location=Vector((-.11,0,.52))+v
c.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler(); c.data.ortho_scale=3.63
s.render.resolution_percentage=100;s.render.resolution_x=1870;s.render.resolution_y=1250;s.cycles.samples=26
for ob in s.objects:
 if ob.name=='Studio floor':ob.hide_render=True
for name,col,energy,loc in [('glacier',(.51,.79,1),175,(0,2,3)),('rim',(1,.50,.20),100,(1.9,-1.8,1.7))]:
 light=b.data.lights.new(name,'AREA');light.energy=energy;light.color=col;light.shape='RECTANGLE';light.size=3;light.size_y=.65
 ob=b.data.objects.new(name,light);s.collection.objects.link(ob);ob.location=loc;ob.rotation_euler=(-Vector(loc)).to_track_quat('-Z','Y').to_euler()
def shoot(n):
 s.render.filepath=str(p/(n+'.png'));b.ops.render.render(write_still=True)
d=p.parent/'design'
for n in ('nav_lid_screw_443_-46','nav_lid_screw_443_46'):
 ob=b.data.objects.get(n)
 if ob:ob.hide_render=True
accessories=[]
for f in sorted(d.glob('*.stl')):
 b.ops.wm.stl_import(filepath=str(f),global_scale=.001)
 ob=b.context.selected_objects[0];ob.name=f.stem;accessories.append(ob)
 mat=b.data.materials.new(f.stem);mat.use_nodes=True
 bs=mat.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(.063,.092,.11,1) if f.stem.startswith('oak_pro') else (.35,.40,.41,1)
 bs.inputs['Metallic'].default_value=.68;bs.inputs['Roughness'].default_value=.32;ob.data.materials.append(mat)
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(d/'Yexun_G.blend'),compress=True)
shoot('shell')
for o in s.objects:
 if o.name.startswith(('continuous_body_skin','panel_landing','flush_service','deck_fastener','bonnet','bow_','outer_body','Body mark','front_cowl','rear_service_cover','floating_front_deck','vehicle_fixed_bin_cover','deck_mount','deck_standoff')):o.hide_render=True
shoot('reveal')

for ob in s.objects:
 if ob.type in ('MESH','FONT'):ob.hide_render=ob not in accessories
at=Vector((.404,0,1.286));v=Vector((-2,-2.1,1.15));c.location=at+v;c.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=.185
s.render.resolution_x=900;s.render.resolution_y=620;s.cycles.samples=18;shoot('camera')
