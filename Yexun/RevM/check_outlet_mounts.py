"""Inspect installed head scraper, fixing bores, occlusions, and the full low-rib radial clearance."""
import sys,hashlib,json,math
from itertools import combinations
from pathlib import Path
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
here=Path(__file__).resolve().parent;sys.path.insert(0,str(here))
from pickup_shoe_mounts import OP,OUTLET_HOLES
from paved_belt import xyz
def measure(scene):
    parts=[o for o in scene.objects if o.name.startswith(OP)]
    plate=next(o for o in scene.objects if o.type=='MESH' and o.name.startswith('Pickup.Shoe.') and ('剥离' in o.name or '卸料' in o.name))
    parts.append(plate)
    dg=bpy.context.evaluated_depsgraph_get();trees={}
    def tree(ob):
        if ob not in trees:
            ev=ob.evaluated_get(dg);me=ev.to_mesh()
            try:trees[ob]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
            finally:ev.to_mesh_clear()
        return trees[ob]
    def box(ob):
        pts=[ob.matrix_world@Vector(p) for p in ob.bound_box];return [(min(p[i] for p in pts),max(p[i] for p in pts)) for i in range(3)]
    all_me=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith('STAGE ')]
    bb={o:box(o) for o in all_me};broad=0;hits=[]
    for i,a in enumerate(parts):
        for b in [k for k in all_me if k not in parts]+parts[i+1:]:
            if all(min(q,t)-max(p,r)>.00001 for (p,q),(r,t) in zip(bb[a],bb[b])):
                broad+=1
                if tree(a).overlap(tree(b)):hits.append([a.name,b.name])
    holes=[]
    for sign,sid in [(-1,'左'),(1,'右')]:
        anchor=scene.objects['Paved.Belt.侧板.'+sid]
        for u,n in OUTLET_HOLES:
            v=xyz(u,0,n)
            for angle_ in range(0,360,30):
                a=math.radians(angle_);p=Vector((v.x+.0025*math.cos(a),sign*.275,v.z+.0025*math.sin(a)))
                assert all(tree(o).ray_cast(p,(0,sign,0),.034)[0] is None for o in (anchor,scene.objects[OP+'出料耳.'+sid],scene.objects[OP+'出料耳沉孔层.'+sid]))
            for j in (0,90,180,270):
                a=math.radians(j);p=Vector((v.x+.0056*math.cos(a),sign*.317,v.z+.0056*math.sin(a)))
                c=tree(anchor).ray_cast(p,(0,-sign,0),.033)[0]
                assert c is not None and abs(abs(c.y)-.306)<.00015
            holes.append([sid,round(v.x*1000,3),round(v.z*1000,3)])
    axis=scene.objects['Paved.Belt.主动鼓.筒体'];B=bb[axis];ctr=Vector(((B[0][0]+B[0][1])*.5,(B[2][0]+B[2][1])*.5))
    uvec=Vector((math.cos(math.radians(38)),math.sin(math.radians(38))));nvec=Vector((-uvec.y,uvec.x))
    # Obtain the extreme actual rib orbit at both end wraps from its true installed section.
    rib=scene.objects['Paved.Belt.横挡板.8'];vv=[rib.matrix_world@p.co for p in rib.data.vertices]
    tailbb=bb[scene.objects['Paved.Belt.从动鼓.筒体']];base=Vector((sum(tailbb[0])/2,sum(tailbb[2])/2));pts=[Vector((p.x,p.z))-base for p in vv]
    station=(max(p.dot(uvec) for p in pts)+min(p.dot(uvec) for p in pts))*.5
    rib_r=max(math.hypot(p.dot(uvec)-station,p.dot(nvec)) for p in pts)
    pts=[plate.matrix_world@v.co for v in plate.data.vertices];dist=[]
    for ed in plate.data.edges:
        a,b=[Vector((pts[i].x,pts[i].z))-ctr for i in ed.vertices]
        diff=b-a;s=max(0,min(1,-a.dot(diff)/diff.length_squared)) if diff.length_squared>1e-12 else 0
        dist.append((a+s*diff).length)
    return {'源模型_SHA256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'包含剥离舌的检查部件数':len(parts),
        '候选三角面精查对':broad,'刚性相交对':hits,'支板Ø5通规十二方位及螺母承压面':holes,
        '剥离舌至头鼓绕行筋条的最小名义净空_mm':round((min(dist)-rib_r)*1000,3),'实际筋径向极点_mm':round(rib_r*1000,3),
        '导舌末端到顶部固定仓盖前缘的X向间距_mm':round((bb[scene.objects['vehicle_fixed_bin_cover']][0][0]-bb[plate][0][1])*1000,3),
        '剥离舌最低点到仓沿最高点垂向差_mm':round((bb[plate][2][0]-bb[scene.objects['bin_rim']][2][1])*1000,3),
        '验证范围':'静止装配与低筋全周刚性包络，不包含载荷变形、磨损、杂石撞击或真实湿叶剥离效果；新板厚、倒角、紧固件规格待台架和制造试验。'}
if __name__=='__main__':
    r=measure(bpy.context.scene);out=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else here/'头鼓剥离导舌装配与净空.json'
    out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    assert not r['刚性相交对'] and r['剥离舌至头鼓绕行筋条的最小名义净空_mm']>0, r
    print('OUTLET',len(r['支板Ø5通规十二方位及螺母承压面']),r['剥离舌至头鼓绕行筋条的最小名义净空_mm'])
