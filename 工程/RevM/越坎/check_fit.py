import bpy
from mathutils.bvhtree import BVHTree
from mathutils import Vector
s=bpy.context.scene
def geom(o):
 pts=[o.matrix_world@v.co for v in o.data.vertices]
 return BVHTree.FromPolygons(pts,[p.vertices[:] for p in o.data.polygons])
for f in (1,51,101):
 s.frame_set(f)
 hits=set()
 objs=[o for o in s.objects if o.type=='MESH']
 bounds={o:[tuple(func(p[i] for p in (o.matrix_world@Vector(v) for v in o.bound_box)) for i in range(3)) for func in (min,max)] for o in objs}
 trees={}
 for a in objs:
  if not a.name[:1].isdigit():continue
  for b in objs:
   if b==a or b.name[:1].isdigit():continue
   if any(bounds[a][0][i]>=bounds[b][1][i]-0.0001 or bounds[b][0][i]>=bounds[a][1][i]-0.0001 for i in range(3)):continue
   for o in (a,b):
    if o not in trees:trees[o]=geom(o)
   if trees[a].overlap(trees[b]):hits.add((a.name,b.name))
 print('HITS',f,sorted(hits))
