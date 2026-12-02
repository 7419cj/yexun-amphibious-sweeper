"""Quasi-static solid leaf gauges from downstream of the intake to a settled basket. CadQuery 2.7."""
import math,json
from pathlib import Path
import cadquery as cq
import build_land as d
root=Path(__file__).resolve().parent
targets=('L02_lift_frame','L04_brush_hub','L11_hard_lip','L14_leaf_drawer','L15_gate_pin',
         'L16_gate_carrier','L17_gate_flaps','L28_return_comb')
def broad(a,b):
    return all(min(getattr(a,q+'max'),getattr(b,q+'max'))-max(getattr(a,q+'min'),getattr(b,q+'min'))>.001 for q in 'xyz')
def hits(shape,solids):
    a=shape.BoundingBox();out=[]
    for k,obj,b in solids:
        if broad(a,b) and shape.intersect(obj).Volume()>.0001:
            out.append(k)
    return out
def surroundings(angle):
    out=[]
    for k in targets:
        s=d.parts[k]
        if k.startswith(('L16_','L17_')):
            s=d.rotate(s,-182,29,-(angle-8))
        out.append((k,s,s.BoundingBox()))
    return out
cases=[]
test=[(35,20,.4,0),(70,35,.6,90),(70,35,.6,0),(90,45,.6,90),(70,35,6,90),(70,35,12,90)]
opened=surroundings(65);closed=surroundings(8)
for lo,wi,th,angle in test:
    base=cq.Workplane('XY').ellipse(lo/2,wi/2).extrude(th).val().rotate((0,0,0),(0,0,1),angle)
    ext=base.BoundingBox().xlen/2
    # The leading edge begins at the beltless intake exit at X=-187.6, bottom Z=7.
    # Advance without any forced deformation; then lower into the drawer behind the gate.
    start=-187.6-ext;end=-152.5
    n=math.ceil((end-start)/2.0)
    stages=[('喉口后水平向后',start+(end-start)*i/n,7.0,opened) for i in range(n+1)]
    stages += [('下放到仓底',end,7.0-(7.0-3.4)*i/8,opened) for i in range(1,9)]
    s=base.translate((end,0,3.4))
    res={}
    for stage,x,z,env in stages:
        hit=hits(base.translate((x,0,z)),env)
        if hit:res.setdefault(stage,set()).update(hit)
    for a in (60,50,40,30,20,10,8):
        hit=hits(s,surroundings(a))
        if hit:res.setdefault('留仓后关门',set()).update(hit)
    cases.append({'叶样长宽厚_mm':[lo,wi,th],'偏航_deg':angle,'姿态数':len(stages)+7,
                  '固定路线有实体交叠':{k:sorted(v) for k,v in res.items()},'全程几何可容纳':not res})
(root/'六种实体叶片通规.json').write_text(json.dumps(cases,ensure_ascii=False,indent=2)+'\n')
print(cases)
