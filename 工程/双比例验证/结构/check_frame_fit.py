"""Check the added material below three full-size RevM crossmembers in original mesh coordinates."""
from pathlib import Path
from itertools import product
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE=bpy.context.scene
DEP=bpy.context.evaluated_depsgraph_get()
QUADS=((0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3))


def bounds(points):
    return tuple(tuple(fn(p[k] for p in points) for k in range(3)) for fn in (min,max))


def contains_box_center(tree, mesh, lo, hi):
    """A new closed wall can fall wholly inside another watertight closed mesh."""
    count = {}
    for face in mesh.polygons:
        for edge in face.edge_keys:
            count[edge] = count.get(edge, 0) + 1
    if any(n != 2 for n in count.values()):
        return False
    ray = Vector((0.9127, 0.3421, 0.1877)).normalized()
    origin = (Vector(lo) + Vector(hi)) * 0.5
    crossings = 0
    while True:
        point, _, face, _ = tree.ray_cast(origin, ray)
        if face is None:
            return bool(crossings % 2)
        crossings += 1
        origin = point + ray * 0.000001


def check(lo,hi,ignore):
    shell=BVHTree.FromPolygons([Vector(pt) for pt in product(*zip(lo,hi))],QUADS)
    hits=set()
    for obj in SCENE.objects:
        if obj.type!="MESH" or obj.hide_render or obj.name in ignore or obj.name.startswith("STAGE "):
            continue
        amin,amax=bounds([obj.matrix_world @ Vector(x) for x in obj.bound_box])
        if any(amin[k]>=hi[k] or amax[k]<=lo[k] for k in range(3)):
            continue
        evaluated=obj.evaluated_get(DEP)
        mesh=evaluated.to_mesh()
        try:
            pts=[obj.matrix_world @ v.co for v in mesh.vertices]
            tree=BVHTree.FromPolygons(pts,[p.vertices[:] for p in mesh.polygons])
            if (shell.overlap(tree) or any(all(lo[k]<p[k]<hi[k] for k in range(3)) for p in pts)
                    or contains_box_center(tree, mesh, lo, hi)):
                hits.add(obj.name)
        finally:
            evaluated.to_mesh_clear()
    return hits


out={}
for i in range(3):
    name=f"crossmember_{i}"
    source=SCENE.objects[name]
    a,b=bounds([source.matrix_world @ Vector(p) for p in source.bound_box])
    out[name]={}
    for variant,depth,wall,up_mm in [(f"A2_抬高{up}",64,3,up) for up in (0,12,18,24)]+[("A5", (45,64,40)[i],(4,3,4)[i],0)]:
        zlo=b[2]-depth/1000+up_mm/1000
        zhi=zlo+depth/1000
        t=wall/1000
        tube=[((a[0],a[1],zlo),(b[0],b[1],zlo+t)),
              ((a[0],a[1],zhi-t),(b[0],b[1],zhi)),
              ((a[0],a[1],zlo+t),(a[0]+t,b[1],zhi-t)),
              ((b[0]-t,a[1],zlo+t),(b[0],b[1],zhi-t))]
        hits=set()
        for low,high in tube:
            for za,zb in ((low[2],min(high[2],a[2])),(max(low[2],b[2]),high[2])):
                if zb-za>1e-7:
                    hits.update(check((*low[:2],za),(*high[:2],zb),{name}))
        out[name][variant]=sorted(hits)
dest=Path(__file__).resolve().with_name('车架候选增高区干涉.json')
dest.write_text(json.dumps({"基线":Path(bpy.data.filepath).name,"检验":"表中键为新顶面比旧顶面抬高 mm。新增材料区与现有可见网格的面交叉、顶点包含及封闭网格内的壁块包含。几何接触与结构连接需逐对复核。","相交或接触候选":out},ensure_ascii=False,indent=2)+"\n")
print(out)
