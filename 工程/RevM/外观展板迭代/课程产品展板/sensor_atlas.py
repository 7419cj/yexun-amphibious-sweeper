"""Orthographic product photograph and installed sensor locations in the same camera frame."""
from pathlib import Path
import json, math
import bpy
from mathutils import Vector, Quaternion
from bpy_extras.object_utils import world_to_camera_view

root=Path(__file__).resolve().parent
s=bpy.context.scene
for o in s.objects:
    if o.name.startswith('STAGE '):o.hide_render=True
cam=s.camera
cam.data.type='ORTHO';cam.data.ortho_scale=4.70
cam.location=(0,0,6);cam.rotation_euler=(0,0,0)
s.render.resolution_x=1250;s.render.resolution_y=805;s.render.resolution_percentage=100
s.view_settings.exposure=-.21
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.render.filepath=str(root/'十向测距俯视.png');s.cycles.samples=25;s.cycles.use_denoising=False
bpy.context.view_layer.update()
def project(p):
    v=world_to_camera_view(s,cam,p);return [round(v.x,6),round(1-v.y,6)]
def center(n):
    o=bpy.data.objects[n];return sum((o.matrix_world@Vector(k) for k in o.bound_box),Vector())/8
def direction_fan(pos,angle,width,length):
    return [project(pos)]+[project(pos+Vector((math.cos(a),math.sin(a),0))*length) for a in [angle+width*(2*j/18-1) for j in range(19)]]
data={'rings':[]}
for j in range(8):
    a=math.pi*j/4
    p=Vector((.646+.082*math.cos(a),.082*math.sin(a),1.324))
    data['rings'].append(direction_fan(p,a,math.atan(118/700),1.35))
data['stereo']=direction_fan(Vector((.338,0,1.299)),math.pi,math.atan(965/1150),1.9)
for label,n in [('左舷','L.Side.L.transducer'),('右舷','L.Side.R.transducer'),('顶部','L.Top.zenith_optical_window')]:
    data[label]=project(center(n))
data['底部']=project(Vector((-1.205,.770,.256)))
(root/'测距投影.json').write_text(json.dumps(data,ensure_ascii=False,indent=1)+'\n')
bpy.ops.render.render(write_still=True)
