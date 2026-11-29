"""Check projected optical paths and compare original/revised hull sections at one waterline."""
from pathlib import Path
import math,json,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
s=bpy.context.scene;dg=bpy.context.evaluated_depsgraph_get()
def ray(p,d,length,skip=()):
    p=Vector(p);d=Vector(d).normalized();remaining=length
    for _ in range(12):
        if remaining<=0:return None
        hit,q,_,_,o,_=s.ray_cast(dg,p,d,distance=remaining)
        if not hit:return None
        if not o.name.startswith(skip):return o.name
        dist=(q-p).length+.00003;p=q+d*.00003;remaining-=dist
    raise RuntimeError('Unexpected nested window stack')
def section(o,y):
    m=o.matrix_world
    p,*_=BVHTree.FromPolygons([v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons]).ray_cast(m.inverted()@Vector((-2,y,.62158)),m.inverted().to_3x3()@Vector((1,0,0)))
    assert p is not None
    return round((m@p).x*1000,2)
with bpy.data.libraries.load(str(root.parent/'Yexun_M2_Design.blend'),link=True) as (src,ref):
    ref.objects=['M.Skin.nose','M.Skin.aft']
mesh=s.objects['Flow.M.Skin.nose'];old=bpy.data.objects['M.Skin.nose']
ys=[0,.25,.50,.75,1.0];before=[section(old,y) for y in ys];after=[section(mesh,y) for y in ys]
assert after == sorted(after) and after[0] < before[0] and after[-1]-after[0]>50
skin='Flow.环向近红外窗'
# Two physical apertures per sector. Trace axial and four corner rays from each.
# Default central rays from the head's nominal centre would pass through the Tx/Rx separator.
path=[];far=[]
for j in range(8):
    a=math.tau*j/8;ax=Vector((math.cos(a),math.sin(a),0));side=Vector((-ax.y,ax.x,0));z=Vector((0,0,1))
    for opt in (-1,1):
        p=Vector((.646,0,1.324))+ax*.073+side*(opt*.0044)
        for u,v in ((0,0),(-1,-1),(-1,1),(1,-1),(1,1)):
            d=(ax+(side*u+z*v)*(118/700)).normalized()
            first=ray(p,d,.028)
            path.append([j,opt,u,v,first])
            # Window boundary crossed, retain genuine occluders farther away.
            far.append([j,opt,u,v,ray(p,d,4,(skin,))])
extra={}
for name,p,axis,hh,vv in [('天顶',(.646,0,1.352),(0,0,1),.169,.169),('双目',(.338,0,1.299),(-1,0,0),965/1150,599/1150),('下视',(-1.205,.770,.254),(0,0,-1),.169,.169)]:
    ax=Vector(axis);u=(Vector((0,0,1)) if abs(ax.z)<.9 else Vector((1,0,0))).cross(ax).normalized();v=ax.cross(u)
    extra[name]=[ray(p,ax+u*hh*i+v*vv*j,4,('STAGE ',)) for i,j in ((0,0),(-1,-1),(-1,1),(1,-1),(1,1))]
# check preserved functional zone of reshaped stern, from the actual finished mesh.
aft=s.objects['Flow.M.Skin.aft']
def rear(o,y,z):
    m=o.matrix_world;p,*_=BVHTree.FromPolygons([v.co for v in o.data.vertices],[f.vertices[:] for f in o.data.polygons]).ray_cast(m.inverted()@Vector((2,y,z)),m.inverted().to_3x3()@Vector((-1,0,0)))
    return round((m@p).x*1000,2) if p is not None else None
stations=[.0,.25,.4,.6,.80,.95,1.02]
stern=[[y,rear(bpy.data.objects['M.Skin.aft'],y,.62158),rear(aft,y,.62158)] for y in stations]
# Test the horizontal optical band of the separate scanner against added shroud surfaces.
scan_paths=[]
seat_paths=[]
for j in range(72):
    a=math.tau*j/72;ax=Vector((math.cos(a),math.sin(a),0));start=Vector((.220,0,1.182))+ax*.0615
    ob=ray(start,ax,4,('STAGE ',))
    if ob and ob.startswith('Flow.'):scan_paths.append([j*5,ob])
    if ob and ob.startswith('RoofSeat.'):seat_paths.append([j*5,ob])
required=['inlet_float_weir','pickup_drum','L.Side.L.transducer','L.Side.R.transducer','inductive_receiver_face','L.Scan.scan_window','oak_pro_poe','L.Top.zenith_optical_window']
assert all(s.objects.get(k) for k in required)
doc={'范围':'名义静水参考截面和直线射线。未计算折射、实窗透光率、流场、湿叶接触、碰撞强度或实际检测性能。',
     '参考水线z_mm':621.58,'前罩截面_横向y_mm':[int(1000*y) for y in ys],
     '前罩截面_原x_mm':before,'前罩截面_新x_mm':after,'中线相对外肩前伸_mm':round(after[-1]-after[0],2),
     '尾罩截面_y米_原x毫米_新x毫米':stern,'保护罩内射线数':len(path),'先到达环窗':sum(k[-1]==skin for k in path),
     '窗前异常': [k for k in path if k[-1]!=skin], '穿过窗后的遮挡': [k for k in far if k[-1]],'其余方向_中心与四角':extra,
     '前扫描器水平抽样方位数':72,'首先击中导叶版外饰的方位':scan_paths,'首先击中贴体承座的方位':seat_paths,'保留的独立接口':required}
(root/'导叶外形与光窗复核.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
print('CHECK',doc)

assert doc['先到达环窗']==80 and not scan_paths and all(not first[0] for first in extra.values())
