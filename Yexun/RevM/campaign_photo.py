"""Photograph the assembled multi-surface vehicle on transparent film for the A3 cover."""
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
scene=bpy.context.scene
for obj in scene.objects:
    if obj.name.startswith('STAGE '):
        obj.hide_render=True
cam=scene.camera
cam.location=(-4.9,-5.6,3.15)
cam.rotation_euler=(Vector((-.04,0,.58))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=71
scene.view_settings.exposure=-.74
scene.render.film_transparent=True
scene.render.resolution_x,scene.render.resolution_y=1850,1320
scene.render.resolution_percentage=100
scene.render.engine='CYCLES';scene.cycles.samples=40;scene.cycles.use_denoising=False
scene.render.image_settings.file_format='PNG';scene.render.image_settings.color_mode='RGBA'
scene.render.filepath=str(root/'多地表整机主视觉.png')
bpy.ops.render.render(write_still=True)
