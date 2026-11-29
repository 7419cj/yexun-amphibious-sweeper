"""Continue actual three-link pickup states, at their drive phase, against the complete installed section.

python replay_leaf_handoff.py section_y31.json actual_handoffs.json --output result.json
Requires Pymunk 7.4.0. State/geometry coordinates are converted to mm to match pickup_dynamics.py.
"""
import argparse,collections,hashlib,json,math
from pathlib import Path
import pymunk as pm
from pymunk import Vec2d as V
from simulate_belt_transfer import Section,PREFIX

def run(sec,state,dt):
    speed=state['belt_speed_mm_s'];time0=state['time_s'];phase=state['belt_phase_mm'];duration=state.get('duration_s',8)
    sp=pm.Space(threaded=False);sp.gravity=(0,-9810);sp.iterations=24;sp.collision_slop=.025
    sp.sleep_time_threshold=math.inf;sp.collision_persistence=3
    mech=pm.ShapeFilter(categories=1,mask=2);leaf_filter=pm.ShapeFilter(categories=2,mask=1)
    names={}
    def mech_shape(shape,name,friction):
        shape.filter=mech;shape.friction=friction;shape.elasticity=.03;shape.collision_type=1;sp.add(shape);names[shape]=name
    for name,edges in sec.fixed.items():
        if name.startswith(('roller_strip_','pickup_drum')):continue
        for p,q in edges:
            a,b=V(*p)*1000,V(*q)*1000
            if a==b:continue
            shape=pm.Segment(sp.static_body,a,b,.013 if name==PREFIX+'闭环输送带' else .012)
            mu=.43
            if name==PREFIX+'闭环输送带':
                shape.surface_velocity=sec.surface_dir((a+b)*.0005)*speed;mu=.75
            elif name.startswith('Pickup.Shoe.'):
                mu=.29 if ('导罩' in name) else .35
            mech_shape(shape,name,mu)
    moving=[]
    for name,offset,poly in sec.flights:
        body=pm.Body(body_type=pm.Body.KINEMATIC)
        pos,d=sec.pose(offset+.001*phase)
        body.position=pos*1000;body.angle=d.angle;sp.add(body)
        mech_shape(pm.Poly(body,[(1000*x,1000*y) for x,y in poly]),name,.68)
        moving.append([offset,body,None])
    pieces=[]
    for item in state['links']:
        body=pm.Body(item['mass_kg'],item['moment_kg_mm2'])
        body.position=item['position_mm'];body.angle=item['angle_rad']
        body.velocity=item['velocity_mm_s'];body.angular_velocity=item['omega_rad_s'];sp.add(body)
        pts=[V(*q) for q in item['local_points_mm']]
        for a,b in zip(pts,pts[1:]):
            shape=pm.Segment(body,a,b,.225);shape.friction=state['leaf_friction'];shape.elasticity=.025
            shape.filter=leaf_filter;shape.collision_type=2;sp.add(shape)
        if pieces:
            prev,coords=pieces[-1]
            sp.add(pm.PivotJoint(prev,body,coords[-1],pts[0]),pm.DampedRotarySpring(prev,body,0,700,3.4),pm.RotaryLimitJoint(prev,body,-.88,.88))
        pieces.append((body,pts))
    assert len(pieces)==3
    step_contacts=set()
    def hit(event,space_,data_):
        step_contacts.update(names[x] for x in event.shapes if x in names)
    sp.on_collision(1,2,post_solve=hit)
    total=sum(b.mass for b,_ in pieces)
    ctr=lambda:sum((b.position*(b.mass/total) for b,_ in pieces),V(0,0))
    before=ctr();path=[];contacts={};open_cross=None;fully_below=False;rest_since=None;first_floor=None;status='截止时未稳定留底'
    maxu=-1e4;maxz=-1e4;threshold=(sec.zrim)*1000;ap=[x*1000 for x in sec.ap]
    end=time0
    for i in range(int(duration/dt)):
        now=time0+i*dt;step_contacts.clear()
        for motion in moving:
            offset,body,old=motion
            start=(offset+.001*(phase+speed*i*dt))%sec.loop;finish=start+speed*.001*dt
            straight='carry' if finish<=sec.L else ('return' if sec.L+math.pi*sec.R<=start and finish<=2*sec.L+math.pi*sec.R else None)
            if straight and straight==old:continue
            a,d=sec.pose(start);b,e=sec.pose(finish)
            body.position=a*1000;body.angle=d.angle;body.velocity=(b-a)*1000/dt;body.angular_velocity=d.get_angle_between(e)/dt;motion[2]=straight
        sp.step(dt);end=now+dt;c=ctr()
        for n in step_contacts:
            if n not in contacts:contacts[n]=round(end,4)
        pts=[body.local_to_world(v) for body,coords in pieces for v in coords]
        mins=[min(v[j] for v in pts) for j in (0,1)];maxs=[max(v[j] for v in pts) for j in (0,1)]
        inside=ap[0]<mins[0] and maxs[0]<ap[1]
        u=((c*.001)-sec.tail).dot(sec.T)*1000;maxu=max(maxu,u);maxz=max(maxz,c.y)
        if before.y>=threshold>c.y and inside and open_cross is None:open_cross=end
        if open_cross and maxs[1]<threshold and inside:fully_below=True
        onfloor=('washthrough_floor_screen' in step_contacts or 'bin' in step_contacts) and abs(c.y-sec.floor*1000)<45
        if fully_below and onfloor and first_floor is None:first_floor=end
        vmax=max(b.velocity_at_local_point(v).length for b,ps in pieces for v in ps)
        if fully_below and first_floor and sec.inner[0]*1000<c.x<sec.inner[1]*1000 and vmax<35:
            if rest_since is None:rest_since=end
            if end-rest_since>=.55:
                status='整叶通过仓沿并低速停留仓底';break
        else:rest_since=None
        if u<110 and open_cross is None:
            status='退出输送段回到刷腔方向';break
        if c.y<150:
            status='穿过供应的二维截面底部';break
        if i%max(1,round(.06/dt))==0:path.append([round(end,4),round(c.x,2),round(c.y,2),round(u,2)])
        before=c
    return {'工况':state['case'],'交接全局时刻_s':time0,'传送带速度_mm_s':speed,'步长_s':dt,'时间坐标':'地面试验启动为零秒',
            '交接时计算带相位_mm':round(phase%(1000*sec.loop),4),'交接原始全状态':state,
            '结论':status,'整叶低于仓沿':fully_below,'中心过仓沿_s':round(open_cross,4) if open_cross else None,
            '首次到达仓底_s':round(first_floor,4) if first_floor else None,'最后时刻_s':round(end,4),'最终XZ_mm':[round(v,2) for v in ctr()],
            '最大带向坐标_mm':round(maxu,2),'最高质心Z_mm':round(maxz,2),'首次接触部件及全局秒':contacts,'续算采样_全局秒_XZ_u毫米':path}

if __name__=='__main__':
    cli=argparse.ArgumentParser();cli.add_argument('geometry',type=Path);cli.add_argument('handoff',type=Path);cli.add_argument('--dt',type=float,default=1/3200);cli.add_argument('--check-half-step',action='store_true');cli.add_argument('--omit-scraper',action='store_true');cli.add_argument('--output',type=Path,default=Path(__file__).with_name('实得叶片上带状态续算.json'));params=cli.parse_args()
    data=json.loads(params.geometry.read_text())
    removed=[]
    if params.omit_scraper:
        for section in data['sections']:
            for name in list(section):
                if name.startswith('Pickup.Shoe.') and ('剥离' in name or '卸料' in name):
                    removed.append(name);del section[name]
        assert removed,'controlled comparison requested but no actual scraper was present'
    index=next(i for i,y in enumerate(data['y']) if abs(y-.031)<.00001);sec=Section(data,index)
    source=json.loads(params.handoff.read_text());states=[]
    for name,original in source.items():
        h=original['交接']
        links=[{'position_mm':q['质心XZ'],'velocity_mm_s':q['质心速度XZ'],'angle_rad':q['角度'],'omega_rad_s':q['角速度'],
                'mass_kg':q['质量_kg'],'moment_kg_mm2':q['转动惯量_kgmm2'],'local_points_mm':q['局部顶点']} for q in h['叶段']]
        assert all(abs(q['碰撞圆边半径_mm']-.225)<1e-6 for q in h['叶段'])
        states.append({'case':name,'dt_s':params.dt,'time_s':h['时间_s'],'belt_speed_mm_s':h['带速_mm_s'],
                       'belt_phase_mm':h['闭环带初相行程_mm'],'leaf_friction':h['叶片表面摩擦'],'links':links,
                       '原连续求解的终点':original['最终末端XZ_mm'],'原连续求解入仓':original['原算越过仓口'],'原连续求解留底':original['停留']})
    reports=[run(sec,state,state['dt_s']) for state in states]
    result={'方法':'从地面连续求解所得三段柔叶的每段质心、线/角速度、角度、转动惯量和局部轮廓恢复，并按同一全局时间恢复真实挡筋相位，继续自由接触求解。全车固定截面来自Blender求值网格。交接时不设路标、入仓速度或落点。',
            '模型_SHA256':data['sha256'],'对照移除的零件':removed,'交接输入_SHA256':hashlib.sha256(params.handoff.read_bytes()).hexdigest(),'切面Y_mm':sec.y*1000,
            '求解器':pm.version,'范围':'二维三节叶，角度和线速度来自同一初态的地面轨迹。再启动不携带上一求解器的接触冲量缓存。横向运动、三维托举、水膜及风场待验证。停留为全段边缘速度<35 mm/s持续0.55秒。','工况':reports}
    if params.check_half_step:
        doubled=[run(sec,state,state['dt_s']*.5) for state in states]
        result['减半步长检查']=[{'工况':r['工况'],'步长_s':r['步长_s'],'结论':r['结论'],'最高质心Z_mm':r['最高质心Z_mm'],
                              '最大带向坐标_mm':r['最大带向坐标_mm'],'中心过仓沿_s':r['中心过仓沿_s'],'首次到达仓底_s':r['首次到达仓底_s'],
                              '最终XZ_mm':r['最终XZ_mm'],'最后时刻_s':r['最后时刻_s'],'整叶低于仓沿':r['整叶低于仓沿'],
                              '部件首次接触':r['首次接触部件及全局秒'],'续算采样_全局秒_XZ_u毫米':r['续算采样_全局秒_XZ_u毫米']} for r in doubled]
    if any(any('主动鼓.筒体' in key for key in r['首次接触部件及全局秒']) for r in reports):
        result['接触边界提示']='有算例记录到位于带面内侧的主动鼓筒体接触，薄片与分段网格的近表面接触可能发生数值穿越。禁止用该算例推断皮带实际磨损或受力。'
    params.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    for r in reports:print(r['工况'],r['结论'],r['最终XZ_mm'],r['最大带向坐标_mm'])
