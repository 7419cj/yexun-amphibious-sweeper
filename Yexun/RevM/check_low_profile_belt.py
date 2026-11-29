"""Compare original and interchangeable belts over a complete revolution.

    blender -b 叶巡_多地表清扫总装.blend -P check_low_profile_belt.py [-- /tmp/result.json]
The inspection never saves or overwrites a .blend. All dimensions below are mm.
"""

import bpy
import bmesh
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from low_profile_belt import (
    BASE,
    RIB,
    HEIGHT,
    ROOT_WIDTH,
    TOP_WIDTH,
    HEEL_RADIUS,
    CROWN_RADIUS,
    END_RUN,
    frame,
    install,
    objects,
    restore,
)

scene = bpy.context.scene
scene.frame_set(1)
tail, head, tangent, normal, base_radius = frame(scene)
length = (head - tail).length
axes = np.array([tangent, (0, 1, 0), normal], dtype=float).T
origin = np.array(tail)


def local(points):
    return (np.asarray(points) * 1000 - origin) @ axes


def part_mesh(obj):
    geo = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = geo.data
    p = np.empty(3 * len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get("co", p)
    M = np.array(geo.matrix_world)
    world = p.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3]
    mesh.calc_loop_triangles()
    faces = np.empty(3 * len(mesh.loop_triangles), np.int32)
    mesh.loop_triangles.foreach_get("vertices", faces)
    return local(world), faces.reshape(-1, 3)


def radial(u, n):
    return math.hypot(max(0, -u, u - length), n)


def point_line(x, z, A, B):
    du = B[0] - A[0]
    dn = B[1] - A[1]
    l = du * du + dn * dn
    q = max(0, min(1, ((x - A[0]) * du + (z - A[1]) * dn) / l)) if l else 0
    return math.hypot(x - A[0] - q * du, z - A[1] - q * dn)


def inside(q, pts):
    orient = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        orient.append((b[0] - a[0]) * (q[1] - a[1]) - (b[1] - a[1]) * (q[0] - a[0]))
    # An edge-on triangular face projects to a line, not an infinite inside region.
    return (max(orient) > 1e-7 and min(orient) >= -1e-7) or (
        min(orient) < -1e-7 and max(orient) <= 1e-7
    )


def radius_interval(poly):
    pts = [(q[0], q[2]) for q in poly]
    radial_values = [radial(*p) for p in pts]
    lo, hi = min(radial_values), max(radial_values)
    if inside((0, 0), pts) or inside((length, 0), pts):
        return 0, hi
    for a, b in zip(pts, pts[1:] + pts[:1]):
        if a[1] * b[1] <= 0 and abs(a[1] - b[1]) > 1e-10:
            v = a[0] + (b[0] - a[0]) * a[1] / (a[1] - b[1])
            if 0 <= v <= length:
                return 0, hi
        lo = min(lo, point_line(0, 0, a, b), point_line(length, 0, a, b))
    return lo, hi


def clip_side(poly, y, sign):
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        da = (a[1] - y) * sign
        db = (b[1] - y) * sign
        if da >= 0:
            out.append(a)
        if da * db < 0:
            out.append(a + (b - a) * (da / (da - db)))
    return out


def bounds(points):
    lo = points.min(axis=0)
    hi = points.max(axis=0)
    u = max(-hi[0], lo[0] - length, 0)
    n = max(-hi[2], lo[2], 0)
    near = math.hypot(u, n)
    far = max(radial(a, b) for a in (lo[0], hi[0]) for b in (lo[2], hi[2]))
    return near, far, lo[1], hi[1]


def separation(a, b, c, d):
    return max(0, c - b, a - d)


def shape_band(objects_, label):
    sections = []
    ymax = -math.inf
    ymin = math.inf
    for o in objects_:
        p, _ = part_mesh(o)
        u = (min(p[:, 0]) + max(p[:, 0])) * 0.5
        ymin = min(ymin, min(p[:, 1]))
        ymax = max(ymax, max(p[:, 1]))
        sections.extend((x - u, z) for x, _, z in p)
    return {
        "id": label,
        "r0": min(z for _, z in sections),
        "r1": max(math.hypot(x, z) for x, z in sections),
        "y0": ymin,
        "y1": ymax,
        "crest": max(z for _, z in sections) - base_radius,
    }


def test_band(band, meshes, threshold=18):
    r0, r1, y0, y1 = (band[k] for k in ("r0", "r1", "y0", "y1"))
    result = {}
    suspects = {}
    for name, (points, triangles) in meshes.items():
        near, far, ya, yb = bounds(points)
        if math.hypot(separation(near, far, r0, r1), separation(ya, yb, y0, y1)) > threshold:
            continue
        limit = math.inf
        overlaps = 0
        for tri in points[triangles]:
            near, far, ya, yb = bounds(tri)
            lower = math.hypot(separation(near, far, r0, r1), separation(ya, yb, y0, y1))
            if lower > min(threshold, limit) + 0.00001:
                continue
            points3 = list(tri)
            near, far = radius_interval(points3)
            lower = math.hypot(separation(near, far, r0, r1), separation(ya, yb, y0, y1))
            limit = min(limit, lower)
            if lower > 1e-5:
                continue
            p = clip_side(points3, y0, 1)
            if p:
                p = clip_side(p, y1, -1)
            if len(p) >= 2:
                near, far = radius_interval(p)
                if r0 - 1e-5 <= far and near <= r1 + 1e-5:
                    overlaps += 1
        if limit <= threshold:
            result[name] = round(limit, 3)
        if overlaps:
            suspects[name] = overlaps
    return suspects, dict(sorted(result.items(), key=lambda kv: kv[1]))


def mesh_y(band):
    return [round(band["y0"], 4), round(band["y1"], 4)]


def verify_rib_shapes(parts):
    counts = []
    for part in parts:
        bm = bmesh.new()
        try:
            bm.from_mesh(part.data)
            counts.append(
                {
                    "非零面积": all(f.calc_area() > 0 for f in bm.faces),
                    "闭合且双面邻接": all(edge.is_manifold for edge in bm.edges),
                    "有向容积_mm3": round(bm.calc_volume(signed=True) * 1.0e9, 2),
                }
            )
        finally:
            bm.free()
    return {
        "检查件数": len(counts),
        "全部面非零面积": all(q["非零面积"] for q in counts),
        "全部边双面邻接": all(q["闭合且双面邻接"] for q in counts),
        "全部法向朝外": all(q["有向容积_mm3"] > 0 for q in counts),
        "单筋有向容积范围_mm3": [
            min(q["有向容积_mm3"] for q in counts),
            max(q["有向容积_mm3"] for q in counts),
        ],
    }


def end_stations(parts):
    # Measure both end tapers directly in the installed 17 rib meshes.
    sample_dist = (0, 0.6, 6.84, 12)
    table = {}
    for d in sample_dist:
        heights = []
        actual_insets = []
        for obj in parts:
            p, _ = part_mesh(obj)
            for sign in (-1, 1):
                end = max(p[:, 1] * sign)
                inset = end - p[:, 1] * sign
                nearest = np.argmin(abs(inset - d))
                station = inset[nearest]
                row = p[np.abs(inset - station) < 0.0001]
                actual_insets.append(station)
                heights.append(float(row[:, 2].max() - base_radius))
        table[str(d)] = {
            "实际测站_mm": round(float(np.mean(actual_insets)), 3),
            "17筋左右截面最高点_mm": [round(min(heights), 4), round(max(heights), 4)],
        }
    return table


def witness(rib, targets):
    """Move one real rib around the full loop. Equivalent stations differ only in initial phase."""
    if not targets:
        return {}
    p, tri = rib
    x = p[:, 0] - (min(p[:, 0]) + max(p[:, 0])) * 0.5
    z = p[:, 2]
    fixed = {
        k: BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)
        for k, (v, f) in targets.items()
    }
    first = {}
    poses = []
    for u in np.linspace(0, length, math.ceil(length / 2) + 1):
        poses.append(("工作直段", round(u, 2), "mm", u, 0, 1, 0, 0, 1))
    for degrees in range(181):
        a = math.radians(degrees)
        c = math.cos(a)
        sn = math.sin(a)
        poses.append(("驱动鼓圆弧", degrees, "deg", length, 0, c, -sn, sn, c))
    for u in np.linspace(length, 0, math.ceil(length / 2) + 1):
        poses.append(("返程直段", round(u, 2), "mm", u, 0, -1, 0, 0, -1))
    for degrees in range(180, -1, -1):
        a = math.radians(degrees)
        c = math.cos(a)
        sn = math.sin(a)
        poses.append(("从动鼓圆弧", degrees, "deg", 0, 0, c, sn, -sn, c))
    for segment, value, unit, u0, n0, tu, tn, nu, nn in poses:
        verts = np.column_stack((u0 + x * tu + z * nu, p[:, 1], n0 + x * tn + z * nn))
        rib_tree = BVHTree.FromPolygons(verts.tolist(), tri.tolist(), all_triangles=True)
        for name in fixed.keys() - first.keys():
            pairs = rib_tree.overlap(fixed[name])
            if pairs:
                first[name] = {
                    "部位": segment,
                    "相位数值": value,
                    "单位": unit,
                    "相交三角面对": len(pairs),
                }
        if len(first) == len(fixed):
            break
    return first


def original_signature(parts):
    hashes = []
    for part in parts:
        mesh = part.data
        verts = np.empty(3 * len(mesh.vertices), np.float32)
        mesh.vertices.foreach_get("co", verts)
        inds = np.empty(len(mesh.loops), dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", inds)
        signature = hashlib.sha256(verts.tobytes() + inds.tobytes()).hexdigest()
        hashes.append((mesh.name, signature, tuple(mat.name if mat else "" for mat in mesh.materials)))
    return hashes


was_low = all(o.get("M04_低筋整带") for o in objects(scene))
restore(scene)
original = original_signature(objects(scene))
old = shape_band(objects(scene)[1:], "原高挡条")
old_mesh = part_mesh(objects(scene)[1])
install(scene)
new = shape_band(objects(scene)[1:], "可选共硫化低筋")
new_mesh = part_mesh(objects(scene)[1])
solid_check = verify_rib_shapes(objects(scene)[1:])
terminal = end_stations(objects(scene)[1:])
shared_mat = len({o.data.materials[0].name for o in objects(scene)}) == 1
brush = scene.objects["pickup_drum"]
bp, bf = part_mesh(brush)
u0, n0 = (bp[:, k].min() * 0.5 + bp[:, k].max() * 0.5 for k in (0, 2))
brush_radius = 0.0
n_strips = 0
files = {}
for o in scene.objects:
    if o.type != "MESH" or o.hide_render or o.name.startswith(RIB) or o.name == BASE:
        continue
    p, f = part_mesh(o)
    if o.name.startswith("roller_strip_"):
        brush_radius = max(brush_radius, max(np.hypot(p[:, 0] - u0, p[:, 2] - n0)))
        n_strips += 1
    if len(p) > 0 and len(f) > 0:
        near, far, ya, yb = bounds(p)
        if (
            math.hypot(
                separation(near, far, min(old["r0"], new["r0"]), max(old["r1"], new["r1"])),
                separation(ya, yb, new["y0"], new["y1"]),
            )
            <= 18.0001
        ):
            files[o.name] = (p, f)
brush_distance = radial(u0, n0)


def tension_to_brush(s, band):
    # A positive setting moves the tail towards the head. The other axis stays fixed.
    dist = math.hypot(max(0, s - u0, u0 - length), n0)
    return round(dist - brush_radius - band["r1"], 5)


rear = {name: part_mesh(scene.objects[name]) for name in ("bin", "bin_rim", "bin_vacuum_fixed_roof")}
results = []
for band in (old, new):
    other = {k: v for k, v in files.items() if not k.startswith("roller_strip_")}
    suspects, nearby = test_band(band, other)
    hits = witness(old_mesh if band is old else new_mesh, {k: other[k] for k in suspects})
    _, bin_bounds = test_band(band, rear, threshold=150)
    guide_clearance = {name: value for name, value in nearby.items() if name.startswith("Pickup.Shoe.")}
    unresolved = sorted(set(suspects) - set(hits))
    checks = {
        "增设承接弧板_尾鼓上导罩_头鼓剥料舌_18mm内连续相位保守下界_mm": guide_clearance,
        "包围候选但实际采样未证实相交_需独立复核": unresolved,
        "包围环连续相位候选_固定零件面数": suspects,
        "18mm邻近_独立坐标保守下界_mm": nearby,
        "后端料仓三件连续相位保守间隙下界_mm": bin_bounds,
        "实际运动网格相交见证_BVH": hits,
    }
    checks.update(
        {
            "配置": band["id"],
            "原位最大筋高_mm": round(band["crest"], 4),
            "跨宽Y_mm": mesh_y(band),
            "连续扫掠包围环内外半径_mm": [round(band["r0"], 5), round(band["r1"], 5)],
            "张紧槽位置至主刷全相位保守净空_mm": {
                str(s): tension_to_brush(s, band) for s in (-5, 0, 5)
            },
            "含任意两者相位的主刷条连续间隙保守下界_mm": round(
                brush_distance - brush_radius - band["r1"], 5
            ),
        }
    )
    print(
        "PHASE_CHECK",
        band["id"],
        checks["含任意两者相位的主刷条连续间隙保守下界_mm"],
        checks["包围环连续相位候选_固定零件面数"],
        flush=True,
    )
    results.append(checks)
restore(scene)
roundtrip = original == original_signature(objects(scene))
if was_low:
    install(scene)
source = Path(bpy.data.filepath)
report = {
    "输入模型": source.name,
    "输入SHA256": hashlib.sha256(source.read_bytes()).hexdigest(),
    "量纲": "mm",
    "源模型带面半径": round(base_radius, 5),
    "两鼓轴距": round(length, 4),
    "横筋数量": 17,
    "主刷轴至两鼓轴心连线段的最短距离": round(brush_distance, 5),
    "刷条网格回转半径": round(brush_radius, 5),
    "新低筋截面假设_mm": {
        "筋高": HEIGHT,
        "根部切点宽": ROOT_WIDTH,
        "顶部切点宽": TOP_WIDTH,
        "根部圆角": HEEL_RADIUS,
        "冠部圆角": CROWN_RADIUS,
        "每侧渐薄长度": END_RUN,
    },
    "低筋端部真实截面测量": terminal,
    "胶带与17横筋共用一份PBR材质": shared_mat,
    "张紧行程敏感性": "尾鼓沿长槽中心线前后移动5 mm，槽规格来自paved_belt.py的假设。负数向主刷、正数向驱动鼓；只比较刷条和横筋刚体包络，不求橡胶受力变形或作为推荐工作位置。",
    "真实刷条数": n_strips,
    "低筋网格拓扑": solid_check,
    "还原后18件原网格名与几何SHA256及材质相同": roundtrip,
    "候选总装网格": len(files),
    "比较基准": "对同一份输入总装仅切换输送带。源高挡条与增设导罩、托板、剥料舌的相交属于互换兼容性比较；源总装尚未安装这些新增件时，不会产生相应配对。",
    "配置对照": results,
    "实网格交叉检索": "仅对包围环命中的固定件，逐实际筋姿态与固定件做三角面BVH相交。直段间隔≤2 mm，半圆间隔1°；检出的第一处相交即为事实见证。全相位无干涉结论来自连续包围而非采样。",
    "方法": "将17条实际三维筋网格相对带面切点投影。整个带周上，直段及两半圆通过的材料必落在由筋截面最小法向半径和最大角点半径包围的胶囊形环带；环带沿真实筋宽拉伸。它覆盖连续相位，尤其包括返程。对近邻装配的求值三角面逐一裁剪至筋宽并求到双鼓连线段的距离区间。包围环与结构面分离即可排除该面所有相位的干涉；进入包围环的面须再看真实接触。两个转件用刷条实际最大半径同时覆盖全部相对转角。",
    "验证范围": "名义配置筛查当前场景中允许渲染的网格和源模型12条刷条，固定件保持装配位置。另列出的张紧槽极限只复核横筋和主刷条；不含带挠曲、刷丝变形、跑偏、拆装状态或输送物。邻近距离为保守下界。包围候选数与实际穿透计数不同。",
}
out = (
    Path(sys.argv[sys.argv.index("--") + 1])
    if "--" in sys.argv
    else ROOT / "低筋带全周刚体间隙复核.json"
)
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
