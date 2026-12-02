"""用 A1 浮稳网格核算 500 元模型换头工况。单车净质量用 g，车身坐标用 mm。"""
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
import sys
import warnings

import numpy as np
from scipy.optimize import brentq

DIR = Path(__file__).resolve().parent
BASE = DIR.parents[1] / "浮稳"
sys.dont_write_bytecode = True
sys.path.insert(0, str(BASE))
from hydro import equilibrium, hydrostatics, integrate, matrix, prism, tris

BASE_MASS = 546.009
BASE_CG = np.array([-1.8124, 0, 67.1658])
HEAD_CG = np.array([-153., 0., 58.])
LEAF_CG = np.array([-146., 0., 61.])
HINGE = np.array([-163., 0., 55.])
LIP_FRONT_X = -185.
LIP_TOP_Z = 60.4
LIP_HALFWIDTH = 34.
TRAVEL = (-12., 16.)
TARGET = (1., 3.)
HEAD_WEIGHTS = (0, 10, 15, 20, 25, 40)
LEAF_WEIGHTS = (0, 5, 10, 15, 20)
DAMAGE = ("完好", "前格破损", "中格破损", "后格破损")


def water_depth(point, h, rotation):
    # Positive values mean submerged. h and the body point are physical mm.
    return h - np.dot(rotation[2], point)


def lip(angle, side):
    a = math.radians(angle)
    dx, dz = LIP_FRONT_X-HINGE[0], LIP_TOP_Z-HINGE[2]
    return HINGE + [math.cos(a)*dx+math.sin(a)*dz, side*LIP_HALFWIDTH,
                    -math.sin(a)*dx+math.cos(a)*dz]


def lip_reach(h, rotation):
    def bounds(a):
        depths = [water_depth(lip(a,s),h,rotation) for s in (-1,1)]
        return min(depths), max(depths)
    low_travel, high_travel = TRAVEL
    lower = bounds(low_travel); upper = bounds(high_travel)
    min_depth, max_depth = TARGET
    assert upper[1] < lower[1] and upper[0] < lower[0]
    def root(a,b,idx,target):
        return brentq(lambda angle:bounds(angle)[idx]-target, a, b)
    feasible_lo = (low_travel if lower[1] <= max_depth else
                   root(*TRAVEL,1,max_depth) if upper[1] <= max_depth else None)
    feasible_hi = (high_travel if upper[0] >= min_depth else
                   root(*TRAVEL,0,min_depth) if lower[0] >= min_depth else None)
    feasible = feasible_lo is not None and feasible_hi is not None and feasible_lo<=feasible_hi
    n0,n1=bounds(0)
    return {'唇中位左或右浅端浸深_mm':round(n0,3),'唇中位深端浸深_mm':round(n1,3),
            '唇最低位浅端浸深_mm':round(lower[0],3),'唇最高位深端浸深_mm':round(upper[1],3),
            '可同时达目标':bool(feasible),'可用角下限_deg':round(feasible_lo,3) if feasible else '',
            '可用角上限_deg':round(feasible_hi,3) if feasible else ''}


def restored_gm(tri, grams, cg, row):
    # Heave is free at every perturbed attitude. Result is righting stiffness/weight, physical mm/rad.
    angles=np.radians([row['roll_deg'],row['trim_deg']]);h0=row['water_z_at_world_origin_mm']*10.
    def generalized(ar):
        roll,trim=ar
        R=matrix(roll,trim); geom=tri@R.T
        h=brentq(lambda z:integrate(geom,z)[0]-grams,h0-65,h0+65)
        B=integrate(geom,h)[1]; G=R@(cg*10)
        return .1*np.array([(B[1]-G[1])*math.cos(trim),B[0]-G[0]])
    d=math.radians(.08)
    k=np.column_stack([(generalized(angles+v)-generalized(angles-v))/(2*d) for v in np.eye(2)*d])
    return k


def load_baseline():
    _,craft=hydrostatics()
    blocks=[tris(prism((a+10,772,224),(b-10,1067,782))) for a,b in zip(craft.ends,craft.ends[1:])]
    surfaces={'完好':np.concatenate(craft.intact)}
    for idx,case in enumerate(DAMAGE[1:]):
        surfaces[case]=np.concatenate([craft.intact[1]]+[t for j,t in enumerate(craft.cells) if j!=idx]+[blocks[idx]])
    return craft,surfaces


def save_table(path,rows):
    keys=list(dict.fromkeys(k for row in rows for k in row))
    with path.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)


def main():
    craft,surfaces=load_baseline()
    @lru_cache(maxsize=None)
    def run(total,cgx,cgy,cgz,case):
        cg=np.array([cgx,cgy,cgz]); tri=surfaces[case]
        row=equilibrium(craft,tri,total,cg*10,case)
        out={'平衡收敛':row['converged'],'质量_g':round(total,3),'CG_X_mm':round(cgx,4),
             'CG_Y_mm':round(cgy,4),'CG_Z_mm':round(cgz,4),'残差':row['res_max']}
        if not row['converged']:return out
        r=matrix(*np.radians([row['roll_deg'],row['trim_deg']]));h=row['water_z_at_world_origin_mm']
        heights=[(x,y,-water_depth([x,y,80.7],h,r)) for x in (-100,93) for y in (-109,109)]
        x,y,lim=min(heights,key=lambda v:v[2])
        assert abs(lim-row['min_ref_dry_mm'])<.003
        front_water=(h-r[2,0]*LIP_FRONT_X)/r[2,2]
        k=restored_gm(tri,total,cg,row)
        out.update({'水面世界Z_mm':h,'水面在车身X负185处Z_mm':round(front_water,3),
                    '横倾正为左沉_deg':row['roll_deg'],'纵倾正为尾沉_deg':row['trim_deg'],
                    '最低顶角干舷_mm':row['min_ref_dry_mm'],'最低顶角XY_mm':f'{x}/{y}',
                    '横向局部复原系数_mm每弧度':round(k[0,0],3),'纵向局部复原系数_mm每弧度':round(k[1,1],3),
                    '耦合复原矩阵最小特征值_mm每弧度':round(np.linalg.eigvalsh((k+k.T)/2)[0],3),
                    '接口中心离水面_mm':round(-water_depth([-120,0,48],h,r),3),**lip_reach(h,r)})
        return out

    def scenario(hw,leaf,case,extra=(),moment_shift=(0,0,0),head_pos=HEAD_CG,leaf_pos=LEAF_CG):
        mass=BASE_MASS+hw+leaf+sum(m for m,_ in extra)
        moment=BASE_MASS*BASE_CG + hw*np.array(head_pos)+leaf*np.array(leaf_pos)+np.array(moment_shift)
        for gram,point in extra:moment+=gram*np.array(point)
        return run(float(mass),*(moment/mass),case)

    rows=[]
    for hw in HEAD_WEIGHTS:
        for leaf in LEAF_WEIGHTS:
            for case in DAMAGE:
                rows.append({'机头等效净质量_g':hw,'前篮额外湿载_g':leaf,'舱况':case,**scenario(hw,leaf,case)})
    for base_target,case in zip((13.823,10.265,6.443),DAMAGE[1:]):
        assert abs(scenario(0,0,case)['最低顶角干舷_mm']-base_target)<.004
    save_table(DIR/'前置机头与湿叶配载.csv',rows)

    def margin(hw,leaf,name,case):
        q=scenario(hw,leaf,case)
        if not q['平衡收敛']:return -1
        if name=='浮舱顶角正干舷':return q['最低顶角干舷_mm']
        # Necessary and sufficient common-angle condition for monotonic lip at the two ends.
        roll,trim=np.radians([q['横倾正为左沉_deg'],q['纵倾正为尾沉_deg']]); r=matrix(roll,trim)
        enddiff=abs(2*LIP_HALFWIDTH*r[2,1])
        return min(TARGET[1]-q['唇最高位深端浸深_mm'],q['唇最低位浅端浸深_mm']-TARGET[0],
                   TARGET[1]-TARGET[0]-enddiff)
    limits=[]
    # Find first positive-to-negative crossing. The routine also handles an already-failed zero load.
    for hw in (0,10,15,20,25,40):
        for case in DAMAGE:
            for name in ('浮舱顶角正干舷','整条入口可达1–3mm'):
                grid=range(0,46,5); v0=margin(hw,0,name,case); cross=None
                if v0<0:res='空篮已越界';cross=0.
                else:
                    res='扫至45g仍满足'
                    for a,b in zip(grid,list(grid)[1:]):
                        if margin(hw,b,name,case)<0:
                            res='初次失去条件';cross=brentq(lambda v:margin(hw,v,name,case),a,b,xtol=.03);break
                limits.append({'机头等效净质量_g':hw,'舱况':case,'边界':name,
                               '前篮额外湿载临界_g':round(cross,1) if cross is not None else '', '说明':res})
    save_table(DIR/'增载临界.csv',limits)
    checks=[]
    alternatives=[
       ('名义 15g机头+10g前置湿叶',(),(0,0,0),LEAF_CG),
       ('10g湿叶转入车身中部',(),(0,0,0),(0,0,61)),
       ('10g湿叶移至左侧30mm',(),(0,0,0),(-146,30,61)),
       ('电池37g再后移25mm_仅敏感性',(),(37*25,0,0),LEAF_CG),
       ('额外10g后部驱动五金_等效点',( (10,(66,0,53)),),(0,0,0),LEAF_CG),
       ('原有20g陆驱等效件抬高45mm_无净增',(),(0,0,20*45),LEAF_CG)]
    for name,extra,move,leaf_pos in alternatives:
        for case in DAMAGE:
            checks.append({'布置':name,'舱况':case,**scenario(15,10,case,extra,move,leaf_pos=leaf_pos)})
    save_table(DIR/'前后移重与高置敏感性.csv',checks)
    meta={'浮稳来源':'A1双矩形浮舱，29.5 mm泡材；保留A1预算的520g标准载荷、泡材和隔板，不引入气囊浮力。',
          '模型质量_g':BASE_MASS,'模型重心_mm':BASE_CG.tolist(),'换头净增参考重心_mm':HEAD_CG.tolist(),
          '额外湿载参考重心_mm':LEAF_CG.tolist(),'铰轴_mm':HINGE.tolist(),'唇前缘中位XZ_mm':[LIP_FRONT_X,LIP_TOP_Z],
          '唇两端半宽_mm':LIP_HALFWIDTH,'唇可调角_deg':TRAVEL,'唇目标浸深_mm':TARGET,
          '主矩阵工况数':len(rows),'越顶角工况数':int(sum(q.get('最低顶角干舷_mm',1)<=0 for q in rows)),
          '主矩阵收敛数':sum(q['平衡收敛'] for q in rows),'主矩阵最大残差':max(q['残差'] for q in rows),
          '恢复力定义':'固定质量，±0.08度扰动后重求升沉，广义纵/横复原力臂对角度的中心差分。正特征值限于当地平衡小扰动。'}
    (DIR/'工况定义.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(meta,ensure_ascii=False))


if __name__=='__main__':main()
