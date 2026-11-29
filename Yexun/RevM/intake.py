"""Render the intake path in place from the linked M.2 studio assembly."""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
prefixes=('pickup_drum','roller_strip','G10_Throat','incline_belt','belt_flight','conveyor_cheek','belt_pulley','belt_motor')
points=[]
for part in s.objects:
    if part.library:
        part.hide_render=not part.name.startswith(prefixes)
        if not part.hide_render:
            points.extend(part.matrix_world @ Vector(corner) for corner in part.bound_box)
if not points: raise ValueError('M.2 linked intake geometry is missing')
center=Vector([(min(p[i] for p in points)+max(p[i] for p in points))/2 for i in range(3)])
s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage=1100,570,100
cam=s.camera
cam.data.lens=70
view=Vector((-1.05,-2.0,1.10)).normalized()
cam.rotation_euler=(-view).to_track_quat('-Z','Y').to_euler()
distance=2.8
while True:
    cam.location=center+view*distance
    bpy.context.view_layer.update()
    xy=[world_to_camera_view(s,cam,p) for p in points]
    if all(.06<q.x<.94 and .04<q.y<.96 for q in xy):break
    distance+=.04
    if distance>12:raise ValueError('Intake view cannot be framed')
s.cycles.samples=28
s.render.image_settings.file_format='JPEG'
s.render.image_settings.quality=95
s.render.filepath=str(Path(__file__).resolve().parent/'进料机构.jpg')
bpy.ops.render.render(write_still=True)
