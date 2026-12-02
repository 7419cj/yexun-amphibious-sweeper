"""低价模型三点支承的静态轮荷与倾覆边界，实际 CAD 陆头，两前轮与后随动球。"""
import csv
import hashlib
import json
import math
from pathlib import Path
import numpy as np

DIR=Path(__file__).resolve().parent
DATA=DIR.parent/'陆用/实体与质量预算.json'
CONTACT=np.array([[-82.,64.5],[-82.,-64.5],[66.,0.]])
LEAF=np.array([-156.,0,20.])
BASE_CG=np.array([-1.8124,0.,67.1658])
def main():
    cad=json.loads(DATA.read_text());rows=[]
    ledger=list(csv.DictReader((DIR/'从零质量合计与重心.csv').open(encoding='utf-8-sig')))
    ground_cases=[('历史配载引用',546.009,BASE_CG)]
    for r in ledger:
        if r['装饰外罩']=='False' and r['模式']=='裸基车':
            ground_cases.append(('从零_'+r['情景'],float(r['质量_g']),np.array([float(r['重心'+k+'_mm']) for k in 'XYZ'])))
    for mode in ('hard','grass'):
        g=cad[mode]['质量预算_g']; c=np.array(cad[mode]['质心预算_mm'])
        for basis,base,base_cg in ground_cases:
            for leaf in (0,10,25,40):
                m=base+g+leaf; center=(base*base_cg+g*c+leaf*LEAF)/m
                support=np.linalg.solve(np.vstack([CONTACT.T,np.ones(3)]),np.r_[center[:2],1.])
                projected=[]
                for p,q in zip(CONTACT,np.roll(CONTACT,-1,axis=0)):
                    line=q-p; n=np.array([-line[1],line[0]])
                    n/=np.linalg.norm(n)
                    projected.append(float(n@(center[:2]-p)))
                assert min(projected)>0 and min(support)>0 and abs(np.sum(support)-1)<1e-8
                rows.append({'基车来源':basis,'工况':{'hard':'硬地刷头','grass':'短草刷头'}[mode],'未装头基车_g':base,
                             '陆头预算_g':g,'叶仓额外载荷_g':leaf,'总质量_g':round(m,3),
                             'CG_X_mm':round(center[0],3),'CG_Y_mm':round(center[1],3),'CG_Z_mm':round(center[2],3),
                             '左驱动轮静载_gf':round(m*support[0],2),'右驱动轮静载_gf':round(m*support[1],2),
                             '后随动轮静载_gf':round(m*support[2],2),'驱动轮总载占比_pct':round(sum(support[:2])*100,2),
                             'CG投影至最近支承边_mm':round(min(projected),3),
                             '最不利方向静倾覆几何角_deg':round(math.degrees(math.atan(min(projected)/center[2])),3)})
    with (DIR/'陆头三点轮荷.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return rows


if __name__=='__main__':print(main()[4])
