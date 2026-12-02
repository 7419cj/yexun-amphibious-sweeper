"""Closed enclosure pressure and nominal squeeze screening. Unit conventions are explicit."""
import csv
from pathlib import Path

HERE=Path(__file__).resolve().parent
atm_kPa=101.325
cooling=atm_kPa*(1-(273.15+15)/(273.15+45))
rows=[]
with (HERE/'浮态工况.csv').open(encoding='utf-8-sig') as source:
    cases=list(csv.DictReader(source))
for branch in ('整机','模型'):
    for component in ('battery_lid','axle','battery_gland','receiver_bottom'):
        selected=[r for r in cases if r['branch']==branch and r.get(component+'_head_kPa')]
        if not selected:
            continue
        worst=max(selected,key=lambda row: float(row[component+'_head_kPa']))
        head=float(worst[component+'_head_kPa'])
        rows.append({'分支':branch,'参照点':component,'最高计算静水压_kPa':head,
                     '对应工况':worst['case']+' @ '+worst['mass_kg']+'kg',
                     '叠加密闭干腔温降后压差估计_kPa':round(head+cooling,3)})
with (HERE/'密封压差.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)

def squeeze(t,dt,g,dg):
    return [(1-(g+dg)/(t-dt))*100,(1-(g-dg)/(t+dt))*100]
for row in [('1:1 原螺孔面密封',.75,.05,.60,.05),('1:1 候选',2.,.05,1.60,.04),
            ('1:10 候选',1.,.03,.80,.02)]:
    print(row[0],*[round(x,2) for x in squeeze(*row[1:])])
