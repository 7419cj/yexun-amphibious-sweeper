"""Probe A2 bracket footprints on the underlying A0 Blender assembly.

blender -b <assembly.blend> -P check_root_seat.py -- <1 or 0.1>
"""
import json
import sys
from itertools import product
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


def probe(scene, scale, x, side):
    x0, y0, z0 = (v*scale/1000 for v in (x, 749*side, 734))
    width = (70 if scale == 1 else 60)*scale/1000
    depth = 22*scale/1000
    offsets = [(a, b) for a,b in product((-.48,0,.48), repeat=2) if (a,b)!=(0,0)]
    samples = [[] for _ in offsets]
    depsgraph = bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or any("M09" in c.name for c in obj.users_collection):
            continue
        corners = [obj.matrix_world @ Vector(p) for p in obj.bound_box]
        lo,hi = [[fn(p[k] for p in corners) for k in range(3)] for fn in (min,max)]
        if any((lo[0]>x0+width/2, hi[0]<x0-width/2, lo[1]>y0+depth/2, hi[1]<y0-depth/2,
                lo[2]>z0+.0001*scale, hi[2]<z0-.35*scale)):
            continue
        evaluated = obj.evaluated_get(depsgraph)
        mesh = evaluated.to_mesh()
        try:
            if not mesh.polygons:
                continue
            tree = BVHTree.FromPolygons([evaluated.matrix_world @ v.co for v in mesh.vertices],
                                        [p.vertices[:] for p in mesh.polygons])
            for i,(u,v) in enumerate(offsets):
                origin = Vector((x0+u*width,y0+v*depth,z0+.0001*scale))
                hit,_,_,_ = tree.ray_cast(origin,Vector((0,0,-1)),.35*scale)
                if hit is not None:
                    samples[i].append(((z0-hit[2])*1000, obj.name))
        finally:
            evaluated.to_mesh_clear()
    results = []
    for offset,candidates in zip(offsets,samples):
        entry = {"脚壁采样点相对中心XY_mm":[round(1000*x,3) for x in (offset[0]*width,offset[1]*depth)]}
        if candidates:
            gap,name = min(candidates)
            entry.update({"首个下方表面":name, "竖直间隙_mm":round(gap,5)})
        results.append(entry)
    return results


scale = float(sys.argv[sys.argv.index("--")+1])
assert scale in (1,.1)
record = {"输入装配":Path(bpy.data.filepath).name,"比例":scale,
          "四支架底面八点射线":{f"X{x*scale:g}_侧{side}":probe(bpy.context.scene,scale,x,side)
                                for x,side in product((-390,550),(-1,1))}}
name = "全尺寸" if scale == 1 else "模型"
Path(__file__).with_name(f"支架落座_{name}.json").write_text(json.dumps(record,ensure_ascii=False,indent=2)+"\n")
