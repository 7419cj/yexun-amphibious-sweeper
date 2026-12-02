"""Frontal silhouette in local level water and additional tow-resistance sensitivity."""
import csv
import json
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw

from skimmer import pieces,posed,csvout

root=Path(__file__).resolve().parent
geometry=pieces()[0]
states=list(csv.DictReader((root/'水位与入水唇平衡.csv').open(encoding='utf-8-sig')))
def face_area(wl,angle,pixel):
    width=int(196/pixel)+1;height=int((wl-36)/pixel)+1
    im=Image.new('1',(width,height),0)
    draw=ImageDraw.Draw(im)
    for name,shape,material in geometry:
        q=posed(shape,angle) if name in ('Lip','Port_float','Starboard_float') else shape
        vertices,faces=q.tessellate(.12,.12)
        yz=[(round((v.y+98)/pixel),round((v.z-36)/pixel)) for v in vertices]
        for a,b,c in faces:
            pts=[yz[a],yz[b],yz[c]]
            draw.polygon(pts,fill=1)
    return np.count_nonzero(np.array(im))*pixel**2
rows=[]
for state in states:
    wl=float(state['局部水面Z_mm'])
    if wl not in (58,62,67):continue
    angle=float(state['浮唇角_deg'])
    coarse=face_area(wl,angle,.10)
    area=face_area(wl,angle,.05)
    assert abs(coarse-area)/area<.035
    for speed in (.10,.149,.20):
        for label,cd,hull_cda in (('低参考',.8,.002),('高参考',1.3,.006)):
            q=.5*1000*speed**2
            delta=q*cd*area*1e-6
            old=q*hull_cda
            rows.append({'局部水面Z_mm':wl,'平水参考迎流投影_mm2':round(area,1),'0.1mm与0.05mm网格差_pct':round((coarse/area-1)*100,2),
             '来流速度_m_s':speed,'参数组':label,'头部假设Cd':cd,'旧整机参考CdA_m2':hull_cda,
             '水头阻力敏感值_N':round(delta,5),'原整机阻力参考_N':round(old,5),
             '保守叠加乘1.30后双侧合计需求_N':round(1.30*(old+delta),5),
             '说明':'以未装头基线作保守独立叠加比较；实际互扰、绕流、杂物、波浪和整船拖阻须测。实测同航速推进力减需求才有余量。'})
csvout('水头拖阻与整船推进门槛.csv',rows)
