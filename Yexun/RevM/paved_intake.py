"""Removable soil-head receiver and return-air service coupling, Blender 4.3.
Coordinates below are assembly mm. All new dimensions are design assumptions.
The two inherited rectangular duct ends meet at z=134. The clamp transfers
mechanical load to rail_0 independently of the return-air hose.
"""
import math
import bpy
from mathutils import Vector

GROUP='07 吹吸头快拆与供气接头'
PREFIX='Intake.'
CX,CY=-529.,-541.
PORT=(-458.,-576.)


def install(scene):
    existing=next((c for c in scene.collection.children if c.name==GROUP),None)
    if existing is not None:return existing
    if not scene.objects.get('rail_0') or not any(o.name.startswith('偏置上升管') for o in scene.objects):
        raise ValueError('The multi-surface vehicle assembly is required')
    col=bpy.data.collections.new(GROUP);scene.collection.children.link(col)
    def finish(name,rgb,metal,rough):
        m=bpy.data.materials.new('吹吸接口 / '+name);m.use_nodes=True
        sh=m.node_tree.nodes['Principled BSDF']
        sh.inputs['Base Color'].default_value=(*rgb,1);sh.inputs['Metallic'].default_value=metal
        sh.inputs['Roughness'].default_value=rough;m.diffuse_color=(*rgb,1)
        return m
    alloy=finish('喷粉铝支架',(.079,.110,.107),.54,.29)
    steel=finish('拉丝紧固件',(.40,.48,.49),.84,.28)
    bronze=finish('铜橙夹持件',(.52,.192,.050),.73,.29)
    rubber=finish('密封及回风管',(.025,.036,.032),.02,.64)

    def make(name,pts,faces,material,unit,edge=0):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([Vector(p)*.001 for p in pts],[],faces)
        mesh.update();mesh.validate();mesh.materials.append(material)
        obj=bpy.data.objects.new(PREFIX+name,mesh);col.objects.link(obj)
        obj['intake_part']=unit;obj['尺寸状态']='假设 / 名义装配'
        if edge:
            bev=obj.modifiers.new('机加工边缘','BEVEL');bev.width=edge*.001;bev.segments=3
            norm=obj.modifiers.new('平面法向','WEIGHTED_NORMAL');norm.keep_sharp=True
        return obj
    def loft(name,sections,mat,unit,edge=0):
        # Each row contains outer and inner loops, oriented consistently along the axis.
        n=len(sections[0][0]);vs=[];fs=[]
        for o,i in sections:vs.extend(o+i)
        for k in range(len(sections)-1):
            q=k*2*n
            for a in range(n):
                b=(a+1)%n
                fs.extend([(q+a,q+b,q+2*n+b,q+2*n+a),(q+n+b,q+n+a,q+3*n+a,q+3*n+b)])
        end=(len(sections)-1)*2*n
        for a in range(n):
            b=(a+1)%n;fs.extend([(a,n+a,n+b,b),(end+a,end+b,end+n+b,end+n+a)])
        return make(name,vs,fs,mat,unit,edge)
    def prismatic(name,polygon,a,b,axis,mat,unit,edge=.4):
        n=len(polygon)
        def coord(t,u,v):
            return (t,u,v) if axis=='X' else ((u,t,v) if axis=='Y' else (u,v,t))
        vs=[coord(t,u,v) for t in (a,b) for u,v in polygon]
        fs=[tuple(reversed(range(n))),tuple(range(n,2*n))]
        fs += [(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
        return make(name,vs,fs,mat,unit,edge)
    def box(name,x0,x1,y0,y1,z0,z1,mat,unit,edge=.35):
        return prismatic(name,[(x0,y0),(x1,y0),(x1,y1),(x0,y1)],z0,z1,'Z',mat,unit,edge)
    def axis(name,origin,direction,rows,mat,unit,n=48,lobes=0):
        # Axial stations contain (distance along axis, outside radius, bore radius).
        base=Vector(origin);ax=Vector(direction).normalized();u=ax.orthogonal().normalized();v=ax.cross(u)
        sections=[]
        for t,outer,inner in rows:
            ring=[]
            for radius in (outer,inner):
                ring.append([base+t*ax+(u*math.cos(a)+v*math.sin(a))*radius*
                             (1+.075*math.cos(6*a) if lobes and radius==outer else 1)
                             for a in [math.tau*j/n for j in range(n)]])
            sections.append(ring)
        return loft(name,sections,mat,unit)
    def solidpin(name,p,d,length,r,mat,unit,n=36):
        a=Vector(d).normalized();u=a.orthogonal().normalized();v=a.cross(u);base=Vector(p)
        pts=[base+t*a+r*(u*math.cos(j*math.tau/n)+v*math.sin(j*math.tau/n)) for t in (0,length) for j in range(n)]
        return make(name,pts,[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)],mat,unit)
    def clip(name,cx,cy,low,high,ri,ro,mat,unit):
        # Open spring-steel ring in a turned shaft groove; no deformation is animated.
        stations=[]
        for i in range(49):
            a=math.radians(21+318*i/48)
            stations.append([(cx+r*math.cos(a),cy+r*math.sin(a),z)
                    for r,z in ((ri,low),(ro,low),(ro,high),(ri,high))])
        vertices=[v for row in stations for v in row]
        faces=[(3,2,1,0),tuple(range(4*48,4*49))]
        faces.extend((4*i+j,4*(i+1)+j,4*(i+1)+(j+1)%4,4*i+(j+1)%4)
                     for i in range(48) for j in range(4))
        return make(name,vertices,faces,mat,unit)
    def threaded(name,cx,cy,zlo,zhi,is_nut):
        # Nominal M6 × 1 right-hand profile. Thread truncation and radial running
        # clearance are modelling assumptions, with actual mating helices.
        pitch=1.;m=48;ns=math.ceil((zhi-zlo)/pitch*12)
        pts=[];faces=[]
        walls=2 if is_nut else 1
        for i in range(ns+1):
            z=zlo+(zhi-zlo)*i/ns
            for wall in range(walls):
                for j in range(m):
                    psi=math.tau*j/m;phase=((z-135.)/pitch-j/m)%1
                    fraction=min(1.,max(0.,(min(phase,1-phase)-.065)/.33))
                    profile=2.38+.50*fraction
                    if is_nut:
                        r=profile+.12 if wall else (8.25+.62*math.cos(6*psi)-.55*max(0,1-min(z-zlo,zhi-z)))
                    else:
                        r=profile if not wall else .0001
                    pts.append((cx+r*math.cos(psi),cy+r*math.sin(psi),z))
        for i in range(ns):
            for wall in range(walls):
                base=(i*walls+wall)*m
                for j in range(m):
                    k=(j+1)%m
                    face=(base+j,base+k,base+k+walls*m,base+j+walls*m)
                    faces.append(face[::-1] if wall else face)
        for base,reverse in ((0,True),(walls*m*ns,False)):
            if not is_nut:
                loop=tuple(base+j for j in range(m));faces.append(loop[::-1] if reverse else loop)
                continue
            for j in range(m):
                k=(j+1)%m;face=(base+j,base+k,base+m+k,base+m+j)
                faces.append(face[::-1] if reverse else face)
        obj=make(name,pts,faces,bronze if is_nut else steel,h)
        obj['螺距_mm']=pitch
        return obj
    def rectangular_ring(name,ox,oy,ix,iy,z0,z1,mat,unit,inner_offset=0):
        return loft(name,[ [[(CX+sx*w,CY+sy*h+(inner_offset if w==ix else 0),z) for sx,sy in ((-1,-1),(1,-1),(1,1),(-1,1))]
                           for w,h in ((ox,oy),(ix,iy))] for z in (z0,z1)],mat,unit,.32)

    u='fixed';h='head';air='removable_air'
    rectangular_ring('固定承力法兰',50,34,45.12,28.13,134.9,141.0,alloy,u)
    rectangular_ring('吸头承力法兰',50,35.5,45.12,30.70,127.5,133.1,alloy,h,-1.62)
    rectangular_ring('矩形外缘面密封',49.2,33.4,45.25,30.50,133.1,134.9,rubber,h,-1.0)
    # The unit can be lowered past its upper U forks. The captive swing bolts remain with the head.
    for side in (-1,1):
        sign='外' if side==-1 else '内'
        y=CY+42*side
        for k in (-1,1):
            xx=CX+k*8.0
            # Full transverse bores in both lugs support the hinge pin in double shear.
            axis(sign+'摆栓耳板'+str(k),(xx-2.1,y,120),(1,0,0),[(0,6.9,2.60),(4.2,6.9,2.60)],alloy,h)
            box(sign+'耳板上接桥'+str(k),xx-2.1,xx+2.1,y-4.9,y+4.9,125.5,128.5,alloy,h)
            x0,x1=sorted((CX+k*4.0,CX+k*14.5))
            box(sign+'下法兰分叉耳台'+str(k),x0,x1,*sorted((CY+34*side,CY+48.7*side)),127.5,133.1,alloy,h)
            box(sign+'上法兰开口叉'+str(k),x0,x1,*sorted((CY+34*side,CY+48.7*side)),134.9,141.0,alloy,u)
        solidpin(sign+'摆栓铰销',(CX-12,y,120),(1,0,0),24,2.48,steel,h)
        for k in (-1,1):
            xx=CX+k*11.25
            axis(sign+'销端挡圈'+str(k),(xx-.4,y,120),(1,0,0),[(0,3.25,2.30),(.8,3.25,2.30)],steel,h)
        axis(sign+'摆栓眼环',(CX-3.4,y,120),(1,0,0),[(0,5.9,2.60),(6.8,5.9,2.60)],bronze,h)
        solidpin(sign+'摆栓芯轴',(CX,y,124),(0,0,1),11,2.38,steel,h)
        threaded(sign+'摆栓螺纹段',CX,y,135,154.25,False)
        axis(sign+'芯轴尾槽',(CX,y,154.25),(0,0,1),[(0,2.38,.001),(.25,2.38,.001),
             (.25,2.10,.001),(1.04,2.10,.001),(1.04,2.55,.001),(1.60,2.55,.001)],steel,h)
        clip(sign+'螺母防脱卡圈',CX,y,154.56,155.22,2.15,3.58,steel,h)
        axis(sign+'锁紧垫圈',(CX,y,141),(0,0,1),[(0,8.9,4.64),(.60,8.9,4.64),(.60,8.9,4.01),(1.30,8.9,4.01)],steel,h)
        threaded(sign+'防滑手拧螺母',CX,y,142.3,149.4,True)
        axis(sign+'螺母浮动垫圈翻边',(CX,y,141.10),(0,0,1),
             [(0,4.43,3.05),(.40,4.43,3.05),(.40,3.83,3.05),(1.20,3.83,3.05)],bronze,h,64)
    # The passive interface uses two locating lips rather than loose dowels through solid walls.
    for k in (-1,1):
        xx=CX+k*50.95
        box('固定导向颊板'+str(k),xx-.7,xx+.7,CY-21,CY+21,124,140.4,steel,u,.32)
    # Steel web and open-sided saddle grip the pre-existing 56 × 66 mm rail without drilling it.
    for x in (-559.,-499.):
        prismatic('折边吊架承力颊'+str(int(x)),[(-512.8,139),(-499,139),(-361,324.5),(-361,333),(-373,333),(-512.6,149)],
                  x-1.9,x+1.9,'X',alloy,u,.8)
    box('吊架下横撑',-562,-496,-512.7,-509,138.0,145,alloy,u)
    # Outer-edge toe clamp: top and bottom toes press on the rail, both tie bolts
    # stay outboard. The outboard heel spacer reacts the opposite clamp moment.
    # The inboard face must stay free for the inclined belt cheek plate.
    for z in (330,398):
        box('纵梁平面隔垫'+str(z),-553,-505,-358.8,-320,z-1,z+1,rubber,u)
    box('纵梁外面隔垫',-552,-506,-361.6,-360,331,397,rubber,u)
    box('抱箍外侧定位颊',-552,-506,-365.6,-361.6,329,398.5,alloy,u)
    box('夹座跟部间隔块',-551,-507,-397,-389,329,398.9,alloy,u)
    for z in (326.8,401.2):
        box('夹座趾板'+str(z),-552,-506,-369,-319,z-2.2,z+2.2,alloy,u)
        box('夹座跟板'+str(z),-552,-506,-397,-383,z-2.2,z+2.2,alloy,u)
        # The eye and side bridges connect both plates, leaving a through bore for each screw.
        for x in (-544.,-514.):
            axis('夹座通孔耳'+str((z,x)),(x,-376,z-2.2),(0,0,1),[(0,9.2,3.35),(4.4,9.2,3.35)],alloy,u)
        box('夹座中桥'+str(z),-535,-523,-384,-368,z-2.2,z+2.2,alloy,u)
    for x in (-544.,-514.):
        solidpin('抱箍通栓'+str(x),(x,-376,322),(0,0,1),86,3.0,steel,u)
        solidpin('防转六角头'+str(x),(x,-376,321),(0,0,1),3.6,5.4,steel,u,6)
        axis('夹座六角螺母'+str(x),(x,-376,403.4),(0,0,1),[(0,5.7,2.65),(5,5.7,2.65)],steel,u,6)
    # Slight rake brings the two hanger tops into the width of the clamp body.
    for ob in col.objects:
        if ob.name.removeprefix(PREFIX).startswith('折边吊架承力颊'):
            for vertex in ob.data.vertices:
                factor=max(0,min(1,(vertex.co.z*1000-146)/(329-146)))
                side=1 if vertex.co.x>-.529 else -1
                vertex.co.x-=side*.013*factor
    # Ease the two original near-side profiles around the existing supply opening.
    # Both original skins keep their position, stock thickness and remote mounting ends.
    def replace_profile(stem,limits,points,new_name,mat):
        for ob in list(scene.objects):
            if not ob.name.startswith(stem) or ob.type!='MESH':continue
            cx=sum((ob.matrix_world@Vector(v)).x for v in ob.bound_box)/8
            if abs(cx*1000-(limits[0]+limits[1])/2)>1:continue
            for c in list(ob.users_collection):
                if c in list(scene.collection.children_recursive) and not c.library:c.objects.unlink(ob)
            break
        prismatic(new_name,points,*limits,'X',mat,h,.26)
    replace_profile('侧挡风帘',(-480,-478),[(-701,32),(-619,66),(-617,49),(-663.5,27.3),
                    (-669,28.8),(-683,30.1),(-697.5,31.8)],'避让供气端柔性侧帘',rubber)
    replace_profile('连接耳 / 侧臂',(-483,-481),[(-698,28.8),(-683,30.8),(-617,56.8),
                    (-604,58),(-604,65),(-622,63),(-690,36),(-698,35)],'绕供气端侧臂',alloy)
    # A smooth, open transition follows the open end of the inherited slot nozzle.
    yc,zc=-683.5,22.6
    boundary=[(-698,17),(-667,21),(-667,24),(-698,28)]
    inner=[(-696.8,18.3),(-668.2,21.7),(-668.2,23.3),(-696.8,26.6)]
    def interp(poly):
        return [(poly[j][0]+(poly[(j+1)%4][0]-poly[j][0])*k/12,
                 poly[j][1]+(poly[(j+1)%4][1]-poly[j][1])*k/12)
                for j in range(4) for k in range(12)]
    # Start exactly at the nozzle's open side, x=-486 mm. Its other end is capped.
    def circular(r):
        return [(yc+r*math.cos(math.radians(220)+math.tau*k/48),zc+r*math.sin(math.radians(220)+math.tau*k/48)) for k in range(48)]
    def section_x(x,outer,inside):
        return [[(x,y,z) for y,z in ring] for ring in (outer,inside)]
    loft('气刀侧口渐变接管',[section_x(-486,interp(boundary),interp(inner)),section_x(-478,interp(boundary),interp(inner)),
                           section_x(-466,circular(8.8),circular(7))],bronze,air)
    axis('气刀倒钩管嘴',(-466,yc,zc),(1,0,0),[(0,8.8,7),(2,8,7),(4,8.9,7),(10,8.05,7),(12,8.7,7),(17,8,7)],steel,air)
    # Smooth cubic swept tube; the first and last tangents follow their metal barbs.
    P=[Vector(t) for t in [(-464,yc,zc),(-409,yc,zc),(-458,-663,52),(-458,-632,64),
                           (-458,-601,76),(-458,-576,88),(-458,-576,128)]]
    route=[]
    for start in (0,3):
        a,b,c,d=P[start:start+4]
        for j in range(33 if start==3 else 32):
            t=j/32;route.append((1-t)**3*a+3*t*(1-t)**2*b+3*t*t*(1-t)*c+t**3*d)
    rows=[]
    normal=Vector((0,0,1))
    for i,p in enumerate(route):
        direction=(route[min(i+1,len(route)-1)]-route[max(0,i-1)]).normalized()
        normal=(normal-direction*normal.dot(direction)).normalized()
        v=direction.cross(normal)
        rows.append([[p+rad*(normal*math.cos(k*math.tau/28)+v*math.sin(k*math.tau/28)) for k in range(28)] for rad in (10.6,8.1)])
    loft('回风柔管',rows,rubber,air)
    axis('软管端压套',(-463,yc,zc),(1,0,0),[(0,10.9,10.25),(1,11.7,10.25),(10,11.7,10.25),(11,10.9,10.25)],steel,air)
    px,py=PORT
    axis('快接公插与管尾',(px,py,110),(0,0,1),
         [(0,8.2,6.8),(9,8.8,6.8),(15,8.2,6.8),(17,10.7,6.8),(19,11.2,6.8),(22,8.8,6.8),(26,8.8,6.8),(27,7.8,6.8),(30,7.8,6.8),(31,8.8,6.8),(34,8.65,6.8)],bronze,air)
    # An inward swaged lip retains each ball with the plug absent. The sleeve
    # is pulled towards the fixed vehicle socket (+Z) against the return spring.
    socket=axis('快接母座',(px,py,137),(0,0,1),[
        (0,11.35,9.08),(8.0,11.35,9.08),(8.5,11.35,7),(13,11.35,7),
        (13,9.6,7),(23.63,9.6,7),(23.63,9.18,7),(24.6,9.18,7),
        (24.6,9.6,7),(28,9.6,7),(47,10,7)],steel,u,96)
    sleeve=axis('快接滑套',(px,py,130.9),(0,0,1),[
        (0,13.2,11.67),(.65,14.55,11.67),(1.12,14.85,11.67),
        (1.55,15,12.96),(4.50,15,12.96),(5.70,15,11.67),
        (17.0,15,11.67),(19.1,13.7,11.67),(19.1,13.7,9.90),
        (21.0,13.7,9.90)],bronze,u,96,1)
    sleeve['解锁方向']='向车体固定母座上提套筒 +Z 4.3 mm；保持上提，向下拔公插。'
    sleeve['释放行程_mm']=4.3
    for j in range(3):
        a=2*math.pi*j/3;dx,dy=math.cos(a),math.sin(a);z=138.9
        for start,radius in ((7.0,1.60),(9.15,1.84)):
            drill=solidpin('临时球孔',(px+start*dx,py+start*dy,z),(dx,dy,0),13.4-start,radius,steel,u,72)
            cut=socket.modifiers.new('阶梯球孔','BOOLEAN');cut.operation='DIFFERENCE';cut.solver='EXACT';cut.object=drill
            bpy.context.view_layer.update()
            ev=socket.evaluated_get(bpy.context.evaluated_depsgraph_get())
            old=socket.data;socket.data=bpy.data.meshes.new_from_object(ev)
            socket.modifiers.remove(cut);bpy.data.objects.remove(drill,do_unlink=True)
            if old.users==0:bpy.data.meshes.remove(old)
        center=Vector((px+9.922*dx,py+9.922*dy,z))
        n=20;r=1.73;vertices=[center+Vector((0,0,r))]
        for row in range(1,12):
            t=math.pi*row/12
            for k in range(n):
                phi=2*math.pi*k/n
                vertices.append(center+Vector((r*math.sin(t)*math.cos(phi),r*math.sin(t)*math.sin(phi),r*math.cos(t))))
        vertices.append(center-Vector((0,0,r)))
        faces=[(0,1+k,1+(k+1)%n) for k in range(n)]
        for row in range(10):
            off=1+row*n
            faces.extend((off+k,off+n+k,off+n+(k+1)%n,off+(k+1)%n) for k in range(n))
        off=1+10*n;faces.extend((len(vertices)-1,off+(k+1)%n,off+k) for k in range(n))
        ball=make('快接锁珠'+str(j+1),vertices,faces,steel,u)
        for f in ball.data.polygons:f.use_smooth=True
    # Sleeve return spring sits outside the relieved steel body. Wire is closed at both ends.
    vs=[];fs=[];turns=3.5;steps=96
    for i in range(steps+1):
        a=i/steps*turns*math.tau;c=Vector((px+10.75*math.cos(a),py+10.75*math.sin(a),152.30+7.50*i/steps))
        for j in range(10):
            t=math.tau*j/10
            vs.append(c+Vector((.400*math.cos(t)*math.cos(a),.400*math.cos(t)*math.sin(a),.400*math.sin(t))))
    for i in range(steps):
        off=i*10;fs.extend((off+j,off+(j+1)%10,off+10+(j+1)%10,off+10+j) for j in range(10))
    fs.extend([tuple(reversed(range(10))),tuple(range(steps*10,steps*10+10))])
    spring=make('滑套复位弹簧',vs,fs,steel,u)
    for f in spring.data.polygons:f.use_smooth=True
    axis('弹簧止推圈',(px,py,156.2),(0,0,1),[(0,13.15,11.95),(4,13.15,11.95),
        (4,13.15,9.66),(4.48,13.15,9.66)],steel,u,96)
    clip('母座沟槽止挡卡环',px,py,160.68,161.50,9.20,11.15,steel,u)
    # An elastomer seal is backed by the bore shoulder, compressed against the inserted male face.
    axis('快接端面密封',(px,py,144),(0,0,1),[(0,9.05,7.05),(1.1,9.05,7.05)],rubber,u)
    axis('穿板座与锁母',(px,py,165),(0,0,1),[(0,14,9.6),(4,14,9.6),(4.5,11,9.6),(7,11,9.6),(7.5,14,9.6),(11,14,9.6)],steel,u,6)
    axis('供气穿板吊耳',(px,py,169),(0,0,1),[(0,15.5,11.0),(3,15.5,11.0)],alloy,u)
    prismatic('穿板耳折弯支架',[(-494,138),(-486,138),(-473.6,168),(-472.5,169),(-472.5,172),(-475,172)],
              py-2,py+2,'Y',alloy,u,.45)
    # The bracket foot touches the fixed duct flange only, keeping the quick-release joint free.
    box('穿板耳安装根',-497,-488,py-2,CY-29,138.3,142,alloy,u)

    for o in col.objects:
        o['系统']='侧吸快拆 / 净气回风'
        o['paved_group']='可拆吸头'
    return col
