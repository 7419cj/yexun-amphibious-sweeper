"""RevM removable form study. Geometry in metres, added dimensions are design assumptions."""
import math
import bpy
import bmesh
from mathutils import Vector

CX=.646
GROUP='03 导叶曲面与测距护罩'

def smooth(x):
    t=min(1.,max(0.,x))
    return t*t*(3-2*t)

def bow_offset(p):
    x,y,z=p
    # Leave intake and sonar below z=.453, side returns, and service seams fixed.
    # Preserve the inherited overall length by reducing lead near its forward limit.
    edge=(math.sqrt(y*y+.06**2)-.06)/(1.09-.06)
    return .145*math.tanh(max(0.,x+1.204)*.83/.145)*max(0.,1-edge)**1.35*smooth((z-.453)/.055)*smooth((-.72-x)/.20)

def replace_parts(scene):
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    source=list(scene.objects); dep=bpy.context.evaluated_depsgraph_get()
    def drop(o):
        for c in list(o.users_collection):
            if not c.library and c in list(scene.collection.children_recursive)+[scene.collection]:
                c.objects.unlink(o)
    def finish(name,rgb,metal,rough):
        m=bpy.data.materials.new(name);m.use_nodes=True;m.diffuse_color=(*rgb,1)
        p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*rgb,1)
        p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
        return m
    shell=finish('深石墨护壳 / 成型材料待选',(.018,.023,.024),.22,.34)
    trim=finish('护罩压环 / 阳极氧化铝',(.14,.17,.16),.78,.28)
    optical=finish('近红外深色窗 / 可见外观示意',(.016,.025,.030),.16,.14)
    p=optical.node_tree.nodes['Principled BSDF']
    p.inputs['Transmission Weight'].default_value=.34;p.inputs['Coat Weight'].default_value=.38
    rubber=finish('消光隔光筋',(.009,.011,.011),0,.69)
    def obj(name,verts,faces,material,smooth_faces=True):
        mesh=bpy.data.meshes.new(name);mesh.from_pydata(verts,[],faces);mesh.update();mesh.materials.append(material)
        ob=bpy.data.objects.new('Flow.'+name,mesh);col.objects.link(ob)
        if smooth_faces:
            for face in mesh.polygons:face.use_smooth=True
        return ob
    def revolved(name,cx,profile,material):
        n=128
        vs=[(cx+r*math.cos(j*math.tau/n),r*math.sin(j*math.tau/n),z) for r,z in profile for j in range(n)]
        faces=[]
        for i in range(len(profile)):
            k=(i+1)%len(profile)
            for j in range(n):
                q=(j+1)%n;faces.append((i*n+j,i*n+q,k*n+q,k*n+j))
        return obj(name,vs,faces,material)
    def blade(name,angle,r1,r2,half,z0,z1):
        a,b=math.cos(angle),math.sin(angle)
        vs=[(CX+r*a-u*b,r*b+u*a,z) for z in (z0,z1) for r,u in ((r1,-half),(r2,-half),(r2,half),(r1,half))]
        return obj(name,vs,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],rubber,False)
    # Form the front moulding and its attached fascia with one continuous deformation.
    # The aft quarter narrows only beyond the central bin/charging corridor.
    for o in source:
        n=o.name
        nose=n=='M.Skin.nose' or n.startswith(('M2.front guard','M2.guard socket','M2.wear rib','M2.return highlight','M2.nose designation','M2.classification'))
        stern=n=='M.Skin.aft'
        if not (nose or stern):continue
        g=bpy.data.meshes.new_from_object(o.evaluated_get(dep),depsgraph=dep)
        g.transform(o.matrix_world)
        bm=bmesh.new();bm.from_mesh(g)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        for _ in range(5):
            long=[e for e in bm.edges if e.calc_length()>.084]
            if not long:break
            bmesh.ops.subdivide_edges(bm,edges=long,cuts=1,use_grid_fill=True)
        for v in bm.verts:
            x,y,z=v.co
            if nose:v.co.x-=bow_offset(v.co)
            else:v.co.x-=.018*smooth((abs(y)-.855)/.25)*smooth((x-.68)/.26)*smooth((z-.455)/.113)
        bm.normal_update();bm.to_mesh(g);bm.free();g.update()
        ob=bpy.data.objects.new('Flow.'+n,g);col.objects.link(ob);ob['replaces']=n
        for i,ms in enumerate(o.material_slots):
            if i<len(g.materials) and ms.material:g.materials[i]=ms.material
        drop(o)
    # Replace the ring's original outer optical inserts, preserving the emitter/receiver pockets.
    for o in source:
        if o.name.startswith(('L.Top.window_','L.Top.lower_bowl','L.Top.crown_cap','L.Scan.protective_cap','L.Top.cap_fastener')):
            drop(o)
    revolved('冠座圆滑防撞肩',CX,[(.028,1.294),(.044,1.294),(.067,1.298),(.082,1.303),(.087,1.308),(.087,1.312),(.083,1.315),(.0795,1.316),(.0789,1.312),(.071,1.307),(.039,1.299),(.028,1.298)],shell)
    revolved('环向近红外窗',CX,[(.0805,1.312),(.0820,1.312),(.0820,1.3375),(.0805,1.3375)],optical)
    cap=revolved('冠顶承力压盖',CX,[(.0805,1.3355),(.084,1.3355),(.086,1.338),(.0856,1.340),(.082,1.342),(.072,1.3447),(.059,1.3472),(.037,1.3493),(.0122,1.3507),(.0116,1.3485),(.037,1.347),(.059,1.345),(.069,1.343),(.0776,1.340),(.0805,1.338)],shell)
    revolved('底座压环',CX,[(.085,1.309),(.0874,1.309),(.0874,1.3104),(.085,1.3104)],trim)
    # Continuous boot encloses both mounting cheeks. The hollow underside leaves the
    # original cable entry and feet accessible after releasing the cover.
    prof=[(.074,.066,1.265),(.074,.065,1.269),(.066,.059,1.278),(.055,.052,1.290),
          (.049,.047,1.300),(.046,.044,1.300),(.052,.049,1.289),(.063,.056,1.278),
          (.071,.062,1.268),(.071,.063,1.265)]
    count=96
    vv=[(.633+rx*math.cos(j*math.tau/count),ry*math.sin(j*math.tau/count),z) for rx,ry,z in prof for j in range(count)]
    ff=[(i*count+j,i*count+(j+1)%count,((i+1)%len(prof))*count+(j+1)%count,((i+1)%len(prof))*count+j)
        for i in range(len(prof)) for j in range(count)]
    obj('颈部包覆裙罩',vv,ff,shell)
    # Reuse three original crown screw axes (R62) as mounting bosses. Socket heads
    # use the original CAD mesh and sit against the replacement cap surface.
    for i in range(3):
        a=math.tau*i/3+.34
        x=CX+.062*math.cos(a);y=.062*math.sin(a)
        bore_radius=.00175
        bpy.ops.mesh.primitive_cylinder_add(vertices=32,radius=bore_radius,depth=.015,location=(x,y,1.345))
        tool=bpy.context.object;cut=cap.modifiers.new('安装通孔','BOOLEAN');cut.operation='DIFFERENCE';cut.object=tool
        bpy.context.view_layer.objects.active=cap;bpy.ops.object.modifier_apply(modifier=cut.name)
        bpy.data.objects.remove(tool,do_unlink=True)
        old=next(o for o in source if o.name=='L.Top.cap_fastener'+str(i))
        mesh=bpy.data.meshes.new_from_object(old.evaluated_get(dep),depsgraph=dep);mesh.transform(old.matrix_world)
        ob=bpy.data.objects.new('Flow.压盖紧固件'+str(i),mesh);col.objects.link(ob);ob.location.z=-.0013
    for j in range(8):
        blade('收发隔光片'+str(j),j*math.pi/4,.071,.0805,.0004,1.3175,1.3305)
        blade('通道挡光筋'+str(j),j*math.pi/4+math.pi/8,.0785,.0805,.001,1.313,1.336)
    # The separate lower front scanner retains its original optical belt.
    revolved('前扫描头圆肩压盖',.220,[(.003,1.196),(.060,1.196),(.066,1.1975),(.067,1.200),(.064,1.202),(.053,1.2048),(.036,1.2063),(.003,1.207)],shell)
    col['设计边界']='中央尾堰、滚刷、前向双目与左右舷超声波沿用原接口；新增罩体厚度及曲面属布置假设。'
    return col
