"""Finite-envelope OBB test and independent continuous four-stop bounds (mm and degrees)."""
import csv
import json
from itertools import product
from math import cos,sin,tan,atan,sqrt,degrees,radians
import numpy as np
from fixture import FULL, MODEL, ROOT, items, centered


def rotation(a,b):
    # Apply Ry(pitch), then Rz(yaw), with intersecting axes at the coupling face.
    return np.array([[cos(b)*cos(a),-sin(b),cos(b)*sin(a)],
                     [sin(b)*cos(a), cos(b),sin(b)*sin(a)],[-sin(a),0,cos(a)]])


def cap(s):
    # The four fixed jaw-centre probes stay over the moving cross throughout the
    # original ±1.5° target prism, including the specified lateral misalignment.
    angle=radians(1.5)
    qmax=s.lever+s.lateral
    x_bound=(s.sheet_x+s.sheet_t/2)/cos(angle)**2+(tan(angle)+tan(angle)/cos(angle))*qmax
    y_error=sin(angle)*x_bound+(1-cos(angle))*s.lever+s.lateral
    z_error=sin(angle)*x_bound+sin(angle)**2*qmax+(1-cos(angle))*s.lever+s.lateral
    edge=min(s.arm_w/2,s.reach-s.lever)-max(y_error,z_error)
    assert edge>0
    g=s.gap+s.tolerance
    slope=g/s.lever
    angle_max=degrees(atan(slope))
    dx_max=g+s.sheet_x*(sqrt(1+2*slope**2)-1)+2*s.lateral*slope
    assert angle_max<1.5 and dx_max<s.dx_target
    nominal=19.5 if s is FULL else 3.
    drift=sin(radians(angle_max))*(s.w+s.h)/2
    return {"每侧最松间隙_mm":g,"核对中心点落在十字板的最小保守边距_mm":edge,
            "双轴各自转角绝对上界_deg":angle_max,"中心轴向绝对位移保守上界_mm":dx_max,
            "试验面相对无限接收平面角隙保守区间_mm":[nominal-dx_max-drift,nominal+dx_max+drift]}


def separated(shapes):
    result={'moving':[],'fixed':[]}
    for name,group,bounds in shapes:
        low, high=np.array(bounds)
        result[group].append((name,(low+high)/2,(high-low)/2))
    return result


def free_mask(s, boxes, degrees_a, degrees_b, shift):
    rot=rotation(radians(degrees_a),radians(degrees_b))
    basis=np.eye(3)
    axes=[*basis,*rot.T,*(np.cross(i,j) for i,j in product(basis,rot.T))]
    axes=np.array([a/np.linalg.norm(a) for a in axes if np.linalg.norm(a)>1e-8])
    move,still=boxes['moving'],boxes['fixed']
    # Separating-axis theorem for rigid moving boxes against fixed boxes. Geometry
    # is exact for rectangular walls/pads; screw/spacer cylinders and dummy holes
    # use closed boxes so an overlap can reject an otherwise feasible pose.
    moving_c=np.array([p[1] for p in move])@rot.T@axes.T
    fixed_c=np.array([p[1] for p in still])@axes.T
    move_r=np.array([p[2] for p in move])@np.abs(axes@rot).T
    fix_r=np.array([p[2] for p in still])@np.abs(axes).T
    displacement=shift@axes.T
    free=np.ones(len(shift),dtype=bool)
    for cm,rm in zip(moving_c,move_r):
        distance=cm-fixed_c[:, :]
        allowance=rm+fix_r
        # Exclude pairs which cannot approach each other over the sampled translations.
        can=np.all(np.abs(distance)<allowance+np.max(np.abs(displacement),axis=0)+1e-8,axis=1)
        if not np.any(can):
            continue
        ids=np.flatnonzero(free)
        if not len(ids):
            break
        overlaps=np.all(np.abs(distance[None,can,:]+displacement[ids,None,:])<
                        allowance[None,can,:]-1e-7,axis=2)
        free[ids]=~np.any(overlaps,axis=1)
    return free


def one(s):
    parts, rows=items(s)
    head_h, head_w = (3,8) if s is FULL else (.5,2)
    for y,z in product((-s.bolt_span,s.bolt_span),repeat=2):
        rows.append(('bolt_head_envelope','moving',
                    centered(s.sheet_x+s.sheet_t/2,s.sheet_x+s.sheet_t/2+head_h,y,z,head_w,head_w)))
    boxes=separated(rows)
    dx=np.linspace(-s.dx_target,s.dx_target,33)
    offsets=(-s.lateral,0,s.lateral)
    shift=np.array(list(product(dx,offsets,offsets)))
    failures=len(shift)
    statistics={'all':[0,-float('inf')],'pure_axial':[],'pure_pitch':[],'pure_yaw':[],'double':[],
                'outer_examples':[]}
    active_at_center = set()
    accepted=0
    trial_count=0
    angles=np.linspace(-1.5,1.5,25)
    path=ROOT/(s.title+'_限位实件扫掠.csv')
    with path.open('w',encoding='utf-8-sig',newline='') as out:
        writer=csv.writer(out)
        writer.writerow(('俯仰_deg','偏航_deg','横移Y_mm','升降Z_mm','首个无干涉X_mm','最后无干涉X_mm','自由X网格点数'))
        for a,b in product(angles,repeat=2):
            free=free_mask(s,boxes,a,b,shift)
            trial_count+=len(free)
            accepted+=int(np.sum(free))
            valid=shift[free]
            if len(valid):
                statistics['all'][0]=max(statistics['all'][0],float(np.max(np.abs(valid[:,0]))))
                statistics['all'][1]=max(statistics['all'][1],abs(a),abs(b))
            for y,z in product(offsets,repeat=2):
                hits=valid[(valid[:,1]==y)&(valid[:,2]==z),0]
                writer.writerow((a,b,y,z,min(hits) if len(hits) else '',max(hits) if len(hits) else '',len(hits)))
                if y==z==0 and len(hits):
                    if a==b==0:
                        statistics['pure_axial']=[min(hits),max(hits)]
                    if 0 in hits:
                        active_at_center.add((a,b))
                        if b==0:statistics['pure_pitch'].append(a)
                        if a==0:statistics['pure_yaw'].append(b)
                        if abs(a)==abs(b):statistics['double'].append(abs(a))
            if a==b==0:
                assert free[np.all(shift==0,axis=1)][0]
                for y,z in product(offsets,repeat=2):
                    assert free[np.all(shift==[0,y,z],axis=1)][0], (s.title,y,z)
    assert (1.5,1.5) not in active_at_center
    summary={"采样姿态总数":trial_count,"不发生正体积相交的网格点":accepted,
             "横向行程各轴_mm":s.lateral,"轴向网格步长_mm":float(dx[1]-dx[0]),"角度网格步长_deg":.125,
             "所有采样中已达到的最大轴移mm及单轴角绝对值deg":statistics['all'],
             "纯轴向已达到区间_mm":statistics['pure_axial'],
             "零轴移纯俯仰已达到区间_deg":[min(statistics['pure_pitch']),max(statistics['pure_pitch'])],
             "零轴移纯偏航已达到区间_deg":[min(statistics['pure_yaw']),max(statistics['pure_yaw'])],
             "零轴移双轴等幅已达到最大各自角度_deg":max(statistics['double']),
             "最松设置下的连续几何上界":cap(s)}
    return summary


if __name__=='__main__':
    result={s.title:one(s) for s in (FULL,MODEL)}
    (ROOT/'限位范围验证.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
