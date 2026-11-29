"""Write three service sections by intersecting the fitted model on a vertical plane.

blender -b 叶巡_多地表清扫总装.blend --python-exit-code 1 -P side_release_drawing.py
"""

from collections import defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET
import bpy

model = Path(bpy.data.filepath)
assert model.name == "叶巡_多地表清扫总装.blend"
root = ET.Element(
    "svg",
    xmlns="http://www.w3.org/2000/svg",
    viewBox="0 0 1200 713",
    width="300mm",
    height="178.25mm",
)
data = bpy.context.evaluated_depsgraph_get()
scene = bpy.context.scene


def node(parent, tag, **attrib):
    return ET.SubElement(parent, tag, {k.replace("_", "-"): str(v) for k, v in attrib.items()})


def words(x, y, s, size=15, color="#273833", weight=400):
    e = node(
        root,
        "text",
        x=x,
        y=y,
        fill=color,
        font_size=size,
        font_weight=weight,
        font_family="Noto Sans CJK SC, sans-serif",
    )
    e.text = s


def path(parent, v, **kw):
    return node(parent, "path", d=v, **kw)


def sector(obj):
    ob = obj.evaluated_get(data)
    mesh = ob.to_mesh()
    mesh.calc_loop_triangles()
    yt = 0.447037
    try:
        verts = [ob.matrix_world @ v.co for v in mesh.vertices]
        edges = set()
        for tri in mesh.loop_triangles:
            coords = [verts[i] for i in tri.vertices]
            ends = []
            for i, p in enumerate(coords):
                q = coords[i - 1]
                if (p.y > yt) == (q.y > yt):
                    continue
                t = (yt - p.y) / (q.y - p.y)
                v = p + (q - p) * t
                ends.append((round((v.x + 0.89) * 1000, 3), round(v.z * 1000, 3)))
            if len(set(ends)) == 2:
                edges.add(tuple(sorted(ends)))
        adj = defaultdict(set)
        for a, b in edges:
            adj[a].add(b)
            adj[b].add(a)
        loops = []
        while edges:
            a, b = edges.pop()
            ring = [a, b]
            while b != ring[0]:
                candidates = [pt for pt in adj[b] if tuple(sorted((pt, b))) in edges]
                if not candidates:
                    break
                n = candidates[0]
                edges.remove(tuple(sorted((n, b))))
                ring.append(n)
                b = n
            if len(ring) > 3 and ring[-1] == ring[0]:
                loops.append(ring)
        return loops
    finally:
        ob.to_mesh_clear()


parts = [
    ("双轴承筒", "#83958f"),
    ("刷轴_台阶与六方端", "#4a625c"),
    ("刷盘_六方驱动孔", "#d6e0d7"),
    ("止退垫圈", "#c48a59"),
    ("止退螺钉_头与内六方", "#a95129"),
    ("止退螺钉_螺纹包络", "#c4794c"),
]
profiles = {n: sector(scene.objects["Side.L." + n]) for n, _ in parts}
assert all(profiles.values()), {k: len(v) for k, v in profiles.items()}
node(root, "rect", x=0, y=0, width=1200, height=713, fill="#f6f3eb")
words(40, 44, "叶巡  /  硬地侧刷维修", 20, "#9b542e", 650)
words(37, 111, "刷盘如何固定，如何拆下", 49, weight=700)
words(40, 150, "左侧刷轴纵剖  ·  三个位置取自同一总装  ·  右侧镜像", 20)
defs = node(root, "defs")
scale = 2.72
for idx, (heading, first, second) in enumerate(
    [
        ("01  工作位置", "六方孔传扭，刷盘顶面抵住轴肩。", "中心螺钉通过垫圈限制轴向退出。"),
        ("02  从盘底旋松", "先断能、支撑车身和刷盘。", "5 mm 内六角旋出中心螺钉。"),
        ("03  沿轴下拔", "取下垫圈，托住刷盘向下退出。", "装回时对准六方，垫圈就位后旋紧。"),
    ]
):
    left = 40 + 380 * idx
    top = 213
    pane_width = 355
    pane_height = 315
    mid = left + pane_width / 2
    node(root, "rect", x=left, y=top, width=pane_width, height=pane_height, fill="#e6e9df")
    clip = node(defs, "clipPath", id="section" + str(idx))
    node(clip, "rect", x=left + 2, y=top + 2, width=pane_width - 4, height=pane_height - 4)
    g = node(root, "g", clip_path=f"url(#section{idx})")
    base = top + 264
    path(
        g,
        f"M{mid} {top} v{pane_height}",
        stroke="#78958b",
        stroke_width=1,
        stroke_dasharray="10 4 2 4",
        fill="none",
    )
    for n, color in parts:
        if idx == 2 and n.startswith("止退"):
            continue
        dz = (
            -12
            if idx == 1 and n.startswith("止退螺钉")
            else -30 if idx == 2 and n.startswith("刷盘") else 0
        )

        def xy(p):
            return (mid + p[0] * scale, base - (p[1] + dz) * scale)

        shape = " ".join(
            "M" + " L".join("%.2f %.2f" % xy(v) for v in ring) + " Z" for ring in profiles[n]
        )
        path(
            g,
            shape,
            fill=color,
            fill_rule="evenodd",
            stroke="#344b42",
            stroke_width=1.2,
            stroke_linejoin="round",
        )
    if idx == 0:
        for label, px, zz, tx, ty in [
            ("盘底垫圈", 13.5, 52, left + 225, top + 201),
            ("中心螺钉", -4, 47.4, left + 25, top + 235),
            ("六方刷轴", -6.5, 67, left + 25, top + 195),
        ]:
            ax, ay = mid + px * scale, base - zz * scale
            ex = tx - 4 if px > 0 else tx + 69
            path(g, f"M{ax} {ay} L{ex} {ty-5}", stroke="#9d4b29", stroke_width=1, fill="none")
            node(
                g, "circle", cx=ax, cy=ay, r=2.7, fill="#aa542b", stroke="#fff9e8", stroke_width=0.6
            )
            words(tx, ty, label, 15, "#6d452f", 550)
    if idx == 1:
        # Tool is an illustrative servicing envelope, distinct from the original parts above.
        def xz(x, z):
            return f"{mid+x*scale:.2f} {base-z*scale:.2f}"

        outline = (
            "M"
            + " L".join(
                xz(x, z)
                for x, z in (
                    (-2.45, 36.1),
                    (2.45, 36.1),
                    (2.45, 15),
                    (3.3, 15),
                    (3.3, -14),
                    (-3.3, -14),
                    (-3.3, 15),
                    (-2.45, 15),
                )
            )
            + " Z"
        )
        path(g, outline, fill="#70a89c", stroke="#364c46", stroke_width=1)
        words(left + 17, top + 288, "5 mm 内六角", 14, "#286154", 650)
    if idx == 2:
        px = mid + 70
        path(
            g,
            f"M{px} {base-40*scale} v44 m-5 -7 l5 7 5 -7",
            stroke="#ae542f",
            stroke_width=2.6,
            fill="none",
        )
    words(left, 194, heading, 22, color="#286154", weight=650)
    words(left, 560, first, 19, weight=600)
    words(left, 592, second, 16)
node(root, "line", x1=40, y1=620, x2=1153, y2=620, stroke="#aebcaf")
words(40, 653, "名义几何", 16, "#9b542e", 650)
words(
    144,
    653,
    "六方轴 / 盘孔对边 20.00 / 20.20 mm　　止退垫圈外径 34.00 mm　　刷盘轴向脱开量大于 21.75 mm",
    16,
)
words(
    40,
    684,
    "剖切平面距轴心 0.037 mm。中图示意退钉 12 mm，右图刷盘下移 30 mm。轴端螺纹显示选型包络；拧紧扭矩和实物拉脱待试验。",
    15,
    "#54645c",
)
ET.ElementTree(root).write(
    str(Path(__file__).with_name("侧刷锁定与拆卸纵剖.svg")), encoding="utf-8", xml_declaration=True
)
