"""Hidden side brushes: restore the torque and suspension paths at the Rev L axes.

Dimensions in this script are in millimetres. New dimensions are nominal design
assumptions. The 6003 size envelope is a bearing selection, not a supplier BOM.
"""
from math import cos, sin, pi, hypot
import bpy
from mathutils import Vector
from cassette_interfaces import finish

CX = -890.0
CY = 447.0


def install(scene):
    """Install both brush spindles, retaining the bristle geometry and the old deck."""
    col=bpy.data.collections.new('05 铺装 / 双侧刷驱动与悬置')
    scene.collection.children.link(col)
    mats={
        'cast':finish('侧刷 / 阳极氧化端盖',(.093,.132,.136),.66,.31),
        'metal':finish('侧刷 / 车削不锈钢',(.45,.50,.51),.86,.23),
        'graph':finish('侧刷 / 黑色电机表面',(.045,.061,.064),.50,.35),
        'bronze':finish('侧刷 / 维护识别',(.44,.18,.063),.67,.34),
        'rubber':finish('侧刷 / 密封橡胶',(.022,.028,.025),.04,.55),
        'poly':finish('侧刷 / 纤维增强刷盘',(.069,.081,.073),.12,.48),
        'clamp':finish('侧刷 / 隔离涂装支架',(.21,.275,.265),.53,.39)
    }
    def remove(obj):
        for c in list(obj.users_collection):
            if not c.library and c in [scene.collection,*scene.collection.children_recursive]:
                c.objects.unlink(obj)

    for n in ('brush_arm_0','brush_arm_1','brush_cap_-1','brush_cap_1',
              'brush_motor_0','brush_motor_1','side_disk_0','side_disk_1'):
        remove(scene.objects[n])
    deck=scene.objects['floating_front_deck']
    # Booleans are applied to a local copy. The historical linked library stays untouched.
    deck_copy=deck.copy();deck_copy.data=deck.data.copy()
    deck_copy.name='Side.Deck / 侧刷安装桥穿孔'
    col.objects.link(deck_copy);remove(deck)
    deck_copy['side_cutaway']=True
    skirt=scene.objects['segmented_rubber_bumper']
    skirt_copy=skirt.copy();skirt_copy.data=skirt.data.copy()
    skirt_copy.name='Side.Deck / 侧裙后缘出料口'
    col.objects.link(skirt_copy);remove(skirt);skirt_copy['side_cutaway']=True
    for skin in (deck_copy,skirt_copy):
        cut_passage(col,skin,-.842,-.51,-.383,.383,.012)
        cut_passage(col,skin,-.779,-.505,.360,.520,.009)
    # Preserve every original bristle tip; only move the moulded root inboard to the smaller carrier.
    template=scene.objects['side_tuft_1_0']
    tuft=template.data.copy()
    for vertex in tuft.vertices:
        x,y,z=template.matrix_world@vertex.co
        x-=CX*.001;y-=CY*.001
        r=hypot(x,y);factor=max(0.,min(1.,(.213-r)/(.213-.118)))
        scale=(r-.033*factor)/r
        vertex.co=(x*scale,y*scale,z)
    tuft.update()
    for i,sign in enumerate((-1,1)):
        for j in range(18):
            old=scene.objects['side_tuft_'+str(i)+'_'+str(j)]
            remove(old)
            ob=bpy.data.objects.new('Side.'+('L' if sign>0 else 'R')+'.尼龙刷束_'+str(j),tuft)
            col.objects.link(ob);ob.location=(CX*.001,sign*CY*.001,0);ob.rotation_euler.z=2*pi*j/18
            ob['paved_flexible']=True;ob['side_role']='tuft'
    holes=[]
    for sign,label in ((1,'L'),(-1,'R')):
        fab=Spindle(col,label,sign,mats)
        holes.extend(fab.make())
    cut_bores(col,deck_copy,holes)
    return col


class Spindle:
    def __init__(self,col,label,sign,mats):
        self.col,self.prefix,self.sign,self.mat=col,'Side.'+label+'.',sign,mats

    def p(self,x,y,z):
        return ((CX+x)*.001,self.sign*(CY+y)*.001,z*.001)

    def mesh(self,name,vertices,faces,material,smooth=False,cutaway=False,edge=0,role=''):
        data=bpy.data.meshes.new(self.prefix+name)
        coords=[self.p(*v) for v in vertices]
        data.from_pydata(coords,[],[tuple(reversed(f)) if self.sign<0 else f for f in faces])
        data.update()
        obj=bpy.data.objects.new(self.prefix+name,data)
        self.col.objects.link(obj)
        data.materials.append(self.mat[material])
        if smooth:
            for f in data.polygons:f.use_smooth=True
        if edge:
            bevel=obj.modifiers.new('真实边缘圆角','BEVEL')
            bevel.width=edge*.001;bevel.segments=3
            bevel.limit_method='ANGLE'
            obj.modifiers.new('平面法线','WEIGHTED_NORMAL')
        if cutaway:obj['side_cutaway']=True
        if role:obj['side_role']=role
        return obj

    def turned(self,name,profile,mat,x=0,y=0,n=72,**kw):
        """Closed radial section. Individual rings can be circular or keyed hex flats."""
        vs=[];fs=[]
        for row in profile:
            r,z=row[:2];hexagon=len(row)==3 and row[2]=='hex'
            for i in range(n):
                a=2*pi*i/n
                rad=(r/cos(((a+pi/6)%(pi/3))-pi/6)) if hexagon else r
                vs.append((x+rad*cos(a),y+rad*sin(a),z))
        size=len(profile)
        for j in range(size):
            for i in range(n):
                k=(i+1)%n;l=(j+1)%size
                fs.append((j*n+i,j*n+k,l*n+k,l*n+i))
        return self.mesh(name,vs,fs,mat,**kw)

    def ring(self,name,r,ri,lo,hi,mat,x=0,y=0,n=72,**kw):
        return self.turned(name,[(r,lo),(r,hi),(ri,hi),(ri,lo)],mat,x,y,n,**kw)

    def bar(self,name,ctr,dim,mat,**kw):
        x,y,z=ctr;a,b,c=[v/2 for v in dim]
        coords=[(x+i*a,y+j*b,z+k*c) for k in (-1,1) for j in (-1,1) for i in (-1,1)]
        faces=[(0,2,3,1),(4,5,7,6),(0,1,5,4),(1,3,7,5),(2,6,7,3),(0,4,6,2)]
        return self.mesh(name,coords,faces,mat,**kw)

    def tube_along(self,name,path,r,mat,n=14,**kw):
        pts=[Vector(v) for v in path];vs=[];faces=[]
        for i,p in enumerate(pts):
            tangent=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized()
            u=tangent.cross(Vector((1,0,0))).normalized()
            if u.length<.1:u=tangent.cross(Vector((0,1,0))).normalized()
            v=tangent.cross(u)
            for j in range(n):
                a=2*pi*j/n;vs.append(tuple(p+r*(cos(a)*u+sin(a)*v)))
            if i:
                for j in range(n):
                    k=(j+1)%n;m=(i-1)*n;faces.append((m+j,m+k,m+n+k,m+n+j))
        faces.extend([tuple(reversed(range(n))),tuple(range((len(pts)-1)*n,len(pts)*n))])
        return self.mesh(name,vs,faces,mat,**kw)

    def balls(self,name,rad,orbit,z):
        verts=[];faces=[];n=12;rows=8
        for k in range(8):
            a=2*pi*k/8;x,y=orbit*cos(a),orbit*sin(a)
            offset=len(verts);verts.append((x,y,z+rad))
            for p in range(1,rows):
                ph=pi*p/rows
                verts.extend((x+rad*sin(ph)*cos(2*pi*j/n),y+rad*sin(ph)*sin(2*pi*j/n),z+rad*cos(ph)) for j in range(n))
            bottom=len(verts);verts.append((x,y,z-rad))
            for j in range(n):
                b=offset+1;h=(j+1)%n
                faces.append((offset,b+j,b+h))
                for k2 in range(rows-2):
                    q=b+k2*n;faces.append((q+j,q+n+j,q+n+h,q+h))
                q=b+(rows-2)*n;faces.append((q+h,q+j,bottom))
        return self.mesh(name,verts,faces,'metal',smooth=True)

    def screws(self,points,z0,z1,r,head):
        for i,(x,y) in enumerate(points):
            self.ring('紧固螺杆',r,.08,z0,z1,'metal',x,y,n=24)
            self.turned('内六角螺钉头',[(head,z1),(head,z1+r*1.6),(r*.8,z1+r*1.6,'hex'),(r*.8,z1+.55,'hex'),(.08,z1+.55),(.08,z1)],'metal',x,y,n=36,edge=.14)

    def make(self):
        # Brush tips keep their original radius. The smaller rigid disk clears the adjacent rotating drum.
        self.turned('刷盘_六方驱动孔',[(99,53),(100,54),(100,73.6),(98.6,75),
                    (85,75),(78,70),(48,68),(36,75),(10.10,75,'hex'),(10.10,53,'hex')], 'poly',edge=.4,role='disk')
        # A flat shoulder seats on the hub; tapering its underside would wedge into the bore.
        self.turned('刷轴_台阶与六方端',[(10,53.25,'hex'),(10,74.8,'hex'),(10,75,'hex'),(13.0,75),(13.0,76.5),
                    (8.5,76.5),(8.5,117.9),(10.1,118),(10.1,121),(6,121,'hex'),(6,132,'hex'),
                    (.15,132),(.15,68),(2.55,68),(2.55,53.25)],'metal',role='shaft',edge=.08)
        self.ring('止退垫圈',17,3.2,51,53,'metal',edge=.20)
        self.ring('止退螺钉_螺纹包络',3,.1,51,64,'metal',n=36)
        self.turned('止退螺钉_头与内六方',[(5,45.6,'hex'),(5,51,'hex'),(1,51),(1,48.5),(2.5,48.5,'hex'),(2.5,45.6,'hex')],'bronze',n=36,edge=.14,role='retainer')
        # V-ring and lip cartridge are above the removable brush carrier.
        self.turned('径向轴封',[(17.4,76.9),(17.4,82.8),(10.3,82.8),(8.6,81),(8.45,79.8),(10.2,80),(11,78.4),(13.6,78.4),(13.6,76.9)],'rubber',cutaway=True)
        housing=self.turned('双轴承筒',[(23,76.7),(24.5,78.2),(24.5,121),(31,121),(31,125),
                           (17.7,125),(17.5,118),(17.5,108),(16.7,108),(16.7,94),(17.5,94),(17.5,84),(18.1,84),(18.1,82.9),(17.5,82.9),(17.5,76.7)],'cast',cutaway=True,role='bearing_housing',edge=.18)
        arc=[(18.02*cos(i*pi/180),18.02*sin(i*pi/180)) for i in range(10,351,5)]
        arc.extend((16.4*cos(i*pi/180),16.4*sin(i*pi/180)) for i in range(350,9,-5))
        q=len(arc);rr=[(x,y,z) for z in (83.,84.) for x,y in arc]
        ff=[tuple(reversed(range(q))),tuple(range(q,2*q))]+[(i,(i+1)%q,(i+1)%q+q,i+q) for i in range(q)]
        self.mesh('下轴承_孔用开口止圈',rr,ff,'metal',cutaway=True)
        for z in (84,108):
            tag=('下' if z==84 else '上')+'轴承'
            # Ball grooves in both rings provide a visible, non-intersecting running channel.
            self.turned(tag+'_内圈',[(10.9,z),(12,z+.65),(12,z+2.25),(11.22,z+3.6),(10.94,z+5),(11.22,z+6.4),(12,z+7.75),(12,z+9.35),(10.9,z+10),(8.5,z+10),(8.5,z)],'metal',role='bearing_inner',edge=.09)
            self.turned(tag+'_外圈',[(17.5,z),(17.5,z+10),(15.15,z+10),(14.25,z+9.35),(14.25,z+7.75),(15.18,z+6.4),(15.48,z+5),(15.18,z+3.6),(14.25,z+2.25),(14.25,z+.65),(15.15,z)],'metal',role='bearing_outer',edge=.09)
            self.balls(tag+'_滚珠组',2.17,13.2,z+5)
            for zz in (z+2.45,z+7.25):
                self.ring(tag+'_保持架圈',13.7,12.7,zz,zz+.30,'bronze',cutaway=True)
            for j in range(8):
                a=(j+.5)*pi/4
                self.ring(tag+'_保持架连柱',.43,.08,z+2.75,z+7.25,'bronze',13.2*cos(a),13.2*sin(a),n=12,cutaway=True)
            self.ring(tag+'_密封片',15.0,11.6,z+.21,z+.62,'rubber',cutaway=True)
            self.ring(tag+'_后密封片',15.0,11.6,z+9.38,z+9.79,'rubber',cutaway=True)
        self.ring('轴承内圈隔套',10.7,8.55,94,108,'metal')
        self.ring('下端调整隔套',10.7,8.55,82.75,84,'metal')
        self.turned('六方传动套',[(13.5,121.2),(13.5,146),(6.08,146,'hex'),(6.08,121.2,'hex')],'bronze',role='coupling')
        self.turned('减速器输出端',[(6,133,'hex'),(6,146.4,'hex'),(8,146.4),(8,156),(0.05,156),(.05,133)],'metal',role='motor_shaft')
        reducer=self.turned('齿轮减速箱_选型外廓',[(31,125),(38,128.4),(41.5,132),(41.5,154),(40,156),(8.2,156),(8.2,147),(14.3,147),(14.3,125)],'cast',cutaway=True,edge=.45)
        # Four accessible cap screws attach the spindle flange to the gearbox face.
        bolt_circle=[(27.5*cos(i*pi/2),27.5*sin(i*pi/2)) for i in range(4)]
        cut_bores(self.col,housing,[(self.p(x,y,123),2.22,7.) for x,y in bolt_circle])
        cut_bores(self.col,reducer,[(self.p(x,y,127),1.67,15.) for x,y in bolt_circle])
        for x,y in bolt_circle:
            self.ring('轴承筒法兰_安装螺杆',2,.06,121,132,'metal',x,y,n=24)
            self.turned('轴承筒法兰_内六角头',[(3.05,118),(3.05,121),(.08,121),(.08,119.7),(1.5,119.7,'hex'),(1.5,118,'hex')],'bronze',x,y,n=36,edge=.12)
        self.turned('封闭电机_机壳',[(40,156),(43,159),(43,208),(40,213),(5,213),(5,156)],'graph',cutaway=True,edge=.36)
        for z in (165,172,179,186,193,200):
            self.turned('电机壳散热环',[(43,z),(45,z+.4),(45,z+1.7),(43,z+2.3)],'graph',cutaway=True)
        cap=self.turned('电机端盖_安装法兰',[(40,210),(51.4,211),(55,214.5),(55,220),(52,224.5),(7.3,224.5),(7.3,210)],'cast',cutaway=True,edge=.4)
        holes=[]
        pts=[(48*cos(pi/4+i*pi/2),48*sin(pi/4+i*pi/2)) for i in range(4)]
        for x,y in pts:
            self.ring('中空支承柱',6.8,3.4,224.5,244,'clamp',x,y)
            self.ring('上平垫',7,3.3,252,253.3,'metal',x,y)
            self.ring('锁紧螺母',5.75,2.56,207.8,214,'metal',x,y,n=6)
        cut_bores(self.col,cap,[(self.p(x,y,219),3.3,24) for x,y in pts])
        self.screws(pts,208,253.3,3,5.1)
        holes.extend((self.p(x,y,248),3.35,20) for x,y in pts)
        # Capped wet connector and relief sleeve. Pin count, seal and harness remain selection items.
        self.ring('出线_密封格兰',8.5,3.65,224.5,232,'metal',n=12,cutaway=True)
        self.turned('出线_橡胶应力释放',[(6,231),(6.2,234),(4.3,238),(3.55,238),(3.55,231)],'rubber',cutaway=True)
        self.tube_along('出线_护套电缆',[(0,0,230),(0,0,236),(0,-2.4,239),(0,-7,240),(0,-19,240),(0,-23,237),(0,-26,232.5),(0,-32,229),(0,-41,229)],3.4,'rubber',smooth=True)
        self.tube_along('接插件_格兰与可拆对接环',[(0,-40,229),(0,-47,229)],6.4,'bronze',n=12)
        self.tube_along('接插件_带键护套',[(0,-47,229),(0,-62,229)],5.8,'graph',n=24)
        self.tube_along('接插件_对接尾缆',[(0,-62,229),(0,-68,229),(2,-75,229),(10,-80,229),(22,-80,229)],3.3,'rubber',smooth=True)
        # Two-pad deck hinge mount, with an elastomer sandwich and a rail clamp.
        deck_pts=[(17,-76),(34,-76)]
        lower=self.bar('甲板座_底压板',(25.5,-76,241.5),(37,26,5),'clamp',edge=1.15)
        upper=self.bar('甲板座_上压板',(25.5,-76,255),(37,26,6),'clamp',edge=1.15)
        for plate,z in ((lower,241.5),(upper,255)):
            cut_bores(self.col,plate,[(self.p(xx,yy,z),3.35,15) for xx,yy in deck_pts])
        self.screws(deck_pts,234,258,3,5)
        for xx,yy in deck_pts:self.ring('底压板_防转螺母',5.75,2.55,233.5,239,'metal',xx,yy,n=6)
        holes.extend((self.p(xx,yy,248),3.35,20) for xx,yy in deck_pts)
        self.bar('甲板座_隔振垫',(25.5,-86,261.5),(34,6,7),'rubber',edge=.8)
        self.bar('甲板座_粘接托板',(25.5,-86,267),(34,6,4),'clamp',edge=.9)
        self.bar('甲板悬座_外立板',(25.5,-84,304),(27,5,71),'clamp',edge=.9)
        # Rail centre is y=332, section 56 x 66. Wrap the section without machining the source rail.
        for z,title in ((328.4,'下半箍'),(399.6,'上半箍')):
            band=self.bar('纵梁夹具_'+title,(36.5,-115,z),(27,82,5.2),'clamp',edge=.65)
            # Outer tie is outboard of the side face; inner tie passes inside its opposite face.
            for yy in (-151,-79):
                cut_bores(self.col,band,[(self.p(36.5,yy,z),3.35,13)])
        for yy in (-151,-79):
            self.screws([(36.5,yy)],322,402.2,3,5)
            self.ring('纵梁夹具_自锁螺母',5.8,2.55,319.5,325.8,'metal',36.5,yy,n=6)
        return holes


def cut_bores(collection,ob,holes):
    """Bore round holes as a single difference; no external cutter objects remain in the file."""
    vs=[];fs=[];n=32
    for center,r,h in holes:
        x,y,z=center;start=len(vs)
        for height in (-h/2,h/2):
            vs.extend((x+r*.001*cos(2*pi*j/n),y+r*.001*sin(2*pi*j/n),z+height*.001) for j in range(n))
        fs.extend([(start+j,start+(j+1)%n,start+n+(j+1)%n,start+n+j) for j in range(n)])
        fs.extend([tuple(start+j for j in reversed(range(n))),tuple(start+n+j for j in range(n))])
    subtract_mesh(collection,ob,vs,fs)


def cut_passage(collection,ob,x0,x1,y0,y1,r):
    # A rounded three-sided throat opens to the rear, into the enclosed conveyor path.
    poly=[]
    for i,(xx,yy) in enumerate(((x1-r,y1-r),(x0+r,y1-r),(x0+r,y0+r),(x1-r,y0+r))):
        for k in range(7):
            a=(i+k/6)*pi/2;poly.append((xx+r*cos(a),yy+r*sin(a)))
    n=len(poly);points=[(x,y,z) for z in (-.04,.39) for x,y in poly]
    faces=[tuple(reversed(range(n))),tuple(range(n,2*n))]+[(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)]
    subtract_mesh(collection,ob,points,faces)


def subtract_mesh(collection,ob,vs,fs):
    me=bpy.data.meshes.new('临时加工孔');me.from_pydata(vs,[],fs);me.update()
    tool=bpy.data.objects.new('临时加工孔',me);collection.objects.link(tool)
    mod=ob.modifiers.new('加工通孔','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=tool
    dg=bpy.context.evaluated_depsgraph_get()
    old=ob.data;ob.data=bpy.data.meshes.new_from_object(ob.evaluated_get(dg),depsgraph=dg)
    ob.modifiers.clear()
    if old.users==0:bpy.data.meshes.remove(old)
    bpy.data.objects.remove(tool,do_unlink=True)
    if me.users==0:bpy.data.meshes.remove(me)
