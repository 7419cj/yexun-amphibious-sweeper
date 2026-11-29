"""Differential triangle-surface check against retained, fixed vehicle components."""
from pathlib import Path
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
meshparts=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith('STAGE ')]
def bounds(o):
    corners=[o.matrix_world@Vector(k) for k in o.evaluated_get(dg).bound_box]
    return [(min(coords),max(coords)) for coords in zip(*corners)]
def intersects(a,b):
    return all(lo<=hi2 and lo2<=hi for (lo,hi),(lo2,hi2) in zip(a,b))
def evaluated_tree(o):
    e=o.evaluated_get(dg);m=e.to_mesh()
    try:return BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[f.vertices[:] for f in m.polygons])
    finally:e.to_mesh_clear()
bb=[bounds(o) for o in meshparts]
with bpy.data.libraries.load(str(root.parent/'Yexun_M2_Design.blend'),link=True) as (src,ref):
    ref.objects=['M.Skin.nose','M.Skin.aft']
added={};count={}
for name in ('M.Skin.nose','M.Skin.aft'):
    new=s.objects['Flow.'+name];old=bpy.data.objects[name]
    box=bounds(new);newtree=evaluated_tree(new)
    oldtree=BVHTree.FromPolygons([old.matrix_world@v.co for v in old.data.vertices],[f.vertices[:] for f in old.data.polygons])
    added[name]=[];count[name]=0
    for component,b in zip(meshparts,bb):
        if component.name.startswith(('Flow.','M2.')) or not intersects(box,b):continue
        count[name]+=1;tree=evaluated_tree(component)
        if newtree.overlap(tree) and not oldtree.overlap(tree):added[name].append(component.name)
result={'范围':'名义静止位置。比较新、旧前后外罩的三角面与保留部件相交的变化，排除同步改形的饰件和外罩，不含装配公差和动态扫掠。',
        '外罩近邻网格候选数':count,'新增相交部件':added,
        '整车可见网格外包络_mm':[round((max(b[i][1] for b in bb)-min(b[i][0] for b in bb))*1000,2) for i in range(3)]}
(root/'导叶版静态接口复核.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
assert not any(added.values()),added
