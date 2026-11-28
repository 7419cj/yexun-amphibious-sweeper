from pathlib import Path
import bpy as b
from mathutils import Vector
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
for ob in sc.objects:
 if ob.type not in ('MESH','FONT'):continue
 n=ob.name;ob.hide_render=not n.startswith('power_') or n.startswith(('power_shelf','power_feed'))
 if n.startswith('power_cover_screw'):ob.location.z=.143
 elif n=='power_cover':ob.location.z=.092
 elif n=='power_seal':ob.location.z=.043
v=Vector((-.38,.75,.55));cam.location=Vector((-.026,.463,.756))+v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.59
sc.cycles.samples=22;sc.render.film_transparent=True;sc.render.filepath=str(p/'power.png');sc.render.resolution_x=1080;sc.render.resolution_y=825
b.ops.render.render(write_still=True)
