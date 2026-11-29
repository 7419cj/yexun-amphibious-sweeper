"""Measure actual through-slots and their short external line of sight (no CFD).

blender -b 叶巡_多地表清扫总装.blend --python-exit-code 1 -P check_water_screen_openings.py
"""

import bpy, json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from collections import Counter

src = Path(bpy.data.filepath)
assert src.name == "叶巡_多地表清扫总装.blend"
scene = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get()
parts = [
    o
    for o in scene.objects
    if o.type in ("MESH", "CURVE") and not o.hide_render and not o.name.startswith("STAGE ")
]


def bbox(points):
    return [(min(p[k] for p in points), max(p[k] for p in points)) for k in range(3)]


bounds = {}
for o in parts:
    e = o.evaluated_get(dg)
    bounds[o.name] = bbox([e.matrix_world @ Vector(v) for v in e.bound_box])
cache = {}


def tree(o):
    if o.name not in cache:
        e = o.evaluated_get(dg)
        m = e.to_mesh()
        try:
            cache[o.name] = BVHTree.FromPolygons(
                [e.matrix_world @ v.co for v in m.vertices], [tuple(p.vertices) for p in m.polygons]
            )
        finally:
            e.to_mesh_clear()
    return cache[o.name]


def mm(x):
    return round(x * 1000, 3)


def inspect(name, axis, sign, along):
    screen = scene.objects[name]
    box = bounds[name]
    normal = Vector((0.0, 0.0, 0.0))
    normal[axis] = sign
    t = tree(screen)
    start = box[axis][0] - 0.00015 if sign == 1 else box[axis][1] + 0.00015
    end = box[axis][1] + 0.00015 if sign == 1 else box[axis][0] - 0.00015
    depth = abs(end - start)

    def origin(x, l):
        o = Vector((0.0, 0.0, 0.0))
        o.x = x
        o[axis] = start
        o[along] = l
        return o

    def free(x, l):
        return t.ray_cast(origin(x, l), normal, depth)[0] is None

    def boundary(test, a, b):
        first = test(a)
        assert first != test(b)
        for _ in range(20):
            mid = (a + b) * 0.5
            if test(mid) == first:
                a = mid
            else:
                b = mid
        return (a + b) * 0.5

    # The screen's tangential centre line cannot intersect the off-line fixing holes.
    # Detect alternating metal and openings without assuming pitch or slot count.
    middle = sum(box[along]) / 2
    left, right = box[0]

    def open_intervals(test):
        x = left + 0.00022
        step = 0.00025
        prev = x
        flag = test(x)
        assert not flag
        spans = []
        while x < right - 0.00022:
            state = test(x)
            if state != flag:
                edge = boundary(test, prev, x)
                if state:
                    opening = edge
                else:
                    spans.append((opening, edge))
            prev = x
            flag = state
            x = min(x + step, right)
        assert spans and not flag
        return spans

    spans = open_intervals(lambda xx: free(xx, middle))
    # Exterior investigation intentionally stops 25 mm past the far screen face,
    # so that its result cannot be interpreted as long-range hydraulic connectivity.
    course = depth + 0.025
    testbox = list(box)
    testbox[axis] = (min(start, end + sign * 0.025), max(start, end + sign * 0.025))
    candidates = []
    for o in parts:
        if o == screen:
            continue
        b = bounds[o.name]
        if all(a0 <= b1 + 1e-7 and b0 <= a1 + 1e-7 for (a0, a1), (b0, b1) in zip(testbox, b)):
            candidates.append((o.name, b, tree(o)))
    table = []
    evidence = Counter()
    total = open_count = clear_whole = 0
    area = 0.0
    for index, (lo, hi) in enumerate(spans, 1):
        xc = (lo + hi) / 2
        check = lambda l: free(xc, l)
        lmin, lmax = box[along]
        a = boundary(check, lmin + 0.00022, middle)
        b = boundary(check, middle, lmax - 0.00022)
        w = hi - lo
        ln = b - a
        area += w * ln
        checks = clear = 0
        obstruct = Counter()
        for i in range(5):
            xx = lo + w * (0.1 + i * 0.2)
            for j in range(35):
                le = a + ln * (j + 0.5) / 35
                o = origin(xx, le)
                assert free(xx, le)
                nearest = None
                for key, bb, geom in candidates:
                    if not (
                        bb[0][0] - 1e-7 <= xx <= bb[0][1] + 1e-7
                        and bb[along][0] - 1e-7 <= le <= bb[along][1] + 1e-7
                    ):
                        continue
                    hit = geom.ray_cast(o, normal, course)
                    if hit[0] is not None and (nearest is None or hit[3] < nearest[0]):
                        nearest = (hit[3], key)
                checks += 1
                if nearest is None:
                    clear += 1
                else:
                    obstruct[nearest[1]] += 1
        evidence.update(obstruct)
        total += checks
        open_count += clear
        clear_whole += int(clear == checks)
        table.append(
            {
                "槽": index,
                "中心X_mm": mm(xc),
                "净宽_mm": mm(w),
                "净长_mm": mm(ln),
                "短程无遮挡/175点": clear,
                "短程首遮挡": dict(obstruct),
            }
        )
    additional = {}
    if axis == 1:
        bin_mesh = tree(scene.objects["bin"])
        at_mid = lambda xx: bin_mesh.ray_cast(origin(xx, middle), normal, course)
        windows = open_intervals(lambda xx: at_mid(xx)[0] is None)
        solid = at_mid(left + 0.00022)
        assert solid[0] is not None
        wall_gap = (solid[0][axis] - box[axis][1]) * sign
        additional = {
            "筛板中高截线_原仓壁出水窗X边界_mm": [[mm(lo), mm(hi)] for lo, hi in windows],
            "中高处筛外表面至此处仓壁内表面的间隔_mm": mm(wall_gap),
        }
    return {
        "网格": name,
        **additional,
        "测量面法向": ("正Y" if sign > 0 else "负Z"),
        "筛板实体厚度_mm": mm(depth - 0.0003),
        "贯通长槽数": len(table),
        "狭缝宽度范围_mm": [min(x["净宽_mm"] for x in table), max(x["净宽_mm"] for x in table)],
        "狭缝长度范围_mm": [min(x["净长_mm"] for x in table), max(x["净长_mm"] for x in table)],
        "狭缝几何总面积_网格估算至10mm2": round(area * 1e6, -1),
        "仅筛板逐点通孔": total,
        "装配后短程无遮挡点数": open_count,
        "短程样点全无遮挡槽数": clear_whole,
        "短程部分样点受遮挡槽数": sum(0 < r["短程无遮挡/175点"] < 175 for r in table),
        "短程全部样点受遮挡槽数": sum(r["短程无遮挡/175点"] == 0 for r in table),
        "短程首遮挡计数": dict(evidence),
        "逐槽": table,
    }


out = {
    "总装": src.name,
    "侧筛": inspect("gill_screen_5mm", 1, 1, 2),
    "底筛": inspect("washthrough_floor_screen", 2, -1, 1),
    "计算方法": "沿实际网格法向穿过整块筛板。在板切向中线上逐段探测金属到孔隙的边界，二分细化后逐槽测宽、测长，并在各槽内按 5×35 点验证贯通。侧筛沿 +Y、底筛沿 −Z；螺栓孔不计入长槽。独立检验已安装总装，从内表面前 0.15 mm 延伸至外表面后约 25 mm，记录每点沿法向的第一障碍物。",
    "验证范围": "结果为当前未堵塞名义网格的板面几何。短程直线受阻时，水仍可能经侧隙绕流；射线畅通也不足以证明水量。没有用几何面积推算有效过水面积、流速、收集率或排水能力。湿叶糊筛、浮态水位与压差需试验。",
}
for k in ("侧筛", "底筛"):
    v = out[k]
    assert min(v["狭缝宽度范围_mm"]) > 4.98 and max(v["狭缝宽度范围_mm"]) < 5.02
    print(k, {n: x for n, x in v.items() if n != "逐槽"}, flush=True)
Path(__file__).with_name("集叶仓双筛贯通与短程遮挡复核.json").write_text(
    json.dumps(out, indent=2, ensure_ascii=False) + "\n"
)
