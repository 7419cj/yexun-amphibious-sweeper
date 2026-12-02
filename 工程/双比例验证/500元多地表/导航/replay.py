"""Closed-loop tests of the same controller, with synthetic noisy sensors. No truth fed to policy."""
import csv, json, math, random
from pathlib import Path
from sweep_policy import Controller, DIRECTIONS, OFFSETS, HULL_RADIUS, plan, wall_distance
ROOT=Path(__file__).resolve().parent
SIZE=(1.6,1.25)
START=(.35,.35)
TARGETS=[(1.25,.35),(1.25,.85),(.4,.85)]
def sweep_targets():
    # Eleven lanes 50 mm apart. Allow the whole turning envelope at each end.
    points=[]
    for j in range(11):
        y=.35+.05*j
        ends=(.35,1.25) if j%2==0 else (1.25,.35)
        points.extend((x,round(y,2)) for x in ends)
    return points[1:]

def ray(p,a,obstacles):
    vx,vy=math.cos(a),math.sin(a)
    d=wall_distance(p,a,SIZE)
    for x,y,r in obstacles:
        px,py=x-p[0],y-p[1]
        t=px*vx+py*vy;disc=r*r-(px*vy-py*vx)**2
        if t>0 and disc>0:d=min(d,t-math.sqrt(disc))
    return d

def frame(ctrl,p,yaw,obs,t,rng,mode,stress=False):
    z=[]
    for alpha,off in zip(DIRECTIONS,OFFSETS):
        a=yaw+alpha
        # 3 discrete rays around optical axis model near-axis return. Full ToF FoV
        # is wider; optical loss and environmental failures are injected separately.
        beam=.06 if stress else .006
        e=.01 if stress else .0015
        d=min(ray(p,a+b,obs) for b in (-beam,0,beam))-off+rng.uniform(-e,e)
        z.append(d if .035<=d<=1.45 else None)
    bearing=.026 if stress else .002
    return dict(yaw=yaw+rng.uniform(-bearing,bearing),brush_pulse_age=.1,ts=t,ranges=z,brush_a=.18,jam_limit_a=.35,
                leak=False,bumper=False,estop=False,charging=False,compass_valid=True,drive_ready=True,mode=mode)
def run(tag,mode,known=(),unknown=(),drift=0.,bound=None,goals=TARGETS,stress=False,seed=4):
    import collections
    ctrl=Controller(SIZE,START,goals,known,bound)
    rng=random.Random(seed);x,y=START; yaw=0.;obs=list(known)+list(unknown)
    minclr=100.;err=0.;actual=[];states=collections.Counter();detected=None
    for i in range(4200):
        t=i*.1
        s=frame(ctrl,(x,y),yaw,obs,t,rng,mode,stress)
        v,w,brush,state=ctrl.tick(t,s)
        states[state]+=1
        if state in ('REPLAN_HIT','UNMAPPED_HIT') and detected is None:detected=round(t,1)
        if i%3==0 or state in ('DONE','REPLAN_HIT'):
            actual.append([tag,seed,round(t,2),round(x,4),round(y,4),round(yaw,4),round(ctrl.pose[0],4),round(ctrl.pose[1],4),state])
        err=max(err,math.dist((x,y),ctrl.pose))
        yaw+=w*.1
        x+=v*math.cos(yaw)*.1
        y+=(v*math.sin(yaw)+drift)*.1
        clearance=min(x,y,SIZE[0]-x,SIZE[1]-y,*[math.hypot(x-a,y-b)-r for a,b,r in obs])-HULL_RADIUS
        minclr=min(minclr,clearance)
        if state=='DONE' or state in ('UNMAPPED_HIT','NO_ROUTE','RELOCALIZE','NO_PROGRESS') or minclr<0:break
    return actual,dict(case=tag,seed=seed,final=state,remaining=len(ctrl.goals),t_s=round(t,2),
           min_envelope_clearance_mm=round(1000*minclr,1),max_pose_error_mm=round(1000*err,1),
           replans=ctrl.replans,first_detection_s=detected,states=dict(states))
def fault(name):
    ctrl=Controller(SIZE,START,TARGETS);rng=random.Random(2)
    s=frame(ctrl,START,0,[],0,rng,'land')
    ctrl.tick(0,s); out=[]
    for i in range(1,38):
        t=i*.1;s=frame(ctrl,START,0,[],t,rng,'land')
        if name=='过期测距': s['ts']=t-.3
        if name=='罗盘无效':s['compass_valid']=False
        if name=='前向无回波':s['ranges'][0]=None
        if name=='失去定位':s['ranges']=[None]*3
        if name=='触边':s['bumper']=True
        if name=='刷轴无脉冲' and t>=.6:s['brush_pulse_age']=t
        if name=='急停':s['estop']=True
        if name=='漏水':s['leak']=True
        if name=='充电':s['charging']=True
        if name=='模式未确认':s['drive_ready']=False
        if name=='过流卡刷' and t<=.401:s['brush_a']=.4
        v,w,b,state=ctrl.tick(t,s);out.append((round(t,2),v,w,b,state))
    return dict(case=name,first_disabled=next((t for t,v,w,b,st in out if v==w==0 and not b),None),final=out[-1][-1],trace=out)
if __name__=='__main__':
    scenarios=[
      ('硬地_十一条往返清扫带','land',[],[],0,None,sweep_targets()),
      ('水池_十一条往返清扫带','water',[],[],.003,None,sweep_targets()),
      ('水池_增大角度噪声及回波偏差','water',[],[],.003,None,TARGETS,True),
      ('硬地_连续航点','land',[],[],0,None,TARGETS),
      ('水池_横向漂移3毫米每秒','water',[],[],.003,None,TARGETS),
      ('地图已知立柱绕行','land',[(.83,.36,.03)],[],0,None,TARGETS),
      ('未知尺寸障碍停车','land',[],[(.85,.35,.03)],0,None,TARGETS),
      ('限定直径立柱自主重规划','land',[],[(.85,.35,.03)],0,.06,TARGETS),
    ]
    trace=[];results=[]
    for args in scenarios:
        for seed in [4,17,31]:
            tr,rr=run(*args,seed=seed);trace+=tr;results.append(rr)
    with (ROOT/'导航轨迹.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f);w.writerow(['工况','种子','秒','真值X_m','真值Y_m','真艏向_rad','估计X_m','估计Y_m','控制状态']);w.writerows(trace)
    faults=[fault(k) for k in ('过期测距','罗盘无效','前向无回波','失去定位','触边','漏水','充电','模式未确认','过流卡刷','刷轴无脉冲','驱动空转无位移','急停')]
    assert not plan(START,(1.25,.85),SIZE,[(.88,.62,.45)])
    (ROOT/'导航回放结果.json').write_text(json.dumps({'闭环工况':results,'故障注入':faults,'地图封死无路':True},ensure_ascii=False,indent=2))
    for s in results[::3]: print(s)
    for s in faults: print(s['case'],s['first_disabled'],s['final'])
