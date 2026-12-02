"""Cross-check selected extreme poses with OpenCascade solids; estimate small-load fixture compliance."""
import json
from itertools import product
import cadquery as cq
from fixture import FULL, MODEL, ROOT, items


def disjoint(a,b):
    aa,bb=a.BoundingBox(),b.BoundingBox()
    return any(min(getattr(aa,k+'max'),getattr(bb,k+'max'))-
               max(getattr(aa,k+'min'),getattr(bb,k+'min'))<=1e-7 for k in 'xyz')


def at_pose(s,parts,delta,a,b):
    axis=cq.Vector(0,0,0)
    movable={n:p.rotate(axis,cq.Vector(0,1,0),a).rotate(axis,cq.Vector(0,0,1),b)
             .translate(cq.Vector(delta,0,0)) for n,p,kind in parts if kind=='moving'}
    obstacles={n:p for n,p,kind in parts if kind=='fixed'}
    hits=[]
    for (m,mp),(f,fp) in product(movable.items(),obstacles.items()):
        if not disjoint(mp,fp):
            vol=mp.intersect(fp).Volume()
            if vol>1e-8:hits.append([m,f,round(vol,9)])
    return {"轴移mm俯仰deg偏航deg":[delta,a,b],"发生实体重叠":hits}


def compliance(s):
    # Single straight cantilever envelopes. Does not establish an assembled rating.
    E=69000.
    force=0.25 if s is FULL else .020
    margin=s.tolerance
    out=[]
    for part,length,width,depth in [('叉臂',s.post_r-s.lever,s.jaw_w,s.jaw_t),
                                     ('十字板臂',s.lever,s.arm_w,s.sheet_t)]:
        inertia=width*depth**3/12
        deflection=force*length**3/(3*E*inertia)
        stress=6*force*length/(width*depth**2)
        out.append({"构件":part,"理想单悬臂长度_mm":length,"端部名义位移_mm":deflection,
                    "名义端载根部弯曲应力_MPa":stress})
    return {"铝制弹性模量假设_MPa":E,"每次仅对一组施加的探测力_N":force,"估算":out,
            "两件理想变形和_mm":sum(r["端部名义位移_mm"] for r in out),
            "设置加变形总预算_mm":margin}


if __name__=='__main__':
    out={}
    for s in (FULL,MODEL):
        parts,_=items(s)
        pure=1.25 if s is FULL else .15625
        poses=[(0,0,0),(pure,0,0),(0,.875,.875),(0,-.875,.875),
               (s.dx_target,0,0),(0,1.5,1.5),(pure,.875,.875)]
        comparisons=[at_pose(s,parts,*p) for p in poses]
        assert [bool(x["发生实体重叠"]) for x in comparisons]==[False,False,False,False,True,True,True]
        out[s.title]={"OpenCascade实体交集":comparisons,"低力读数灵敏度估算":compliance(s)}
    (ROOT/'极限实体对照与受力灵敏度.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n')
    print({k:v["低力读数灵敏度估算"] for k,v in out.items()})
