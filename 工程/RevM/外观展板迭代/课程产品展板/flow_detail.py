"""Photograph the actual crown, bow and stern geometry with a common lens and light rig."""
from pathlib import Path
import bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
s=bpy.context.scene;cam=s.camera
def shot(name,target,view,width):
    target=Vector(target);unit=Vector(view).normalized()
    cam.data.lens=72;cam.location=target+unit*(width*72/36)
    cam.rotation_euler=(-unit).to_track_quat('-Z','Y').to_euler()
    s.render.filepath=str(root/(name+'.jpg'));bpy.ops.render.render(write_still=True)
s.render.engine='CYCLES';s.cycles.samples=28;s.cycles.use_denoising=False
s.render.resolution_x,s.render.resolution_y=1140,700;s.render.resolution_percentage=100
s.render.image_settings.file_format='JPEG';s.render.image_settings.quality=95;s.view_settings.exposure=-.46
shot('深色测距护罩',(.516,0,1.230),(-1.25,-3,.92),.55)
shot('前缘导叶曲面',(-.33,0,.45),(-3,-1.75,1.95),3.32)
shot('尾堰与收束肩面',(.52,.04,.6),(3,-1.0,1.25),2.9)
