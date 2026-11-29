"""Check the trial head against the visible vehicle at rest, with original slot removed."""
from pathlib import Path
import bpy,json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
s=bpy.context.scene
vehicle=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.name not in ('slot_transition','straight_riser')]
with bpy.data.libraries.load(str(root/'土面吹吸头.blend')) as (src,dst):
    dst.collections=[c for c in src.collections if c.startswith(('01 ','02 '))]
head=[]
for c in dst.collections:
    s.collection.children.link(c);head.extend(c.objects)

bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
def bounds(o):
    p=[o.matrix_world@Vector(v) for v in o.evaluated_get(dg).bound_box]
    return [(min(v[i] for v in p),max(v[i] for v in p)) for i in range(3)]
def touches(a,b):return all(min(av[1],bv[1])-max(av[0],bv[0])>=-.000001 for av,bv in zip(a,b))
def tree(o):
    e=o.evaluated_get(dg);m=e.to_mesh()
    try:return BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[f.vertices[:] for f in m.polygons])
    finally:e.to_mesh_clear()
vb=[(o,bounds(o)) for o in vehicle];hits=[]
for h in head:
    hb=bounds(h);ht=tree(h)
    for v,b in vb:
        if touches(hb,b) and ht.overlap(tree(v)):hits.append([h.name,v.name])
summary={'工况':'M.2 静止名义姿态，替换原侧吸渐变段及直管，含近侧盖板；仅检查三角面交叉，不含公差、扫掠、软管布线、密封及风量验证。','对比车上可见网格数':len(vb),'新增零件数':len(head),'三角面相交对':hits}
(root/'土面吸头接口复核.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(summary)
