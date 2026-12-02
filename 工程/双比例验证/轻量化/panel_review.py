"""Evaluate A0 protective panels and export closed inner-pocket alternatives, dimensions in mm.

Run with numpy and manifold3d. Arguments: extracted A0 drawing package, output directory.
The coordinate origin of each replacement STL is exactly that of the corresponding A0 STL.
"""
import argparse
import csv
import json
from math import pi
from pathlib import Path

import numpy as np
from manifold3d import Manifold, Mesh64, Error

STL = np.dtype([("normal", "<3f"), ("tri", "<f4", (3, 3)), ("attribute", "<u2")])
FULL = "F_1to1"
MODEL = "M_1to10"
PARTS = {
    FULL: ["F01-312-2", "F01-342-2", "F01-412-2", "F01-442-2"],
    MODEL: ["M01-2L", "M01-2R"],
}
DENSITY = 1.20e-3  # assumed solid polymer density in g/mm3
# A1 aggressively thins the selected underside. A2 makes smaller, shallower pockets.
PARAMETERS = {
    FULL: {"A1": (1.55, 38., 37., 4., 3.), "A2": (1.95, 38., 37., 7., 4.)},
    MODEL: {"A1": (0.8, 15., 15., 2., 1.5), "A2": (1.05, 15., 15., 3., 1.5)},
}
MATERIAL = (1800., 0.35)  # assumed effective printed in-plane modulus MPa and Poisson ratio


def read_stl(path):
    raw = path.read_bytes()
    count = int.from_bytes(raw[80:84], "little")
    assert len(raw) == 84 + count * STL.itemsize
    return np.frombuffer(raw, STL, offset=84)["tri"].astype(float)


def closed_solid(tri):
    pts, faces = np.unique(tri.reshape(-1, 3), axis=0, return_inverse=True)
    faces = faces.reshape(-1, 3)
    edges = np.concatenate((faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]))
    unique, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    assert np.all(count == 2) and len(np.unique(edges, axis=0)) == len(unique) * 2
    s = Manifold(Mesh64(pts, faces.astype(np.uint64)))
    assert s.status() == Error.NoError and s.volume() > 0
    assert len(s.decompose()) == 1
    return s


def write_stl(path, solid):
    mesh = solid.to_mesh64()
    tri = np.array(mesh.vert_properties[:, :3][mesh.tri_verts], dtype=np.float32)
    normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    lengths = np.linalg.norm(normals, axis=1)
    assert np.all(lengths > 1e-10)
    records = np.zeros(len(tri), STL)
    records["tri"] = tri
    records["normal"] = normals / lengths[:, None]
    path.write_bytes(b"Yexun A2 inner pocket; same local origin as A0".ljust(80, b" ") +
                     len(tri).to_bytes(4, "little") + records.tobytes())


class Heights:
    def __init__(self, tri):
        self.root = tri[:, 0]
        self.d1, self.d2 = tri[:, 1] - self.root, tri[:, 2] - self.root
        self.det = self.d1[:, 0] * self.d2[:, 1] - self.d2[:, 0] * self.d1[:, 1]
        self.valid = abs(self.det) > 1e-9
        self.den = np.where(self.valid, self.det, 1)

    def __call__(self, x, y):
        dx, dy = x - self.root[:, 0], y - self.root[:, 1]
        u = (dx * self.d2[:, 1] - dy * self.d2[:, 0]) / self.den
        v = (dy * self.d1[:, 0] - dx * self.d1[:, 1]) / self.den
        hit = self.valid & (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1.0000001)
        z = self.root[hit, 2] + u[hit] * self.d1[hit, 2] + v[hit] * self.d2[hit, 2]
        if not len(z):
            return None
        return np.array([min(z), max(z)])


def bounds(part, variant):
    if variant == MODEL:
        # Geometrically flat roof; retain centre seam, large canopy slopes and original outer rails.
        y = (8., 84.) if part.endswith("L") else (-84., -8.)
        return (-34., 57., *y)
    # Preserve the existing X550 longitudinal mounting region, deck covers and service eyes.
    x = (-226., 183.) if part.startswith(("F01-31", "F01-34")) else (230., 477.)
    y = (706., 802.) if part.startswith(("F01-34", "F01-44")) else (-802., -706.)
    return (*x, *y)


def cells(limits, params):
    x0, x1, y0, y1 = limits
    _, px, py, web, radius = params
    rows = []
    for x in np.arange(x0 + px / 2, x1 - px / 2 + 1e-5, px):
        for y in np.arange(y0 + py / 2, y1 - py / 2 + 1e-5, py):
            rows.append((x, y, (px - web)/2, (py - web)/2, radius))
    return rows


def rounded_outline(cell):
    x, y, hx, hy, rad = cell
    result = []
    for deg, (sx, sy) in zip((0, 90, 180, 270), ((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for theta in np.radians(np.linspace(deg, deg + 90, 6)):
            result.append((x + sx*(hx-rad) + rad*np.cos(theta),
                           y + sy*(hy-rad) + rad*np.sin(theta)))
    return result


def pocket(solid, height, origin, params, boxes):
    recesses = []
    probes = []
    for box in boxes:
        x, y, hx, hy, _ = box
        outline = rounded_outline(box)
        xyz = []
        for a, b in outline:
            h = height(a-origin[0], b-origin[1])
            assert h is not None and h[1] - h[0] >= params[0] - .025
            z = h[1] - params[0]
            xyz.extend([(a-origin[0], b-origin[1], z),
                        (a-origin[0], b-origin[1], z-5.)])
        for ax, ay in [(0., 0.), (.75, .75), (.75, -.75), (-.75, .75), (-.75, -.75)]:
            probes.append((x + ax*hx-origin[0], y + ay*hy-origin[1]))
        recesses.append(Manifold.hull_points(np.asarray(xyz)))
    cut = Manifold.compose(recesses)
    candidate = solid - cut
    assert candidate.status() == Error.NoError and candidate.volume() < solid.volume()
    # Read thickness again on the surface of the actual Boolean result.
    m = candidate.to_mesh64()
    candidate_height = Heights(m.vert_properties[m.tri_verts][:, :, :3])
    min_wall = min(float(np.diff(candidate_height(x,y))[0]) for x,y in probes)
    assert min_wall >= params[0]-.055
    return candidate, min_wall


def ritz_plate(lim, boxes, t0, tfloor, q, modes):
    """Simply supported rectangular witness plate, Kirchhoff-Love elastic Ritz solution."""
    x0,x1,y0,y1 = lim
    lx,ly = x1-x0,y1-y0
    nx,ny = 160,100
    xx,yy = np.meshgrid((np.arange(nx)+.5)*lx/nx,(np.arange(ny)+.5)*ly/ny)
    x,y=xx.ravel(),yy.ravel()
    thickness=np.full(len(x),t0)
    for cx,cy,hx,hy,r in boxes:
        ax=np.maximum(np.abs(x+x0-cx)-(hx-r),0)
        ay=np.maximum(np.abs(y+y0-cy)-(hy-r),0)
        inside=(ax**2+ay**2<=r*r)
        thickness[inside]=tfloor
    E,nu=MATERIAL
    kx,ky=np.meshgrid(np.arange(1,modes+1)*pi/lx,np.arange(1,modes+1)*pi/ly)
    kx,ky=kx.ravel()[:,None],ky.ravel()[:,None]
    shape=np.sin(kx*x)*np.sin(ky*y)
    cx,cy=-kx*kx*shape,-ky*ky*shape
    cxy=kx*ky*np.cos(kx*x)*np.cos(ky*y)
    rigidity=E*thickness**3/(12*(1-nu**2))
    K=(cx*rigidity)@cx.T+(cy*rigidity)@cy.T+2*(1-nu)*(cxy*rigidity)@cxy.T
    coupled=(cx*rigidity)@cy.T
    K+=nu*(coupled+coupled.T)
    coeff=np.linalg.solve(K,q*np.sum(shape,axis=1))
    w=coeff@shape
    sigscale=E*thickness/(2*(1-nu*nu))
    sigx=sigscale*(coeff@(cx+nu*cy))
    sigy=sigscale*(coeff@(cy+nu*cx))
    shear=sigscale*(1-nu)*(coeff@cxy)
    vm=np.sqrt(sigx**2-sigx*sigy+sigy**2+3*shear**2)
    return {"最大挠度_mm":round(float(abs(w).max()),5),
            "面内等效弯曲应力峰值_MPa":round(float(vm.max()),5)}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("a0",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    output=args.output
    output.mkdir(exist_ok=True,parents=True)
    geometry=json.loads((args.a0/"geometry.json").read_text())
    summary={}
    manifest=[]
    for variant in (FULL,MODEL):
        rows={r["part"]:r for r in geometry[variant]["打印件"]}
        count=len(rows)
        base_mass=0
        for part in rows:
            solid=closed_solid(read_stl(args.a0/variant/"STL_mm"/(part+".stl")))
            base_mass+=solid.volume()*DENSITY
        data={}
        for stage in ("A1","A2"):
            stage_data=[]
            params=PARAMETERS[variant][stage]
            for part in PARTS[variant]:
                org=np.array(rows[part]["origin_mm"])
                tri=read_stl(args.a0/variant/"STL_mm"/(part+".stl"))
                original=closed_solid(tri)
                lim=bounds(part,variant)
                boxes=cells(lim,params)
                if variant == MODEL:
                    # Reserve the full 14 x 14 mm deck landing around X55 / |Y|74.
                    boxes=[cell for cell in boxes if (abs(cell[0]-55) >= cell[2]+7 or
                                                       abs(abs(cell[1])-74) >= cell[3]+7)]
                candidate,wall=pocket(original,Heights(tri),org,params,boxes)
                delta=(original.volume()-candidate.volume())*DENSITY
                stage_data.append({"面板":part,"盲腔数":len(boxes),"原重_g":round(original.volume()*DENSITY,3),
                                   "候选重_g":round(candidate.volume()*DENSITY,3),"减重_g":round(delta,3),"抽测最小竖向厚度_mm":round(wall,3)})
                if stage=="A2":
                    directory=output/variant
                    directory.mkdir(exist_ok=True)
                    path=directory/(part+".stl")
                    write_stl(path,candidate)
                    reopened=closed_solid(read_stl(path))
                    assert abs(reopened.volume()/candidate.volume()-1)<1e-5
                    manifest.append([variant,part,*org,len(boxes),params[0],round(delta,3)])
            # Uniform reference and both pockets are checked on a sample of the patterned region.
            characteristic=(152.,74.) if variant==FULL else (60.,60.)
            t0=2.2 if variant==FULL else 1.2
            q=.00010 if variant==FULL else .00005
            lim=(0.,characteristic[0],0.,characteristic[1])
            basis={}
            for modes in (5,9,13):
                basis[str(modes)]={
                    "A0":ritz_plate(lim,[],t0,t0,q,modes),
                    stage:ritz_plate(lim,cells(lim,params),t0,params[0],q,modes),
                }
            data[stage]={"面板":stage_data,"合计减重_g":round(sum(r["减重_g"] for r in stage_data),3),
                         "试片长宽_mm":characteristic,"试片压力_Pa":round(q*1e6),
                         "模态数每方向":basis}
        summary[variant]={"读回原始STL数":count,"A0整套外罩质量_g":round(base_mass,3),
                          "同密度材料费用假设_元每kg":[60,110],"迭代":data}
    (output/"轻量化数据.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    with (output/"替换件坐标.csv").open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.writer(f)
        writer.writerow(["比例","对应A0零件","装配X_mm","装配Y_mm","装配Z_mm","盲腔数","名义竖向留壁_mm","单件减重_g"])
        writer.writerows(manifest)


if __name__=="__main__":
    main()
