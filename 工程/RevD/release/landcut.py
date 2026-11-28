import bpy
from mathutils import Vector
from pathlib import Path
p=Path(__file__).parent;sc=bpy.context.scene;cam=sc.camera
keep=('rail_','crossmember_','lower_rear_rail','rear_wheel_','rear_rail_drop','brush_arm_','brush_motor_','side_disk_','side_tuft_','rubber_tire_','traction_hub_','hub_cap_','steering_yoke_','wheel_face_','wheel_rim_mark_','wheel_screw_','yoke_bridge_','slewing_bearing_','steer_drive_','wheel_mount_','pickup_drum','roller_strip_','roller_gearmotor','roller_encoder','incline_belt','belt_flight_','conveyor_cheek_','belt_pulley_','belt_motor','battery_48','pack_','sealed_pack_enclosure','tray_','power_','bin','weir_','inlet_float_weir','dual_bay','washthrough','screen_','gill_screen','floor_nut','floor_fastener','side_grille','receiver_roller_track','draw_stud','return_screen','debris_feed','screened_return','slot_transition','straight_riser','swept_elbow','transfer_to_basket','pickup_adapter','centrifugal','blower_discharge')
for ob in sc.objects:
 if ob.type in ('MESH','FONT'):ob.hide_render=not ob.name.startswith(keep)
v=Vector((-3.3,-4,2.5));cam.location=Vector((-.1,0,.47))+v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=2.91
sc.cycles.samples=22;sc.render.film_transparent=True;sc.render.filepath=str(p/'cut.png');sc.render.resolution_x=1050;sc.render.resolution_y=680
bpy.ops.render.render(write_still=True)
