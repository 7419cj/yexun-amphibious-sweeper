"""Extract the actual RevM solids intersecting the driven pickup lane. Input Blender 4.3.2."""
from pathlib import Path
import json
import hashlib
import math
import sys
import bpy
from itertools import combinations
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
out=Path(sys.argv[-1]) if '--' in sys.argv else ROOT/'硬地拾叶碰撞截面.json'
scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
y=.031  # Stay away from coincident faces on the symmetry plane.
static=('G10_Throat','front_guard','Side.Deck','crossmember_','Flow.M.Skin.nose','M.Skin.service',
        'vehicle_fixed_bin_cover','sealed_pack_enclosure','pack_tray','pack_cover','bin','washthrough_floor_screen','bonnet_rear','bonnet_front')
moving=('Pickup.Shoe.','PVBlade.','roller_strip_','pickup_drum','Paved.Belt.闭环输送带','Paved.Belt.横挡板.','Paved.Belt.从动鼓.筒体','Paved.Belt.主动鼓.筒体')
polylines={}
for ob in scene.objects:
    if ob.type!='MESH' or ob.hide_render:continue
    name=ob.name
    if not name.startswith(static+moving):continue
    ev=ob.evaluated_get(dg);corners=[ev.matrix_world@Vector(p) for p in ev.bound_box]
    if not min(v.y for v in corners)<y<max(v.y for v in corners):continue
    # Intersect evaluated triangles directly. Degenerate/non-manifold presentation
    # meshes can crash a modifying BMesh bisect even though their surface is readable.
    m=ev.to_mesh();m.calc_loop_triangles()
    vs=[ev.matrix_world@v.co for v in m.vertices]
    edges=set()
    for tri in m.loop_triangles:
        pts=[vs[i] for i in tri.vertices];ds=[p.y-y for p in pts]
        if min(ds)>1e-8 or max(ds)<-1e-8 or max(abs(k) for k in ds)<1e-8:continue
        cuts=set()
        for i,j in ((0,1),(1,2),(2,0)):
            if abs(ds[i])<=1e-8:
                c=pts[i]
            elif ds[i]*ds[j]<0:
                c=pts[i].lerp(pts[j],ds[i]/(ds[i]-ds[j]))
            else:continue
            cuts.add(tuple(round(c[k]*1000,3) for k in (0,2)))
        if len(cuts)>1:
            pair=max(combinations(cuts,2),key=lambda pair:sum((a-b)**2 for a,b in zip(*pair)))
            edges.add(tuple(sorted(pair)))
    ev.to_mesh_clear()
    if edges:polylines[name]=sorted(edges)
required=('pickup_drum','roller_strip_0','front_guard','G10_Throat','Paved.Belt.闭环输送带','Paved.Belt.横挡板.0','bin')
assert all(s in polylines for s in required)
data={'源场景':Path(bpy.data.filepath).name,'源场景SHA256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'剖面Y_mm':31,'坐标':'X 和 Z，mm；齿条、外罩、喉口和带面均来自求值网格。','物件截线_mm':polylines}
out.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':'))+'\n')
print('PLANAR PICKUP',len(polylines),sum(map(len,polylines.values())),out)
