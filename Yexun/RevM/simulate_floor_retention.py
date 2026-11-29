"""3-D dry-leaf drop in the native slotted bin. Requires Python 3.11, numpy and pybullet==3.2.7."""
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse,gzip,json,subprocess,hashlib,math
import pybullet as pb
import numpy as np

HERE=Path(__file__).resolve().parent
par=argparse.ArgumentParser()
par.add_argument('--model',type=Path,default=HERE/'叶巡_多地表清扫总装.blend')
par.add_argument('--entry',type=Path,default=HERE/'三维落筛_越仓沿初态.json')
par.add_argument('--output',type=Path,default=HERE/'越沿自由落筛三维复核.json')
par.add_argument('--mesh-cache',type=Path,help='Pre-extracted evaluated collision meshes, whose source digest must match --model.')
args=par.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source_sha=sha(args.model)
with TemporaryDirectory() as td:
    cache=args.mesh_cache or Path(td)/'screen.json.gz'
    if not args.mesh_cache:
        subprocess.run(['blender','-b',str(args.model.resolve()),'-t','1','--python-exit-code','1','-P',str(HERE/'extract_floor_contact.py'),'--',str(cache)],check=True,stdout=subprocess.DEVNULL)
    with gzip.open(cache,'rt') as f:scene=json.load(f)
assert scene['sha256']==source_sha
geom_sha=hashlib.sha256(json.dumps(scene['geometry'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
entry=json.loads(args.entry.read_text())
if geom_sha!=entry['原初态仓件三角几何_SHA256']:
    raise ValueError('The native bin geometry differs from the upstream crossing-state reference.')
links=entry['三段叶片状态'];total_length=entry['叶长_mm'];native_t=entry['叶厚_mm']
masses=np.array([x['质量_kg']*1000 for x in links]);pos=np.array([x['质心XYZ_mm'] for x in links])/10
speed=np.array([x['速度XYZ_mm_s'] for x in links])/10;angles=[x['俯仰_rad'] for x in links]
spin=np.array([x['角速度XYZ_rad_s'] for x in links]);center=np.average(pos,axis=0,weights=masses);vel=np.average(speed,axis=0,weights=masses)
def rodrigues(axis,a):
    axis=np.asarray(axis,dtype=float);axis=axis/np.linalg.norm(axis);u,v,w=axis
    k=np.array([[0,-w,v],[w,0,-u],[-v,u,0]]);return np.eye(3)+math.sin(a)*k+(1-math.cos(a))*(k@k)
def matquat(m):
    tr=np.trace(m)
    if tr>0:
        q=np.array([m[2,1]-m[1,2],m[0,2]-m[2,0],m[1,0]-m[0,1],1+tr]);return q/np.linalg.norm(q)
    i=int(np.argmax(np.diag(m)));j=(i+1)%3;k=(i+2)%3
    q=np.zeros(4);q[i]=1+m[i,i]-m[j,j]-m[k,k];q[j]=m[j,i]+m[i,j];q[k]=m[k,i]+m[i,k];q[3]=m[k,j]-m[j,k]
    return q/np.linalg.norm(q)
def mat(q):return np.array(pb.getMatrixFromQuaternion(q)).reshape(3,3)
base=[rodrigues((0,1,0),-theta) for theta in angles]
axis=sum(mass*b[:,0] for mass,b in zip(masses,base));axis/=np.linalg.norm(axis)
def new_world(dt):
    pb.resetSimulation()
    pb.setPhysicsEngineParameter(fixedTimeStep=dt,numSolverIterations=60,contactBreakingThreshold=.012,deterministicOverlappingPairs=1)
    pb.setGravity(0,0,-981)
    solids={};shapes={}
    for name,(vertices,faces) in scene['geometry'].items():
        shape=pb.createCollisionShape(pb.GEOM_MESH,vertices=vertices,indices=np.asarray(faces,dtype=int).ravel().tolist(),flags=pb.GEOM_FORCE_CONCAVE_TRIMESH)
        obj=pb.createMultiBody(0,shape);pb.changeDynamics(obj,-1,lateralFriction=.70,restitution=.025,collisionMargin=.002)
        solids[obj]=name;shapes[name]=obj
    return solids,shapes
def mesh_hull(width,thickness):
    # The shared section supplies the longitudinal nodes and mass. The assumed leaf
    # lens tapers in plan, with a continuous cross-width at the two hinged joins.
    result=[];span=0.
    for item in links:
        nodes=item['局部截面XZ节点_mm'];xmin=nodes[0][0]
        vertices=[]
        for x,z in nodes:
            u=(span+x-xmin)/total_length
            w=width/2*max(.055,math.sin(math.pi*max(0,min(1,u)))**.82)
            for side in (-1,1):
                for dz in (-.5,.5):vertices.append([x/10,side*w/10,(z+dz*thickness)/10])
        span+=nodes[-1][0]-xmin;result.append(np.array(vertices))
    return result
def prepare(width,thickness,yaw,roll):
    tilt=rodrigues((0,0,1),math.radians(yaw))@rodrigues(axis,math.radians(roll))
    hulls=mesh_hull(width,thickness);objects=[]
    for i,(item,vs) in enumerate(zip(links,hulls)):
        shape=pb.createCollisionShape(pb.GEOM_MESH,vertices=vs.tolist())
        q=matquat(tilt@base[i]);obj=pb.createMultiBody(masses[i],shape,basePosition=(center+tilt@(pos[i]-center)).tolist(),baseOrientation=q.tolist())
        lengths=np.ptp(vs,axis=0);lx,wy,t=lengths
        inertia=[masses[i]*(wy**2+t**2)/12,item['绕Y惯量_kgmm2']*10,masses[i]*(lx**2+wy**2)/12]
        pb.changeDynamics(obj,-1,localInertiaDiagonal=inertia,lateralFriction=1,restitution=.025,collisionMargin=.002,
                          linearDamping=0,angularDamping=.015,activationState=pb.ACTIVATION_STATE_DISABLE_SLEEPING)
        pb.resetBaseVelocity(obj,(vel+tilt@(speed[i]-vel)).tolist(),(tilt@spin[i]).tolist());objects.append(obj)
    for a,b in [(0,1),(1,2)]:
        pb.setCollisionFilterPair(objects[a],objects[b],-1,-1,0)
        for side in (-1,1):
            cb=links[b]['局部截面XZ节点_mm'][0];ca=links[a]['局部截面XZ节点_mm'][-1]
            ja=[ca[0]/10,side*width*.017,ca[1]/10];jb=[cb[0]/10,side*width*.017,cb[1]/10]
            cid=pb.createConstraint(objects[a],-1,objects[b],-1,pb.JOINT_POINT2POINT,(0,0,0),ja,jb)
            pb.changeConstraint(cid,maxForce=5000,erp=.3)
    return objects,hulls
def poses(objects):
    loc=[];rot=[];vs=[];ws=[]
    for body in objects:
        p,q=pb.getBasePositionAndOrientation(body);v,w=pb.getBaseVelocity(body)
        loc.append(np.asarray(p));rot.append(mat(q));vs.append(np.asarray(v));ws.append(np.asarray(w))
    return loc,rot,vs,ws
def trial(yaw,roll,thick,dt,width=30):
    solid,byname=new_world(dt);ids,hulls=prepare(width,thick,yaw,roll)
    pb.performCollisionDetection();initial_contacts=sorted({solid[c[2]] for x in ids for c in pb.getContactPoints(bodyA=x) if c[2] in solid and c[8]<-.002})
    maxover=0;first={};contacts=[];finvz=0;whole=False;rest=0;times={'穿底':None};floating=False
    loc,rot,vs,ws=poses(ids);startpoints=np.vstack([l+h@r.T for l,r,h in zip(loc,rot,hulls)])*10
    assert np.min(startpoints[:,0])>280 and np.max(startpoints[:,0])<896 and np.max(startpoints[:,2])<810
    assert not initial_contacts, initial_contacts
    t=0.
    while t<2.5:
        for a,b in ((0,1),(1,2)):
            axisY=rot[a][:,1]+rot[b][:,1];axisY/=np.linalg.norm(axisY)
            d0=rot[a][:,0];d1=rot[b][:,0]
            angle=math.atan2(np.dot(axisY,np.cross(d0,d1)),np.dot(d0,d1));dv=np.dot(ws[b]-ws[a],axisY)
            # Original 2D hinge spring parameters converted from kg mm² to g cm².
            force=-7000*angle-34*dv
            # Original bend stop at ±0.88 rad, softened in 3D for numerical integration.
            if abs(angle)>.88:force-=30000*(abs(angle)-.88)*math.copysign(1,angle)
            pb.applyExternalTorque(ids[a],-1,(-axisY*force).tolist(),pb.WORLD_FRAME)
            pb.applyExternalTorque(ids[b],-1,(axisY*force).tolist(),pb.WORLD_FRAME)
        pb.stepSimulation();t+=dt;loc,rot,vs,ws=poses(ids)
        touches=[]
        for x in ids:
            for c in pb.getContactPoints(bodyA=x):
                if c[2] in solid and c[8]<.01:
                    n=solid[c[2]];touches.append(n);first.setdefault(n,round(t,5));maxover=max(maxover,-c[8]*10)
        if int(round(t/dt))%5:continue
        cloud=np.vstack([l+h@r.T for l,r,h in zip(loc,rot,hulls)])*10
        edgespeed=max(max(np.linalg.norm(v+np.cross(w,h@r.T),axis=1)) for v,w,h,r in zip(vs,ws,hulls,rot))*10
        mid=np.average(loc,axis=0,weights=masses)*10;finvz=edgespeed
        if cloud[:,2].max()<318.5:
            whole=True;times['穿底']=round(t,4);contacts=touches;break
        quiet=edgespeed<15 and bool(touches)
        rest=(rest+5*dt) if quiet else 0
        if rest>=.50:contacts=touches;break
        contacts=touches
    retained=rest>=.50 and min(cloud[:,0])>258 and max(cloud[:,0])<918 and min(cloud[:,1])>-396 and max(cloud[:,1])<396 and max(cloud[:,2])<810
    where='全叶下穿底筛平面' if whole else ('稳定且底筛直接支承' if 'washthrough_floor_screen' in contacts else '稳定留仓，由其他仓件支承') if retained else '截止仍未达停稳阈值'
    return {'偏航_deg':yaw,'侧倾_deg':roll,'宽_mm_假设':width,'厚_mm_假设':thick,'时间步_s':dt,'结论':where,
      '初态对应实体穿入逾0.02mm':initial_contacts,'初始各顶点z范围_mm':[round(min(startpoints[:,2]),3),round(max(startpoints[:,2]),3)],
      '停止时刻_s':round(t,4),'满足停稳时长_s':round(rest,4),'停止时最大顶点速率_mm_s':round(finvz,2),
      '终点质心XYZ_mm':[round(v,3)for v in mid],'最终构件接触':sorted(set(contacts)),'各构件首接触_s':first,
      '整叶首次低于底筛底面_s':times['穿底'],'最大报告接触穿深_mm':round(maxover,3)}
def witness(width):
    solids,_=new_world(1/1600)
    shape=pb.createCollisionShape(pb.GEOM_BOX,halfExtents=(width/20,1.5,.0225))
    leaf=pb.createMultiBody(1,shape,basePosition=(35.5,0,35))
    pb.changeDynamics(leaf,-1,collisionMargin=.002,lateralFriction=.7)
    contacts=set()
    for i in range(2400):
        pb.stepSimulation()
        contacts.update(solids[c[2]] for c in pb.getContactPoints(bodyA=leaf) if c[2] in solids)
        if pb.getBasePositionAndOrientation(leaf)[0][2]<31:break
    z=pb.getBasePositionAndOrientation(leaf)[0][2]*10
    return {'校验片宽_mm':width,'静止释放位置XYZ_mm':[355,0,350],'末态高度_mm':round(z,3),'通过筛面':z<310,'接触':sorted(contacts)}
cid=pb.connect(pb.DIRECT)
cases=[(0,0,.45,1/1600),(0,0,.45,1/3200),(0,0,.25,1/3200),(0,0,.90,1/3200),(45,0,.45,1/3200),(90,0,.45,1/3200),(0,65,.45,1/3200),(60,80,.45,1/3200),(0,0,.45,1/6400),(60,80,.45,1/6400)]
result={'总装':args.model.name,'总装SHA256':source_sha,'入仓初态_SHA256':sha(args.entry),'原连续求解模型SHA256':entry['坐标源模型_sha256'],
    '仓件三角几何_SHA256':geom_sha,'参考初态的仓几何匹配':True,'转接时刻_s':entry['时间_s'],'软件':'PyBullet 3.2.7 / Bullet DIRECT，三角网格静态仓件，厘米、克、秒。接触边缘余量0.02 mm。',
    '评估网格':{n:len(f) for n,(v,f) in scene['geometry'].items()},'控制片试落':[witness(2),witness(30)],'工况':[]}
assert result['控制片试落'][0]['通过筛面'] and not result['控制片试落'][1]['通过筛面']
for c in cases:
    r=trial(*c);result['工况'].append(r);print(c,r['结论'],r['终点质心XYZ_mm'],r['各构件首接触_s'],flush=True)
pb.disconnect(cid)
result['假设与边界']='仅从三段轮廓已越过仓沿的独立状态开始。零偏航侧倾沿用三段质心、速度、俯仰及角速度；其余姿态围绕质量中心转动各段相对位置/速度，自转亦按同一旋转变换，保留整体质心和线动量。横向速度与宽度形态原二维模型未测。52条真实槽保留，没有用整块平板替代。三段凸薄片、成对球铰和扭转弹簧近似纤维弯曲；干式重力与接触，忽略空气、水膜、水流、叶脉断裂、蠕变及多叶堆积。核验片单独由槽上方静止释放，检验模型确实允许穿槽。'
if entry['坐标源模型_sha256']==source_sha:
    result['验证前提']='最终总装非凸低筋足部与真实托板接触，二维连续求解1/6400秒组从地面实得68 mm轻卷干叶N5a全轮廓越沿；1/3200秒组同一工况未上带。此处沿用该实得来姿进入相同总装的三维仓体。粗细步长的上游入仓结果不同，尚无稳健输送效率依据。'
else:
    result['验证前提']='旧候选低筋足部使用凸包近似，其二维干平叶N1b只在一档时间步观测到整叶越沿。正式最终版采用非凸足部分块，1/3200秒组12个地面初态均未观察到整叶越沿。三维续算将旧候选实得入仓状态送入最终仓体，两者40件仓件逐顶点、逐三角相等，仅检验给定来叶的留筛行为。'
result['入仓判定平面']='上游以X=280..896 mm、各叶段全轮廓均低于Z=810 mm作为入仓事件。最终仓沿实体bin_rim实际高程为Z=800..822 mm，最高点822 mm。'
result['停稳判据']='连续0.50 s，所有凸片网格顶点线速低于15 mm/s，且与仓件接触。每5积分步检查，2.5 s截止。分类单列底筛直接接触、其他仓件支承、下穿与未稳定。'
args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
