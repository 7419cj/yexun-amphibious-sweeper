"""Detachable pickup guide brackets. Millimetre coordinates, formed/welded sheet-metal design assumptions."""
import bpy
import math
from mathutils import Vector
from cassette_interfaces import Parts,finish
from paved_belt import xyz,make_cheek,circle
P='ShoeMount.'
HALF={'下托':274.,'上罩':272.}
def install(scene,collection,profile_pts,keeper_pts):
    """Use independent mounting faces on both cheeks. profile is the leaf-facing side of each sheet."""
    if scene.objects.get(P+'下托内侧耳.左'):return
    if len(profile_pts)<4 or len(keeper_pts)<2:raise ValueError('missing guide outline')
    fab=Parts(collection)
    plate_mat=finish('Surface kit / 拉丝不锈钢侧耳',(.32,.37,.35),.74,.30)
    fixing=finish('Surface kit / 镀层埋头连接件',(.40,.43,.42),.82,.25)
    def mm(x,y,z):return (x*.001,y*.001,z*.001)
    def polygon(name,points,y1,y2):
        return fab.section(P+name,[(x*.001,z*.001) for x,z in points],(y1+y2)*.0005,abs(y2-y1)*.001,plate_mat,edge=.00022)
    def shaft(name,x,z,a,b,r,mat=fixing,bore=0,n=32):
        return fab.shaft(P+name,mm(x,a,z),mm(x,b,z),r*.001,mat,bore=bore*.001,n=n)
    def cut(obj,holes):
        # Machine all functional holes in one evaluated mesh; cutters are private and are removed on return.
        # The transport cheek is local to RevM. Do not mutate the linked product master.
        for cutter in holes:
            m=obj.modifiers.new('安装孔 / 独立机械加工','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
        scene.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
        new=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        obj.modifiers.clear();obj.data=new
        for cutter in holes:
            data=cutter.data;bpy.data.objects.remove(cutter,do_unlink=True)
            if not data.users:bpy.data.meshes.remove(data)
    def shifted(pts,dx,dz):
        return [(x+dx,z+dz) for x,z in pts]
    def edge_flange(label,points,side,sign,half,dx,dz):
        a=shifted(points,-.55*dx,-.55*dz)
        b=shifted(points,6.5*dx,6.5*dz)
        obj=polygon(label+'焊接翼缘.'+sign,a+list(reversed(b)),side*half,side*279.5)
        obj['接口']='贴合曲面板侧边焊接；焊缝、焊接工装和变形量待试制'
        return a,b
    def position(u,n):
        p=xyz(-550+u,0,n)
        return (p.x*1000,p.z*1000)
    lp=[tuple(q[:2]) for q in profile_pts if 98<=q[1]<=149 and q[0]>-602]
    # The ascending back of the working face is the load-bearing region. Isolate the monotone arc.
    lp=lp[:next((i for i in range(1,len(lp)) if lp[i][1]<lp[i-1][1]-.01),len(lp))]
    if len(lp)<2:raise ValueError('lower sheet must provide its upturned edge from z=98 to 149 mm')
    kp=[tuple(p[:2]) for p in keeper_pts[-2:]]
    holes={'下托':[position(u,-34) for u in (72,108)],'上罩':[position(u,53) for u in (157,183)]}
    for side,sign in [(-1,'左'),(1,'右')]:
        cheek=scene.objects['Paved.Belt.侧板.'+sign]
        cheek_holes=[]
        for name,pts in [('下托',lp),('上罩',kp)]:
            # The lower attachment lives radially outside the brush. For the keeper the flange
            # faces away from the drum, on the dry side of the leaf-facing surface.
            if name=='下托':
                dx,dz=1,0
            else:
                tang=Vector((kp[-1][0]-kp[0][0],kp[-1][1]-kp[0][1])).normalized()
                dx,dz=-tang.y,tang.x
            lower,upper=edge_flange(name,pts,side,sign,HALF[name],dx,dz)
            A,B=holes[name]
            if name=='下托':
                path=lower+[(lower[-1][0]+8,lower[-1][1]+6),(A[0]-12,A[1]+8),
                    (B[0]+8,B[1]+10),(B[0]+12,B[1]-4),(A[0]+11,A[1]-17),
                    (lower[0][0]+23,lower[0][1]-1)]
            else:
                # Join from the last straight portion of the guide to two separate shear anchors.
                path=[lower[0],lower[-1],(A[0]-5,A[1]-10),(B[0]+8,B[1]-8),
                      (B[0]+10,B[1]+7),(B[0]+2,B[1]+11),(A[0]-6,A[1]+10),
                      (upper[-1][0]-4,upper[-1][1]+2),upper[0]]
            ear=polygon(name+'内侧耳.'+sign,path,side*279.5,side*284)
            inner_cut=[]
            for i,(x,z) in enumerate((A,B)):
                tag=name+'.'+sign+str(i+1)
                def drill(label,y1,y2,r):
                    return shaft('钻具.'+label+tag,x,z,side*y1,side*y2,r)
                inner_cut+= [drill('耳通孔',278,285,2.75),drill('耳沉孔',278.5,282.05,4.65)]
                u0,n0=((72,108)[i],-34) if name=='下托' else ((157,183)[i],53)
                cheek_holes.append(circle(-550+u0,n0,2.75))
                # Two-piece screw geometry meets at the counterbore seat, with a flush head.
                head=shaft('齐平螺头.'+tag,x,z,side*279.55,side*282.00,4.45)
                cut(head,[shaft('钻具.内六角'+tag,x,z,side*279.20,side*280.94,1.72,n=6)])
                shaft('M5等效螺杆.'+tag,x,z,side*282,side*314.3,2.45)
                shaft('外垫圈.'+tag,x,z,side*306,side*307,5.4,bore=2.65)
                nut=shaft('防松螺母.'+tag,x,z,side*307,side*312.4,4.62,n=6)
                cut(nut,[shaft('钻具.螺母内孔'+tag,x,z,side*306.4,side*313,2.55)])
                nut['装配假设']='M5全金属防松螺母；扭矩、腐蚀与防松耐久待实测。螺纹用名义包络。'
            cut(ear,inner_cut)
            ear['接口']='4.5 mm侧耳、两处Ø5.5通孔、内侧齐平沉孔；侧向拆下两支螺钉，可移除对应导板。'
        replacement=make_cheek(Parts(cheek.users_collection[0]),sign,side,cheek.data.materials[0],cheek_holes)
        old=cheek.data;cheek.data=replacement.data
        bpy.data.objects.remove(replacement,do_unlink=True)
        if old.users==0:bpy.data.meshes.remove(old)
        cheek['换装导件接口']='新增4个Ø5.5孔承托上下导件，避开尾轮轴承与张紧槽。'

OP='OutletMount.'
OUTLET_HOLES=[(442,-31),(476,-31)]
def install_outlet(scene,collection,outlet_pts):
    """Ear pair for a 516 mm wide, gravity-discharging head scraper. Coordinates are chassis X,Z in mm."""
    from paved_belt import make_plate,rect
    if scene.objects.get(OP+'出料耳.左'):return
    fab=Parts(collection);steel=finish('Surface kit / 出料支承与防松件',(.37,.41,.39),.78,.28)
    def world(x,y,z):return Vector((x*.001,y*.001,z*.001))
    def polygon(name,outline,holes,a,b,mat=steel,e=.18):
        ob=make_plate(fab,name,outline,holes,a,b,mat,e,project=world);ob.name=OP+name;return ob
    def rod(label,x,z,y0,y1,r,n=36,bore=0):
        return fab.shaft(OP+label,world(x,y0,z),world(x,y1,z),r*.001,steel,bore=bore*.001,n=n)
    holes=[]
    for u,z in OUTLET_HOLES:
        p=xyz(u,0,z);holes.append((p.x*1000,p.z*1000))
    A,B=holes
    # Attach to the middle straight cross-section. Leave the free scraper edge undrilled.
    p,q=outlet_pts[2],outlet_pts[3]
    key=[(p[0],p[1]+.4),(q[0],q[1]+.4),(q[0],q[1]-5.7),(p[0],p[1]-5.7)]
    for side,sid in [(-1,'左'),(1,'右')]:
        polygon('出料边翼.'+sid,key,[],side*258,side*279.5)
        ear=[(A[0]-12,A[1]-7),(A[0]+3,A[1]-10),(B[0]+9,B[1]-9),(p[0]+3,p[1]-9),
             (q[0],q[1]-5.7),(q[0],q[1]+.3),(p[0],p[1]+.3),(B[0]-3,B[1]+10),(A[0]-11,A[1]+8)]
        # A stepped through-hole leaves the cap flush at the inboard face, outside the belt.
        c_lo=[circle(x,z,4.65,36) for x,z in holes]
        c_hi=[circle(x,z,2.75,36) for x,z in holes]
        polygon('出料耳沉孔层.'+sid,ear,c_lo,side*279.5,side*282, e=.05)
        obj=polygon('出料耳.'+sid,ear,c_hi,side*282,side*284, e=.05)
        obj['结构']='两网格表示同一4.5mm铣阶孔板；内侧埋头。外侧孔用全金属防松螺母。'
        for i,(x,z) in enumerate(holes,1):
            tag=sid+str(i)
            rod('出料齐平头底.'+tag,x,z,side*281.18,side*282,4.45)
            polygon('出料齐平头内六角.'+tag,circle(x,z,4.45,36),[circle(x,z,1.72,6)],side*279.55,side*281.18,e=.025)
            rod('出料M5杆.'+tag,x,z,side*282,side*314.3,2.45)
            rod('出料垫圈.'+tag,x,z,side*306,side*307,5.4,bore=2.65)
            polygon('出料防松螺母.'+tag,circle(x,z,4.62,6),[circle(x,z,2.55,36)],side*307,side*312.4,e=.07)
        cheek=scene.objects['Paved.Belt.侧板.'+sid];drill=[circle(u,n,2.75) for u,n in OUTLET_HOLES]
        if scene.objects.get(P+'下托内侧耳.'+sid):
            drill+=[circle(-550+u,n,2.75) for u,n in [(72,-34),(108,-34),(157,53),(183,53)]]
        replacement=make_cheek(Parts(cheek.users_collection[0]),sid,side,cheek.data.materials[0],drill)
        old=cheek.data;cheek.data=replacement.data;bpy.data.objects.remove(replacement,do_unlink=True)
        if not old.users:bpy.data.meshes.remove(old)
