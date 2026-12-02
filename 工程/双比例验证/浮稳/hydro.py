"""Static calm-water study in the RevM axes. Run from any directory inside the repository."""
from dataclasses import dataclass
from pathlib import Path
import csv
import json
import math
import sys

import cadquery as cq
import numpy as np
from scipy.optimize import least_squares

HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0,str(HERE / "原版几何"))
from stability import integrate, tank, equilibrium_at
from reserve import blocks


@dataclass(frozen=True)
class Craft:
    name: str
    scale: float
    intact: list
    cells: list
    foam: list
    foam_mass: float
    foam_cg: np.ndarray
    ends: tuple
    deck_xyz: list
    cg: np.ndarray


def tris(shape, offset=(0, 0, 0)):
    verts, faces = shape.tessellate(.38, .11)
    return (np.array([v.toTuple() for v in verts]) + offset)[np.array(faces)]


def prism(lo, hi):
    dims = np.subtract(hi, lo)
    return cq.Workplane("XY").box(*dims).val().translate(tuple((np.array(hi) + lo) / 2))


def mirrored(tri):
    # Reflection reverses face orientation. Reverse triangle winding to preserve outward normals.
    return tri[:, ::-1] * [1, -1, 1]


def hydrostatics():
    skin = tank(0)
    intact = tris(skin, (0, 934, 0))
    cuts = (-1100, -390, 310, 1000)
    cells = [tris(skin.intersect(prism((lo, -200, 100), (hi, 200, 900))), (0, 934, 0))
             for lo, hi in zip(cuts, cuts[1:])]
    pieces = list(blocks())
    foam = [np.concatenate([tris(shape, (0, 934, 0)) for idx, _, shape in pieces if idx == i]) for i in range(3)]
    neutral_cg_x = equilibrium_at(0,520)[1][0]
    deck = [(x, y, 810) for x in (-390, 550) for y in (-1072, 1072)]
    full = Craft("整机", 1.0, [intact, mirrored(intact)], cells, foam, 0.0, np.zeros(3),
                 cuts, deck, np.array([neutral_cg_x, 0.0, 680.0]))
    # Scale A0's rectangular model envelopes by ten for the common integration coordinates.
    ends = (-1000, -390, 310, 930)
    intact = tris(prism((-1000, 760, 212), (930, 1090, 807)))
    cells = [tris(prism((lo, 760, 212), (hi, 1090, 807))) for lo, hi in zip(ends, ends[1:])]
    inserts = [prism((lo + 20, 775, 227), (hi - 20, 970, 757)) for lo, hi in zip(ends, ends[1:])]
    foam = [tris(item) for item in inserts]
    mass = sum(q.Volume() for q in inserts) * 2 * 30e-9
    foam_xz = sum(q.Volume() * np.array(q.Center().toTuple()) for q in inserts) / sum(q.Volume() for q in inserts)
    foam_xz[1] = 0
    model = Craft("模型", .1, [intact, mirrored(intact)], cells, foam, mass, foam_xz,
                  ends, [(x, y, 807) for x in (ends[0], ends[-1]) for y in (-1090, 1090)],
                  np.array([-35., 0., 680.]))
    return full, model


def bag(side, rings=32):
    """Closed ellipsoid in normalized millimetres, common A0 bag dimensions."""
    def point(theta, phi):
        return [60 + 390 * math.cos(theta) * math.cos(phi),
                1312 * side + 120 * math.cos(theta) * math.sin(phi), 600 + 120 * math.sin(theta)]
    faces = []
    for j in range(rings):
        lo, hi = (math.pi * (k / rings - .5) for k in (j, j + 1))
        for i in range(2 * rings):
            u, v = (math.pi * k / rings for k in (i, i + 1))
            a,b,c,d = point(lo,u),point(lo,v),point(hi,v),point(hi,u)
            if j: faces.append((a,b,c))
            if j != rings - 1: faces.append((a,c,d))
    return np.array(faces)


def matrix(roll, trim):
    a, b = math.cos(roll), math.sin(roll)
    c, d = math.cos(trim), math.sin(trim)
    return np.array([[c, -d*b, d*a], [0, a, b], [-d, -c*b, c*a]])


def equilibrium(craft, tri, mass, cg, label):
    def residual(u):
        roll, trim, h = u
        r = matrix(roll, trim)
        vol, buoyancy = integrate(tri @ r.T, h)
        g = r @ cg
        return [(vol - mass) / mass, (buoyancy[0] - g[0]) / 900, (buoyancy[1] - g[1]) / 900]
    sol = least_squares(residual, [0, 0, 640], bounds=([-.52, -.45, 140], [.52, .45, 970]),
                        gtol=5e-9, xtol=1e-9, ftol=1e-9)
    roll, trim, h = sol.x
    err = max(abs(x) for x in residual(sol.x))
    s = craft.scale
    row = {"branch": craft.name, "case": label, "mass_kg": round(mass*s**3,6),
           "cg_x_mm": round(cg[0]*s,4), "cg_y_mm": round(cg[1]*s,4), "cg_z_mm":round(cg[2]*s,4),
           "converged": bool(err < 2e-5), "res_max": round(err,9)}
    if row["converged"]:
        r = matrix(roll,trim)
        def head(p):
            return (h - (r @ p)[2])*s
        # Head over component reference points; largest side for mirrored components. kPa = mm * 0.00981.
        sites = {"axle": [(x, y, 155) for x in (-282,664) for y in (-545,545)],
                 "battery_gland": [(-146,216,190),(-114,216,190)],
                 "receiver_bottom": [(983,-725,622),(983,-455,622)],
                 "battery_lid": [(x,y,252) for x in (-431,61) for y in (-224,224)]}
        if s < 1:
            sites["battery_lid"] = [(x,y,280) for x in (-440,60) for y in (-225,225)]
            sites["receiver_bottom"] = [(983,-730,617),(983,-450,617)]
            del sites["battery_gland"]  # Model has only a tray and harness concept; gland height is undecided.
        row.update({"water_z_at_world_origin_mm": round(h*s,3), "roll_deg":round(math.degrees(roll),4),
                    "trim_deg":round(math.degrees(trim),4), "min_ref_dry_mm":round(-max(head(p) for p in craft.deck_xyz),3)})
        for name, pts in sites.items():
            row[name+"_head_kPa"] = round(max(0,max(head(p) for p in pts))*.00981,5)
    return row


def cases_for(craft):
    rows=[]
    geom = np.concatenate(craft.intact)
    base = craft.cg
    def test(name, m, tri=geom, cg=None):
        row = equilibrium(craft, tri, m, base if cg is None else cg, name)
        rows.append(row)
        return row
    for m in (450,520,575):
        test("完好_气囊收拢",m)
    test("两轴偏载_70kg等效移350mm",520,cg=base + [70*350/520,70*350/520,0])
    for flag, sides in (("双侧充起",(-1,1)),("单侧充起",(1,))):
        test(flag,520,np.concatenate(craft.intact + [bag(side) for side in sides]))
    if craft.scale == .1:
        for shift in (20,25,30):
            test(f"37g电芯后移{shift}mm",520,cg=base + [37*shift*10/520,0,0])
    for i, loc in enumerate(("前","中","后")):
        flooded = [craft.intact[1]] + [t for j,t in enumerate(craft.cells) if i != j]
        improved = np.concatenate(flooded + [craft.foam[i]])
        for m in (520,575):
            if craft.scale == .1:
                test("单格"+loc+"进水_气囊收拢_无泡材",m,np.concatenate(flooded))
                with_mass = m + craft.foam_mass
                cg = (base*m + craft.foam_mass*craft.foam_cg) / with_mass
                test("单格"+loc+"进水_新增泡材计重",with_mass,improved,cg)
            else:
                test("单格"+loc+"进水_原储备泡材",m,improved)
                test("单格"+loc+"进水_已有泡材_双气囊",m,np.concatenate([improved,bag(-1),bag(1)]))
            if craft.scale == 1 and m == 520:
                for screen_mass in (530, 540, 550, 560):
                    test("水上质量筛查_原泡材_单格"+loc+"进水",screen_mass,improved)
    return rows


def model_iteration(craft):
    """Each candidate includes the added foam and the two replacement partition pairs."""
    results=[]
    for width in (200, 235, 270, 295):
        blocks3 = [prism((lo+10, 772, 224), (hi-10, 772+width, 782))
                   for lo, hi in zip(craft.ends, craft.ends[1:])]
        # Foam dimensions are in normalized mm. Full-scale equivalent kg is numerically model grams.
        foam_mass=2*sum(q.Volume() for q in blocks3)*30e-9
        bulkhead_mass=4*33*59.5*.8*1.2/1000
        extra=foam_mass+bulkhead_mass
        cx=sum(q.Volume()*q.Center().x for q in blocks3)/sum(q.Volume() for q in blocks3)
        extra_cg=(np.array([cx,0,503])*foam_mass+np.array([-40,0,509.5])*bulkhead_mass)/extra
        for payload in (520,575):
            # New partitions and foam are added conservatively even if baseline mass budget already included partitions.
            total=payload+extra
            cg=(payload*craft.cg+extra*extra_cg+np.array([37*30*10,0,0]))/total
            for idx,location in enumerate(("前","中","后")):
                tri=np.concatenate([craft.intact[1]]+[q for i,q in enumerate(craft.cells) if i!=idx]+[tris(blocks3[idx])])
                row=equilibrium(craft,tri,total,cg,f"迭代泡材宽{width/10:g}mm_后移30mm_单格{location}进水")
                row.update({"pre_change_mass_g":payload,"foam_width_mm":width/10,
                            "added_foam_g":round(foam_mass,4),"added_partitions_g":round(bulkhead_mass,4)})
                results.append(row)
                if width == 295:
                    cg25 = cg - np.array([37*5*10/total,0,0])
                    row25 = equilibrium(craft,tri,total,cg25,f"实施候选泡材宽29.5mm_后移25mm_单格{location}进水")
                    row25.update({"pre_change_mass_g":payload, "foam_width_mm":29.5,
                                  "added_foam_g":round(foam_mass,4), "added_partitions_g":round(bulkhead_mass,4)})
                    results.append(row25)
    return results


def run():
    full, small = hydrostatics()
    rows = cases_for(full) + cases_for(small) + model_iteration(small)
    for row in rows:
        print(row["branch"],row["case"],row["mass_kg"],row.get("min_ref_dry_mm"),flush=True)
    ref = next(q for q in rows if q["branch"]=="整机" and q["case"]=="完好_气囊收拢" and q["mass_kg"]==520)
    assert abs(ref["water_z_at_world_origin_mm"]-621.58) < 0.15
    ref_small = next(q for q in rows if q["branch"]=="模型" and q["case"]=="完好_气囊收拢" and q["mass_kg"]==.52)
    analytic = 21.2 + 520000/(193*33*2)
    assert abs(ref_small["water_z_at_world_origin_mm"]-analytic) < .001
    # Mesh convergence check at the A0 flat water plane.
    h=621.58
    bag_litres=[]
    for n in (16,32,64):
        vol=integrate(bag(1,n),h)[0]
        bag_litres.append([n,round(vol,5)])
    ref_fraction=(h-480)/240
    exact=4*math.pi/3*390*120**2/1e6*(3*ref_fraction**2-2*ref_fraction**3)
    assert abs(bag_litres[1][1]-exact)/exact < .005
    keys=list(dict.fromkeys(key for row in rows for key in row))
    with (HERE/"浮态工况.csv").open("w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows)
    info={"units":"CSV uses actual branch kg, mm, degrees and kPa. The model field case label 70kg represents 70g at 1:10.",
          "first_iteration_foam_volume_ml":round(small.foam_mass/30*1000,2),"first_iteration_foam_mass_g":round(small.foam_mass,3),
          "small_single_pontoon_full_kg":round(193*33*59.5/1e6,6),"small_intact_waterline_analytic_mm":round(analytic,4),
          "bag_half_submerged_mesh":[list(v) for v in bag_litres],"exact_bag_under_revm_plane_L":round(exact,5),
          "full_reference_head_kPa":ref,"pressure_compartment_delta_cooling_45to15_C_kPa":round(101.325*(1-288.15/318.15),3),
          "case_count":len(rows),"no_equilibrium":sum(not r['converged'] for r in rows)}
    (HERE/"数值复核.json").write_text(json.dumps(info,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    run()
