"""Blender 4.3.2. Verify the service route on the opened native model.
blender -b 叶巡_多地表清扫总装.blend -P service_intake.py -- --audit
The release motion is fixture-supported and quasi-static. Dimensions are nominal mm.
"""
from pathlib import Path
from math import atan2,cos,sin,pi,sqrt,radians
import argparse,hashlib,json,sys
from functools import lru_cache
import bpy
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from bpy_extras.object_utils import world_to_camera_view

p=argparse.ArgumentParser();p.add_argument('--audit',action='store_true');p.add_argument('--photos',action='store_true');p.add_argument('--output',type=Path,default=Path(__file__).parent)
args=p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;model=Path(bpy.data.filepath);deps=bpy.context.evaluated_depsgraph_get()
assembly_hash=hashlib.sha256(model.read_bytes()).hexdigest()
PX,PY=-458.,-576.;CX,CY=-529.,-541.;ZBALL=138.90;R=1.73;STROKE=4.3;R0=9.922
def xyz(x,y,z):return Vector((x*.001,y*.001,z*.001))
I=Matrix.Identity(4)
def zt(d):return Matrix.Translation((0,0,d*.001))
def rotate(around,angle,axis):
    t=Matrix.Translation(around)
    return t@Matrix.Rotation(angle,4,axis)@t.inverted()
def steps(a,b,n):return [a+(b-a)*i/n for i in range(1,n+1)]
parts={o.name:o for o in s.objects if o.type=='MESH' and not o.hide_render}
own=[n for n in parts if n.startswith('Intake.') or any(c.name.startswith('02 土面适配件') for c in parts[n].users_collection)]
assert 'Intake.母座沟槽止挡卡环' in own
def group(n):
    o=parts[n];tag=o.get('intake_part')
    k=n.removeprefix('Intake.')
    if k=='快接滑套':return 'sleeve'
    if k=='滑套复位弹簧':return 'spring'
    if k.startswith('快接锁珠'):return 'ball'+k[-1]
    if tag=='head' and k[0] in ('内','外'):
        side=k[0];tail=k[1:]
        if tail.startswith(('防滑手拧螺母','螺母浮动垫圈翻边')):return side+'nut'
        if tail=='锁紧垫圈':return side+'washer'
        if tail in ('摆栓芯轴','摆栓螺纹段','芯轴尾槽','螺母防脱卡圈','摆栓眼环'):return side+'swing'
    if n in own and (tag in ('removable_air','head') or (tag is None and not n.startswith('偏置上升管'))):
        return 'head'
    return 'fixed'
groups={n:group(n) for n in parts}
def limits(rows,z):
    for (a,ra),(b,rb) in zip(rows,rows[1:]):
        if a<=z<=b and b>a:return ra+(rb-ra)*(z-a)/(b-a)
    return None
plug_profile=[(110,8.2),(119,8.8),(125,8.2),(127,10.7),(129,11.2),(132,8.8),(136,8.8),(137,7.8),(140,7.8),(141,8.8),(144,8.65)]
sleeve_profile=[(130.9,11.67),(132.02,11.67),(132.45,12.96),(135.4,12.96),(136.6,11.67),(150.,11.67)]
samples=[(R*(i-120)/120,R*sqrt(max(0,1-((i-120)/120)**2))) for i in range(241)]
def required_ball_radius(drop):
    return max([R0]+[rad+w+.008 for dz,w in samples if (rad:=limits(plug_profile,ZBALL+dz+drop)) is not None])
def radius_allowed(lift):
    return min(rad-w for dz,w in samples if (rad:=limits(sleeve_profile,ZBALL+dz-lift)) is not None)
def stages():
    state={'内nut':0.,'外nut':0.,'内angle':0.,'外angle':0.,'lift':0.,'r':R0,'drop':0.,'out':0.}
    result=[('锁紧',state.copy())]
    def setpar(stage,key,values):
        for value in values:
            state[key]=value;result.append((stage,state.copy()))
    for side in ('内','外'):setpar('松防脱螺母',side+'nut',steps(0,5,20))
    for side in ('内','外'):setpar('翻出摆栓',side+'angle',steps(0,62,31))
    setpar('上提锁套','lift',steps(0,STROKE,43))
    for drop in steps(0,10,50):
        state['r']=max(state['r'],required_ball_radius(drop))
        setpar('托架下移、公插解锁','drop',[drop])
    for lift in steps(STROKE,0,43):
        state['r']=max(R0,min(state['r'],radius_allowed(lift)-.018))
        setpar('空母座复位','lift',[lift])
    setpar('托架下移','drop',steps(10,52,42));setpar('向车外移出','out',steps(0,180,45))
    setpar('送回车下','out',steps(180,0,45));setpar('托架升至导向区','drop',steps(52,10,42))
    setpar('上提锁套准备插合','lift',steps(0,STROKE,43))
    for drop in steps(10,0,50):
        state['r']=max(state['r'],required_ball_radius(drop))
        setpar('托架顶升、公插就位','drop',[drop])
    for lift in steps(STROKE,0,43):
        state['r']=max(R0,min(state['r'],radius_allowed(lift)-.018))
        setpar('松手锁套复位','lift',[lift])
    for side in ('外','内'):setpar('两侧摆栓入叉',side+'angle',steps(62,0,31))
    for side in ('外','内'):setpar('螺母旋紧',side+'nut',steps(5,0,20))
    assert all(abs(state[k]-v)<1e-9 for k,v in result[0][1].items())
    return result
state_list=stages()
def motions(st):
    head=Matrix.Translation(xyz(0,-st['out'],-st['drop']))
    transforms={'fixed':I,'head':head,'sleeve':zt(st['lift'])}
    # Affine centreline bounds; tree() and the action photograph use winding-aware deformation.
    scale=1.-st['lift']/7.5
    top=xyz(0,0,159.8)
    transforms['spring']=Matrix.Translation(top)@Matrix.Diagonal((1,1,scale,1))@Matrix.Translation(-top)
    for j in range(3):
        a=2*pi*j/3;d=st['r']-R0
        transforms['ball'+str(j+1)]=Matrix.Translation(xyz(d*cos(a),d*sin(a),0))
    for side,sign in [('内',1),('外',-1)]:
        pivot=xyz(CX,CY+sign*42,120)
        turn=rotate(pivot,radians(-sign*st[side+'angle']),'X');release=st[side+'nut']
        transforms[side+'swing']=head@turn
        transforms[side+'nut']=head@turn@zt(release)@rotate(pivot,2*pi*release,'Z')
        transforms[side+'washer']=head@turn@zt(max(0,release-.1))
    return transforms
def corners(obj):
    e=obj.evaluated_get(deps);return [e.matrix_world@Vector(pt) for pt in e.bound_box]
def bounds(points):
    return tuple((min(a),max(a)) for a in zip(*points))
def contact(a,b,tol=.000015):
    return all(min(h,k)-max(l,j)>tol for (l,h),(j,k) in zip(a,b))
native={};fixed_trees={}
def mesh(n):
    if n not in native:
        ob=parts[n].evaluated_get(deps);m=ob.to_mesh()
        try:native[n]=([ob.matrix_world@v.co for v in m.vertices],[list(f.vertices) for f in m.polygons])
        finally:ob.to_mesh_clear()
    return native[n]
def spring_points(points,lift):
    # Recover the winding station from angle and height. Preserve circular wire diameter
    # while changing pitch, including vertices created by the inset's half-section.
    result=[]
    for q in points:
        a=(atan2(q.y*1000-PY,q.x*1000-PX)/(2*pi))%1
        winding=a+round(3.5*(q.z*1000-152.30)/7.50-a)
        u=min(1.,max(0.,winding/3.5))
        result.append(q+Vector((0,0,(1-u)*lift*.001)))
    return result
def tree(n,xf=I):
    v,f=mesh(n)
    if n=='Intake.滑套复位弹簧':
        return BVHTree.FromPolygons(spring_points(v,(1-xf[2][2])*7.50),f)
    return BVHTree.FromPolygons([xf@q for q in v],f)
def identity_key(g,st):
    if g=='head':return (st['drop'],st['out'])
    if g=='sleeve' or g=='spring':return (st['lift'],)
    if g.startswith('ball'):return (st['r'],)
    return (st['drop'],st['out'],st[g[0]+'angle'],0 if g.endswith('swing') else st[g[0]+'nut'])
def audit():
    moving=[n for n in own if groups[n]!='fixed']
    corners_by={n:corners(parts[n]) for n in parts}
    static_bounds={n:bounds(v) for n,v in corners_by.items() if groups[n]=='fixed'}
    # Restrict static geometry to a conservative box containing both poses and the approach.
    static=[n for n,b in static_bounds.items() if contact(b,[(-.73,-.38),(-.95,-.43),(-.10,.20)])]
    blocked=[];test_count=0;seen=set();checked=set()
    for stage,st in state_list:
        xf=motions(st)
        for n in moving:
            g=groups[n];key=(n,identity_key(g,st))
            if key in seen:continue
            seen.add(key)
            bounds_n=bounds([xf[g]@v for v in corners_by[n]])
            possible=[f for f in static if contact(bounds_n,static_bounds[f])]
            if not possible:continue
            tb=tree(n,xf[g])
            for f in possible:
                if f not in fixed_trees:fixed_trees[f]=tree(f)
                test_count+=1;checked.add((n,f))
                if n=='Intake.快接滑套' and ((f=='Intake.快接母座' and st['lift']==0) or
                      (f=='Intake.弹簧止推圈' and abs(st['lift']-STROKE)<1e-6)):continue  # actual positive stops
                if tb.overlap(fixed_trees[f]):
                    pair=(n,f)
                    if pair not in [tuple(v['零件']) for v in blocked]:
                        blocked.append({'阶段':stage,'零件':pair,'状态':st.copy()})
    # Gauge the male's axial retention against the three spherical detents,
    # and its release with the sleeve relief aligned. 2-D swept sphere support
    # matches the radial section of the actual revolved meshes.
    release_clear=min(radius_allowed(st['lift'])-st['r'] for _,st in state_list)
    max_pull=max(required_ball_radius(d)-radius_allowed(0) for d in steps(0,6,300))
    bounds_inner=(1.73**2-1.60**2)**.5+9.15
    seating_holes=3
    for _stage,st in state_list:
        assert st['r']>=required_ball_radius(st['drop'])-.015
        assert st['r']>bounds_inner and st['r']<=radius_allowed(st['lift'])+.002
    assert max_pull>.35 and release_clear>0
    return {'总装SHA256':assembly_hash,'公差条件':'新增尺寸为名义设计假设。图中状态为中位尺寸。',
       '状态数_含四百余正反向姿态':len(state_list),'检查_唯一运动件姿态':len(seen),'检查_刚性静件物件数':len(static),
       '检查_包围盒后网格相交测试':test_count,'检查_唯一候选配对':len(checked),'静件交叉记录':blocked,
       '球锁':{'锁珠数':seating_holes,'球径_mm':3.46,'内侧缩口直径_mm':3.20,'导向孔直径_mm':3.68,
         '解锁套运动_mm':STROKE,'解锁方向':'沿母座轴线向车体上提（+Z），保持上提时使公插和托住的吸头共同向下。',
         '锁态径向止退量_mm_计算':round(max_pull,3),'运动中钢球对套内轮廓最小径向余量_mm_计算':round(release_clear,3),
         '最小值所在界面与工位':'球外缘与套筒锁紧圆柱内壁。锁态初始 z行程0、公插下移0，11.670 − (9.922 + 1.730) = 0.018 mm；凸轮复位的说明性轨迹亦保留0.018 mm。加工图上的配合公差须另行确定。',
         '释放槽位置的额外径向空间_mm_计算':round(radius_allowed(STROKE)-max(st['r'] for _,st in state_list),3),
         '试制判据':'必须结合孔位度、偏心、涂层与配合公差核算。含砂卡滞试验后再择取裕量、污染防护和保养安排，并以锁持力、脱开力及泄漏试验放行。',
         '空座球孔缩口最小中心半径_mm_计算':round(bounds_inner,3),'球所在的穿孔':'径向外孔包容球体，朝通气孔一端为缩口。空母座的球由缩口和套筒共同限位。'},
       '复位与限位':{'套下止':'套内凸肩抵母座外台阶 z=150.0 mm','套上止':'外唇抵钢制限位杯下边 z=156.2 mm',
         '压簧安装长_mm':8.30,'上提到底后的可用长_mm':4.00,'线径_mm':.8,'模型螺旋圈数':3.5,
         '满行程相邻圈中心距_mm_计算':.914,'满行程名义圈间隙_mm_计算':.114,'备注':'名义同相位处螺距减去线径。弹簧端圈型式、刚度及预压力待台架确认。'},
       '摆栓':{'铰接轴':'两侧各一根 X 向铰销','手拧螺距_mm':1.,'上退转数':5,'上退_mm':5.,'翻出角度_deg':62,
        '端部卡圈':'柄端卡圈落在轴槽内。螺母上端留 0.16 mm 至防脱圈。浮动垫圈由螺母下翻边捕获。',
        '上退后的残余螺纹长度_mm_计算':round(154.25-147.3,2),'侧导板单侧名义间隙_mm_假设':.25},
       '检修轨迹':{'隔离':'平地停机、动力断开、回路泄压、上机械维修架。用移动托台接住吸头。','竖直脱开_mm':52,'外移_mm':180,
            '最低名义硬件z_mm_运行位':11,'无托架时下移末端相对原地面_mm':-41,'检修提升_mm_假设':100,
            '完全下移后距地_mm_按最低硬件计算':59},
       '验证范围':'三角表面交叉按离散姿态检测，不含完全包容、公差最坏叠加、支架变形、泥沙、线束、工具可达率、密封、压簧力及压力。联锁为机械形状约束。'}
def witness(a,xa,b,xb):
    return bool(tree(a,xa).overlap(tree(b,xb)))
def interaction_checks():
    male='Intake.快接公插与管尾';tube='Intake.快接母座';sleeve='Intake.快接滑套'
    stop='Intake.弹簧止推圈';expected=[];bad=[];tests=0;cache=set()
    lower_stop=[witness(sleeve,zt(mm),tube,I) for mm in (-.08,.08)]
    upper_stop=[witness(sleeve,zt(mm),stop,I) for mm in (STROKE-.08,STROKE+.08)]
    assert lower_stop==[True,False] and upper_stop==[False,True],(lower_stop,upper_stop)
    for j in (1,2,3):
        ball='Intake.快接锁珠'+str(j);expected.append(witness(male,zt(-2.),ball,I))
        assert not witness(male,I,ball,I)
    assert all(expected)
    for side,sgn in [('内',1),('外',-1)]:
        shaft='Intake.'+side+'摆栓螺纹段';nut='Intake.'+side+'防滑手拧螺母';clip='Intake.'+side+'螺母防脱卡圈'
        pivot=xyz(CX,CY+sgn*42,120)
        for release in steps(0,5,41):
            move=zt(release)@rotate(pivot,2*pi*release,'Z')
            if witness(nut,move,shaft,I):bad.append([side,'螺纹旋转升程',release])
        assert witness(nut,zt(.50),shaft,I), 'False axial escape on thread'
        assert witness(nut,zt(5.34)@rotate(pivot,2*pi*5.34,'Z'),clip,I)
    for stage,st in state_list:
        # Only these objects have relative motion in the air joint. Reuse pair
        # states on return and while the user operates the independent clamps.
        if st['out'] or st['drop']>11:continue
        x=motions(st)
        for j in (1,2,3):
            b='Intake.快接锁珠'+str(j)
            for n,g in ((sleeve,'sleeve'),(male,'head'),(tube,'fixed')):
                key=(j,n,round(st['r'],6),round(st['lift'] if g=='sleeve' else st['drop'] if g=='head' else 0.,6))
                if key in cache:continue
                cache.add(key);tests+=1
                if witness(b,x['ball'+str(j)],n,x[g]):bad.append([stage,j,n,key[2:]])
    return {'止肩越位对照_±0.08mm_碰撞布尔':{'下止前后':lower_stop,'上止前后':upper_stop},
      '闭锁强拉公插2mm_三球干涉':expected,'正反路径钢球相对公插、套及球座网格测试':tests,
      '摆栓螺纹':'两侧从0–5圈各41个中间姿态；不旋转直接拔0.5 mm，两端牙面均干涉。背出5.34 mm两端均与防脱卡圈相交。',
      '预期外网格干涉':bad}
def finger_routes():
    # Two small fingertip pads represent only the first pair of contacts. The access
    # route is tested from a free starting point on the vehicle exterior, in 2 mm
    # increments. Wrist shape and gloves must still be checked in the full-size mockup.
    output={};box_by={n:corners(parts[n]) for n in parts};radius=.005
    for target,center,grip,phase in [
            ('Intake.快接滑套',(PX,PY,142.5),20.2,'上提锁套'),
            ('Intake.外防滑手拧螺母',(CX,CY-42,147.7),13.9,'松防脱螺母'),
            ('Intake.内防滑手拧螺母',(CX,CY+42,147.7),13.9,'松防脱螺母')]:
        state=next(st for phase0,st in state_list if phase0==phase)
        transforms=motions(state)
        bounds_by={n:bounds([transforms[groups[n]]@v for v in corners]) for n,corners in box_by.items() if n!=target}
        trees={}
        def clear(pt):
            bbox=[(v-radius,v+radius) for v in pt]
            for n,b in bounds_by.items():
                if not contact(bbox,b,0):continue
                if n not in trees:trees[n]=tree(n,transforms[groups[n]])
                nearest=trees[n].find_nearest(pt,radius)
                if nearest[0] is not None:return False
            return True
        ok=None
        for angle in (270,315,225,0,180,245,295,335,205,45,135,90):
            if ok:break
            for dz in (.0,.40,.75,.95,.995,-.30,-.62,-.88):
                a=radians(angle);h=sqrt(1-dz*dz);approach=Vector((cos(a)*h,sin(a)*h,dz))
                lateral=Vector((-sin(a),cos(a),0))
                center3=xyz(*center)
                test=lambda delta: all(clear(center3+lateral*grip*.001*side+delta) for side in (-1,1))
                if not all(test(approach*(i*.002)) for i in range(46)):continue
                if not all(test(Vector((0,0,i*.001))) for i in range(6)):continue
                ok={'双指触区中心_mm':center,'进手方向_从触区指向入口':[round(x,4) for x in approach],
                    '指腹双侧方向':[round(x,4) for x in lateral],
                    '入口中心_mm':[round(x*1000,2) for x in center3+approach*.09],'直线长度_mm':90,'累计两指进入采样':92}
                break
        output[target]=ok
    return {'假设':'两枚直径10 mm指腹球，沿90 mm直线路径、每2 mm检测到车上三角表面的最近距离。额外检查两指从触点上移5 mm。托台、整掌、手套尺寸和实际扭矩须样机复核。','途径':output}

def swing_clearance():
    # Rigid components are compared in the removable head's translating reference
    # frame. Only the hinge, nut and swivel washer introduce relative movement.
    labels=[n for n in own if groups[n].startswith(('内','外'))]
    heads=[n for n in own if groups[n]=='head']
    corners_by={n:corners(parts[n]) for n in heads+labels}
    base={n:bounds(v) for n,v in corners_by.items()}
    local_tree={};found=[];count=0;seen=set()
    for side in ('内','外'):
        for release,angle in ([(v,0) for v in [0]+steps(0,5,20)]+[(5,a) for a in steps(0,62,31)]):
            state=state_list[0][1].copy();state[side+'nut']=release;state[side+'angle']=angle
            trans=motions(state)
            names=[n for n in labels if groups[n].startswith(side)]
            for n in names:
                xf=trans[groups[n]]
                bounds_n=bounds([xf@q for q in corners_by[n]]);active=None
                for other in heads:
                    if not contact(bounds_n,base[other]):continue
                    key=(n,other,angle,0 if groups[n].endswith('swing') else release)
                    if key in seen:continue
                    seen.add(key);count+=1
                    if active is None:active=tree(n,xf)
                    if other not in local_tree:local_tree[other]=tree(other)
                    if active.overlap(local_tree[other]):
                        pair=(n,other)
                        if not any(tuple(r['物件'])==pair for r in found):found.append({'物件':pair,'退旋_mm':release,'摆角_deg':angle})
    return {'随头运动件相对两侧摆栓螺母、垫圈及摆栓的候选网格测试':count,'意外交叉':found}

if args.audit:
    data=audit()
    data['功能止退对照']=interaction_checks()
    data['随头关节']=swing_clearance()
    data['指腹可达性']=finger_routes()
    (out/'吸头快拆完整动作复核.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    assert not data['静件交叉记录'] and not data['功能止退对照']['预期外网格干涉'] and not data['随头关节']['意外交叉'], data
    assert all(route is not None for route in data['指腹可达性']['途径'].values()), data['指腹可达性']
    print('SWEEP',len(state_list),'poses passed')
if args.photos:
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from service_intake_photo import photograph
    photograph(s,model,state_list,groups,motions,spring_points,parts,out)
