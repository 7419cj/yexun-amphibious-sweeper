"""OpenSees elastic 3D frame analysis of the four independent M09 saddle brackets.
Coordinates and section dimensions in mm, forces in N. Run with OpenSeesPy 3.8.
"""
from dataclasses import dataclass, asdict
from pathlib import Path
from math import pi, sqrt
import json
import numpy as np
import openseespy.opensees as ops

ROOT = Path(__file__).resolve().parent
E = 69000.0
G = E / 2.66
DENSITY = 2.70e-6  # kg/mm3


@dataclass(frozen=True)
class Section:
    width: float   # along vehicle X on all three members (beam local y)
    depth: float   # local z, perpendicular to X and the member axis
    wall: float = 0

    def properties(self):
        b, h, t = self.width, self.depth, self.wall
        bi, hi = (b - 2*t, h - 2*t) if t else (0, 0)
        area = b*h - bi*hi
        iy = (b*h**3 - bi*hi**3) / 12
        iz = (h*b**3 - hi*bi**3) / 12
        large, small = max(b, h), min(b, h)
        torsion = large * small**3 * (1/3 - .21*(small/large)*(1 - small**4/(12*large**4)))
        avy = avz = 5*area/6
        if t:
            torsion = 4 * ((b-t)*(h-t))**2 / (2*(b+h-2*t)/t)
            avy, avz = 2*(b-t)*t, 2*(h-t)*t
        return area, iy, iz, torsion, avy, avz

    def nominal_stress(self, end):
        p, vy, vz, torque, my, mz = map(abs, end)
        b, h, t = self.width, self.depth, self.wall
        a, iy, iz, _, avy, avz = self.properties()
        # Envelope of longitudinal and shear stresses; maxima may occur at different points.
        normal = p/a + my*h/(2*iy) + mz*b/(2*iz)
        tau_q = 1.2*(vy/avy + vz/avz)
        if t:
            tau_t = torque/(2*t*(b-t)*(h-t))
        else:
            tau_t = torque/(0.208*max(b,h)*min(b,h)**2)
        return sqrt(normal**2 + 3*(tau_t+tau_q)**2)


@dataclass(frozen=True)
class Bracket:
    upright: Section
    beam: Section
    drop: Section


def configurations(s):
    if s == 1:
        return {
            "A0_实心等效": Bracket(Section(44,22),Section(44,24),Section(44,24)),
            "A1_同外廓薄壁": Bracket(Section(44,22,2),Section(44,24,2),Section(44,24,2)),
            "A2_增高截面": Bracket(Section(70,22,4),Section(44,40,3),Section(44,24,2)),
        }
    return {
        "A0_实心等效": Bracket(Section(4.4,2.2),Section(4.4,2.4),Section(4.4,2.4)),
        "A1_同外廓薄壁": Bracket(Section(4.4,2.2,.35),Section(4.4,2.4,.35),Section(4.4,2.4,.35)),
        "A2_增高截面": Bracket(Section(6,2.2,.5),Section(5,4,.5),Section(4.4,2.4,.4)),
    }


def loads(s):
    bag_v = pi/6 * (780*240*240) * s**3 * 1e-9
    # Conservative full immersion and aligned projected silhouette.
    buoy = 1000*9.81*bag_v
    speed = .8 if s == 1 else .25
    drag = .5*1000*1.3*(.780*.240*s*s)*speed**2
    one_box_kg = 7.5 if s == 1 else .035
    hand = 150 if s == 1 else 3
    return {
        "全浸浮力与横流": [0, drag*.75*1.5, buoy*.75*1.5],
        "陆上湿盒垂向冲击": [0, 0, -one_box_kg*9.81*3*.75],
        "维护侧推单支架": [hand, 0, 0],
    }


def model(scale, bracket, force, mesh, eccentric=(0,0,0), include_weight=True):
    ops.wipe()
    ops.model("basic", "-ndm", 3, "-ndf", 6)
    # Beam centrelines share the corner joint; vertical span follows actual beam depth.
    root = np.array([0., 749*scale, 734*scale])
    roof = 897*scale + bracket.beam.depth/2
    knee = np.array([0.,749*scale, roof])
    outside = np.array([0.,1255*scale,roof])
    foot = np.array([0.,1255*scale,825*scale])
    coordinates = [root]
    ops.node(1, *root)
    ops.fix(1, 1, 1, 1, 1, 1, 1)
    ops.geomTransf("Linear", 1, 0,1,0)
    ops.geomTransf("Linear", 2, 0,0,1)
    elems = []
    members = [(root,knee,bracket.upright,1), (knee,outside,bracket.beam,2),
               (outside,foot,bracket.drop,1)]
    for group,(start,end,part,transf) in enumerate(members):
        a,iy,iz,j,avy,avz = part.properties()
        for q in range(1, mesh+1):
            point = start + (end-start)*q/mesh
            n = len(coordinates)+1
            ops.node(n,*point)
            coordinates.append(point)
            e = len(elems)+1
            ops.element("ElasticTimoshenkoBeam", e, n-1,n, E,G,a,j,iy,iz,avy,avz,transf)
            elems.append((e,n-1,n,part,group))
    ops.timeSeries("Linear", 1)
    ops.pattern("Plain", 1, 1)
    external = np.zeros((len(coordinates), 3))
    external[-1] = force
    # Direct comparison to the three non-overlapping A0 CAD bars, including their lips.
    lengths = (163*scale,565*scale,72*scale)
    masses = np.array([part.properties()[0]*l*DENSITY for part,l in
                       zip((bracket.upright,bracket.beam,bracket.drop),lengths)])
    if include_weight:
        for _,n1,n2,_,group in elems:
            external[[n1-1,n2-1],2] -= masses[group]*9.81/(2*mesh)
    end_moment = np.cross(np.array(eccentric)*scale, force)
    for n,f in enumerate(external,1):
        nodal_m = end_moment if n == len(coordinates) else [0,0,0]
        ops.load(n, *f, *map(float, nodal_m))
    ops.system("BandGeneral")
    ops.numberer("RCM")
    ops.constraints("Plain")
    ops.integrator("LoadControl",1)
    ops.algorithm("Linear")
    ops.analysis("Static")
    assert ops.analyze(1) == 0
    ops.reactions()
    reaction = np.array(ops.nodeReaction(1))
    applied_m = np.cross(np.asarray(coordinates) - root,external).sum(axis=0) + end_moment
    residual_f = np.linalg.norm(reaction[:3]+external.sum(axis=0))
    residual_m = np.linalg.norm(reaction[3:]+applied_m)
    assert residual_f < 1e-4 and residual_m < 0.05
    maximum = -1.
    location = ""
    for e,_,_,part,group in elems:
        ends = ops.eleResponse(e,"localForce")
        assert len(ends) == 12
        sig = max(part.nominal_stress(ends[:6]), part.nominal_stress(ends[6:]))
        if sig > maximum:
            maximum,location = sig, ["内立腿","横臂","外落脚"][group]
    disp_vector = ops.nodeDisp(len(coordinates))[:3]
    deflection = np.linalg.norm(disp_vector)
    return {"四支架材料质量_kg":float(4*masses.sum()), "自由端合位移_mm":float(deflection),"自由端三向位移_mm":disp_vector,
            "名义组合应力包络_MPa":float(maximum),"应力控制部位":location,
            "根反力_N":reaction[:3].tolist(),"根反矩_Nmm":reaction[3:].tolist(),
            "力平衡残差_N":float(residual_f),"力矩平衡残差_Nmm":float(residual_m)}


def run():
    output = {}
    for s in (1,.1):
        options = {}
        for name,bracket in configurations(s).items():
            cases = {}
            for key,f in loads(s).items():
                eccentric = (0,57,-225) if key == "全浸浮力与横流" else (0,-48,-42.5) if key == "陆上湿盒垂向冲击" else (0,0,0)
                seq = [model(s,bracket,f,n,eccentric) for n in (2,4,8,16)]
                final = seq[-1]
                final["外加载荷_N"]=f
                final["载荷点相对外落脚_mm"]=(np.asarray(eccentric)*s).tolist()
                final["收敛_每段单元数_自由端位移mm_应力MPa"] = [
                    [n,g["自由端合位移_mm"],g["名义组合应力包络_MPa"]] for n,g in zip((2,4,8,16),seq)]
                cases[key]=final
            unit=model(s,bracket,(0,0,1),8,include_weight=False)
            span=506*s
            top=897*s+bracket.beam.depth/2
            rise=top-734*s
            fall=top-825*s
            a1,i1,*_=bracket.upright.properties()
            a2,i2,_,_,_,as2=bracket.beam.properties()
            a3=bracket.drop.properties()[0]
            # Unit vertical tip force: virtual work of root bending+axial,
            # horizontal-span bending+shear and drop-end axial deformation.
            flex=span**2*rise/(E*i1) + rise/(E*a1) + span**3/(3*E*i2) + span/(G*as2) + fall/(E*a3)
            fem_flex=abs(unit["自由端三向位移_mm"][2])
            assert abs(fem_flex-flex) < 1e-6*flex, (name,s,fem_flex,flex)
            options[name]={"截面参数_mm":asdict(bracket),"工况":cases,
                "自由端竖向等效刚度_N每mm":1/fem_flex,"单位力虚功法对照_N每mm":1/flex}
        output["1比1" if s == 1 else "1比10"]=options
    (ROOT/"M09_三维支架有限元.json").write_text(json.dumps({
        "求解器":"OpenSees "+ops.version()+" / ElasticTimoshenkoBeam",
        "结果":output},ensure_ascii=False,indent=2)+"\n")
    for k,variants in output.items():
        for n,var in variants.items():
            results=list(var["工况"].values())
            print(k,n,"kg",round(results[0]["四支架材料质量_kg"],5),
                  "disp",[round(r["自由端合位移_mm"],3) for r in results],
                  "sigma",[round(r["名义组合应力包络_MPa"],2) for r in results])


if __name__=="__main__":
    run()
