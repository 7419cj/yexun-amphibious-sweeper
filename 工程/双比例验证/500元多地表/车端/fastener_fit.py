"""Verify head screws, commercial-nut capture and frontal tool access against the actual CAD."""
from itertools import product
from pathlib import Path
import json
import cadquery as cq
from build_carrier import make_bridge,yz_hex,cyl,ROOT


def touching(s,other):
    return s.intersect(other).Volume()


def hardware(y,thickness):
    nut=yz_hex(-116,y,48,5.5,2.4).cut(cyl(-116.1,y,48,1.5,2.7,(1,0,0)))
    pin=cyl(-114.66,y-6.5,51.38,.4,13,(0,1,0))
    x=-120-thickness-.5
    washer=cyl(x,y,48,3.,.5,(1,0,0)).cut(cyl(x-.1,y,48,1.6,.7,(1,0,0)))
    bolt=cyl(x,y,48,1.5,12,(1,0,0)).fuse(cyl(x-3,y,48,2.75,3,(1,0,0)))
    bolt=bolt.cut(yz_hex(x-3.01,y,48,2.5,1.61))
    return nut,pin,washer,bolt


def main():
    bridge=make_bridge()
    geometries={'硬地':(ROOT.parent/'陆用/CAD/陆用_硬地总装.step',4),
                '短草':(ROOT.parent/'陆用/CAD/陆用_短草总装.step',4),
                '水面':(ROOT.parent/'水用/前置水面撇叶头_毫米.step',2.4)}
    results={}
    for title,(filename,thickness) in geometries.items():
        head=cq.importers.importStep(str(filename)).val()
        rows=[]
        for y in (-45,45):
            nut,pin,washer,bolt=hardware(y,thickness)
            washer_at=-120-thickness-.5
            # Centred tool path through the 2.5-mm socket; after insertion the long
            # key shank stays straight up to the first tool bend.
            tool=cyl(washer_at-3-16,y,48,1.46,16,(1,0,0))
            pieces={'M3螺母':nut,'横销':pin,'平垫':washer,'M3螺钉':bolt,'内六角直杆':tool}
            positives=[]
            for label,p in pieces.items():
                for othername,o in [('换头桥',bridge),('作业头',head)]:
                    v=touching(p,o)
                    if v>1e-4:positives.append([label,othername,v])
            swept=cyl(washer_at-16,y,48,1.5,28,(1,0,0)).fuse(
                cyl(washer_at-3-16,y,48,2.75,19,(1,0,0)))
            vol=swept.intersect(head).Volume()
            if vol>1e-4:positives.append(['螺钉连续直抽16mm包络','作业头',vol])
            assert not positives,(title,positives)
            assert touching(nut.translate((.8,0,0)),bridge)>.1
            assert touching(nut.translate((0,0,1.2)),pin)>.1
            # Before inserting retention wire, the nut must travel cleanly down the top opening.
            assert all(touching(nut.translate((0,0,z)),bridge)<1e-5 for z in (.1,.5,1,2,4,6,8))
            rows.append({'孔Y_mm':y,'名义安装正体积干涉':positives,
                         '螺钉超出2.4厚标准螺母_mm':round(washer_at+12-(-113.6),3),
                         '工具直入长度_mm':16,'完整螺钉直抽有效长_mm':16,'测得防脱':'径向上提1.2mm受到横销阻挡；轴向后退0.8mm受到后壁阻挡。'})
        results[title]=rows
    (ROOT/'快换螺母与工具空间.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
    print('6 mounted fasteners, nuts and key access checked')
if __name__=='__main__':main()
