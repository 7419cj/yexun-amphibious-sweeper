"""Check both installed brush-retaining joints and their complete service translation paths.

blender -b 叶巡_多地表清扫总装.blend --python-exit-code 1 -P check_side_release.py
A cutaway or exploded photograph is never used as the source of clearances.
"""

from math import cos, sin, pi, hypot
from pathlib import Path
import json
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

SCENE = bpy.context.scene
DG = bpy.context.evaluated_depsgraph_get()
assert Path(bpy.data.filepath).name == "叶巡_多地表清扫总装.blend"
PARTS = {
    o.name: o
    for o in SCENE.objects
    if o.type in ("MESH", "CURVE") and not o.hide_render and not o.name.startswith("STAGE ")
}
ZERO = Vector((0, 0, 0))
LIFT = 0.200
DOWN = 0.095
OUT = 0.95


def bounds(points):
    return tuple((min(p[i] for p in points), max(p[i] for p in points)) for i in range(3))


def overlap(a, b):
    return all(min(amax, bmax) > max(amin, bmin) + 1e-7 for (amin, amax), (bmin, bmax) in zip(a, b))


boxes = {}
for n, o in PARTS.items():
    ev = o.evaluated_get(DG)
    boxes[n] = bounds([ev.matrix_world @ Vector(v) for v in ev.bound_box])
geometry = {}
trees = {}


def mesh(n):
    if n not in geometry:
        o = PARTS[n].evaluated_get(DG)
        m = o.to_mesh()
        try:
            geometry[n] = (
                [o.matrix_world @ v.co for v in m.vertices],
                [tuple(p.vertices) for p in m.polygons],
                [tuple(e.vertices) for e in m.edges],
            )
        finally:
            o.to_mesh_clear()
    return geometry[n]


def static_tree(n):
    if n not in trees:
        v, f, _ = mesh(n)
        trees[n] = BVHTree.FromPolygons(v, f)
    return trees[n]


def record_mesh(n, v, faces):
    edges = {tuple(sorted((face[i - 1], face[i]))) for face in faces for i in range(len(face))}
    geometry[n] = (v, faces, list(edges))
    boxes[n] = bounds(v)


def cylinder(name, x, y, z0, z1, r):
    # Circumscribe the round swept silhouette, including all rotations of the handle or head.
    steps = 48
    radius = r / cos(pi / steps)
    v = [
        Vector((x + radius * cos(i * 2 * pi / steps), y + radius * sin(i * 2 * pi / steps), z))
        for z in (z0, z1)
        for i in range(steps)
    ]
    faces = [tuple(reversed(range(steps))), tuple(range(steps, 2 * steps))] + [
        (i, (i + 1) % steps, steps + (i + 1) % steps, steps + i) for i in range(steps)
    ]
    record_mesh(name, v, faces)


def support_blocks():
    keys = []
    for wheel in ["FL", "FR", "RL", "RR"]:
        contact = boxes["L.Wheel." + wheel + ".tread_0"]
        xc, yc = [sum(q) / 2 for q in contact[:2]]
        zt = contact[2][0]
        key = "维修轮台 " + wheel
        vs = [
            Vector((xc + dx, yc + dy, zz))
            for zz in (zt - LIFT, zt)
            for dx, dy in [(-0.13, -0.100), (0.13, -0.100), (0.13, 0.100), (-0.13, 0.100)]
        ]
        record_mesh(
            key,
            vs,
            [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)],
        )
        keys.append(key)
    return keys


SUPPORTS = support_blocks()
support_witness = {}
for support in SUPPORTS:
    wheel = support.split()[-1]
    tire = "L.Wheel." + wheel + ".tread_0"
    points = mesh(tire)[0]
    zt = min(p.z for p in points)
    p = next(p for p in points if p.z <= zt + 1.0e-7)
    xb, yb, zb = boxes[support]
    assert xb[0] <= p.x <= xb[1] and yb[0] <= p.y <= yb[1] and abs(zt - zb[1]) < 0.00005
    colliding = [
        n
        for n in PARTS
        if n != tire
        and overlap(boxes[support], boxes[n])
        and static_tree(support).overlap(static_tree(n))
    ]
    assert not colliding, colliding
    support_witness[wheel] = {
        "轮台中心XY_mm": [round(500 * sum(xb), 2), round(500 * sum(yb), 2)],
        "实际接地点Z_mm": round(zt * 1000, 2),
        "维修台与其余车件穿面": colliding,
    }


def shifted_box(name, start, travel):
    return tuple(
        (q[0] + min(start[i], start[i] + travel[i]), q[1] + max(start[i], start[i] + travel[i]))
        for i, q in enumerate(boxes[name])
    )


def swept_against(name, start, travel, fixed):
    bb = shifted_box(name, start, travel)
    neighbors = [n for n in fixed if overlap(bb, boxes[n])]
    if not neighbors:
        return [], bb[2][0] + LIFT
    vertices, faces, edges = mesh(name)
    a = [v + start for v in vertices]
    b = [v + travel for v in a]
    count = len(a)
    # Sweep every mesh face by sweeping its boundary edges and including its endpoint faces.
    sweep_faces = (
        faces
        + [tuple(i + count for i in f) for f in faces]
        + [(i, j, count + j, count + i) for i, j in edges]
    )
    swept = BVHTree.FromPolygons(a + b, sweep_faces)
    orig = static_tree(name)
    collisions = []
    for other in neighbors:
        # A small fixed object may lie entirely within a swept face prism. Check a vertex
        # of every fixed face against a reverse translation ray if no boundary crosses it.
        hit = bool(swept.overlap(static_tree(other)))
        if not hit:
            direction = -travel.normalized()
            distance = travel.length
            for p in mesh(other)[0]:
                if not all(lo - 1e-7 <= p[k] <= hi + 1e-7 for k, (lo, hi) in enumerate(bb)):
                    continue
                if orig.ray_cast(p - start, direction, distance)[0] is not None:
                    hit = True
                    break
        if hit:
            collisions.append(other)
    return collisions, bb[2][0] + LIFT


def mm(value):
    return round(value * 1000, 2)


def side(tag, sgn):
    prefix = "Side." + tag + "."
    xc = -0.890
    yc = sgn * 0.447
    disk = prefix + "刷盘_六方驱动孔"
    shaft = prefix + "刷轴_台阶与六方端"
    washer = prefix + "止退垫圈"
    screw = prefix + "止退螺钉_螺纹包络"
    head = prefix + "止退螺钉_头与内六方"
    tufts = [n for n in PARTS if n.startswith(prefix + "尼龙刷束_")]
    assert len(tufts) == 18

    def radius(p):
        return hypot(p.x - xc, p.y - yc)

    def ring_levels(n, z, r0, r1):
        v = [o.matrix_world @ p.co for o in (PARTS[n],) for p in o.data.vertices]
        levels = [radius(p) for p in v if abs(p.z - z) < 2.0e-6 and r0 < radius(p) < r1]
        assert levels, (n, z)
        return min(levels), max(levels)

    z_off = boxes[shaft][2][0]
    z_head = boxes[head][2][0]
    raw_hole = ring_levels(disk, 0.053, 0.006, 0.019)
    shaft_flat = ring_levels(shaft, 0.05325, 0.008, 0.016)[0]
    screw_af = 2 * ring_levels(head, 0.0456, 0.0018, 0.0035)[0]
    shoulder_radius = ring_levels(shaft, 0.075, 0.0126, 0.015)[1]
    wr = ring_levels(washer, 0.053, 0.014, 0.020)[1]
    socket_floor = 0.0485
    assert ring_levels(head, socket_floor, 0.0018, 0.0035)[0] > 0.0024
    screw_over = boxes[screw][2][1] - z_off
    assert (
        round(screw_af * 1000, 2) == 5
        and round(shaft_flat * 2000, 2) == 20
        and round(raw_hole[0] * 2000, 2) == 20.20
    )
    assert (
        round((socket_floor - z_head) * 1000, 1) == 2.9
        and wr > raw_hole[1]
        and shoulder_radius > raw_hole[1]
    )

    # A central planar patch on both washer faces captures a hex drive hub from below.
    # Probe multiple actual meshed, un-bevelled regions instead of relying on bounding-box contact.
    def face_z(n, r, z, dz):
        hit = static_tree(n).ray_cast(Vector((xc + r, yc, z)), Vector((0, 0, dz)), 0.08)[0]
        assert hit is not None, (n, r, z)
        return hit.z

    under_disk = face_z(disk, 0.015, 0.040, 1)
    washer_top = face_z(washer, 0.015, 0.060, -1)
    shoulder_stop = face_z(shaft, 0.012, 0.065, 1)
    disk_top = face_z(disk, 0.012, 0.083, -1)
    top_gap = shoulder_stop - disk_top
    assert abs(under_disk - washer_top) < 0.00004 and abs(top_gap) < 0.000015, (
        under_disk,
        washer_top,
        top_gap,
    )

    def blocked_if_shifted(dz, stop):
        vertices, faces, _ = mesh(disk)
        shifted = BVHTree.FromPolygons([v + Vector((0, 0, dz)) for v in vertices], faces)
        return bool(shifted.overlap(static_tree(stop)))

    blocked_below = blocked_if_shifted(-0.0005, washer)
    blocked_above = blocked_if_shifted(0.0005, shaft)
    assert blocked_below and blocked_above, "Unverified axial capture"
    # Separate planar seating contact by 20 microns, then test both actual keyed
    # solids over the full remainder of extraction, including the shoulder runout.
    indexed_collision, _ = swept_against(
        disk, Vector((0, 0, -0.00002)), Vector((0, 0, -(DOWN - 0.00002))), [shaft]
    )
    assert not indexed_collision, indexed_collision
    # From below, the nominal 5 mm hex bit is indexed to the recess faces. A 4.9 mm
    # across-flats fit body is an explicit tooling assumption. The torque/fastener
    # interface is checked analytically and excluded only where it intentionally mates.
    names = {k: tag + "工具/" + k for k in ("工作端", "杆", "转柄扫掠", "旋转螺钉头")}
    cylinder(names["工作端"], xc, yc, 0.038, 0.0481, 0.0049 / 2 / cos(pi / 6))
    cylinder(names["杆"], xc, yc, -0.047, 0.038, 0.0033)
    cylinder(names["转柄扫掠"], xc, yc, -0.059, -0.047, 0.035)
    cylinder(
        names["旋转螺钉头"],
        xc,
        yc,
        boxes[head][2][0],
        boxes[head][2][1],
        max(radius(v) for v in mesh(head)[0]),
    )
    fixture = list(PARTS) + SUPPORTS
    path = []

    def stage(label, items, zstart, dz, dy, absent, mates=None):
        rigid = []
        flexible = []
        floor = 1.0e3
        for item in items:
            exclude = set(absent) | set(items) | {item} | set((mates or {}).get(item, ()))
            cand = [n for n in fixture if n not in exclude]
            hits, clearance = swept_against(
                item, Vector((0, 0, zstart)), Vector((0, sgn * dy, dz)), cand
            )
            floor = min(floor, clearance)
            for ob in hits:
                local = (
                    flexible
                    if item in tufts or ob.startswith(("roller_strip_", prefix + "尼龙刷束"))
                    else rigid
                )
                local.append([item, ob])
        result = {
            "步骤": label,
            "起始下移_mm": mm(-zstart),
            "继续下移_mm": mm(-dz),
            "向外_mm": mm(dy),
            "扫掠件数": len(items),
            "刚性意外交叉": rigid,
            "柔性件轮廓相交": flexible,
            "移动件至维修地面的最小净空_mm": mm(floor),
        }
        path.append(result)
        return result

    tool = list(names.values())[:3]
    sc = [screw, head]
    held_tool = tool + [names["旋转螺钉头"], screw]
    stage("从盘底沿轴插入内六角工具", tool, -0.080, 0.080, 0, [], {names["工作端"]: [head]})
    stage("工具与螺钉旋松并退离螺孔，继续向下", held_tool, 0, -0.085, 0, sc, {screw: [shaft]})
    stage("工具与螺钉从车侧撤出", held_tool, -0.085, 0, OUT, sc)
    stage("取下止退垫圈并向下降低", [washer], 0, -0.085, 0, sc)
    stage("从车侧取走垫圈", [washer], -0.085, 0, OUT, sc)
    brush = [disk] + tufts
    stage("已托住刷盘，沿六方轴垂直下拔到底", brush, 0, -DOWN, 0, sc + [washer], {disk: [shaft]})
    stage("将与轴脱开的刷盘移出车侧", brush, -DOWN, 0, OUT, sc + [washer])
    assert boxes[disk][2][1] - DOWN < z_off
    clearance_floor = min(boxes[n][2][0] for n in brush)
    return {
        "轴心_mm": [mm(xc), mm(yc)],
        "名义接触与传扭": {
            "内六方工具规格_mm": mm(screw_af),
            "工具孔深_mm": mm(socket_floor - z_head),
            "轴与盘孔对边_mm": [mm(2 * shaft_flat), mm(raw_hole[0] * 2)],
            "垫圈外径_mm": mm(2 * wr),
            "盘孔角点至垫圈外沿最小径向覆盖_mm": mm(wr - raw_hole[1]),
            "盘孔角点至上轴肩的最小径向覆盖_mm": mm(shoulder_radius - raw_hole[1]),
            "盘底与垫圈接触面轴向间隙_mm": mm(under_disk - washer_top),
            "盘顶与轴肩接触面轴向间隙_mm": mm(top_gap),
            "螺钉杆进入轴端底孔的名义包络长度_mm": mm(screw_over),
            "杆外径与轴端底孔名义直径_mm": [
                mm(2 * ring_levels(screw, 0.051, 0.0028, 0.0032)[1]),
                mm(2 * ring_levels(shaft, 0.05325, 0.0023, 0.0029)[0]),
            ],
            "下移0.5_mm时垫圈实体阻挡": blocked_below,
            "上移0.5_mm时轴肩实体阻挡": blocked_above,
            "移开接触面0.02_mm后盘孔与轴肩及六方段全下拔扫掠交叉": indexed_collision,
            "六方轴脱开所需的理论最低下移量_mm": mm(boxes[disk][2][1] - z_off),
            "原地姿态最低刷毛离地_mm": mm(clearance_floor),
            "搬出至外侧时刷盘最高面低于轴端_mm": mm(z_off - (boxes[disk][2][1] - DOWN)),
        },
        "拆卸路径": path,
        "回装复核": "清除配合面杂质、对刷盘和工具的六方相位，按相同平移扫掠体逆序复位。装上垫圈、旋紧中心螺钉。逆路径扫掠空间与拆卸相同。",
        "锁紧与拆出": "装配时盘孔套至轴肩，垫圈贴盘底，螺钉将其压紧。六方承担旋转传动，垫圈阻止刷盘向下退出，轴肩限制向上移动。拆洗时先隔离动力，可靠支稳车身，并托住刷盘且防止跟转，再从盘底向上插入内六角，旋出螺钉、取下垫圈，刷盘沿六方轴下拔。",
    }


out = {
    "基线": Path(bpy.data.filepath).name,
    "计算方法": "Blender 4.3.2 对场景中所有可见车件与四个维修台进行候选筛选。刚件和刷束沿每一直线段连续平移，用已求值实体的起止面、全部扫过的棱面与固定网格 BVH 相交，并用反向射线补查完全落入面扫掠体的固定顶点。无离散步长。工具与螺钉头的旋转采用外接回转包络。接触的夹持面、六方配合及螺纹区域则专项核对名义止退与啮入尺寸。",
    "假设_维修布置": "四轮同高升举，分别由四个 260×200 mm 维修轮台从轮胎下面支承并机械锁定，车轮可靠止动，车体较运行地面抬高 200 mm。刷盘向下 95 mm，再向对应外侧移出 950 mm。轮台支承面按四只下方滚子的实际坐标设置；手、手套和托住刷盘的操作空间尚待人机试验。",
    "验算_轮台位置与接触": support_witness,
    "假设_工具": "5 mm内六角，计算用工作端对边4.90 mm，插入2.5 mm，杆半径3.3 mm，手柄旋转包络半径35 mm。工具手柄及杆随螺钉退开；螺钉未脱开期间的配合依照共轴螺纹包络。根据杆 Ø6.0 mm、轴端底孔 Ø5.1 mm，拟选 M6×1 右旋；按此选型从盘底朝上看逆时针旋松。现有螺钉头为复合驱动外形；没有指定标准件产品型号。旋向、底孔和公差等级需随最终加工图确认，锁紧扭矩与防松措施待湿态、正反转工况试验。",
    "左组": side("L", 1),
    "右组": side("R", -1),
    "验证范围": "名义装配与规定的维修路径；轴端底孔和螺钉是简化螺纹包络，未检验实际螺牙。刷束形变、主刷防卷入和旋转相位、工具公差、预紧力、正反转防松、湿脏环境下抗咬死及实物拉脱/疲劳/挡木与轮台承载另验。维修用轮台及工具只作为检查几何。",
    "对照专利": {
        "公开号": "CN108294692A",
        "题名": "一种智能家用清扫机器人",
        "附图": "图2/边刷机构安装图",
        "参考": "102六角联轴器传扭，104内六角螺钉固定边刷；103用于电机与联轴器间定位。本机以单独轴肩、中心螺钉及止退垫圈固定刷盘。",
        "链接": "https://patents.google.com/patent/CN108294692A/zh",
    },
}
path = Path(__file__).with_name("侧刷止退与拆装路径复核.json")
path.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n")
for tag in ["左组", "右组"]:
    for st in out[tag]["拆卸路径"]:
        print(
            tag,
            st["步骤"],
            st["移动件至维修地面的最小净空_mm"],
            st["刚性意外交叉"],
            len(st["柔性件轮廓相交"]),
        )
        assert not st["刚性意外交叉"] and st["移动件至维修地面的最小净空_mm"] > 0, st
