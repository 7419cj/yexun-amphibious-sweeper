"""Extract world-space part projections and route polylines from the currently open A1 .blend."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector
from mathutils.geometry import convex_hull_2d

scene = bpy.context.scene
is_model = scene.name.startswith('1:10')
objects = []
curves = []
for obj in scene.objects:
    group = obj.users_collection[0].name
    if obj.type == 'CURVE' and (group.startswith('M12 线束') or obj.name.startswith(('站口导向基准','A1 J01','J01'))):
        for spline in obj.data.splines:
            points = [obj.matrix_world @ p.co.xyz * 1000 for p in spline.points]
            if points:
                curves.append([obj.name, [[round(v,3) for v in p] for p in points]])
    if obj.type != 'MESH':
        continue
    category = None
    if obj.name.startswith(('F01-', 'M01-')):
        category = 'skin'
    elif obj.name.startswith(('rail_', 'rear_rail', 'crossmember_', 'float_crossarm_', 'hull_load_spreader_')):
        category = 'frame'
    elif obj.name.startswith(('L.Wheel.', 'wheel_')) and ('tire' in obj.name.lower() or 'tyre' in obj.name.lower() or 'hub' in obj.name.lower()):
        category = 'wheel'
    elif obj.name.startswith(('A1 跨肩', 'A1 气囊跨肩', 'A1 外侧落脚', '折叠盒外包络')):
        category = 'saddle'
    elif obj.name.startswith(('薄壁浮舱包络','A1 M02 开口浮舱壳')):
        category = 'float'
    elif obj.name.startswith(('托盘底板','可拆轮驱干盒套筒','电池电芯候选','MCU 与驱动板','5139本体包络')):
        category = 'cartridge'
    elif obj.name.startswith(('bin', 'receiver_roller_track')) and not obj.name.startswith(('bin_rim', 'bin_drain', 'bin_floor')):
        category = 'bin'
    if not category:
        continue
    vertices = [obj.matrix_world @ v.co * 1000 for v in obj.data.vertices]
    if not vertices: continue
    item = {'name':obj.name,'category':category}
    item['bounds'] = [[round(f(v[k] for v in vertices),3) for k in range(3)] for f in (min,max)]
    for key,axes in (('XY',(0,1)),('XZ',(0,2))):
        pts = sorted({tuple(round(v[a],2) for a in axes) for v in vertices})
        hull = convex_hull_2d([Vector(p) for p in pts])
        item[key] = [pts[k] for k in hull]
    objects.append(item)
path=Path(bpy.data.filepath)
record={'scene':scene.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'objects':objects,'curves':curves}
Path(sys.argv[-1]).write_text(json.dumps(record,ensure_ascii=False))
