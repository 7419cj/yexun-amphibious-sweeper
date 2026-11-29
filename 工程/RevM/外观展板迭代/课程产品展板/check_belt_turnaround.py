"""Independent-drive worst phase at the tail from the actual installed CAD section."""
import argparse,json,math
from pathlib import Path
from simulate_belt_transfer import Section,vec,V,dot,axis,hull,PREFIX,read_geometry

def poly_intersection(subject,border):
    # Both convex polygons are CCW; clip only to show a real simultaneously attainable witness.
    poly=list(subject)
    for p,q in zip(border,border[1:]+border[:1]):
        if not poly:return []
        edge=q-p;out=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            A=edge.cross(a-p);B=edge.cross(b-p)
            if A>=0:out.append(a)
            if (A>0)!=(B>0):out.append(a+(b-a)*A/(A-B))
        poly=out
    return poly

def area(poly):
    return abs(sum(a.cross(b) for a,b in zip(poly,poly[1:]+poly[:1])))*.5

def inspect(data):
    sec=Section(data,1);ctr=axis(data['boxes']['pickup_drum'])
    strips=[]
    for name,edges in sec.sections.items():
        if name.startswith('roller_strip_'):
            strips.append((name,[vec(p)-ctr for p in hull([tuple(p) for seg in edges for p in seg])]))
    assert len(strips)==12
    rb=max(p.length for _,pts in strips for p in pts);D=(ctr-sec.tail).length
    flight_name,_,pts=max(sec.flights,key=lambda f:max(math.hypot(x,sec.R+z) for x,z in f[2]))
    v=max(pts,key=lambda p:math.hypot(p[0],sec.R+p[1]));rf=math.hypot(v[0],sec.R+v[1])
    vstart=-v[0]*sec.T-(sec.R+v[1])*sec.N
    theta=(vstart.angle-(ctr-sec.tail).angle)%math.tau
    assert 0<=theta<=math.pi,'outer vertex does not point at brush on the tail semicircle'
    arc=2*sec.L+math.pi*sec.R+sec.R*theta
    body,t=sec.pose(arc);n=t.perpendicular()
    flight=[body+x*t+z*n for x,z in pts];gap=(D-rf-rb)*1000
    best=0;witness=None
    if gap<0:
        for step in range(120):
            angle=math.radians(step*.25)
            for name,local in strips:
                poly=[ctr+p.rotated(angle) for p in local]
                hit=poly_intersection(flight,poly)
                area_mm2=area(hit)*1e6
                if area_mm2>best:
                    best=area_mm2
                    witness={'真实主刷条':name,'刷筒在名义姿态上转角_deg':step*.25,
                             '滚筒回程下切点起尾弧转角_deg':round(math.degrees(theta),3),
                             '剖面相交面积_mm2':round(best,3),'交叠多边形_XZ_mm':[[round(a.x*1000,3),round(a.y*1000,3)] for a in hit]}
        assert best>0,'radial overlap without actual polygon witness'
    return {'总装_SHA256':data['sha256'],'总装':data['source'],'中心剖面Y_mm':round(sec.y*1000,3),
            '主刷轴至带尾轴距_mm':round(D*1000,3),'真实主刷条最大回转半径_mm':round(rb*1000,3),
            '真实挡筋极点绕尾轴半径_mm':round(rf*1000,3),'最不利相位名义径向净空_mm':round(gap,3),
            '尾曲线上达到径向最小值的角度_deg':round(math.degrees(theta),3),'最外挡筋':flight_name,
            '真实截面干涉姿态示例':witness,'方法':'投影实际带尾刚性挡筋截面，计算径向极点精确转到两轴连线的角度，并确认角度落在实际尾部半圆内。刷筒全周转动可使任一条真实刷条的尖端占据同一方位。出现负净空时，再将原始刷条逐0.25度转过一个齿距、逐件裁剪实际凸截面输出可达的相交多边形。',
            '范围':'独立驱动的最不利相位，名义尺寸、刚性截面，剖面位于纵向中线。没有计算弹性变形、装配误差、轴挠度和石块卷入。正净空给出该对部件在相同宽度的恒截面内的名义间隔。'}
if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('section',type=Path);cli.add_argument('out',type=Path);a=cli.parse_args()
    d=inspect(read_geometry(a.section));a.out.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n');print(d['最不利相位名义径向净空_mm'],d['真实截面干涉姿态示例'])
