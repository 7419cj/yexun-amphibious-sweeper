"""RevM main-brush cartridge. Input dimensions in mm. Commercial selections require wet-load tests."""
from math import sin, cos, pi, tau, acos, tan, radians
import bpy
import bmesh
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

X=-700.0
Z=138.0
COLLECTION='铺装滚刷 / 支承与传动'


def fit_vehicle(scene):
    from cassette_interfaces import finish
    if scene.collection.children.get(COLLECTION):
        raise RuntimeError('Main-brush cartridge already fitted')
    collection=bpy.data.collections.new(COLLECTION)
    scene.collection.children.link(collection)
    for name in ('pickup_drum','roller_gearmotor','roller_encoder'):
        old=scene.objects[name]
        for c in list(old.users_collection):
            if c in list(scene.collection.children_recursive) and not c.library:c.objects.unlink(old)
    steel=finish('PVBrush / 不锈钢轴及滚道',(.38,.43,.44),.86,.26)
    silver=finish('PVBrush / 金属喷丸',(.35,.39,.38),.76,.38)
    bronze=finish('PVBrush / 铜橙维修识别',(.45,.175,.054),.68,.31)
    iron=finish('PVBrush / 深石墨涂装',(.055,.073,.073),.53,.36)
    black=finish('PVBrush / 弹性体',(.016,.022,.024),.05,.51)
    blue=finish('PVBrush / 测速线标识',(.08,.16,.17),.31,.47)
    def mesh(n,points,faces,mat,role,edge=0,exact=False,smooth=False):
        d=bpy.data.meshes.new(n)
        d.from_pydata([tuple(v*.001 for v in p) for p in points],[],faces)
        d.update()
        bm=bmesh.new();bm.from_mesh(d);bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(d);bm.free()
        o=bpy.data.objects.new(n if exact else 'PVBrush.'+n,d);collection.objects.link(o)
        d.materials.append(mat);o['brush_role']=role
        if smooth:
            for f in d.polygons:f.use_smooth=True
        if edge:
            mod=o.modifiers.new('机加工圆边','BEVEL');mod.width=edge*.001;mod.segments=3
            mod=o.modifiers.new('端面法线','WEIGHTED_NORMAL');mod.keep_sharp=True
        return o
    def circle(cx,cy,r,n=48):
        return [(cx+r*cos(tau*j/n),cy+r*sin(tau*j/n)) for j in range(n)]
    def roundrect(cx,cy,w,h,r=3):
        pts=[]
        for i,(u,v) in enumerate(((1,1),(-1,1),(-1,-1),(1,-1))):
            for k in range(7):
                a=i*pi/2+k*pi/12
                pts.append((cx+u*(w*.5-r)+r*cos(a),cy+v*(h*.5-r)+r*sin(a)))
        return pts
    def inside(point,poly):
        x,y=point
        return sum(((a[1]>y)!=(b[1]>y)) and x < a[0]+(b[0]-a[0])*(y-a[1])/(b[1]-a[1])
                   for a,b in zip(poly,poly[1:]+poly[:1]))%2
    def plate(n,outer,holes,a,b,mat,role,axis='Y',edge=.35):
        # A constrained planar tessellation leaves genuine through-bores for screws and shafts.
        coords=[];edges=[]
        for loop in [outer]+holes:
            start=len(coords);coords.extend(Vector(p) for p in loop)
            edges.extend((start+j,start+(j+1)%len(loop)) for j in range(len(loop)))
        pts,_,tri,*_=delaunay_2d_cdt(coords,edges,[],0,.000005)
        count=len(pts);faces=[]
        for t in tri:
            ctr=sum((pts[i] for i in t),Vector((0,0)))/len(t)
            if inside(ctr,outer) and not any(inside(ctr,h) for h in holes):
                faces.extend([tuple(reversed(t)),tuple(i+count for i in t)])
        boundary={}
        for t in faces[::2]:
            for i,j in zip(t,t[1:]+t[:1]):
                k=tuple(sorted((i,j)));boundary[k]=boundary.get(k,0)+1
        faces.extend((i,j,j+count,i+count) for (i,j),mult in boundary.items() if mult==1)
        xyz=[(p.x,d,p.y) if axis=='Y' else (p.x,p.y,d) for d in (a,b) for p in pts]
        return mesh(n,xyz,faces,mat,role,edge)
    def turn(n,cx,cz,profile,mat,role,exact=False,axis='Y',sides=64):
        points=[];rows=[];faces=[]
        for pos,r in profile:
            row=[]
            for j in range(sides if r>0 else 1):
                a=tau*j/sides;u=cx+r*cos(a);v=cz+r*sin(a)
                row.append(len(points));points.append((u,pos,v) if axis=='Y' else (u,v,pos))
            rows.append(row)
        for lo,hi in zip(rows,rows[1:]+rows[:1]):
            for j in range(sides):
                k=(j+1)%sides
                if len(lo)==1 and len(hi)==1:continue
                if len(lo)==1:faces.append((lo[0],hi[j],hi[k]))
                elif len(hi)==1:faces.append((lo[j],hi[0],lo[k]))
                else:faces.append((lo[j],lo[k],hi[k],hi[j]))
        obj=mesh(n,points,faces,mat,role,exact=exact,smooth=True)
        for f in obj.data.polygons:
            normal=f.normal.y if axis=='Y' else f.normal.z
            if abs(normal)>.995:f.use_smooth=False
        return obj
    def ann(n,a,b,outer,inner,mat,role,cx=X,cz=Z,axis='Y',sides=64):
        return turn(n,cx,cz,[(a,inner),(a,outer),(b,outer),(b,inner)],mat,role,axis=axis,sides=sides)
    def rounded_ring(n,a,b,r,h,mat,role):
        return turn(n,X,Z,[(a,h),(a,r-.55),(a+.55,r),(b-.55,r),(b,r-.55),(b,h)],mat,role)
    def screw(n,cx,cz,a,b,headend,role,axis='Y',r=3):
        ann(n+' / 螺杆',a,b,r,0,steel,role,cx,cz,axis)
        head_a=b
        head_r=r*1.56
        plate(n+' / 内六角头',circle(cx,cz,head_r,20),[circle(cx,cz,r*.87,6)],head_a,headend,steel,role,axis,.12)
    def balls(n,y):
        # Seven exposed rolling elements lie between the mating raceways.
        vs=[];fs=[]
        for j in range(7):
            a=tau*j/7
            cx,cz=X+19.25*cos(a),Z+19.25*sin(a)
            offset=len(vs);nlon,nlat=24,12
            for q in range(1,nlat):
                t=pi*q/nlat
                for k in range(nlon):
                    u=tau*k/nlon
                    vs.append((cx+4.08*sin(t)*cos(u),y+4.08*cos(t),cz+4.08*sin(t)*sin(u)))
            poles=len(vs);vs.extend([(cx,y+4.08,cz),(cx,y-4.08,cz)])
            for k in range(nlon):
                h=(k+1)%nlon
                fs.extend([(poles,offset+k,offset+h),(poles+1,offset+(nlat-2)*nlon+h,offset+(nlat-2)*nlon+k)])
                for q in range(nlat-2):fs.append((offset+q*nlon+k,offset+q*nlon+h,offset+(q+1)*nlon+h,offset+(q+1)*nlon+k))
        mesh(n,vs,fs,steel,'balls',smooth=True)
    def tube_curve(n,points,r,mat,role):
        d=bpy.data.curves.new(n,'CURVE');d.dimensions='3D';d.bevel_depth=r*.001;d.bevel_resolution=3
        sp=d.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
        for pt,q in zip(sp.bezier_points,points):
            pt.co=Vector(q)*.001;pt.handle_left_type=pt.handle_right_type='AUTO'
        o=bpy.data.objects.new('PVBrush.'+n,d);collection.objects.link(o);d.materials.append(mat);o['brush_role']=role
    turn('pickup_drum',X,Z,[(-365,91.8),(-365,94.65),(-364.65,95),(364.65,95),(365,94.65),(365,91.8)],iron,'drum',True)
    # Integral weld-on hubs, keyed to a single turned shaft. Hub webs close the torque path to the tube wall.
    for side,y in [('L',-274),('R',266)]:
        outer=circle(X,Z,91.8,96);holes=[circle(X,Z,15.01,64)]
        for j in range(6):
            a=tau*j/6;holes.append(circle(X+60*cos(a),Z+60*sin(a),15,28))
        plate(side+' / 轮辐盘',outer,holes,y,y+8,iron,'rotor')
        ann(side+' / 焊接轮毂',y-6,y+14,30,15.01,silver,'hub')
    # Solid shaft with truthful key flats over the two hub stations, and a longitudinal key crossing each interface.
    keyed_spans=[(-280,-260),(260,280)]
    sections=[(-358,0),(-358,11.7),(-357.2,12.5),(-347.2,12.5),(-347.2,11.68),(-346.12,11.68),(-346.12,12.5),(-331,12.5),(-331,15),
              (-280,15),(-260,15),(260,15),(280,15),(301,15),(301,12.5),(316.12,12.5),(316.12,11.68),(317.15,11.68),(317.15,12.5),(317.2,11),(337,11),(337,0)]
    # Create cut keyseats via exact boolean differences on user-editable solids.
    shaft=turn('阶梯通轴',X,Z,sections,steel,'shaft')
    for title,y0,y1 in [('L / 轴用挡圈',-347.16,-346.16),('R / 轴用挡圈',316.15,317.12)]:
        a=[radians(15+i*330/90) for i in range(91)]
        sec=[(X+r*cos(u),Z+r*sin(u)) for r,angles in [(11.71,a[::-1]),(15.6,a)] for u in angles]
        holes=[circle(X+13.7*cos(u),Z+13.7*sin(u),.66,14) for u in (a[0]+.075,a[-1]-.075)]
        plate(title,sec,holes,y0,y1,iron,'retainer',edge=.08)
    def pocket(obj,name,x0,x1,y0,y1,z0,z1):
        from cassette_interfaces import Parts
        cutter=Parts(collection).box('PVBrush.Tool.'+name,tuple(v*.001 for v in ((x0+x1)/2,(y0+y1)/2,(z0+z1)/2)),tuple(v*.001 for v in (x1-x0,y1-y0,z1-z0)),iron,edge=0)
        mod=obj.modifiers.new(name,'BOOLEAN');mod.operation='DIFFERENCE';mod.object=cutter
        dg=bpy.context.evaluated_depsgraph_get();dg.update()
        newmesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        obj.modifiers.remove(mod);obj.data=newmesh
        bpy.data.objects.remove(cutter,do_unlink=True)
    for side,(a,b) in zip(('L','R'),keyed_spans):
        pocket(shaft,'轴键槽'+side,X-2.51,X+2.51,a-.02,b+.02,Z+12.5,Z+18)
        for n in ('轮辐盘','焊接轮毂'):
            hub=collection.objects['PVBrush.'+side+' / '+n]
            pocket(hub,'毂键槽'+side,X-2.51,X+2.51,a-.03,b+.03,Z+12.4,Z+17.55)
        plate(side+' / 平键',roundrect(X,Z+15,5,5,.35),[],a,b,bronze,'key',edge=.08)
    # Bearing envelopes are 25 × 52 × 15 mm. The non-drive-side outer ring can float axially.
    for side,sy,centre in [('L',-1,-338.5),('R',1,308.5)]:
        lo,hi=centre-7.5,centre+7.5
        inner=[(lo,12.5),(lo,16.55),(centre-3.0,16.55)]
        outside=[(lo,26),(hi,26),(hi,22),(centre+3.1,22)]
        for j in range(17):
            t=3.0-6*j/16
            outside.append((centre+t,19.25+(4.17**2-t*t)**.5))
        for j in range(17):
            t=-3.0+6*j/16
            inner.append((centre+t,19.25-(4.17**2-t*t)**.5))
        turn(side+' / 轴承内圈',X,Z,inner+[(hi,16.55),(hi,12.5)],steel,'inner_race')
        turn(side+' / 轴承外圈',X,Z,outside+[(lo,22)],silver,'outer_race')
        balls(side+' / 七粒滚动体',centre)
        for j in (-1,1):
            y=centre+j*6.3;ann(side+' / 防溅密封'+str(j),y-.64,y+.64,22.15,16.70,black,'seal')
            # Two retaining shoulders and bridge strips form the cage around the rolling elements.
            ann(side+' / 保持架肩'+str(j),centre+j*4.40-.32,centre+j*4.40+.32,20.15,18.35,bronze,'cage')
        for j in range(7):
            a=tau*(j+.5)/7
            x=X+19.25*cos(a);z=Z+19.25*sin(a)
            ann(side+' / 保持架连接柱'+str(j),centre-4.25,centre+4.25,.7,0,bronze,'cage',x,z,sides=12)
        # Press-in housing and cartridge flange transfer radial forces to the hanger.
        if sy>0:
            profile=[(296,19.0),(301,19.0),(301,26.01),(316,26.01),(316,29.0),(365,29.0),(365,37),(296,37)]
            flange=(365,373)
        else:
            # Removable outboard cap gives the bearing a real insertion path.
            profile=[(-365,26.07),(-330.6,26.07),(-330.6,20),(-326,20),(-326,35),(-365,35)]
            ann('L / 浮动端止动隔圈',-373.1,-347.1,26.02,20.5,iron,'retainer')
            flange=(-373,-365)
        turn(side+' / 深筒轴承座',X,Z,profile,iron,'housing')
        holes=[circle(X,Z,29 if sy>0 else 26.2)]
        bc=49.5
        for a in (45,135,225,315):
            rad=a*pi/180;holes.append(circle(X+bc*cos(rad),Z+bc*sin(rad),3.35,20))
        plate(side+' / 止口法兰',circle(X,Z,58,72),holes,*flange,silver,'flange')
        # An asymmetric yoke climbs between the guard bracket and the adjacent drive.
        # Its two top holes coincide with a bolted ear under a split saddle on the inherited chassis rail.
        # Use an annular base and a separate gusset with a concave lower edge, both welded to the sleeve flange.
        web=[(-732,177),(-735,209),(-713,241),(-680,313),(-675,324),(-626,324),(-626,305),(-658,274),(-680,226),(-665,177),(-680,187),(-700,192),(-718,188)]
        plate(side+' / 吊臂肋板',web,[],sy*365.3,sy*372.7,iron,'hanger',edge=.9)
        # Horizontal clamp halves sandwich the unmodified 56 x 66 mm longitudinal rail.
        cy=332*sy;cx=-651
        railholes=[(cx+dx,cy+dy) for dx in (-15,15) for dy in (-36,36)]
        outline=roundrect(cx,cy,55,88,4)
        holes=[circle(hx,hy,3.4,20) for hx,hy in railholes]
        for a,b,title in [(324,331,'下夹板'),(397,403,'上夹板')]:
            plate(side+' / '+title,outline,holes,a,b,silver,'clamp','Z',.45)
        for j,(hx,hy) in enumerate(railholes):
            bottom=321.5 if sy>0 and hy>360 else 324
            screw(side+' / 夹紧螺栓'+str(j),hx,hy,bottom-6,403,407,'fastener','Z')
            ann(side+' / 锁紧螺母'+str(j),bottom-4.4,bottom,5.77,3.04,iron,'fastener',hx,hy,'Z',6)
        for j,a in enumerate((45,135,225,315)):
            hx=X+bc*cos(a*pi/180);hz=Z+bc*sin(a*pi/180)
            if sy>0:
                screw(side+' / 法兰连接螺钉'+str(j),hx,hz,385,365,361,'fastener')
            else:
                screw(side+' / 法兰连接螺钉'+str(j),hx,hz,-365,-376,-380,'fastener')
    # The +Y drive is direct and concentric. Each metal hub has three separate jaws.
    # Re-entrant shaft/coupler geometry is retained in section and editable in the assembly.
    inner_coupling=ann('联轴器 / 刷轴轮毂',318.0,326,22,11,bronze,'coupling')
    outer_coupling=ann('联轴器 / 输出轮毂',343,355,22,8,steel,'coupling')
    for j in range(3):
        for n,ang,y0,y1,mat,role,half in [
            ('刷侧爪',j*120,326,342,bronze,'coupling',14),
            ('机侧爪',j*120+60,327,343,steel,'coupling',14),
            ('弹性星块A',j*120+30,326.5,342.5,black,'elastomer',15),
            ('弹性星块B',j*120+90,326.5,342.5,black,'elastomer',15)]:
            angles=[(ang-half+2*half*k/8)*pi/180 for k in range(9)]
            sector=[(X+r*cos(a),Z+r*sin(a)) for r,arc in [(12,angles[::-1]),(22,angles)] for a in arc]
            plate(n+str(j),sector,[],y0,y1,mat,role,edge=.12)
    output=ann('电机 / 输出轴',340,389.5,8,0,steel,'output')
    for name,driven,hub,a,b,r in [('刷端',shaft,inner_coupling,318,326,11),('机端',output,outer_coupling,343,355,8)]:
        half=2 if name=='刷端' else 1.5
        pocket(driven,name+'轴键槽',X-half-.02,X+half+.02,a-.02,b+.02,Z+r-half,Z+r+half+1)
        pocket(hub,name+'毂键槽',X-half-.02,X+half+.02,a-.02,b+.02,Z+r-half-.03,Z+r+half+.07)
        plate(name+' / 联轴器传动键',roundrect(X,Z+r,2*half,2*half,.16),[],a,b,steel,'key',edge=.05)

    # Replace the old cylindrical reservation, keeping its 128 mm / 76 mm envelope.
    bolt_holes=[circle(X+49.5*cos(i*pi/180),Z+49.5*sin(i*pi/180),3.35,20) for i in (45,135,225,315)]
    plate('电机 / 前安装法兰',circle(X,Z,60,72),[circle(X,Z,22)]+bolt_holes,373,376,iron,'motor_mount')
    ann('电机 / 端面止口',373,376.3,21,8.2,iron,'motor_mount')
    fixed_holes=[circle(X+39*cos(tau*j/3),Z+39*sin(tau*j/3),1.72,16) for j in range(3)]
    plate('电机 / 减速前盖',circle(X,Z,61,72),[circle(X,Z,10.0,48)]+bolt_holes+fixed_holes,376.3,386,iron,'motor_mount')
    ann('电机 / 输出轴套',376.3,386,10,8.02,bronze,'gearbox')
    turn('roller_gearmotor',X,Z,[(386,42.04),(386,61),(390,61),(393,57),(395,54),(431,54),(435,51),(438,42),(440,38),(440,13),(432,13),(432,42.04)],iron,'motor_shell',True)
    # Packaging hypothesis: a fixed ring, three planets and a sun all share module and pressure angle.
    # The carrier is integral with the output shaft. The commercial motor ratio remains to be selected.
    module=1.25
    def teeth(cx,cz,count,phase=0,internal=False):
        pitch_r=module*count/2;base=pitch_r*cos(pi/9)
        tip=pitch_r+(-module if internal else module)
        root=pitch_r+(module*1.25 if internal else -module*1.25)
        def half_width(r):
            ang=acos(min(1,base/r))
            involute=(tan(ang)-ang)-(tan(pi/9)-pi/9)
            return pi/(2*count)+(involute if internal else -involute)-.0018
        pts=[]
        for j in range(count):
            a=tau*j/count+phase
            curve=[(root,-pi/count)]
            for side in (-1,1):
                seq=range(7) if side==-1 else reversed(range(7))
                for k in seq:
                    r=root+(tip-root)*k/6;curve.append((r,side*half_width(r)))
            for r,h in curve:pts.append((cx+r*cos(a+h),cz+r*sin(a+h)))
        return pts
    plate('减速 / 固定内齿圈 54',circle(X,Z,42,96),[teeth(X,Z,54,internal=True)]+fixed_holes,390,398,steel,'ring_gear',edge=.022)
    # Three spacers carry the ring fixation from the front endbell to the gearplane.
    for j in range(3):
        a=tau*j/3;xx=X+39*cos(a);zz=Z+39*sin(a)
        ann('减速 / 齿圈隔套'+str(j),386,390,2.55,1.70,silver,'gearbox',xx,zz)
        screw('减速 / 齿圈定位'+str(j),xx,zz,396.8,376.3,373.4,'gearbox',r=1.55)
    plate('减速 / 一体输出行星架',circle(X,Z,27.5,72),
          [circle(X,Z,8),*[circle(X+22.5*cos(tau*j/3),Z+22.5*sin(tau*j/3),2.50,30) for j in range(3)]],
          386.7,389.5,bronze,'carrier',edge=.18)
    for j in range(3):
        a=tau*j/3;xx=X+22.5*cos(a);zz=Z+22.5*sin(a)
        plate('减速 / 行星轮 '+str(j+1),teeth(xx,zz,18,pi/18),[circle(xx,zz,3.5,36)],390.3,397.7,steel,'planet',edge=.022)
        ann('减速 / 行星销 '+str(j+1),386.7,398.8,2.5,0,silver,'planet_pin',xx,zz)
        ann('减速 / 行星衬套 '+str(j+1),390.3,397.7,3.5,2.52,bronze,'planet_pin',xx,zz)
    # Integral sun shaft drives sun teeth at one end and the motor rotor at the other.
    plate('减速 / 太阳轮 18',teeth(X,Z,18),[circle(X,Z,5)],390.3,397.7,steel,'sun',edge=.022)
    ann('电机 / 转子轴',390.3,454,5,0,steel,'sun')
    ann('电机 / 转子铁芯',400.4,429.7,24.5,5,iron,'motor_core')
    ann('电机 / 定子叠片',400.2,430,42.00,30.8,steel,'motor_core')
    for j in range(12):
        a=tau*j/12
        ann('电机 / 绕组线包'+str(j),401.5,429.1,3.8,1.25,bronze,'motor_core',X+29.1*cos(a),Z+29.1*sin(a))
    ann('电机 / 轴尾支承',432,440,13,5.03,steel,'motor_core')
    for j in range(5):
        a=396+j*6.9
        rounded_ring('电机 / 环形散热筋'+str(j),a,a+2.1,64,53.8,silver if j==0 else iron,'motor_fin')
    turn('roller_encoder',X,Z,[(440,31.0),(440,35),(442,38),(451,38),(454,34),(454,31.0)],black,'encoder',True)
    cable_holes=[circle(X-19,Z+8,6.2,28),circle(X+14,Z+12,4.1,28)]
    plate('编码端 / 穿线端盖',circle(X,Z,33.7,64),cable_holes,454,456,iron,'encoder')
    ann('编码端 / 轴尾磁环',441,446,15.6,5,black,'encoder_target')
    plate('编码端 / 霍尔板',roundrect(X+12,Z+3,15,12,1.6),[],447.1,448.3,blue,'encoder_target')
    plate('编码端 / 霍尔封装',roundrect(X+12,Z+3,3,3,.3),[],446.65,447.1,iron,'encoder_target')
    for xx in (X+7,X+17):
        ann('编码端 / 板支柱',448.3,454,1.7,0,silver,'encoder',xx,Z-1)
    for j in (0,1,2):
        a=j*tau/3
        ann('编码端 / 端盖螺钉'+str(j),454,456.4,2.3,0,silver,'encoder',X+25*cos(a),Z+25*sin(a),sides=12)
    # Endcap cable outlets stay outside the shaft projection and are strain-relieved at the frame clamp.
    for name,hx,hz,r,mat in [('动力',X-19,Z+8,4.0,black),('测速',X+14,Z+12,2.4,blue)]:
        ann(name+' / 密封接头',454,466,1.65*r+2,1.07*r,iron,'connector',hx,hz,sides=6)
        ann(name+' / 锁紧螺母',464,471,1.6*r+2,1.07*r,bronze,'connector',hx,hz,sides=6)
        turn(name+' / 应力释放尾套',hx,hz,[(470,1.02*r),(470,1.65*r),(475,1.68*r),(484,1.15*r),(487,1.1*r),(487,1.02*r)],black,'connector')
        shift=-6 if name=='动力' else 7
        path=[(hx,477,hz),(hx,491,hz),(hx+5,503,hz+13),(-675+shift,478,217),(-657+shift,402,291),(-650+shift,385.15,319),(-650+shift,384.2,333),(-647+shift,382,351)]
        tube_curve(name+' / 短尾线',path,r,mat,'harness')
    ann('L / 端盖密封',-375.3,-373,52,26,black,'cap')
    plate('L / 盲端检修盖',circle(X,Z,56,72),bolt_holes,-376,-373.1,iron,'cap')
    # Fixed-side positioning ring is assembled from the cartridge end.
    ann('R / 固定端压环',316,319,29.0,23.7,silver,'retainer')
    # A clamp on each flying lead holds the wet-service loop at its frame exit.
    leads=[('动力',-6,4),('测速',7,2.4)]
    holes=[circle(xx,368,3.4,24) for xx in (-666,-636)]
    holes.extend(circle(-650+dx,385,wire_r+2.0,24) for _,dx,wire_r in leads)
    plate('线束 / 共用夹持支板',roundrect(-651,377,53,32,3),holes,321.5,324,silver,'connector','Z')
    for nm,dx,wire_r in leads:
        cx=-650+dx
        ann(nm+' / 穿板护线套',321.5,324,wire_r+1.95,wire_r+.35,black,'connector',cx,385,'Z')
        ann(nm+' / 护线凸缘',324,326,wire_r+3.1,wire_r+.35,black,'connector',cx,385,'Z')
    # The legacy inner lip straddled the rotating strip envelope at some angles.
    # Machine the relief into the existing cover and retain the end mounting lands outside the sweep.
    old=scene.objects['front_guard']
    guard=old.copy();guard.data=old.data.copy()
    for c in list(old.users_collection):
        if c in list(scene.collection.children_recursive) and not c.library:c.objects.unlink(old)
    collection.objects.link(guard)
    guard.name='front_guard';guard['brush_role']='guard'
    bm=bmesh.new();bm.from_mesh(guard.data)
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=.000001)
    open_edges=[e for e in bm.edges if e.is_boundary]
    if open_edges:bmesh.ops.holes_fill(bm,edges=open_edges,sides=0)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:]);bm.to_mesh(guard.data);bm.free()
    cutter=turn('扫掠避让工具',X,Z,[(-366,0),(-366,140.5),(366,140.5),(366,0)],iron,'temporary',sides=240)
    def relieve(tool,label):
        mod=guard.modifiers.new(label,'BOOLEAN')
        mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
        dg=bpy.context.evaluated_depsgraph_get();dg.update()
        result=bpy.data.meshes.new_from_object(guard.evaluated_get(dg),depsgraph=dg)
        guard.modifiers.remove(mod);guard.data=result
        bpy.data.objects.remove(tool,do_unlink=True)
    relieve(cutter,'刷条内侧避让')
    # The bridge top lies at z=252. Retain the overhanging central lip within
    # the bridge's rounded opening and relieve only its hidden seat by 1.5 mm.
    # 2 mm in-plane setback from the bridge opening allows assembly clearance.
    u=[(-855,-430),(-700,-430),(-700,-381)]
    for cx,cy,start,stop in [(-828,-369,-90,-180),(-828,369,180,90)]:
        for k in range(13):
            a=radians(start+(stop-start)*k/12)
            u.append((cx+12*cos(a),cy+12*sin(a)))
    u.extend([(-700,381),(-700,430),(-855,430)])
    n=len(u);ends=[tuple(reversed(range(n))),tuple(range(n,2*n))]
    faces=ends+[(j,(j+1)%n,n+(j+1)%n,n+j) for j in range(n)]
    cutter=mesh('侧刷桥下座避让工具',[(x,y,z) for z in (233,253.5) for x,y in u],faces,iron,'temporary')
    relieve(cutter,'安装桥贴靠面内铣')
    return collection
