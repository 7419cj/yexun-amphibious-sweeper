"""Editorial views of the released station at real frames, including the actual coupling."""
import json, math
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
s=bpy.context.scene;cam=s.camera
def pose(p,target,lens):
    cam.location=p
    cam.rotation_euler=(Vector(target)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=lens
def shoot(name,w,h,alpha=False):
    s.render.image_settings.file_format='PNG' if alpha else 'JPEG'
    s.render.image_settings.color_mode='RGBA' if alpha else 'RGB'
    s.render.film_transparent=alpha;s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(root/name);bpy.ops.render.render(write_still=True)
def role(r,parent=None):
    return next(o for o in s.objects if o.get('exchange_role')==r and (parent is None or o.parent==parent))
def center(o):
    return sum((o.matrix_world@Vector(p) for p in o.bound_box),Vector())/8
def project(o):
    p=world_to_camera_view(s,cam,center(o))
    return [round(p.x,5),round(1-p.y,5)]
s.cycles.samples=16;s.view_settings.exposure=-.40
for col in s.collection.children:
    if col.name.startswith(('03 /','04 /','01 /')):col.hide_render=True
for o in s.objects:
    if o.name.startswith(('站外铺面','地面引导漆','站端','发射端','Ceiling work light')):o.hide_render=True
s.frame_set(110)
pose((4.18,-3.07,2.49),(1.61,-.035,.33),48)
shoot('双工位换仓台主视觉.png',1500,1000,True)
s.frame_set(79)
stud=next(o for o in s.objects['满仓 A / 水平轨迹'].children if o.name.startswith('bin_pull_stud-1'))
p=center(stud)
pose(p+Vector((.27,-.28,.11)),p+Vector((.027,0,-.009)),66)
shoot('抱爪与牵引销.jpg',1050,720)
jaw=next(o for o in s.objects if o.get('exchange_role')=='jaw' and o['station']=='A' and o['side']==-1 and o['upper']==1)
coords={'牵引销':project(stud),'上抱爪':project(jaw)}
(root/'换仓特写标注.json').write_text(json.dumps(coords,ensure_ascii=False,indent=2)+'\n')
