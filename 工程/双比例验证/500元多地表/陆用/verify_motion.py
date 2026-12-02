"""Blender 4.3 / mathutils BVH geometric sweep in mm from exported binary STL."""
import json,struct
from pathlib import Path
from math import radians
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
root=Path(__file__).resolve().parent
spec=json.loads((root/'实体与质量预算.json').read_text())
def read_stl(k):
    data=(root/'CAD'/'零件_STL_mm'/(k+'.stl')).read_bytes()
    n=struct.unpack_from('<I',data,80)[0]
    v=[];f=[];idx={}
    for i in range(n):
        vals=struct.unpack_from('<12fH',data,84+50*i)[3:12];face=[]
        for j in (0,3,6):
            t=tuple(vals[j:j+3])
            if t not in idx:
                idx[t]=len(v);v.append(Vector(t))
            face.append(idx[t])
        f.append(face)
    return v,f
def bounds(v):return [[min(p[i] for p in v),max(p[i] for p in v)] for i in range(3)]
def overlap(b,c,tol=.005):
    return all(min(x[1],y[1])-max(x[0],y[0])>tol for x,y in zip(b,c))
def tree(o):return BVHTree.FromPolygons(o[0],o[1])
def transform(o,dx=0,dz=0,angle=0,centre=(0,0)):
    v,f=o;p=Vector((centre[0],0,centre[1]));D=Vector((dx,0,dz))
    if abs(angle)<1e-10:return [t+D for t in v],f
    rot=Matrix.Rotation(radians(angle),3,'Y')
    return [rot@(t-p)+p+D for t in v],f
def merge(meshes):
    v=[];f=[]
    for vv,ff in meshes:
        off=len(v);v.extend(vv);f.extend([i+off for i in face] for face in ff)
    return v,f
def obj_named(starts):return [k for k in parts if any(k.startswith(s) for s in starts)]
parts={k:read_stl(k) for k in spec['parts']}
roles={k:p['组别'] for k,p in spec['parts'].items()}
# Separate designed flexible contact, checked once per degree on the true printed strip geometry.
strips=merge([parts[k] for k in parts if k.startswith('L05')])
otherkeys=obj_named(('L03_','L04_','L07_','L08_','L19_','L20_','L21_','L22_','L23_','L24_','L26_','L27_'))
hardrot=merge([parts[k] for k in otherkeys])
gatekeys=obj_named(('L16_','L17_'));gate=merge([parts[k] for k in gatekeys])
basketkeys=obj_named(('L14_','L15_','L16_','L17_'));basket=merge([parts[k] for k in basketkeys])
result={}
for terrain,wet,h in (('硬地','L11_hard_lip',0),('短草','L12_grass_comb',4),('铺石高档','L11_hard_lip',8)):
    allmesh={k:(parts[k] if roles[k]=='fixed' else transform(parts[k],dz=h)) for k in parts
             if (roles[k] not in ('hard','grass') or k==wet)}
    st={k:(bounds(m[0]),tree(m)) for k,m in allmesh.items()}
    def hits(mesh,targets):
        bb=bounds(mesh[0]);cand=[k for k in targets if overlap(bb,st[k][0])]
        if not cand:return []
        t=tree(mesh);return [k for k in cand if t.overlap(st[k][1])]
    sweep={'固定邻件硬碰':{},'柔性扫条与唇接触角度范围':[],'刷条碰到其他件':{},
           '仓抽出碰撞':{},'止回门开合碰撞':{}}
    # Journal/shaft, motor D-shaft, set screws and carrier contact are designed mating interfaces.
    brushfixed=[k for k in allmesh if roles[k]!='rotor' and not k.startswith(('L06_','L09_'))]
    for ang in range(0,360,5):
        for k in hits(transform(hardrot,dz=h,angle=-ang,centre=(-206,18)),brushfixed):
            sweep['固定邻件硬碰'].setdefault(k,[]).append(ang)
    for ang in range(90):
        hs=hits(transform(strips,dz=h,angle=-ang,centre=(-206,18)),brushfixed)
        if wet in hs:sweep['柔性扫条与唇接触角度范围'].append(ang)
        for k in hs:
            if k!=wet:sweep['刷条碰到其他件'].setdefault(k,[]).append(ang)
    draw_targets=[k for k in allmesh if k not in basketkeys]
    for lift in range(1,66):
        mobile=transform(basket,dz=h+lift)
        for k in hits(mobile,draw_targets):sweep['仓抽出碰撞'].setdefault(k,[]).append(lift)
    # Sweep carrier and flexible flaps from the native 8 degree rest datum. 
    # Exclude coaxial pin and the intentional contact with the integral return stop at rest.
    for deg in range(9,66):
        mobile=transform(gate,dz=h,angle=-(deg-8),centre=(-182,29))
        for k in hits(mobile,[k for k in allmesh if k not in gatekeys and not k.startswith('L15_')]):
            sweep['止回门开合碰撞'].setdefault(k,[]).append(deg)
    sweep['刚性转动采样']=72;sweep['刷条四折对称采样']=90;sweep['抽仓独立姿态']=65;sweep['门开启独立姿态']=57
    result[terrain]=sweep
(root/'运动扫掠.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
for key,d in result.items():print(key,{k:len(v) for k,v in d.items() if hasattr(v,'__len__')})
