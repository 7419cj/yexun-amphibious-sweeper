import bpy as b
from mathutils import Vector
from pathlib import Path
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
for ob in sc.objects:
 if ob.type not in ('MESH','FONT'):continue
 n=ob.name;ob.hide_render=not n.startswith('power_') or n.startswith(('power_shelf','power_feed','power_cover','power_seal'))
v=Vector((.01,.04,1));cam.location=Vector((-.026,.463,.705))+v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.38
sc.cycles.samples=22;sc.render.film_transparent=True;sc.render.filepath=str(p/'power_open.png');sc.render.resolution_x=820;sc.render.resolution_y=465
b.ops.render.render(write_still=True)
