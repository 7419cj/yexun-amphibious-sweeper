"""New exterior and internal product photographs of the revised vehicle."""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
# Reuse the project's existing procedural ground, water and fallen leaves.
recipe=next(base/'源程序/render.py' for base in (root.parents[1],root.parent) if (base/'源程序/render.py').is_file())
prefix=recipe.read_text().split('for name in args[1:]:')[0]
sys.argv=['blender','--','final']
ctx={'__file__':str(recipe)}
exec(compile(prefix,str(recipe),'exec'),ctx)
s=bpy.context.scene;cam=s.camera
def pose(loc,at,lens):
    cam.location=loc;cam.rotation_euler=(Vector(at)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.lens=lens
def photo(name,w,h):
    s.render.resolution_x=w;s.render.resolution_y=h;s.cycles.samples=14
    s.render.filepath=str(root/(name+'.jpg'));bpy.ops.render.render(write_still=True)
ctx['stage']('hero');pose((-4.85,-4.15,2.85),(-.04,0,.54),61)
s.view_settings.exposure=-.33
photo('导叶版步道作业',1430,850)
ctx['stage']('water');pose((4.9,-4.1,3.65),(.04,0,.75),63)
photo('导叶版水面作业',1430,850)
ctx['stage']('exploded')
# Internal assembly, separated in one camera frame without using linked children as anchors.
components=bpy.data.collections.new('功能模块分解');s.collection.children.link(components)
anchors={}
for o in list(s.objects):
    if o.type not in ('MESH','CURVE','FONT') or o.hide_render or o.name.startswith('STAGE '):continue
    n=o.name.removeprefix('Flow.');offset=None
    if n in ('M.Skin.nose','M.Skin.service','M.Skin.aft'):
        offset={'M.Skin.nose':(-.45,.29,.85),'M.Skin.service':(0,.31,1.02),'M.Skin.aft':(.48,.30,.87)}[n]
    elif n.startswith('internal_tank_'):
        offset=(.17,-.64 if n.endswith('-1') else .53,.08)
    elif n.startswith(('bin','gill_screen','inlet_float_weir','washthrough_floor','weir_','dual_bay_partition','screen_rest','return_screen')):
        offset=(.81,0,.28)
    elif o.get('paved_group'):
        offset=(0,0,0)
    elif n.startswith(('rail_','crossmember_','internal_','L.Wheel.','wheel_mount','L.Scan.','pickup_drum','roller_strip','incline_belt','belt_flight','conveyor_cheek','guarded_water_thruster')):
        offset=(0,0,0)
    elif n.startswith(('L.Top.','冠','环向','收发','通道挡','底座压','压盖紧固','颈部包','RoofSeat.','nav_','oak_','camera_foot_','cam_window_','cam_barrel_','gnss_')):
        offset=(0,.32,1.22)
    if offset is not None:
        ob=o.copy();m=o.matrix_world.copy();ob.parent=None;ob.animation_data_clear()
        components.objects.link(ob);m.translation+=Vector(offset);ob.matrix_world=m;ob.hide_render=False
        if n in ('bin','internal_tank_-1'):anchors[n]=ob
    o.hide_render=True
pose((-5.8,-6.45,4.25),(0,0,1.16),60)
s.render.resolution_x,s.render.resolution_y=1060,900
bpy.context.view_layer.update()
points={}
for k,o in anchors.items():
    p=sum((o.matrix_world@Vector(c) for c in o.bound_box),Vector())/8;q=world_to_camera_view(s,cam,p)
    points[k]=[round(q.x,6),round(1-q.y,6)]
(root/'导叶版分解标注.json').write_text(json.dumps(points,ensure_ascii=False,indent=2)+'\n')
photo('导叶版整机分解',1060,900)
