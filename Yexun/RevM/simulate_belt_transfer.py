"""Run planar, contact-driven single-leaf transfer from an installed belt inlet.

1. Extract the actual geometry with extract_belt_section.py in Blender 4.3.2.
2. python simulate_belt_transfer.py /tmp/belt_section.json [--result report.json]
   Requires pymunk==7.2.0. No route or velocity is assigned to a released leaf.
"""
import argparse
import collections
import json
import gzip
import math
from pathlib import Path
import pymunk
from pymunk import Vec2d as V

PREFIX='Paved.Belt.'
TAU=math.tau
def read_geometry(path):
    raw=path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)
def angle(v):return math.atan2(v.y,v.x)
def dot(v,w):return v.dot(w)
def axis(box):return V(*(sum(box[i])/2 for i in (0,2)))
def vec(p):return V(*p)
def quant(v):return [round(x*1000,2) for x in v]
def hull(points):
    pts=sorted(set(points))
    def half(seq):
        out=[]
        for p in seq:
            while len(out)>=2 and (vec(out[-1])-vec(out[-2])).cross(vec(p)-vec(out[-1]))<=1e-9:out.pop()
            out.append(p)
        return out
    return half(pts)[:-1]+half(reversed(pts))[:-1]

def reduce_edges(edges):
    # Only dissolve collinear vertices. Preserve the real walls, shell openings, and screen holes.
    graph=collections.defaultdict(set)
    for a,b in edges:
        a,b=tuple(a),tuple(b);graph[a].add(b);graph[b].add(a)
    for p in list(graph):
        if len(graph[p])!=2:continue
        a,b=tuple(graph[p]);ab=vec(b)-vec(a);ap=vec(p)-vec(a)
        if not ab.length or abs(ab.cross(ap))/ab.length>.000002 or not 0 < dot(ab,ap)<ab.length_squared:continue
        graph[a].discard(p);graph[b].discard(p)
        graph[a].add(b);graph[b].add(a);graph[p].clear()
    return [(a,b) for a in graph for b in graph[a] if a<b]

def aperture(segments,z):
    x=set()
    for a,b in segments:
        if (a[1]-z)*(b[1]-z)<0:
            x.add(round(a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]),5))
    hits=sorted(x)
    if len(hits)!=4:raise ValueError(('rim section',hits))
    return hits[1:3]

class Section:
    def __init__(self,data,index):
        self.y=data['y'][index];self.idx=index;self.sections=data['sections'][index]
        self.tail=axis(data['boxes'][PREFIX+'从动鼓.筒体'])
        self.head=axis(data['boxes'][PREFIX+'主动鼓.筒体'])
        D=self.head-self.tail;self.L=D.length;self.T=D.normalized();self.N=self.T.perpendicular()
        belt=self.sections[PREFIX+'闭环输送带']
        self.R=max(dot(vec(p)-self.tail,self.N) for edge in belt for p in edge)
        self.loop=2*self.L+TAU*self.R
        self.flights=[]
        for name,edges in self.sections.items():
            if not name.startswith(PREFIX+'横挡板.'):continue
            pts=[vec(p)-self.tail for edge in edges for p in edge]
            uu=[dot(p,self.T) for p in pts];s=(min(uu)+max(uu))/2
            fp=hull([(round(dot(p,self.T)-s,7),round(dot(p,self.N)-self.R,7)) for p in pts])
            self.flights.append((name,s,fp))
        assert len(self.flights)==17
        self.fixed={name:reduce_edges(edges) for name,edges in self.sections.items()
                    if not name.startswith(PREFIX+'横挡板.')}
        rz=data['boxes']['bin_rim'][2];self.zrim=sum(rz)/2
        self.ap=aperture(self.sections['bin_rim'],self.zrim)
        self.inner=aperture(self.sections['bin'],rz[0]-.0005)
        self.floor=data['boxes']['washthrough_floor_screen'][2][1]
    def pose(self,s):
        s%=self.loop
        T,N,R,L=self.T,self.N,self.R,self.L
        if s<=L:return self.tail+s*T+R*N,T
        s-=L
        if s<=math.pi*R:
            a=s/R;c,h=math.cos(a),math.sin(a)
            return self.head+R*(h*T+c*N),c*T-h*N
        s-=math.pi*R
        if s<=L:return self.head-s*T-R*N,-T
        a=(s-L)/R;c,h=math.cos(a),math.sin(a)
        return self.tail-R*(h*T+c*N),-c*T+h*N
    def surface_dir(self,p):
        u=dot(p-self.tail,self.T)
        if u<0 or u>self.L:
            radius=(p-(self.tail if u<0 else self.head)).normalized()
            return -radius.perpendicular()
        return self.T if dot(p-self.tail,self.N)>0 else -self.T

def run(sec,case,dt,with_flights=True):
    label,u,n,tilt,length,speed,mu,mass,thickness=case
    space=pymunk.Space();space.gravity=(0,-9.81);space.iterations=22;space.damping=1
    space.collision_slop=.00008;space.sleep_time_threshold=math.inf
    tags={};contact=collections.Counter();static_contacts=collections.Counter();obstacle_events={}
    for name,edges in sec.fixed.items():
        for a,b in edges:
            if a==b:continue
            shape=pymunk.Segment(space.static_body,a,b,.000015)
            shape.friction=mu if name==PREFIX+'闭环输送带' else .40
            if name==PREFIX+'闭环输送带':
                shape.surface_velocity=sec.surface_dir((vec(a)+vec(b))*.5)*speed
            shape.elasticity=0;shape.collision_type=1;space.add(shape);tags[shape]=name
    moving=[]
    for name,s,poly in sec.flights if with_flights else ():
        body=pymunk.Body(body_type=pymunk.Body.KINEMATIC);p,t=sec.pose(s)
        body.position=p;body.angle=angle(t)
        shape=pymunk.Poly(body,poly,radius=.000015)
        shape.friction=mu;shape.elasticity=0;shape.collision_type=1
        space.add(body,shape);tags[shape]=name;moving.append((body,s))
    a=length*.5;b=thickness*.5
    outline=[(a*math.cos(TAU*k/12),b*math.sin(TAU*k/12)) for k in range(12)]
    leaf=pymunk.Body(mass,pymunk.moment_for_poly(mass,outline))
    leaf.angle=angle(sec.T)+math.radians(tilt)
    leaf.position=sec.tail+u*sec.T+n*sec.N
    solid=pymunk.Poly(leaf,outline,radius=.00004)
    solid.friction=1;solid.elasticity=0;solid.collision_type=2;space.add(leaf,solid)
    init=quant(leaf.position);t=0
    def on_contact(event,space_,data_):
        other=next(s for s in event.shapes if s!=solid);name=tags[other]
        contact[name]+=1
        if not name.startswith(PREFIX):
            static_contacts[name]+=1
            if name not in obstacle_events:obstacle_events[name]=round(t,3)
    space.on_collision(1,2,post_solve=on_contact)
    start_overlaps=sorted({tags[h.shape] for h in space.shape_query(solid) if h.shape in tags})
    for name,edges in sec.sections.items():
        if not with_flights and name.startswith(PREFIX+'横挡板.'):continue
        for lp in [(0,0)]+outline:
            x,z=leaf.local_to_world(lp)
            inside=sum((a[1]>z)!=(b[1]>z) and x<a[0]+(b[0]-a[0])*(z-a[1])/(b[1]-a[1]) for a,b in edges)%2
            if inside:start_overlaps.append(name);break
    if start_overlaps:raise ValueError(('initial overlap',label,start_overlaps))
    duration=(sec.loop+sec.L)/speed+2.0 if speed else 8.0
    entry=None;floor_time=None;maxu=-1;maxz=leaf.position.y;trav=[];entry_whole=None;peak_v=0;first_side=None
    prior=leaf.position;rest_since=None;screen_crossing=None
    every=max(1,round(.25/dt));Nsteps=math.ceil(duration/dt)
    for i in range(Nsteps):
        for body,s0 in moving:
            p,T=sec.pose(s0+speed*t);q,U=sec.pose(s0+speed*(t+dt))
            body.position=p;body.angle=angle(T)
            body.velocity=(q-p)/dt;body.angular_velocity=math.atan2(T.cross(U),dot(T,U))/dt
        space.step(dt);t+=dt
        now=leaf.position
        maxu=max(maxu,dot(now-sec.tail,sec.T));maxz=max(maxz,now.y);peak_v=max(peak_v,leaf.velocity.length)
        points=[leaf.local_to_world(k) for k in outline]
        near_ap=max(p.x for p in points)<sec.ap[1] and min(p.x for p in points)>sec.ap[0]
        if prior.y>=sec.zrim>now.y and near_ap and entry is None:entry=round(t,3)
        if entry is not None and near_ap and max(p.y for p in points)<sec.zrim and entry_whole is None:entry_whole=round(t,3)
        floor_contact=contact['washthrough_floor_screen']>0 or contact['bin']>0
        if entry_whole and floor_contact and abs(now.y-sec.floor)<.028 and floor_time is None:floor_time=round(t,3)
        if i%every==0:trav.append([round(t,3),*quant(now)])
        if entry_whole and floor_time and screen_crossing is None and prior.y>=sec.floor-.007>now.y:
            screen_crossing={'时刻_s':round(t,3),'中心XZ_mm':quant(now),'叶片轴与水平夹角_deg':round(math.degrees(leaf.angle)%180,2)}
        prior=now
        tip_speed=leaf.velocity.length+abs(leaf.angular_velocity)*a
        if floor_time and tip_speed<.035 and sec.inner[0]<now.x<sec.inner[1]:
            if rest_since is None:rest_since=t
            if t-rest_since>=.55:break
        else:rest_since=None
        if now.y<.1 or abs(now.x)>1.10:
            first_side='跌出所取交接区域';break
    now=leaf.position;tip_speed=leaf.velocity.length+abs(leaf.angular_velocity)*a;settled=tip_speed<.035
    in_bin=(sec.inner[0]<now.x<sec.inner[1] and sec.floor-.016<now.y<sec.zrim-.015)
    success=bool(entry_whole is not None and floor_time is not None and in_bin and rest_since is not None and t-rest_since>=.55)
    if success:outcome='通过仓口并停留仓底'
    elif entry_whole and floor_time and now.y<sec.floor-.016:outcome='通过仓口，触筛后跌出二维截面仓底'
    elif any(k.startswith('roller_strip_') for k in obstacle_events):outcome='退回静止主刷区域，未过仓沿'
    elif speed==0:outcome='停带留在交接端'
    elif not with_flights:outcome='无挡条，未从下端送至仓口'
    else:outcome=first_side or '观察期内未稳定留底'
    return {'算例':label,'切片Y_mm':round(sec.y*1000,3),'入料u_n_mm':[round(u*1e3,1),round(n*1e3,1)],
            '初态世界XZ_mm':init,'与承载面初夹角_deg':tilt,'叶片截面长厚_mm':[round(length*1000,2),round(thickness*1000,2)],
            '假设单叶质量_g':round(mass*1000,2),'带速_m_s':speed,'接触摩擦系数':mu,'时间步_ms':round(dt*1000,4),
            '挡条参与':with_flights,'观察截止_s':round(t,3),'通过仓口并停留仓底':success,'仓口中心向下通过_s':entry,'整叶降至仓沿以下_s':entry_whole,'首达仓底_s':floor_time,
            '最终XZ_mm':quant(now),'最终速率_m_s':round(leaf.velocity.length,4),'是否低速停留':settled,
            '最高Z_mm':round(maxz*1000,2),'最大带向u_mm':round(maxu*1000,2),'末态角速度_rad_s':round(leaf.angular_velocity,4),'末态刚体边缘速率上界_m_s':round(tip_speed,4),'状态':outcome,
            '参与接触的真实挡板数量':sum(k.startswith(PREFIX+'横挡板.') and v>0 for k,v in contact.items()),
            '除输送件外首次接触_s':obstacle_events,'进入二维底筛以下时的状态':screen_crossing,'采样轨迹_秒_XZ毫米':trav}

def main():
    cli=argparse.ArgumentParser();cli.add_argument('geometry',type=Path);cli.add_argument('--result',type=Path,default=Path(__file__).with_name('斜带入仓自由叶片接触计算.json'))
    cli.add_argument('--only',type=int);args=cli.parse_args();data=read_geometry(args.geometry)
    cases=[
        ('中部短叶', .044,.091,0,.042,.26,.36,.0008,.0013),
        ('左部倾叶', .048,.098,16,.055,.26,.36,.0011,.0016),
        ('右部倾叶', .046,.097,-12,.048,.26,.36,.0009,.0013),
        ('尾鼓上游交接',-.010,.094,8,.042,.26,.36,.0008,.0013),
        ('低速高摩擦',.044,.091,0,.042,.16,.57,.0014,.0019),
        ('高速低摩擦',.044,.091,0,.042,.40,.20,.0008,.0013),
        ('停带对照',.044,.091,0,.042,0.,.36,.0008,.0013),
        ('中部短叶时间步减半',.044,.091,0,.042,.26,.36,.0008,.0013),
        ('相同短叶左切面',.044,.091,0,.042,.26,.36,.0008,.0013),
        ('相同短叶右切面',.044,.091,0,.042,.26,.36,.0008,.0013),
        ('移除挡条对照',.044,.091,0,.042,.26,.36,.0008,.0013),
        ('右切面短叶时间步减半',.044,.091,0,.042,.26,.36,.0008,.0013)]
    slices=[1,0,2,1,1,1,1,1,0,2,1,2];results=[]
    for i,c in enumerate(cases):
        if args.only is not None and i!=args.only:continue
        sec=Section(data,slices[i]);result=run(sec,c,1/(1200 if i in (7,11) else 600),with_flights=(i!=10));results.append(result)
        print(result['算例'],result['通过仓口并停留仓底'],result['最终XZ_mm'],result['除输送件外首次接触_s'],flush=True)
    assert results
    report={'方法':'从 Blender 总装真实网格取三条纵剖。Pymunk 求解刚性单叶自由平移、转动、重力和库仑接触。仅驱动实际17块挡条沿滚筒闭合路径及带面切向速度，叶片以零初速释放。',
            '模型_SHA256':data['sha256'],'求解器':f'Pymunk {pymunk.version}','带轴距_mm':round(sec.L*1000,2),'实测带外半径_mm':round(sec.R*1000,2),
            '实际挡条数':len(sec.flights),'原总装挡条沿工作面起始相位_mm':[round(s*1000,1) for _,s,_ in sorted(sec.flights,key=lambda x:x[1])],
            '中央切片仓沿内孔X_mm':quant(Section(data,1).ap),'重力_m_s2':9.81,'固定件摩擦系数假设':.4,'截面线段简化最大局部离线误差_mm':.002,
            '入仓判定':'整叶经实际仓沿内开口向下通过，碰到箱底/筛板，最后中心在内腔且连续0.55秒平移速率与角速度×半叶长之和 <0.035 m/s。',
            '各切片原车及输送网格截面物件数':[len(section) for section in data['sections']],
            '复现':['blender -b 叶巡_多地表清扫总装.blend -t 1 --python-exit-code 1 -P extract_belt_section.py -- /tmp/belt_section.json',
                  'python -m pip install pymunk==7.2.0','python simulate_belt_transfer.py /tmp/belt_section.json'],
            '验证范围':'空仓、静止车身、三个固定Y纵剖，每次一片等效刚性薄叶。从下端交接高度开始，不包含从地面拾取。叶的尺寸、质量、速度、摩擦及时间步均为仿真假设。忽略气流、叶片柔性、湿黏附、横向漂移、叶堆、皮带弹性及负载驱动扭矩。挡条按原模型初始非均布闭环排布，回程段间距不能代表量产实物。主滚刷在此独立输送试验中静止，跌回刷腔的叶片可能在真实转动刷中再次拾起。观察上限为一个整带周转加一次轴距通过时间再加2秒；触底后边缘速度持续低于阈值0.55秒可提前结束。不给出现场清扫率。','算例':results}
    if any('尾鼓上游导罩' in n for n in data['sections'][1]):
        report['同初态对照的物理限制']='旧高挡板方案的静止下放初态位于新导罩上方。在带有导罩的整机中，这些叶体会受到导罩拦挡。该对照只回答相同释放点的现象，不能代表由主刷实际送入带尾的工作初态。后者见真实地面叶片三段交接初态.json及对应续算。'
    if args.only is None:
        driving=[r for j,r in enumerate(results) if j not in (6,7,10,11)]
        grouped=collections.Counter(r['状态'] for r in driving)
        report['结果汇总']={'不同开带算例数':len(driving),'不同开带工况结果':dict(grouped),
        '停带对照':results[6]['状态'],'去挡条对照':results[10]['状态'],
        '中央短叶首次到达仓底_正常和减半步长_s':[results[k]['首达仓底_s'] for k in (0,7)],
        '右切面正常和减半步长结果':[results[k]['状态'] for k in (9,11)],
        '注':'不同输入与切片是敏感性探索，次数没有统计效率含义。有限纵剖缺少横向支承，不能据此断言实物漏筛或筛留。'+('右切面筛底判定随时间步减半而翻转，未达到步长独立。' if results[9]['通过仓口并停留仓底']!=results[11]['通过仓口并停留仓底'] else '右切面两个步长的名义稳留判定一致。')}
    args.result.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
