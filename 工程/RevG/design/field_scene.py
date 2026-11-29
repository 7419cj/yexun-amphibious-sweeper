from pathlib import Path
import bpy as b
from mathutils import Vector
p=Path(__file__).resolve().parent;a=p.parent/'assets';s=b.context.scene;c=s.camera
for n in ['nav_lid_screw_597_-46','nav_lid_screw_597_46']:
 if n in b.data.objects:b.data.objects[n].location.z+=.003
def material(tag,col,m,rough):
 mat=b.data.materials.new(tag);mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Metallic'].default_value=m;bs.inputs['Roughness'].default_value=rough;return mat
specs={'Crown':((.15,.23,.24),.65,.33),'Optics':((.018,.04,.052),.32,.12),'Throat':((.46,.50,.50),.72,.32),'Drive':((.09,.12,.13),.47,.4)}
for n,(col,m,r) in specs.items():
 b.ops.wm.stl_import(filepath=str(p/(n+'_view.stl')),global_scale=.001);o=b.context.selected_objects[0];o.name='G10_'+n;o.data.materials.append(material(n,col,m,r))
def shot(n,at,v,sc,w,h,samples):
 c.location=Vector(at)+Vector(v);c.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=sc
 s.render.resolution_x=w;s.render.resolution_y=h;s.cycles.samples=samples;s.render.filepath=str(a/(n+'.png'));b.ops.render.render(write_still=True)
v=(-3.3,-4.5,2.7);at=(-.11,0,.52)
b.context.preferences.filepaths.save_version=0; b.ops.wm.save_as_mainfile(filepath=str(p/'Yexun_G10.blend'),compress=True)
shot('shell',at,v,3.63,1870,1250,15)
for n,orient in [('side',(0,-5,0)),('front',(-5,0,0))]:shot(n,(-.13,0,.67),orient,2.68,780,445,8)
for o in s.objects:
 if o.name.startswith(('continuous_body_skin','panel_landing','flush_service','deck_fastener','bonnet','bow_','outer_body','Body mark','front_cowl','rear_service_cover','floating_front_deck','vehicle_fixed_bin_cover','deck_mount','deck_standoff')):o.hide_render=True
shot('reveal',at,v,3.63,1870,1250,14)
def show(fun):
 for o in s.objects:
  if o.type in ('MESH','FONT'):o.hide_render=not fun(o.name)
show(lambda n:n.startswith(('G10_Crown','G10_Optics')))
shot('crown',(.645,0,1.317),(-2,-3,2.4),.225,780,550,12)
show(lambda n:n.startswith(('G10_Throat','G10_Drive','pickup_drum','roller_strip')))
shot('jaw',(-.7,0,.243),(-3.5,-1.9,2),.89,920,620,12)
