from pathlib import Path
import bpy
from mathutils import Vector
s=bpy.context.scene;c=s.camera;v=Vector((-3.3,-4.4,2.85))
c.location=v+Vector((-.1,0,.56));c.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();c.data.ortho_scale=3.84
s.cycles.samples=11;s.render.resolution_x=960;s.render.resolution_y=600;s.render.filepath=str(Path(__file__).parent/'oldshot.png')
bpy.ops.render.render(write_still=True)
