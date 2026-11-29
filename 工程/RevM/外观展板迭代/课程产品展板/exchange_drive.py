"""Station-side force path and grip sequence. Provisional geometry, dimensions in metres."""
import math
import bpy
from cassette_interfaces import Parts


def build(s, col, shuttle, grab_a, grab_b, mats, key):
    fab=Parts(col)
    steel, dark, copper, rubber, light=mats
    # A common prismatic carriage drives two split jaws onto the original horizontal pins.
    # Each upper/lower insert wraps the free rear and outer quadrants of the 30 mm pin.
    jaw_arc=[(.0164*math.cos(math.radians(a)),.0164*math.sin(math.radians(a)))
             for a in range(0,145,4)]
    profile=[(.019,0)]+jaw_arc+[(-.0138,.022),(-.002,.030),(.045,.030),(.061,.019),(.061,.005)]
    for station,(lane,grab) in enumerate(((0,grab_a),(1.05,grab_b))):
        letter='AB'[station]
        for side in (-1,1):
            yc=lane+side*.267
            # Two channel cheeks carry the roller axle, with a gap below the roller crown.
            for edge in (-1,1):
                fab.box('纵轨 / 折边侧板',(1.543,yc+edge*.030,.267),(1.052,.006,.064),steel,shuttle)
            for j in range(8):
                x=1.037+j*.144
                fab.shaft('承重托辊 '+letter+' '+str(side)+' '+str(j),(x,yc-.024,.283),(x,yc+.024,.283),.022,dark,shuttle,bore=.0065)
                fab.shaft('托辊 / 贯通销轴',(x,yc-.037,.283),(x,yc+.037,.283),.006,steel,shuttle,n=18)
            for x in (1.27,1.98):
                fab.shaft('横台 / 导轨轴套',(x,yc-.046,.204),(x,yc+.046,.204),.035,dark,shuttle,bore=.0214)
            fab.box('平台 / 纵轨前端脚',(1.17,yc,.242),(.055,.085,.041),dark,shuttle)
        for x in (1.27,1.98):
            fab.box('换仓台 / 横向连接件',(x,lane,.242),(.068,.60,.048),dark,shuttle)
        # Two end pulleys and a continuous closed belt. The moving yoke is fastened to its top strand.
        z=.234;r=.028;x0=1.028;x1=2.142
        verts=[];faces=[]
        for radius in (r+.004,r):
            arc=[(x1+radius*math.cos(math.radians(v)),z+radius*math.sin(math.radians(v))) for v in range(-90,91,9)]
            arc += [(x0+radius*math.cos(math.radians(v)),z+radius*math.sin(math.radians(v))) for v in range(90,271,9)]
            for yp in (lane-.020,lane+.020):verts.extend((x,yp,zz) for x,zz in arc)
        n=len(arc)
        for j in range(n):
            k=(j+1)%n
            for a,b in ((0,1),(1,3),(3,2),(2,0)):faces.append((a*n+j,b*n+j,b*n+k,a*n+k))
        fab.mesh('纵移 / 环形同步带',verts,faces,rubber,shuttle)
        for x in (x0,x1):
            fab.shaft('纵移 / 带轮',(x,lane-.021,z),(x,lane+.021,z),r,steel,shuttle)
            for side in (-1,1):
                fab.shaft('纵移 / 带轮挡边',(x,lane+side*.021,z),(x,lane+side*.024,z),r+.004,copper,shuttle)
                fab.box('纵移 / 轴承耳座',(x,lane+side*.041,.222),(.067,.014,.075),dark,shuttle)
            fab.shaft('纵移 / 带轮轴',(x,lane-.063,z),(x,lane+.063,z),.009,steel,shuttle)
        fab.shaft('纵移 / 减速电机',(x1,lane+.060,z),(x1,lane+.178,z),.040,dark,shuttle)
        for i in range(5):
            y=lane+.075+i*.019
            fab.shaft('电机散热环',(x1,y,z),(x1,y+.005,z),.044,steel,shuttle)
        # Guides share the carrier load; the flexible belt supplies traction only.
        for side in (-1,1):
            y=lane+side*.105
            fab.shaft('纵移 / 圆导杆',(1.013,y,.275),(2.17,y,.275),.0095,steel,shuttle)
            for xx in (1.021,2.161):fab.box('纵档 / 导杆支承',(xx,y,.266),(.017,.043,.043),dark,shuttle)
            y=side*.105
            fab.shaft('纵移 / 轴承滑座',(1.032,y,.275),(1.073,y,.275),.017,dark,grab,bore=.010)
        fab.box('牵引架 / 压带夹板',(1.052,0,.270),(.042,.042,.014),copper,grab)
        fab.box('牵引架 / 下横梁',(1.051,0,.276),(.046,.98,.026),dark,grab)
        for xx in (1.032,1.071):
            fab.shaft('维护释放 / 横向导杆',(xx,-.479,.291),(xx,.479,.291),.0055,steel,grab)
        for sign in (-1,1):
            y=sign*.265
            slide=bpy.data.objects.new('维护释放 / 横向滑座 '+letter+' '+str(sign),None)
            col.objects.link(slide);slide.parent=grab
            slide['exchange_role']='service_slide';slide['side']=sign;slide['station']=letter
            if station==0:key(slide,[(1,(0,0,0)),(240,(0,0,0)),(255,(0,sign*.205,0)),(270,(0,sign*.205,0))])
            for xx in (1.032,1.071):
                fab.shaft('维护释放 / 有肩衬套',(xx,y-.019,.291),(xx,y+.019,.291),.008,steel,slide,bore=.0058)
            fab.section('牵引架 / 叉形肩座',[(1.028,.290),(1.068,.289),(1.050,.454),(.997,.464),(.989,.448),(1.019,.416)],y,.050,dark,slide,.004)
            fab.box('夹具 / 对向导向座',(1.001,y,.442),(.031,.060,.093),steel,slide)
            for side in (-1,1):
                fab.shaft('夹具 / 导向柱',(.974,y+side*.021,.398),(.974,y+side*.021,.486),.0042,steel,slide)
            for up in (-1,1):
                pts=[(.927+x,.442+up*zz) for x,zz in profile]
                if up<0:pts.reverse()
                o=fab.section('分体抱爪 '+letter+' '+str(sign)+' '+str(up),pts,y,.016,copper,slide,.0007)
                o['exchange_role']='jaw';o['station']=letter;o['side']=sign;o['upper']=up
                # Locked/open geometry is shared by A and B; both open only when their bin is held by the vehicle.
                if station==0:frames=[(1,.031),(58,.031),(61,0),(232,0),(240,.031),(270,.031)]
                else:frames=[(1,0),(161,0),(165,.031),(270,.031)]
                key(o,[(f,(0,0,up*gap)) for f,gap in frames])
            fab.shaft('夹头 / 电动夹紧器',(1.003,y-.029,.443),(1.003,y+.029,.443),.021,dark,slide)
        # The stationary pan under the perforated bins collects drips.
    fab.section('维修集水槽 / 底板',[(1.342,.038),(1.902,.038),(1.902,.045),(1.342,.045)],0,2.98,steel,edge=.002)
    for x in (1.347,1.897):fab.box('接水槽 / 挡边',(x,0,.062),(.010,2.98,.042),steel)
    for y in (-1.485,1.485):fab.box('接水槽 / 端沿',(1.62,y,.062),(.56,.010,.042),steel)
    fab.shaft('横移 / 丝杠螺母',(1.46,-.10,.22),(1.46,.10,.22),.029,copper,shuttle,bore=.0144)
    fab.box('横移 / 螺母座连接板',(1.40,0,.238),(.19,.095,.016),dark,shuttle)
    for y in (-1.50,1.40):
        fab.shaft('横移 / 丝杠端轴承',(1.46,y-.018,.22),(1.46,y+.018,.22),.034,steel,bore=.0145)
        fab.box('横移 / 轴承脚',(1.46,y,.158),(.083,.069,.086),dark)
    for y in (-1.05,0):
        fab.shaft('横移 / 到位开关',(1.271,y-.050,.146),(1.271,y-.018,.146),.009,copper)
        fab.box('横移 / 机械限位柱',(1.22,y-.39,.210),(.032,.018,.051),dark)
