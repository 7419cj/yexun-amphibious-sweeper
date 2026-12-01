"""Blender 4.3.2: open the RevM cleaning assembly and run with -P build.py."""
import bpy
import csv
from pathlib import Path
from math import asin, cos, sin, sqrt
from mathutils import Vector, Matrix

OUT = Path(__file__).resolve().parent
R, BASE, H, LENGTH = .155, .946, .030, 2.60
FRONT = -.282
STROKE = .040
scene = bpy.context.scene
graph = bpy.context.evaluated_depsgraph_get()
bench = bpy.data.scenes.new("叶巡 · 30 mm 路坎")
collection = bench.collection

def empty(name, parent=None):
    obj = bpy.data.objects.new(name, None)
    collection.objects.link(obj)
    obj.parent = parent
    obj.empty_display_size = .06
    return obj

pose = empty("车架姿态 · 前轮轴心")
body = empty("四轮同步抬升 · 车身", pose)
bounds = []
def box(name, center, dims, parent, color):
    mesh = bpy.data.meshes.new(name)
    corners = [(x/2,y/2,z/2) for z in (-dims[2],dims[2])
               for y in (-dims[1],dims[1]) for x in (-dims[0],dims[0])]
    mesh.from_pydata(corners, [], [(0,2,3,1),(4,5,7,6),(0,1,5,4),(2,6,7,3),(0,4,6,2),(1,3,7,5)])
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    obj.parent = parent
    obj.location = center
    obj.color = (*color,1)
    return obj

offset = Matrix.Translation((-FRONT,0,-R))
arms = []
for src in list(scene.objects):
    if src.type not in {'MESH','CURVE','FONT'} or src.hide_render or src.name.startswith('STAGE'):
        continue
    ev = src.evaluated_get(graph)
    if src.name.endswith('fixed_drop_arm'):
        pts = [ev.matrix_world @ Vector(v) for v in ev.bound_box]
        arms.append(((max(v.x for v in pts)+min(v.x for v in pts))/2,
                     (max(v.y for v in pts)+min(v.y for v in pts))/2))
        continue
    mesh = bpy.data.meshes.new_from_object(ev, depsgraph=graph)
    obj = bpy.data.objects.new(src.name+" · 越坎",mesh)
    collection.objects.link(obj)
    name = src.name
    # Move the rear riser inboard and shorten the matching outrigger tip.
    # These original mesh vertices are expressed in vehicle coordinates.
    if name.startswith(('rear_wheel_mount_riser','rear_wheel_outrigger')):
        for vertex in mesh.vertices:
            y = vertex.co.y
            delta = .032 if 'riser' in name else .032*min(1,max(0,(abs(y)-.34)/.085))
            vertex.co.y -= delta if y>0 else -delta
    wheel = name.startswith(('L.Wheel.','M.Wheel.','M.CAD.wheel_')) and not any(
        part in name for part in ('fixed_mount_adapter','mount_bridge','mount_bolt'))
    obj.parent = pose if wheel else body
    obj.matrix_basis = offset @ ev.matrix_world
    obj.color = src.active_material.diffuse_color if src.active_material else src.color
    if not wheel:
        points = [obj.matrix_basis @ Vector(v) for v in ev.bound_box]
        bounds.append((name,min(v.x for v in points),max(v.x for v in points),min(v.z for v in points)))

assert len(arms)==4, arms
# Replace each rigid arm with a telescoping rectangular guide and lower slider.
for i,(x,y) in enumerate(arms,1):
    x -= FRONT
    for dx in (-.039,.039):
        box(f"{i} 导轨侧壁",(x+dx,y,.30-R),(.008,.030,.100),body,(.22,.31,.36))
    for dy in (-.012,.012):
        box(f"{i} 导轨面板",(x,y+dy,.30-R),(.070,.006,.100),body,(.22,.31,.36))
    box(f"{i} 滑臂",(x,y,.251-R),(.068,.016,.118),pose,(.82,.40,.09))
    # Actuator beside guide: fixed barrel and moving rod share centerline.
    box(f"{i} 缸座连接耳",(x+.049,y,.344-R),(.035,.025,.014),body,(.22,.31,.36))
    for side in (-1,1):
        box(f"{i} 执行器缸侧",(x+.057+side*.009,y,.295-R),(.004,.022,.096),body,(.28,.33,.35))
        box(f"{i} 执行器缸面",(x+.057,y+side*.009,.295-R),(.014,.004,.096),body,(.28,.33,.35))
    box(f"{i} 活塞杆",(x+.057,y,.255-R),(.010,.010,.108),pose,(.74,.76,.75))
    box(f"{i} 杆端横耳",(x+.027,y,.203-R),(.068,.018,.010),pose,(.82,.40,.09))

box("试验台 · 30 mm",(-LENGTH/2,0,H/2),(LENGTH,2.15,H),None,(.69,.53,.30))
box("试验道",(-1.25,0,-.035),(8,2.25,.07),None,(.28,.32,.34))

def axle_z(x):
    distance = max(x, -LENGTH-x, 0)
    return max(R,H+sqrt(max(0,R*R-distance*distance)))

def posture(front_x):
    z = axle_z(front_x)
    angle = 0.
    for _ in range(12):
        rear_x = front_x + BASE*cos(angle)
        angle = asin((z-axle_z(rear_x))/BASE)
    return z, angle

# 50 mm/s at 25 fps, sampled every 2 mm. Four seconds per 40 mm stroke.
phases = [(1,1.25,0),(101,1.25,STROKE),(2876,-4.30,STROKE),(2976,-4.30,0)]
for frame,x,lift in phases:
    body.location.z=lift
    body.keyframe_insert(data_path="location",frame=frame)
with (OUT/"净空.csv").open("w",newline="") as stream:
    writer=csv.writer(stream)
    writer.writerow(["frame","front_x_m","pitch_deg","part","conservative_gap_mm"])
    for frame in range(101,2877):
        x = 1.25-(frame-101)*.002
        z,a = posture(x)
        pose.location=(x,0,z)
        pose.rotation_euler.y=a
        pose.keyframe_insert(data_path="location",frame=frame)
        pose.keyframe_insert(data_path="rotation_euler",frame=frame)
        # Tilted bounding boxes: conservatively use the higher terrain everywhere
        # if any part of the box could overlap the platform.
        if frame==101 or frame%5==0 or frame==2876:
            for name,lo,hi,bottom in bounds:
                if not any(k in name for k in ("顺行低唇","weir_side_float","吸口侧板")):
                    continue
                low = z+(bottom+STROKE)*cos(a)-max(lo*sin(a),hi*sin(a))
                # 0.1 m is conservative for these objects' pitch-induced x shift.
                top = H if x+hi+.1>=-LENGTH and x+lo-.1<=0 else 0
                writer.writerow([frame,round(x,4),round(a*57.29578,4),name,round((low-top)*1000,3)])
for obj in (pose,body):
    for curve in obj.animation_data.action.fcurves:
        for point in curve.keyframe_points:
            point.interpolation='LINEAR'
bench.render.fps=25
bench.frame_end=2976
for frame,label in [(1,'停扫'),(101,'抬升到位 · 直行'),(726,'前轮上台'),(1199,'后轮上台'),(2026,'前轮下台'),(2499,'后轮下台'),(2876,'停车落架'),(2976,'恢复清扫位')]:
    bench.timeline_markers.new(label,frame=frame)
bench.frame_set(726)
bpy.context.window.scene=bench
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.region_3d.view_location=(.1,0,.35)
            space.region_3d.view_distance=3.7
            space.region_3d.view_rotation=Vector((1,2,-.8)).to_track_quat('-Z','Y')
            space.shading.color_type='OBJECT'
            space.overlay.show_extras=False
# Geometry has been evaluated into local meshes; keep material display colors.
for obj in bench.objects:
    if obj.type=='MESH':
        obj.data.materials.clear()
bpy.data.scenes.remove(scene)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'叶巡_越坎试验.blend'),compress=True)
