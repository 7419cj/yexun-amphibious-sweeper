"""Sample active gripping, mobile lock and nominal longitudinal bearing support."""
from pathlib import Path
import json, bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
s=bpy.context.scene
obj=list(s.objects)
def byrole(r,p=None):
    return next(o for o in obj if o.get('exchange_role')==r and (p is None or o.parent==p))
def center(o):
    return sum((o.matrix_world@Vector(v) for v in o.bound_box),Vector())/8
def tree(o):
    m=o.matrix_world
    return BVHTree.FromPolygons([m@v.co for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])
vehicle=s.objects['车辆进出轨迹'];full=s.objects['满仓 A / 水平轨迹'];spare=s.objects['空仓 B / 水平轨迹']
pin=byrole('lock_pin'); clearance=10.;edge_support=10.; grip_align=0
jaws=[o for o in obj if o.get('exchange_role')=='jaw'];assert len(jaws)==8
for f in range(1,271):
    s.frame_set(f)
    for letter,binframe,grip in [('A',full,s.objects['拉钩 A']),('B',spare,s.objects['拉钩 B'])]:
        attached=(61<=f<=232) if letter=='A' else (1<=f<=161)
        if attached:
            for j in [o for o in jaws if o['station']==letter]:
                assert abs(j.location.z)<1e-6
                candidates=[o for o in binframe.children if 'bin_pull_stud'+str(j['side']) in o.name]
                stud=candidates[0]
                expected=grip.matrix_world@Vector((.927,.265*j['side'],.442))
                delta=(expected-center(stud)).length;grip_align=max(delta,grip_align)
                assert delta<.00015,(f,j.name,delta)
                if f in (64,113,159):
                    assert not tree(j).overlap(tree(stud)),(j.name,stud.name)
        if (64<=f<=90 and letter=='A') or (130<=f<=159 and letter=='B'):
            # Reference is the nominal longitudinal centre of a uniform fill, not measured wet-leaf CG.
            off=binframe.matrix_world.translation.x
            lo,hi=.264+off,.912+off;mid=(lo+hi)/2
            supports=[x for x in (lo,min(.959,hi)) if lo<=x<=.959]
            supports += [1.037+.144*i for i in range(8) if lo<=1.037+.144*i<=hi]
            span=min(mid-min(supports),max(supports)-mid)
            edge_support=min(edge_support,span)
            assert span>0,(f,'support',supports)
    lockface=pin.matrix_world@Vector((.895,.3905,.415))
    if 64<=f<=159:
        clearance=min(clearance,lockface.y-.398)
        assert lockface.y>.398
    if f<=61 or f>=161:
        eye=byrole('cassette_eye',full if f<=61 else spare)
        c=center(eye)
        assert abs(lockface.x-c.x)<.0001 and abs(lockface.z-c.z)<.0001 and lockface.y<c.y
    if 96<=f<=124:
        assert abs(full.location.x-1.05)<1e-5 and abs(spare.location.x-1.05)<1e-5
s.frame_set(255)
limits=[]
for slide in [o for o in obj if o.get('exchange_role')=='service_slide' and o['station']=='A']:
    for part in slide.children:
        pts=[part.matrix_world@Vector(v) for v in part.bound_box]
        if max(v.z for v in pts)>.305:
            limits.append(min(abs(v.y-full.location.y)-.396 for v in pts))
service_gap=min(limits)
assert service_gap>.030
doc={'维护位_抱爪组件距满仓口横向包络最小间隙_mm':round(service_gap*1000,2),'验证范围':'名义网格及动画时序。均匀装载纵向中心为布置假设。未验证全装配干涉、实际重心、器件承载、夹持力及电气联锁。','计算_帧数':270,'计算_抱爪轴线对原牵引销中心最大偏差_mm':round(1000*grip_align,3),'计算_锁销退离锁耳端面_mm':round(1000*clearance,2),'计算_抽送时纵向支承点包络对假设中心最小余量_mm':round(1000*edge_support,2),'抽样_抱爪与牵引销网格相交':False,'取样帧':[64,113,159]}
print(doc)
Path(__file__).with_name('换仓接口与时序复核.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
