import bpy as b
from pathlib import Path
from mathutils import Vector
p=Path(__file__).resolve().parent;a=p.parent/'assets';sc=b.context.scene;cam=sc.camera
o=b.data.objects['oak_pro_poe'];o.location.x+=.00015
glass=b.data.materials.new('Camera optical cover — smoke');glass.use_nodes=True
bs=glass.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.028,.065,.087,1);bs.inputs['Transmission Weight'].default_value=.68;bs.inputs['Roughness'].default_value=.085;bs.inputs['IOR'].default_value=1.48
o.data.materials.append(glass)
for poly in o.data.polygons:
 co=o.matrix_world@poly.center
 if .337<co.x<.3400 and abs(co.y)<.048 and 1.280<co.z<1.308:poly.material_index=1
b.context.preferences.filepaths.save_version=0;b.ops.wm.save_as_mainfile(filepath=str(p/'Yexun_G.blend'),compress=True)
def shot(n,at,v,scale,X,Y):
 cam.location=Vector(at)+Vector(v);cam.rotation_euler=(-Vector(v)).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale
 sc.render.resolution_x=X;sc.render.resolution_y=Y;sc.render.filepath=str(a/(n+'.png'));b.ops.render.render(write_still=True)
sc.cycles.samples=12
for n,v in [('side',(0,-5,0)),('front',(-5,0,0))]:shot(n,(-.13,0,.65),2.68,780,445,v) if False else shot(n,(-.13,0,.65),v,2.68,780,445)
for q in sc.objects:
 if q.type in ('MESH','FONT'):q.hide_render=not q.name.startswith(('oak_','roof_screw','camera_foot'))
shot('camera',(.399,0,1.285),(-2,-2.1,1.15),.174,900,620)
