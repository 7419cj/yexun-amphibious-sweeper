"""Rigid geometric throat screens, oriented leaf patches and illustrative direct-shaft pulse timer."""
from itertools import product
from math import sin,cos,radians,hypot,pi
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parent
def dist_to_segment(cx,cz,x0,z0,x1,z1):
    dx=x1-x0;dz=z1-z0
    p=max(0,min(1,((cx-x0)*dx+(cz-z0)*dz)/(dx*dx+dz*dz)))
    return hypot(cx-(x0+dx*p),cz-(z0+dz*p))
def polar_min(segments):
    return min(dist_to_segment(-206,18,*segment) for segment in segments)
def line_z(x):return .82+(x+204)*.35
smooth=[(-204,.82,-187.60,line_z(-187.60))]
teeth=[(-211.5,2.85,-211.1,2.30),(-211.1,2.30,-204,.82),*smooth]
radius=hypot(18,.31)
hardcore=7.2
wide=91.50 # occupied outermost edges; spaces between adjacent tufts are intentional
tip_yaw=8
def gate_points(a):
    a=radians(a)
    return [(-182+u*cos(a)-w*sin(a),29+u*sin(a)+w*cos(a)) for u,w in ((.44,-24),(.69,-24),(.44,-3.5),(.69,-3.5))]
floor=3.12
storage_length=-127.4-max(x for x,z in gate_points(8))
profiles={}
for kind,segments in [('薄铲',smooth),('梳齿最低间隙',teeth)]:
    rad=polar_min(segments)
    profiles[kind]={'圆轴心至唇最近_mm':round(rad,3),'刚性刷芯至唇最窄法向通道_mm':round(rad-hardcore,3),
        '刷尖扫掠包络压入_mm':round(max(0,radius-rad),3)}
gates={a:round(min(z for x,z in gate_points(a))-floor,3) for a in (8,25,45,65)}
def projection(length,width,yaw):
    s,c=sin(radians(yaw)),cos(radians(yaw))
    return hypot(length*c,width*s),hypot(length*s,width*c)
def write(name,header,rows):
    with (root/name).open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(header);w.writerows(rows)
rows=[];counts={}
for kind,case,theta,door in product(profiles,[(35,20,.4),(50,30,.4),(70,35,.6),(90,45,.6),(120,55,.8),(70,35,6),(70,35,9),(70,35,12)],(0,30,60,90),(8,25,45,65)):
    length,width,thick=case;lx,wy=projection(length,width,theta)
    # One millimetre side and length allowance at each boundary; 0.5 mm normal gauge clearance.
    tests=(wy+2<=wide, lx+2<=storage_length,thick+.5<=profiles[kind]['刚性刷芯至唇最窄法向通道_mm'], thick+.5<=gates[door])
    rows.append([kind,length,width,thick,theta,door,round(lx,2),round(wy,2),*map(int,tests),int(all(tests))])
    counts[kind]=counts.get(kind,0)+int(all(tests))
write('叶片喉口敏感性.csv',['入口','长mm','宽mm','厚/卷团mm','长轴对X偏航deg','止回门角deg','X投影mm','Y投影mm','刷宽','关门后能容纳','刚性刷芯喉口','翻板竖向净空','四项几何全满足'],rows)
# A direct shaft sensor gives one pulse per revolution. Trigger only above a validated minimum commanded speed.
# Timestamp logic, using 10 ms polling (designed threshold, not measured actuator dynamics).
def pulse_case(rpm,jam=None,feedback=True):
    dt=.01;last=None;trip=None
    period=60/rpm
    last_seen=0; consumed=0
    for i in range(1,351):
        t=round(i*dt,2); expected=int((min(t,jam) if jam is not None else t)/period+1e-8)
        if feedback and expected>consumed:
            last_seen=t;consumed=expected;last=t
        limit=1.00 if last is None else .85
        if t-last_seen>=limit-1e-8:
            trip=t;break
    return {'rpm':rpm,'锁止时刻_s':jam,'霍尔完整':feedback,'最后实际刷脉冲_s':last,'输出停转请求_s':trip,
        '锁止至请求_s':round(trip-jam,3) if trip is not None and jam is not None else None}
runs=[pulse_case(120),pulse_case(435),pulse_case(90),pulse_case(120,1.50),pulse_case(120,1.99),
      pulse_case(90,1.60),pulse_case(120,0),pulse_case(120,None,False),pulse_case(40)]
assert all(x['输出停转请求_s'] is None for x in runs[:3])
assert runs[3]['锁止至请求_s']==.85 and runs[6]['输出停转请求_s']==1.0
data={'模型几何非通过率':{'实际有效工作跨宽_mm':wide,'关门后篮有效内长_mm':round(storage_length,3),
        '各入口':profiles,'各开角翻板尖至仓底净空_mm':gates,'总参数组合':len(rows),'四项几何满足数':counts},
     '防缠':{'指间槽_mm':2.10,'梳牙厚_mm':.90,'每侧名义间隙_mm':.60,
           '端圆盖至固定支台_mm':.32,'梳尖至旋转中心最近_mm':round(dist_to_segment(0,0,8.0,8.5,8.5,8.0),3),
           '霍尔磁钢至感应面_mm':.82,'磁钢数':1,'每轴圈脉冲数':1,'单通道验证方向':False},
      '独立计时例_与整车控制集成前需协调':runs}
(root/'喉口与刷轴判停计算.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
print(data)
