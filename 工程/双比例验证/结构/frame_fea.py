"""Rebuild the RevM projected grillage in OpenSees and screen crossmember revisions."""
from pathlib import Path
import json
from math import atan, degrees
import numpy as np
import openseespy.opensees as ops
from support_fea import DENSITY, E, G, Section

ROOT = Path(__file__).resolve().parent
# Archived RevM four-wheel, three-wheel and four-eye original 39-node results
# (nominal MPa, maximum displacement mm). Anchor the comparison in a detached kit.
REVM_REFERENCE = ((38.07, 5.122), (90.32, 49.21), (63.70, 12.630))


def members():
    bars=[]
    def beam(a,b,w,h,t,name):
        bars.append((a,b,w,h,t,name))
    for sign in (-1,1):
        y=332*sign
        xs=(-870,-780,-390,-282,40,214,550,664,770,870)
        for a,b in zip(xs,xs[1:]):
            beam((a,y),(b,y),56,66 if a<214 else 68,4,"纵梁")
        for x in (-282,664):
            beam((x,y),(x,545*sign),92,44,4,"轮支架等效梁")
        for x in (-390,550):
            for a,b in ((332,440),(440,702),(702,735)):
                beam((x,a*sign),(x,b*sign),80,48,5,"浮舱横臂")
        beam((-390,735*sign),(550,735*sign),36,40,4,"舷侧拉梁")
    for x in (-780,40,770):
        for a,b in ((-332,0),(0,332)):
            beam((x,a),(x,b),58,40,4,"中横梁")
    return bars


def analysis(s, cross, case, mesh=1, torsion_multiplier=1.):
    weight=(575 if s==1 else .575)*9.81*1.5
    ops.wipe()
    ops.model("basic","-ndm",3,"-ndf",6)
    wheels=[(x,y) for x in (-282,664) for y in (-545,545)]
    lifts=[(x,y) for x in (-390,550) for y in (-702,702)]
    twist = case=="后轴夹固前轴扭转"
    supports={"后轴夹固前轴扭转":wheels[2:],"四轮":wheels,"前轮X负Y负悬空":wheels[1:],"四吊点垂直":lifts}[case]
    nodes={}
    def node(position):
        key=tuple(np.round(position,5))
        if key not in nodes:
            n=len(nodes)+1
            nodes[key]=n
            ops.node(n,key[0]*s,key[1]*s,0.)
            # 3 free out-of-plane grillage DOFs: w, rx, ry.
            clamp = int(twist and key in supports)
            ops.fix(n,1,1,int(key in supports),clamp,clamp,1)
        return nodes[key]
    ops.geomTransf("Linear",1,0.,0.,1.)
    elements=[]
    mass=0
    for a,b,w,h,t,name in members():
        if name=="中横梁":
            section=cross[a[0]] if isinstance(cross,dict) else cross
        else:
            section=Section(w*s,h*s,t*s)
        ar,iy,iz,j,_,_=section.properties()
        a,b=np.array(a),np.array(b)
        mass+=np.linalg.norm(b-a)*s*ar*DENSITY
        for k in range(mesh):
            n1=node(a + (b-a)*k/mesh)
            n2=node(a + (b-a)*(k+1)/mesh)
            e=len(elements)+1
            ops.element("elasticBeamColumn",e,n1,n2,ar,E,G,j,iy,iz,1)
            elements.append((e,section,name))
    ops.timeSeries("Linear",1)
    ops.pattern("Plain",1,1)
    if twist:
        axle_force=500*s**3*torsion_multiplier
        for sign in (-1,1):
            ops.load(nodes[-282,545*sign],0.,0.,sign*axle_force,0.,0.,0.)
    else:
        for x,fraction in ((-390,.28),(40,.42),(550,.30)):
            for y in (-332,332):
                ops.load(nodes[x,y],0,0,-weight*fraction/2,0,0,0)
    ops.system("BandGeneral")
    ops.numberer("RCM")
    ops.constraints("Plain")
    ops.integrator("LoadControl",1)
    ops.algorithm("Linear")
    ops.analysis("Static")
    assert ops.analyze(1)==0
    ops.reactions()
    r=np.array([ops.nodeReaction(nodes[p])[2] for p in supports])
    equilibrium = r.sum() - (0 if twist else weight)
    assert abs(equilibrium)<1e-6*weight, (case,r,weight)
    torsion={}
    if twist:
        delta=ops.nodeDisp(nodes[-282,545])[2]-ops.nodeDisp(nodes[-282,-545])[2]
        angle=degrees(atan(delta/(1090*s)))
        torque=axle_force*1090*s/1000
        reaction_torque=sum(ops.nodeReaction(nodes[p])[3]+p[1]*s*ops.nodeReaction(nodes[p])[2] for p in supports)/1000
        assert abs(torque+reaction_torque)<1e-5*torque
        torsion={"前轴端点单侧载荷_N":axle_force,"外加扭矩_Nm":torque,"后夹具反扭矩_Nm":reaction_torque,
                 "轮心竖向位移差_mm":delta,"转角_deg":angle,"扭转刚度_Nm每度":torque/angle}
    peak=0;critical=''
    for e,part,name in elements:
        ends=np.array(ops.eleResponse(e,"localForce")).reshape(2,6)
        # Same bending + torsion criterion as RevM so the change is directly comparable.
        _,iy,_,_,_,_=part.properties()
        sigma=max(abs(ends[:,4]))*part.depth/(2*iy)
        tau=max(abs(ends[:,3]))/(2*(part.width-part.wall)*(part.depth-part.wall)*part.wall)
        vm=np.hypot(sigma,np.sqrt(3)*tau)
        if vm>peak: peak,critical=vm,name
    return {**torsion,"峰值名义弯扭应力_MPa":peak,"控制构件":critical,
            "最大竖向挠度_mm":max(abs(ops.nodeDisp(n)[2]) for n in nodes.values()),
            "梁格材料代理质量_kg":mass,"支点竖向反力_N":list(r),
            "轮支承均受压":bool(min(r)>=-1e-7) if case not in ("四吊点垂直","后轴夹固前轴扭转") else None,
            "竖向支承反力合计与外载差_N":float(equilibrium),
            "节点数":len(nodes),"梁单元数":len(elements)}


def tripod_check(scale):
    # Independent rigid-body equilibrium about the original coordinate origin.
    front, rear, half_track = -282.*scale, 664.*scale, 545.*scale
    mass = 575.*scale**3
    weight = mass*9.81*1.5
    center = 72.6*scale
    edge = (front+rear)/2
    results = []
    for name, supports in (
        ("左前悬空", [(front,half_track),(rear,-half_track),(rear,half_track)]),
        ("左后悬空", [(front,-half_track),(front,half_track),(rear,half_track)]),
    ):
        a = np.array([[1.,x,y] for x,y in supports]).T
        values = []
        for x in (center, edge, 225.*scale):
            forces = np.linalg.solve(a, np.array([1.,x,0.])*weight)
            values.append({"质量中心X_mm":x,"各轮反力_N":forces.tolist()})
        results.append({"撤除轮":name,"支承XY_mm":supports,"不同重心的反力":values})
    return {"独立刚体静力解":results,"对称横向重心所在对角线X_mm":edge,
            "当前重心到对角线X增量_mm":edge-center,
            "达到对角线所需质量一阶矩改变量_kgm":mass*(edge-center)/1000}


def run():
    result={}
    for name,s in (("1比1",1),("1比10",.1)):
        versions={
            "A0_原始等效":Section(58*s,40*s,4*s),
            "A1_增高薄壁":Section(58*s,52*s,3*s) if s==1 else Section(6,5,.4),
            "A2_增高薄壁":Section(58*s,64*s,3*s) if s==1 else Section(6,6,.4),
        }
        if s==1:
            original=versions["A0_原始等效"]
            high=versions["A2_增高薄壁"]
            versions["A3_仅中部增高"]={-780:original,40:high,770:original}
            versions["A4_前段局部增高"]={-780:Section(58,48,4),40:high,770:original}
            versions["A5_保留前护罩净距"]={-780:Section(58,45,4),40:high,770:original}
        out={}
        for v,cross in versions.items():
            cases={}
            for i,case in enumerate(("四轮","前轮X负Y负悬空","四吊点垂直","后轴夹固前轴扭转")):
                first=analysis(s,cross,case,1)
                final=analysis(s,cross,case,4)
                assert abs(final["最大竖向挠度_mm"]-first["最大竖向挠度_mm"]) < .2*s
                if s==1 and v.startswith("A0") and i<3:
                    assert abs(first["峰值名义弯扭应力_MPa"]-REVM_REFERENCE[i][0]) < .01
                    assert abs(first["最大竖向挠度_mm"]-REVM_REFERENCE[i][1]) < .001
                final["粗网格峰值应力_MPa"]=first["峰值名义弯扭应力_MPa"]
                final["粗网格最大竖向挠度_mm"]=first["最大竖向挠度_mm"]
                if case=="后轴夹固前轴扭转":
                    half=analysis(s,cross,case,4,.5)
                    assert abs(2*half["轮心竖向位移差_mm"]-final["轮心竖向位移差_mm"])<1e-7
                    final["半载扭矩_Nm"]=half["外加扭矩_Nm"]
                    final["半载轮心竖向位移差_mm"]=half["轮心竖向位移差_mm"]
                cases[case]=final
            sizes={x:[c.width,c.depth,c.wall] for x,c in cross.items()} if isinstance(cross,dict) else [cross.width,cross.depth,cross.wall]
            out[v]={"中横梁矩形管_宽高壁厚_mm":sizes,"工况":cases}
            print(name,v,round(final["梁格材料代理质量_kg"],4),
                  [round(c["峰值名义弯扭应力_MPa"],2) for c in cases.values()],
                  [round(c["最大竖向挠度_mm"],3) for c in cases.values()])
        result[name]=out
    (ROOT/"车架_梁格有限元.json").write_text(json.dumps({"求解器":"OpenSees "+ops.version(),"结果":result,
                                                    "三轮支承几何对照":{"1比1":tripod_check(1.),"1比10":tripod_check(.1)}},
                                                    ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    run()
