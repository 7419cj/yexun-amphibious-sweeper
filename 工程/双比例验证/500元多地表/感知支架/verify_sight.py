"""Test solid optical cones, PCB packaging, and lid-hole registration against three full configurations."""
from hashlib import sha256
from itertools import combinations
from pathlib import Path
import math,json
import cadquery as cq
from sensor_bridge import ROOT, V, sites, build, place
veh=ROOT.parent/'车端'/'三工况整车STEP'
def hits(a,b):
    aa,bb=a.BoundingBox(),b.BoundingBox()
    if any(min(getattr(aa,q+'max'),getattr(bb,q+'max'))-max(getattr(aa,q+'min'),getattr(bb,q+'min'))<.001 for q in 'xyz'):
        return 0
    return a.intersect(b).Volume()
def cone(length=450):
    # Add 1.25 mm to the whole aperture radius so the Tx/Rx optical origins can be off-centre.
    return cq.Solid.makeCone(1.25,1.25+length*math.tan(math.radians(15)),length,V(.05,0,118),V(1,0,0))
def main():
    parts,_=build()
    selfhits={f'{k} / {l}':round(v,4) for (k,a),(l,b) in combinations(parts.items(),2) if (v:=hits(a,b))>.0001}
    raw={}
    for path in sorted(veh.glob('*.step')):
        ass=cq.Assembly.importStep(str(path))
        comps={k:o.toCompound() for k,o in ass.traverse() if o.obj is not None and not k.startswith('S0')}
        mech={}
        for k,a in parts.items():
            for l,b in comps.items():
                vol=hits(a,b)
                if vol>.0001:mech[f'{k} / {l}']=round(vol,4)
        rays={}
        for k in sites:
            probe=place(cone(),k)
            rays[k]={n:round(v,5) for n,b in {**comps,**parts}.items() if (v:=hits(probe,b))>.0001}
        raw[path.name]={'车源SHA256':sha256(path.read_bytes()).hexdigest(),'整车基件组数':len(comps),
                        '安装正体积相交_mm3':mech,'光路遮挡_mm3':rays}
    result={'光路角度半角_deg':15,'轴向扫描_mm':450,'轴线起点离开参考窗_mm':.05,'圆锥起始半径_mm':1.25,
            '支架紧固件板卡间正交叠_mm3':selfhits,'三个整车':raw}
    (ROOT/'三车光路与装配回读.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
if __name__=='__main__':main()
