"""Editable M04 conveyor detail. Dimensions in mm. All new interfaces are design assumptions."""
import math
import bpy
from mathutils import Vector, geometry
from cassette_interfaces import Parts, finish

PREFIX="Paved.Belt."
GROUP="M04 / 斜输送动力与支承"
SHIFT_X=26
SHIFT_Z=73
DEG=math.radians(38)
C,S=math.cos(DEG),math.sin(DEG)
REPLACED=('conveyor_cheek_0','conveyor_cheek_1','belt_pulley_0','belt_pulley_1','belt_motor')


def xyz(u,y,n):
    """u follows the 38° centre line, n points from the return to the carry strand."""
    return Vector(((-159+SHIFT_X+u*C-n*S)*.001,y*.001,(535+SHIFT_Z+u*S+n*C)*.001))


def circle(u,n,r,k=40):
    return [(u+r*math.cos(math.tau*i/k),n+r*math.sin(math.tau*i/k)) for i in range(k)]


def capsule(u,n,r,half):
    return [(u+half+r*math.cos(math.radians(a)),n+r*math.sin(math.radians(a))) for a in range(-90,91,10)]+[(u-half+r*math.cos(math.radians(a)),n+r*math.sin(math.radians(a))) for a in range(90,271,10)]


def rect(u,n,w,h):
    return [(u-w/2,n-h/2),(u+w/2,n-h/2),(u+w/2,n+h/2),(u-w/2,n+h/2)]


def inside(p,poly):
    x,z=p
    return sum((a[1]>z)!=(b[1]>z) and x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0]
               for a,b in zip(poly,poly[1:]+poly[:1]))%2


def key_profile(mode):
    # Matched 6 mm keyway. Flanks are explicit vertices on both shaft and hub.
    r=10.
    a=math.acos(3/r)
    pts=[(r*math.cos(a-(2*math.pi-2*(math.pi/2-a))*i/72),
          r*math.sin(a-(2*math.pi-2*(math.pi/2-a))*i/72)) for i in range(73)]
    z=8 if mode=='shaft' else 12.1
    return pts+[(-3,z),(3,z)]


def make_plate(fab,name,boundary,holes,y0,y1,mat,edge=.5,rail_relief=False,project=xyz):
    # Constrained triangulation keeps the pin, mounting and slot apertures through the solid.
    def ccw(poly):
        area=sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1]))
        return poly if area>0 else list(reversed(poly))
    out=ccw(boundary);holes=[ccw(h) for h in holes];loops=[out]+holes
    points=[Vector(p) for loop in loops for p in loop]
    edges=[];j=0
    for loop in loops:
        edges.extend((j+i,j+(i+1)%len(loop)) for i in range(len(loop)));j+=len(loop)
    if rail_relief:
        # 3.5 mm deep local rebates at the crossed chassis rail, with 2 mm vertical clearance.
        for railz in (329,399):
            j=len(points)
            for u in (-850,850):points.append(Vector((u,(railz-535-SHIFT_Z-u*S)/C)))
            edges.append((j,j+1))
    vv,_,tri,*_=geometry.delaunay_2d_cdt(points,edges,[],1,1e-5)
    vv=[(v.x,v.y) for v in vv]
    y0,y1=sorted((y0,y1));faces=[];verts=[];index={};interface={}
    def vertex(i,y):
        k=(i,y)
        if k not in index:
            index[k]=len(verts);verts.append(project(vv[i][0],y,vv[i][1]))
        return index[k]
    for t in tri:
        mid=tuple(sum(vv[i][a] for i in t)/len(t) for a in range(2))
        if not inside(mid,out) or any(inside(mid,h) for h in holes):continue
        z=535+SHIFT_Z+mid[0]*S+mid[1]*C
        lo,hi=y0,y1
        if rail_relief and 329<z<399:
            if hi<0:lo+=3.5
            else:hi-=3.5
        faces.extend([tuple(vertex(i,lo) for i in t),tuple(vertex(i,hi) for i in reversed(t))])
        for i,j in zip(t,t[1:]+t[:1]):
            pair=tuple(sorted((i,j)))
            if pair not in interface:interface[pair]=(i,j,lo,hi);continue
            _,_,lo2,hi2=interface.pop(pair)
            for l,h,sign in [(min(lo,lo2),max(lo,lo2),lo<lo2),(min(hi,hi2),max(hi,hi2),hi>hi2)]:
                if h-l<1e-8:continue
                wall=(vertex(i,l),vertex(i,h),vertex(j,h),vertex(j,l))
                faces.append(wall if sign else tuple(reversed(wall)))
    for i,j,lo,hi in interface.values():
        faces.append((vertex(i,lo),vertex(i,hi),vertex(j,hi),vertex(j,lo)))
    return fab.mesh(PREFIX+name,verts,faces,mat,edge=edge*.001)

def make_cheek(fab,sid,side,frame,extra_holes=()):
    drive=550;tail=-550
    outer=rect(15*S,15*C,1160,125)
    bracket_stations=(-100,102)
    mount_holes=[circle(u+d,-32,3.4,24) for u in bracket_stations for d in (-12,12)]
    # Slots are along the belt, with 5 mm of adjustment on either side of nominal.
    tension_slots=[capsule(tail+18,k,4.3,5) for k in (-28,28)]
    drive_holes=[circle(drive+d,z,3.4,24) for d,z in ((-22,-24),(22,-24),(-22,24),(22,24))]
    holes=[circle(drive,0,13),capsule(tail,0,13,5)]+drive_holes+tension_slots+mount_holes
    holes += [circle(tail+60,z,2.7,20) for z in (-18,-4)]
    return make_plate(fab,'侧板.'+sid,outer,holes+list(extra_holes),side*284,side*306,frame,1.2,rail_relief=True)


def install(scene):
    """Called after the M.2 machine and intake are linked into the RevM scene."""
    if scene.collection.children.get(GROUP):
        return
    from mathutils import Matrix
    col=bpy.data.collections.new(GROUP)
    scene.collection.children.link(col)
    retained=['incline_belt']+[o.name for o in scene.objects if o.name.startswith('belt_flight_')]
    for name in list(REPLACED)+retained:
        old=scene.objects[name]
        if name in retained:
            ob=old.copy();ob.parent=None
            ob.name=PREFIX+('闭环输送带' if name=='incline_belt' else '横挡板.'+name.split('_')[-1])
            ob['M04原零件']=name
            col.objects.link(ob)
            ob.matrix_world=Matrix.Translation(Vector((SHIFT_X*.001,0,SHIFT_Z*.001)))@old.matrix_world
        for oc in list(old.users_collection):
            if not oc.library and oc in list(scene.collection.children_recursive)+[scene.collection]:
                oc.objects.unlink(old)
    fab=Parts(col)
    steel=finish('M04 / 磨制不锈轴与紧固件',(.45,.49,.49),.84,.25)
    frame=finish('M04 / 喷砂阳极侧板',(.27,.32,.32),.70,.34)
    black=finish('M04 / 石墨轴承座',(.039,.061,.060),.63,.34)
    copper=finish('M04 / 调整与快拆识别',(.46,.18,.056),.69,.30)
    rubber=finish('M04 / 接触密封及线缆',(.017,.023,.021),.03,.51)

    from functools import partial
    plate=partial(make_plate,fab)

    def axis(name,u,n,y0,y1,r,mat,hole=0,steps=48):
        return fab.shaft(PREFIX+name,xyz(u,y0,n),xyz(u,y1,n),r*.001,mat,bore=hole*.001,n=steps)
    def along(name,a,b,r,mat,steps=32,bore=0):
        return fab.shaft(PREFIX+name,xyz(*a),xyz(*b),r*.001,mat,bore=bore*.001,n=steps)
    def shift(poly,u):return [(u+x,z) for x,z in poly]
    def key(name,u,y0,y1):
        plate(name,rect(u,10,5.95,4),[],y0,y1,steel,.08)
    def tagged(ob,kind):
        ob['M04接口']=kind
        return ob

    drive=550;tail=-550
    bracket_stations=(-100,102)
    for side in (-1,1):
        sid='左' if side<0 else '右'
        cheek=make_cheek(fab,sid,side,frame)
        tagged(cheek,'原侧板外廓，含尾轮调节槽')
        for station in bracket_stations:
            u=station
            a=xyz(u,0,-32)
            x=a.x*1000;z=a.z*1000
            # Feet and lower keepers clamp around the existing 56 × 66 longitudinal rail.
            def clamp_block(label,zc,depth):
                taps=[circle(x+dx,-side*pos,3.1,24) for dx in (-24,24) for pos in (294.5,369.5)]
                return plate(label+'.'+sid,rect(x,-side*332,72,92),taps,zc-depth/2,zc+depth/2,
                             frame,.55,project=lambda px,h,ny:Vector((px*.001,-ny*.001,h*.001)))
            clamp_block('纵梁鞍座',400,6);clamp_block('纵梁下压板',328,6)
            for xbolt in (x-24,x+24):
                for yy in (294.5,369.5):
                    yy*=side
                    fab.shaft(PREFIX+'鞍座.侧抱杆',(xbolt*.001,yy*.001,.324),(xbolt*.001,yy*.001,.407),.0028,steel)
                    fab.shaft(PREFIX+'鞍座.锁紧螺母',(xbolt*.001,yy*.001,.403),(xbolt*.001,yy*.001,.408),.0052,black,n=6)
            # Gusset foot is welded to the upper saddle; shoulder screws enter tapped cheek holes.
            top1=xyz(u-22,0,-35);top2=xyz(u+22,0,-35)
            gusset=[((x-28)*.001,.403),((x+28)*.001,.403),(top2.x,top2.z+.016),(top1.x,top1.z+.016)]
            def local(px,pz):
                dx=px*1000-(-159+SHIFT_X);dz=pz*1000-(535+SHIFT_Z)
                return (dx*C+dz*S,-dx*S+dz*C)
            plate('车架.承力立耳.'+sid,[local(px,pz) for px,pz in gusset],
                  [circle(u+du,-32,3.4,24) for du in (-12,12)],side*306,side*314,frame,.8)
            for off in (-12,12):
                axis('车架.侧板支承螺钉.'+sid,u+off,-32,side*296,side*314,3,steel,steps=24)
                axis('车架.六角头.'+sid,u+off,-32,side*314,side*319,5.4,black,steps=6)
        for u,tag in ((tail,'张紧端'),(drive,'驱动端')):
            tag+='.'+sid
            # Both bearing/seat axes coincide with the drum. The bearing outer race is pressed into a cartridge.
            if u==tail:
                outline=[(u-27,-18),(u-16,-36),(u+26,-36),(u+36,-24),(u+36,24),(u+26,36),(u-16,36),(u-27,18)]
                holes=[circle(u,0,21,48)]+[circle(u+18,z,4.3,24) for z in (-28,28)]
                positions=[(18,-28),(18,28)]
            else:
                outline=rect(u,0,62,65)
                holes=[circle(u,0,21,48)]+[circle(u+d,z,3.4,24) for d,z in ((-22,-24),(22,-24),(-22,24),(22,24))]
                positions=[(-22,-24),(22,-24),(-22,24),(22,24)]
            plate('轴承座.'+tag,outline,holes,side*306,side*320,black,1.2)
            for du,z in positions:
                if side>0 and u==drive:continue  # four shared bolts retain both the drive flange and its cartridge
                axis('座固定螺钉.'+tag,u+du,z,side*295,side*321,(4 if u==tail else 3),steel,steps=24)
                axis('座固定螺头.'+tag,u+du,z,side*320,side*324,(6.1 if u==tail else 5),steel,steps=6)
            for part,ro,ri,d1,d2,mat in [
                ('滚道内圈',14,10,307,319,steel),('滚道外圈',21,17.8,307,319,steel),
                ('内侧密封圈',17.8,14,307.1,307.8,rubber),('外侧密封圈',17.8,14,318.2,318.9,rubber),
                ('轴向隔套',13.0,10,278,307,steel),('孔用止圈',22,18,319.1,320,black)]:
                axis(part+'.'+tag,u,0,side*d1,side*d2,ro,mat,ri)
            # 8 rolling elements lie between the two races; raceway curvature and cage design are supplier details.
            for j in range(8):
                a=j*math.pi/4
                vec=xyz(u+15.9*math.cos(a),side*313,15.9*math.sin(a))
                # revolved individual balls, rather than a cylinder pretending to be a bearing.
                nm=PREFIX+'滚动体.'+tag
                segments=12;rings=8
                vs=[vec+Vector((0,0,.0019))];fs=[]
                for t in range(1,rings):
                    ang=math.pi*t/rings
                    for q in range(segments):
                        ph=2*math.pi*q/segments
                        vs.append(vec+Vector((math.sin(ang)*math.cos(ph),math.sin(ang)*math.sin(ph),math.cos(ang)))*.0019)
                bottom=len(vs);vs.append(vec-Vector((0,0,.0019)))
                for q in range(segments):
                    qa=(q+1)%segments
                    fs.append((0,1+q,1+qa))
                    for t in range(rings-2):
                        j=1+t*segments;fs.append((j+q,j+segments+q,j+segments+qa,j+qa))
                    j=1+(rings-2)*segments;fs.append((j+q,bottom,j+qa))
                fab.mesh(nm,vs,fs,steel,smooth=True)
            if u==tail or side<0:
                axis('轴端挡圈.'+tag,u,0,side*319,side*320.5,12.2,steel,9.8)
            if u==tail:
                # Threaded abutment is fixed to the cheek; screw tip pushes on the movable block.
                anchor=plate('张紧.支座背板.'+sid,rect(u+60,-11,20,25),[circle(u+60,z,2.7,20) for z in (-18,-4)],side*306,side*311,frame,.6)
                along('张紧.螺纹座.'+sid,(u+52,side*316,-11),(u+67,side*316,-11),6.5,black,steps=6,bore=3)
                along('张紧.调节螺杆.'+sid,(u+36,side*316,-11),(u+75,side*316,-11),2.9,steel)
                along('张紧.防松螺母.'+sid,(u+67,side*316,-11),(u+71,side*316,-11),5.2,copper,steps=6,bore=3)
                for z in (-18,-4):
                    axis('张紧.支座螺钉.'+sid,u+60,z,side*297,side*312,2.5,steel)
                    axis('张紧.支座螺头.'+sid,u+60,z,side*311,side*314,4.1,steel,steps=6)
    for u,tag in ((tail,'从动'),(drive,'主动')):
        # Ø68 surface remains tangent to the Ø68 inside diameter of the existing rubber return loop.
        drum=axis(tag+'鼓.筒体',u,0,-278,278,34,black,30,96)
        tagged(drum,'原鼓轴线与皮带接触面')
        for sign in (-1,1):
            axis(tag+'鼓.内端盘',u,0,sign*258,sign*269,30,steel,17)
            if sign>0:
                plate(tag+'鼓.键槽轮毂',circle(u,0,17,72),[shift(key_profile('hub'),u)],244,278,steel,.12)
            else:
                axis(tag+'鼓.导向轮毂',u,0,-278,-244,17,steel,10)
        end=348 if u==drive else 323
        boundaries=[(-322,244,False),(244,278,True),(278,322,False)]
        boundaries += [(322,end,u==drive)]
        for start,stop,keyed in boundaries:
            if stop<=start:continue
            if keyed:
                plate(tag+'轴.平键段',shift(key_profile('shaft'),u),[],start,stop,steel,.05)
                key(tag+'轴.可拆平键',u,start+.2,stop-.2)
            else:axis(tag+'轴.磨制轴颈',u,0,start,stop,10,steel)
    # Hollow gearmotor output slides over the driven shaft key. Its lip pilots inside the motor flange.
    plate('减速端.带键输出套',circle(drive,0,17,72),[shift(key_profile('hub'),drive)],322,349,steel,.15)
    drive_flange=plate('驱动.减速器法兰',circle(drive,0,46,96),[circle(drive,0,17.5,72)]+[circle(drive+d,z,3.4,24) for d,z in ((-22,-24),(22,-24),(-22,24),(22,24))],325,330,frame,.6)
    for du,z in ((-22,-24),(22,-24),(-22,24),(22,24)):
        axis('减速端.连接螺栓',drive+du,z,296,330,3,steel)
        axis('减速端.轴肩隔柱',drive+du,z,320,325,5.2,black,3.4)
        axis('减速端.连接头',drive+du,z,330,335,5,steel,steps=6)
    axis('减速端.带油封端盖',drive,0,330,337,26.5,frame,17.5)
    axis('减速端.前箱体',drive,0,337,344,41,frame,17.5)
    axis('减速端.齿轮箱体',drive,0,344,357,48,black,17.2)
    axis('输送电机.定子壳',drive,0,357,397,59,black)
    for i in range(5):axis('输送电机.散热肋',drive,0,358+i*8,360+i*8,65,frame,59)
    axis('输送电机.后盖',drive,0,397,402.5,57,frame)
    for a in range(4):
        ang=math.radians(45+90*a);u=drive+50*math.cos(ang);n=50*math.sin(ang)
        axis('输送电机.后盖螺钉',u,n,400,402.5,3.5,black,steps=6)
    # Flanged P-05 outlet is radial, preserving the old motor's axial packaging.
    along('P05.出线座',(drive-48,379,0),(drive-62,379,0),11,frame)
    along('P05.接口锁环',(drive-62,379,0),(drive-71,379,0),8.2,copper,steps=12,bore=4)
    along('P05.弯曲护套',(drive-70,379,0),(drive-81,379,0),5.5,rubber)
    path=[(drive-80,379,0),(drive-88,378,-3),(drive-94,371,-8),(drive-102,351,-15),
          (drive-111,329,-20),(drive-123,317,-22),(drive-147,315,-22)]
    for a,b in zip(path,path[1:]):along('P05.驱动引线',a,b,3.1,rubber)
    along('P05.应力释放夹',(drive-132,315,-22),(drive-125,315,-22),5.2,black,bore=3.2)
    plate('P05.线束夹脚',rect(drive-128,-22,11,11),[],306,312,frame,.4)
    # Encoder target is fixed on the driven shaft opposite the gearmotor; a stationary face reads it.
    axis('测速.随轴磁钢杯',drive,0,-326,-322,12,copper,4.0)
    axis('测速.封装磁钢',drive,0,-326.5,-323.2,4.0,black)
    axis('测速.固定测头',drive,0,-340,-328.5,9,black)
    plate('测速.支架',rect(drive+16,0,50,11),[circle(drive,0,6,24)],-343,-340,frame,.5)
    axis('测速.支架立柱',drive+37,0,-343,-306,4.7,frame)
    along('测速.信号线密封接头',(drive,-335,7),(drive,-335,15),3.2,black)
    path=[(drive,-335,15),(drive-3,-335,21),(drive-10,-332,25),(drive-30,-316,26),(drive-52,-313,26)]
    for a,b in zip(path,path[1:]):along('测速.反馈尾线',a,b,1.8,rubber)
    scene['M04 布置假设']='原带宽552 mm、倾角38°、鼓中心距1100 mm；新轴承按20×42×12 mm布置，轴径20 mm、张紧槽±5 mm及其余新增尺寸均为假设。'
