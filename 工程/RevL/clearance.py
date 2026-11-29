from pathlib import Path
import sys,math,csv,json,functools
P=Path(__file__).resolve().parent
if (P/'checklib').exists():sys.path.insert(0,str(P/'checklib'))
import numpy as np, fcl
names=json.loads((P/'mesh_names.json').read_text());cache=np.load(P/'evaluated.npz');parts={n:(np.asarray(cache['v'+str(i)],dtype='d'),cache['f'+str(i)]) for i,n in enumerate(names)}
def grab(*prefs):return tuple(n for n in names if n.startswith(prefs))
def union(*sets):return tuple(dict.fromkeys(n for group in sets for n in group))
@functools.lru_cache(maxsize=4000)
def geo(ns):
 p=[];f=[];i=0
 for n in ns:
  a,t=parts[n];p.append(a);f.append(t+i);i+=len(a)
 assert p,ns
 a=np.concatenate(p);t=np.concatenate(f);g=fcl.BVHModel();g.beginModel(len(t),len(a));g.addSubModel(a,t);g.endModel();return g
def co(ns,T=None):return fcl.CollisionObject(geo(tuple(ns)),T) if T else fcl.CollisionObject(geo(tuple(ns)))
def dist(a,b):
 dr=fcl.DistanceResult();return float(fcl.distance(a,b,fcl.DistanceRequest(),dr))
def rotY(deg,p=(0,0,0),delta=(0,0,0)):
 t=math.radians(deg);c=math.cos(t);s=math.sin(t);R=np.array([[c,0,s],[0,1,0],[-s,0,c]]);p=np.array(p);return fcl.Transform(R,p-R@p+R@np.array(delta))
rows=[];detail=[];debug='--debug' in sys.argv
def run(title,ns,targets,samples):
 ns=tuple(ns);targets=tuple(targets);a=co(ns);b=co(targets)
 results=[]
 for key,T in samples:
  a.setTransform(T);val=dist(a,b);results.append((val,key,T))
  if val<.01 and debug and len([r for r in detail if r[0]==title])<6:
   touched=[]
   for n in ns:
    zz=co((n,),T)
    if dist(zz,b)<.01:
     for e in targets:
      if dist(zz,co((e,)))<.01:touched.append((n,e))
    if len(touched)>5:break
   detail.append([title,key,touched]);print('CONTACT',title,key,touched[:5],flush=True)
 r=min(results,key=lambda u:u[0]);rows.append([title,len(results),round(max(0,r[0]),4),r[1],sum(v[0]<.01 for v in results),len(ns),len(targets)]);print('CHECK',rows[-1],flush=True)
once=[('装配位置',fcl.Transform())]
for tag,xc,yc in [('FL',-282,-545),('FR',-282,545),('RL',664,-545),('RR',664,545)]:
 pre='L.Wheel.'+tag+'.';wset=grab(pre);rotation=tuple(n for n in wset if n[len(pre):].startswith(('tread','hub','machined','spider','swept','bearing_eye','support_web','end_bush','keeper','roller_pin','bonded_core','journal_bush')))
 # Avoid designed bearing and mounting interfaces. Assess rotating assembly against unrelated fixed bodies.
 pts=[(str(i)+'°',rotY(i,(xc,yc,155))) for i in range(0,360,5)]
 run('驱动轮'+tag+' / 内浮舱及主车架',rotation,grab('internal_tank_','rail_','rear_wheel_outrigger','rear_wheel_mount_riser','continuous_body_skin'),pts)
 run('驱动轮'+tag+' / 固定叉臂及电机外周',rotation,grab(pre+'fixed_drop_arm',pre+'drive_motor',pre+'planetary_housing',pre+'mount_bridge',pre+'motor_fin'),pts)
 run('电机'+tag+' / 纵梁及相邻作业机构',grab(pre+'drive_motor',pre+'planetary_housing',pre+'brake_endcap',pre+'motor_fin'),grab('rail_','conveyor_cheek_','incline_belt','blower_','bin_shell','battery_48V','pickup_drum','receiver_roller_track','rear_wheel_outrigger','rear_wheel_mount_riser'),once)
 if tag=='FL':
  run('相邻橡胶滚子',grab(pre+'tread_0'),(pre+'tread_1',pre+'tread_8'),once)
  run('滚子端面 / 叉耳',grab(pre+'tread_0'),grab(pre+'bearing_eye_0_'),once)
  run('轴套端部法兰 / 叉耳',grab(pre+'end_bush_0_'),grab(pre+'bearing_eye_0_'),once)
  run('滚子 / 全轮支撑筋与轮辐',grab(pre+'tread_'),grab(pre+'support_web_',pre+'swept_spoke',pre+'spider_rim',pre+'machined_lip'),once)
run('两侧探头卡匣 / 封闭浮舱',grab('L.Side.'),grab('internal_tank_'),once)
run('测距头 / 双目相机及其支架',grab('L.Top.'),grab('oak_pro_poe','camera_foot'),once)
run('线圈发射面 / 车载接收面',grab('Dock.L.pad_polymer_face'),grab('inductive_receiver_face'),once)
binids={r['Part name'] for r in csv.DictReader((P/'parts_F.csv').open(encoding='utf-8-sig')) if r['Visual group']=='bin'}
binset=tuple(n for n in names if n in binids)
cradle=grab('Dock.cradle_track','Dock.rotary_cheek','Dock.cradle_front_tie','Dock.cradle_back_tie','Dock.cradle_stud_seat')
fixed=grab('Dock.L.formed_hopper','Dock.L.rolled_rim','Dock.L.hopper_floor','Dock.L.hopper_tail','Dock.L.lower_sill','Dock.L.guide_fairing','Dock.L.pivot_column_skin','Dock.L.pad_polymer_face','Dock.L.worm_case','Dock.L.braked_motor','Dock.L.motor_cooling','Dock.L.gear_motor_conduit','Dock.L.removable_drain','Dock.L.back_top_hem')
pull=[(f'{x}mm',fcl.Transform(np.array([float(x),0.,0.]))) for x in range(0,1051,10)]
tip=[(f'{a}°',rotY(a,(1962,0,805),(1050,0,0))) for a in range(0,121,2)]
run('集污箱抽出 / 新岸站外罩及料斗',binset,fixed,pull)
run('集污箱翻转 / 新岸站外罩及料斗',binset,fixed,tip)
run('翻转托架 / 新岸站外罩及料斗',cradle,fixed,[(f'{a}°',rotY(a,(1962,0,805))) for a in range(0,121,2)])
run('配电盒 / 浮舱与输送侧板',grab('power_housing'),grab('internal_tank_','conveyor_cheek_'),once)
run('动力电池 / 浮舱及输送侧板',grab('battery_48V'),grab('internal_tank_','conveyor_cheek_'),once)
run('集污箱抽出 / 电池与配电盒',binset,grab('power_housing','battery_48V'),pull)
def write():
 with (P/'名义装配间隙.csv').open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f);w.writerow(['检查组','采样姿态数','最小表面距离_mm','最低间隙姿态','接触或低于0.01毫米的样本数','活动件数','对照件数']);w.writerows(rows)
 (P/'contact.json').write_text(json.dumps(detail,ensure_ascii=False))
write()
