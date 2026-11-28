import bpy as b
from mathutils import Vector
from pathlib import Path
p=Path(__file__).parent;sc=b.context.scene;cam=sc.camera
names={f.stem.split('_',1)[1].rsplit('_',2)[0] for f in (p/'stl').glob('*_bin_*.stl') if f.stem.rsplit('_',2)[1]=='bin'}
for ob in sc.objects:
 if ob.type in ('MESH','FONT'):ob.hide_render=ob.name not in names
b.data.objects['gill_screen_5mm'].location.z=.45
v=Vector((2.9,3.3,2.4));cam.location=Vector((.59,0,.73))+v;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.80
sc.render.film_transparent=True;sc.cycles.samples=22;sc.render.filepath=str(p/'bin.png');sc.render.resolution_x=920;sc.render.resolution_y=750;b.ops.render.render(write_still=True)
