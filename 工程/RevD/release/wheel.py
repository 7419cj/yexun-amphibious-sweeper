import bpy,math
from mathutils import Vector
from pathlib import Path
p=Path(__file__).parent;sc=bpy.context.scene;cam=sc.camera
names=('rubber_tire_0_-1','traction_hub_0_-1','hub_cap_0_-1','steering_yoke_0_-1','wheel_face_0_-1','wheel_rim_mark_0_-1','wheel_screw_0_-1','yoke_bridge_0_-1','slewing_bearing_0_-1','steer_drive_rotary_feed_0_-1','wheel_mount_0_-1')
for ob in sc.objects:
 if ob.type in ('MESH','FONT'):ob.hide_render=not ob.name.startswith(names)
v=Vector((-.46,-.85,.38));cam.location=Vector((-.282,-.50,.210))+v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=.55
sc.cycles.samples=20;sc.render.film_transparent=True;sc.render.filepath=str(p/'wheel.png');sc.render.resolution_x=660;sc.render.resolution_y=660
bpy.ops.render.render(write_still=True)
