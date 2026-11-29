"""Nominal validation of the installed removable guide brackets. Blender 4.3.2.

blender -b 叶巡_多地表清扫总装.blend -P check_pickup_shoe_mounts.py -- /tmp/guide_result.json
"""
from pathlib import Path
from itertools import combinations
import hashlib,json,math,sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from paved_belt import xyz
from pickup_shoe_mounts import P

def check(scene):
    parts=[o for o in scene.objects if o.name.startswith(P)]
    assert len(parts)==40
    others=[o for o in scene.objects if o.type=='MESH' and o not in parts and not o.hide_render and not o.name.startswith('STAGE ')]
    dg=bpy.context.evaluated_depsgraph_get();trees={}
    def tree(o):
        if o not in trees:
            ev=o.evaluated_get(dg);m=ev.to_mesh()
            try:trees[o]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in m.vertices],[f.vertices[:] for f in m.polygons])
            finally:ev.to_mesh_clear()
        return trees[o]
    def aabb(o):
        pts=[o.matrix_world@Vector(p) for p in o.bound_box]
        return [(min(q[i] for q in pts),max(q[i] for q in pts)) for i in range(3)]
    boxes={o:aabb(o) for o in parts+others}
    def meets(a,b):
        return all(min(q,t)-max(p,r)>.00001 for (p,q),(r,t) in zip(boxes[a],boxes[b]))
    hits=[];count=0
    for a,b in [(a,b) for a in parts for b in others]+list(combinations(parts,2)):
        if not meets(a,b):continue
        count+=1
        if tree(a).overlap(tree(b)):hits.append([a.name,b.name])
    manual=[]
    for side,sign in [(-1,'左'),(1,'右')]:
        cheek=scene.objects['Paved.Belt.侧板.'+sign]
        for tag,holes in [('下托',[(72,-34),(108,-34)]),('上罩',[(157,53),(183,53)])]:
            ear=scene.objects[P+tag+'内侧耳.'+sign]
            for i,(u,n) in enumerate(holes):
                c=xyz(-550+u,0,n);res=[]
                # Clear a Ø5.0 cylinder through both the anchoring member and its bracket.
                for a in range(0,360,30):
                    p=Vector((c.x+.0025*math.cos(math.radians(a)),side*.275,c.z+.0025*math.sin(math.radians(a))))
                    res.extend(tree(o).ray_cast(p,(0,side,0),.034)[0] is None for o in (ear,cheek))
                assert all(res),(tag,sign,i)
                # Confirm substantial surrounding metal at the outer seat of the nut.
                for angle_ in (0,90,180,270):
                    x=c.x+.0055*math.cos(math.radians(angle_));z=c.z+.0055*math.sin(math.radians(angle_))
                    p=Vector((x,side*.317,z))
                    hit=tree(cheek).ray_cast(p,(0,-side,0),.034)[0]
                    assert hit is not None and abs(abs(hit.y)-.306)<.00012,(tag,sign,i,angle_)
                manual.append({'组件':tag+sign+str(i+1),'轴线XZ_mm':[round(c.x*1000,3),round(c.z*1000,3)],'配合孔Ø5通规_方位数':12})
    return {'模型_SHA256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'新增零件数':len(parts),
            '与其他可见整机件及新增件彼此的精查候选对':count,'静态刚体三角面交叉':hits,'8个孔及螺母承压面':manual,
            '装配':'下弧板与上导罩各由两侧焊接翼缘接入独立钢制侧耳；每侧耳两枚齐平头M5螺钉穿过斜带侧板，外侧配圆孔六角防松螺母。',
            '范围':'板边焊缝、拧紧扭矩、载荷下的变形与干涉、工具可达性及耐腐蚀均待试装。螺纹为名义包络。'}
if __name__=='__main__':
    d=check(bpy.context.scene)
    dst=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else here/'承接弧板与导罩固定复核.json'
    dst.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    assert not d['静态刚体三角面交叉'],d['静态刚体三角面交叉']
    print('GUIDE FIXINGS',len(d['8个孔及螺母承压面']),d['与其他可见整机件及新增件彼此的精查候选对'])
