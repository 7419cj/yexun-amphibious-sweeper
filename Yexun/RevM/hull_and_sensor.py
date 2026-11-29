"""RevM retrofit, run once on the multi-terrain assembly in Blender 4.3.2."""
from pathlib import Path
import json
import math
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root = Path(__file__).resolve().parent


def install(scene):
    if scene.get("conformal_sensor_mount"):
        raise RuntimeError("This assembly already contains the conformal carrier")
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(obj):
        geo = obj.evaluated_get(dg)
        mesh = geo.to_mesh()
        try:
            return BVHTree.FromPolygons([geo.matrix_world @ v.co for v in mesh.vertices],
                                        [tuple(f.vertices) for f in mesh.polygons])
        finally:
            geo.to_mesh_clear()

    def smooth(t):
        t = max(0.0, min(1.0, t))
        return t*t*(3-2*t)

    def setback(p, stern):
        x,y,z = p
        if stern:
            # Tank ends are at x=.930 m. Fade the set-back at the inner return.
            retreat=.027*smooth((abs(y)-.83)/.24)*smooth((z-.40)/.15)
            return -min(retreat,max(0.,x-.936)*.70)
        # Move the shoulders back without extending the leading point or moving the closing seam.
        shoulder = smooth((abs(y)-.10)/.85)
        # Smooth lateral transition between the lowered outer shoulders and the high centre.
        vertical = smooth((z-.41)/.12)*(1-smooth((abs(y)-.43)/.18)) + smooth((z-.232)/.181)*smooth((abs(y)-.43)/.18)
        return .039*shoulder*vertical*smooth((-.89-x)/.13)

    def radiograph(obj, front):
        bvh = tree(obj)
        row = []
        for y in (0,.25,.5,.75,.90,1.0):
            start = (-2 if front else 2,y,.62158)
            hit = bvh.ray_cast(start,(1 if front else -1,0,0))[0]
            row.append(round(1000*hit.x,2) if hit else None)
        return row

    def visibility(centre, offset):
        result=[]
        for angle in range(360):
            t=math.radians(angle)
            direction=Vector((math.cos(t),math.sin(t),0))
            start=Vector(centre)+offset*direction
            hit,_,_,_,ob,_=scene.ray_cast(dg,start,direction,distance=4.)
            result.append(ob.name if hit and not ob.name.startswith('STAGE ') else None)
        return result

    scan_before=visibility((.22,0,1.182),.0615)
    nose=scene.objects['Flow.M.Skin.nose']
    aft=scene.objects['Flow.M.Skin.aft']
    before=[radiograph(nose,True),radiograph(aft,False)]
    for ob in list(scene.objects):
        if not (ob in (nose,aft) or ob.name.startswith('Flow.M2.')):
            continue
        if ob.matrix_world.to_translation().length>.000001:
            raise ValueError(ob.name)
        for vertex in ob.data.vertices:
            vertex.co.x += setback(vertex.co,ob==aft)
        ob.data.update()
    bpy.context.view_layer.update()
    after=[radiograph(nose,True),radiograph(aft,False)]
    assert after[0]==sorted(after[0]) and before[0][0]==after[0][0]
    assert before[1][:3]==after[1][:3] and after[1][-1]<before[1][-1]

    # A hollow perimeter frame replaces the four exposed stand-offs. The housing
    # bears on the top ledge. Sample the actual triangulated bonnet for its lower flange.
    roof=tree(scene.objects['bonnet_rear'])
    def roof_z(x,y):
        return roof.ray_cast((x,y,1.18),(0,0,-1))[0].z

    col=bpy.data.collections.new('贴体测距承座');scene.collection.children.link(col)
    def material(name,color,metal,rough):
        m=bpy.data.materials.new(name);m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF')
        p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
        return m
    paint=material('测距承座 · 石墨灰涂层',(.059,.073,.068),.52,.31)
    seal=material('检修接缝 · EPDM',(.014,.018,.016),0,.68)
    def ring(rx,ry,r):
        pts=[]
        for cx,cy,a in [(rx-r,ry-r,0),(-rx+r,ry-r,90),(-rx+r,-ry+r,180),(rx-r,-ry+r,270)]:
            for k in range(11):
                t=math.radians(a+k*9)
                pts.append((.520+cx+r*math.cos(t),cy+r*math.sin(t)))
            ex,ey=pts[-1]
            end={0:(.520-rx+r,ry),90:(.520-rx,-ry+r),180:(.520+rx-r,-ry),270:(.520+rx,ry-r)}[a]
            for j in range(1,13):
                pts.append((ex+(end[0]-ex)*j/13,ey+(end[1]-ey)*j/13))
        return pts
    def frame(name,rows,mat):
        vs=[];fs=[]
        for rx,ry,r,z_fn in rows:
            points=ring(rx,ry,r)
            vs.extend((x,y,z_fn(x,y)) for x,y in points)
        n=len(points)
        for i in range(len(rows)):
            k=(i+1)%len(rows)
            for j in range(n):
                h=(j+1)%n;fs.append((i*n+j,i*n+h,k*n+h,k*n+j))
        m=bpy.data.meshes.new(name);m.from_pydata(vs,[],fs);m.update()
        ob=bpy.data.objects.new(name,m);col.objects.link(ob);m.materials.append(mat)
        for f in m.polygons:f.use_smooth=True
        return ob
    def level(offset):return lambda x,y:roof_z(x,y)+offset
    def fixed(z):return lambda x,y:z
    frame('RoofSeat.随形密封垫',[(.114,.080,.027,level(0)),(.114,.080,.027,level(.0016)),
                            (.108,.074,.023,level(.0016)),(.108,.074,.023,level(0))],seal)
    carrier=frame('RoofSeat.一体环框与安装肩',[
        (.114,.080,.027,level(.0016)),(.114,.080,.027,level(.0032)),(.113,.079,.026,level(.005)),
        (.098,.067,.017,fixed(1.177)),(.095,.064,.015,fixed(1.1828)),(.094,.063,.014,fixed(1.184)),
        (.084,.053,.010,fixed(1.184)),(.084,.053,.010,fixed(1.181)),(.091,.060,.013,fixed(1.180)),
        (.109,.075,.023,level(.005)),(.108,.074,.023,level(.0016))],paint)
    # Keep the reference axes inside the enclosed carrier; these bosses register the fasteners.
    # The load-bearing perimeter directly supports the nav enclosure independently of them.
    for ob in list(scene.objects):
        if ob.name.startswith('nav_mount_'):
            for coll in list(ob.users_collection):
                if not coll.library:
                    coll.objects.unlink(ob)
            # A local evaluated copy retains each inherited anchor and its axis for mounting.
            mount=bpy.data.objects.new('RoofSeat.内置定位座 '+ob.name,ob.data)
            col.objects.link(mount);mount.matrix_world=ob.matrix_world.copy()
            assert not scene.objects.get(ob.name)
    scene['conformal_sensor_mount']=True
    bpy.context.view_layer.update()
    housing=tree(scene.objects['nav_housing']);seat=tree(carrier)
    contacts=[]
    for x,y in ((.44,0),(.60,.056),(.44,-.056),(.52,.058),(.52,-.058),(.61,0)):
        point=(x,y,1.183)
        h=housing.ray_cast(point,(0,0,1))[0]
        support=seat.ray_cast((x,y,1.186),(0,0,-1))[0]
        if h is not None and support is not None:
            contacts.append([x,y,round((h.z-support.z)*1000,3)])
    assert len(contacts)>=3 and max(abs(s[2]) for s in contacts)<.015,contacts
    report={'验证范围':'名义静态网格。外罩水线截面和壳体支承抽样可复算。未验证减阻率、抗堵能力、连接强度、密封和实物感知。',
    '横向取样位置_mm':[0,250,500,750,900,1000],'水线z_mm':621.58,'车头外罩x_mm_修改前后':[before[0],after[0]],
    '尾部外罩x_mm_修改前后':[before[1],after[1]],'壳底与承座接触抽查_x米_y米_间隙毫米':contacts,
    '裸土处理':'松散干叶先吸取，贴地叶先负压后辅助吹起。土堆超出入口时应停机或绕行，清除能力待试验。',
    '新尺寸性质':'环框、密封垫、肩部退让均为结构布置假设。保留原定位轴线。'}
    scan_after=visibility((.22,0,1.182),.0615)
    loss=[angle for angle in range(360) if not scan_before[angle] and scan_after[angle]]
    rear=visibility((.6272,0,1.217),.0001)
    report['前扫描器旧形与新形可直视的抽样方向数']=[scan_before.count(None),scan_after.count(None)]
    report['新增遮挡角度_度_车尾方向为零']=loss
    report['后摄像窗在上述方向的无遮挡抽查数']=sum(rear[i] is None for i in loss)
    report['视线验证范围']='前扫描器水平面每度取一条射线，长度 4 m。后摄像窗几何通视不能证明有足够照度、识别率或测距能力。'
    (root/'水线与贴体承座复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')


if __name__ == "__main__":
    install(bpy.context.scene)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
