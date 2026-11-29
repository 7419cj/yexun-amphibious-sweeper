"""Reopen the installed RevM scene, measure both spindles and screen surrounding hardware."""
from pathlib import Path
from math import hypot,pi,sin,cos
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

s=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
parts=[o for o in s.objects if o.type in ('MESH','CURVE') and not o.hide_render and not o.name.startswith('STAGE ')]
boxes={};cache={}
def box(o):
    if o.name not in boxes:
        e=o.evaluated_get(dg);pts=[e.matrix_world@Vector(v) for v in e.bound_box]
        boxes[o.name]=[(min(v[i] for v in pts),max(v[i] for v in pts)) for i in range(3)]
    return boxes[o.name]
def tree(o):
    if o.name not in cache:
        e=o.evaluated_get(dg);m=e.to_mesh()
        try:cache[o.name]=BVHTree.FromPolygons([e.matrix_world@v.co for v in m.vertices],[p.vertices[:] for p in m.polygons])
        finally:e.to_mesh_clear()
    return cache[o.name]
def tp(o):
    return [o.matrix_world@v.co for v in o.data.vertices]
def end_gap(a,b):
    return round(1000*(box(b)[2][0]-box(a)[2][1]),2)
def report_side(tag,sign):
    part=lambda name:s.objects['Side.'+tag+'.'+name]
    hub=part('刷盘_六方驱动孔');shaft=part('刷轴_台阶与六方端')
    lower=part('下轴承_内圈');upper=part('上轴承_内圈')
    xc=-.890;yc=.447*sign
    def rad(v):return hypot(v.x-xc,v.y-yc)
    def flats(ob,z):
        pts=[v for v in tp(ob) if abs(v.z-z)<.00006]
        return min(rad(v) for v in pts)*2000
    outer=part('下轴承_外圈')
    bore=round(min(rad(v) for v in tp(lower))*2000,2);od=round(max(rad(v) for v in tp(outer))*2000,2)
    width=round(1000*(box(lower)[2][1]-box(lower)[2][0]),2)
    assert [bore,od,width]==[17.,35.,10.]
    hexhub=round(flats(hub,.053),2)
    # At the drive tip, exclude the tapped axial bore from the across-flats check.
    hexshaft=round(min(rad(v) for v in tp(shaft) if abs(v.z-.05325)<1.e-5 and rad(v)>.008)*2000,2)
    assert [hexhub,hexshaft]==[20.2,20.]
    fixed=part('双轴承筒')
    axial=end_gap(hub,fixed);assert axial>=1.5
    reducer=part('齿轮减速箱_选型外廓')
    flange_holes=[]
    for i in range(4):
        a=i*pi/2
        origin=Vector((xc+.0275*cos(a),yc+sign*.0275*sin(a),.119))
        head_hole=tree(fixed).ray_cast(origin,Vector((0,0,1)),.007)[0]
        socket=tree(reducer).ray_cast(origin,Vector((0,0,1)),.019)[0]
        flange_holes.append(head_hole is None and socket is not None and abs(socket.z-.1345)<.0001)
    assert all(flange_holes)
    deck=next(o for o in parts if o.name.startswith('Side.Deck / 侧刷安装桥穿孔'))
    borepass=[]
    for x,y in [(48*cos(pi/4+i*pi/2),48*sin(pi/4+i*pi/2)) for i in range(4)]+[(17,-76),(34,-76)]:
        origin=Vector((xc+x*.001,yc+y*sign*.001,.240))
        test=tree(deck).ray_cast(origin,Vector((0,0,1)),.016)[0]
        witness=tree(deck).ray_cast(origin+Vector((.006,0,0)),Vector((0,0,1)),.016)[0]
        borepass.append(test is None and witness is not None)
    assert all(borepass)
    brush=[o for o in parts if o.name.startswith('Side.'+tag+'.') and o.get('paved_flexible')]
    center_radius=max(max(rad(v) for v in tp(o)) for o in brush)
    assert len(brush)==18 and abs(center_radius*1000-237)<1.2
    rail=s.objects['rail_'+('1' if sign>0 else '0')];bottom=part('纵梁夹具_下半箍')
    top=part('纵梁夹具_上半箍')
    assert abs(end_gap(bottom,rail))<.05 and abs(end_gap(rail,top))<.05
    return {'计算_刷盘直径_mm':round(2e3*max(rad(v) for v in tp(hub)),2),
            '计算_刷尖最大半径_mm':round(1000*center_radius,2),'计算_刷尖最低处_mm':round(1000*min(box(o)[2][0] for o in brush),2),
            '选型_上下轴承内径外径宽度_mm':[bore,od,width],
            '计算_六方轴及盘孔对边_mm':[hexshaft,hexhub],
            '计算_盘与固定筒轴向间隙_mm':axial,
            '计算_减速箱与轴承筒法兰螺钉孔数':sum(flange_holes),'计算_空心支柱和隔振座对应甲板通孔数':sum(borepass),'计算_上下半箍与纵梁名义接触':True}
result={side:report_side(side,sign) for side,sign in [('L',1),('R',-1)]}
rigid=[];flexible=[]
for a in [p for p in parts if p.name.startswith(('Side.L.','Side.R.'))]:
    for b in [p for p in parts if not p.name.startswith('Side.')]:
        if any(min(m[1],n[1])-max(m[0],n[0])<=.000001 for m,n in zip(box(a),box(b))):continue
        if tree(a).overlap(tree(b)):
            (flexible if a.get('paved_flexible') else rigid).append([a.name,b.name])
result.update({'轴承外形选型依据':'SKF 6003-2RSH 官方尺寸表仅用于核对17×35×10 mm包络。内圈滚道、滚动体、保持架及密封的显示几何均为项目示意，载荷寿命与密封形式待供应商选型。',
               '尺寸参考链接':'https://www.skf.com/group/products/rolling-bearings/ball-bearings/deep-groove-ball-bearings/productid-6003-2RSH',
               '静态刚件与其余原车及升级件三角面交叉':rigid,'名义姿态柔性刷丝交叠_需台架观察':flexible,
               '说明':'源双轴位置和刷尖扫幅保留。原半径137 mm刚性盘与滚条相交，改为半径100 mm，尼龙刷丝根部移入。原顶罩开后向过料槽，前部及左右围护保留。M03为双边刷和单滚刷。新刷盘、悬置、紧固和接口尺寸均属布置假设；6003为拟选尺寸系列，密封形式及游隙等级待选型。密封电机减速箱按安装及输出外廓表达，额定扭矩、电压、接头脚位未定。螺纹/绕组、减速器齿形、实测防水和电气不在本专项范围。',
               '验证范围':'复核标称静态几何；对侧刷单元与其余机构做三角面筛查，另检查上下半箍接触与每侧六个甲板通孔。未检测自身每处配合、全旋转扫掠、刷丝受力、密封磨耗、公差链、离地高变化、刷毛卷入以及实机寿命。'})
out=Path(__file__).with_name('硬地侧刷装配复核.json')
out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print('SIDE FIT',json.dumps(result,ensure_ascii=False))
assert not rigid,rigid
