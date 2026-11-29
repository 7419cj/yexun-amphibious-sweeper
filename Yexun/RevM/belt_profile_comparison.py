"""Render the high and low transverse belt ribs at the same camera and lighting.

blender -b 叶巡_多地表清扫总装.blend --python-exit-code 1 -P belt_profile_comparison.py
Add -- --preview --output /tmp/belt-compare for a quick editorial proof. The input
assembly stays untouched on disk. For the composite this script uses Inkscape and Pillow.
"""

from pathlib import Path
from tempfile import TemporaryDirectory
from math import radians
from mathutils import Matrix
from base64 import b64encode
from xml.etree import ElementTree as ET
import argparse, subprocess, sys, shutil, os
import bpy, bmesh
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from low_profile_belt import (
    BASE,
    RIB,
    HEIGHT,
    ROOT_WIDTH,
    TOP_WIDTH,
    HEEL_RADIUS,
    CROWN_RADIUS,
    install,
    restore,
    frame,
)

parser = argparse.ArgumentParser()
parser.add_argument("--preview", action="store_true")
parser.add_argument("--anchors-only", action="store_true")
parser.add_argument("--output", type=Path, default=HERE)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else [])
args.output.mkdir(parents=True, exist_ok=True)
base = bpy.context.scene
restore(base)
near, far, t, n, r = frame(base)
t.normalize()
n.normalize()
lat = Vector((0.0, 1.0, 0.0))
centre = (near + far) * 0.0005
near_m = near * 0.001
photo = bpy.data.scenes.new("输送总成 / 两方案同镜头")
photo.world = bpy.data.worlds.new("漫反射 / 摄影背景")
photo.world.use_nodes = True
bg = photo.world.node_tree.nodes.get("Background")
bg.inputs[0].default_value = (0.74, 0.80, 0.77, 1)
bg.inputs[1].default_value = 0.22
parts = []
for ob in base.objects:
    if not ob.name.startswith("Paved.Belt.") or ob.hide_render or ob.type not in ("MESH", "CURVE"):
        continue
    photo.collection.objects.link(ob)
    parts.append(ob)
bpy.context.window.scene = photo
photo.render.engine = "CYCLES"
denoiser = os.environ.get("OIDN_DENOISE") or shutil.which("oidnDenoise")
photo.cycles.samples = 6 if args.preview else (48 if denoiser else 96)
photo.cycles.max_bounces = 5
photo.cycles.use_denoising = False
photo.render.image_settings.file_format = "JPEG"
photo.render.image_settings.quality = 96
photo.render.resolution_x = 1160
photo.render.resolution_y = 745
photo.render.resolution_percentage = 46 if args.preview else 100
photo.view_settings.view_transform = "AgX"
photo.view_settings.look = "AgX - Medium High Contrast"
photo.view_settings.exposure = -0.15
if sys.platform == "darwin":
    try:
        cp = bpy.context.preferences.addons["cycles"].preferences
        cp.compute_device_type = "METAL"
        cp.refresh_devices()
        for dev in cp.devices:
            dev.use = dev.type == "METAL"
        if any(dev.use for dev in cp.devices):
            photo.cycles.device = "GPU"
    except TypeError:
        pass


def material(name, colour, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    s = m.node_tree.nodes.get("Principled BSDF")
    s.inputs["Base Color"].default_value = (*colour, 1)
    s.inputs["Roughness"].default_value = rough
    return m


def lamp(name, offset, size, width, energy, colour):
    d = bpy.data.lights.new(name, "AREA")
    d.shape = "RECTANGLE"
    d.size = size
    d.size_y = width
    d.energy = energy
    d.color = colour
    ob = bpy.data.objects.new(name, d)
    photo.collection.objects.link(ob)
    ob.location = centre + offset
    ob.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()


lamp("条形主光", -t * 1.2 + n * 1.8 - lat * 0.12, 2.15, 0.57, 155, (1, 0.91, 0.76))
lamp("端面柔光", t * 0.8 + n * 1.6 + lat * 0.5, 0.7, 2.30, 135, (0.88, 0.94, 1))
lamp("右侧细长掠光", t * 0.6 + lat * 1.8 + n * 0.42, 1.9, 0.30, 105, (1, 0.82, 0.65))
lamp("近面反光", -0.8 * lat + n * 0.65, 0.8, 0.61, 24, (0.89, 0.96, 1))
floor = bpy.data.meshes.new("背景纸")
floor.from_pydata(
    [(-30, -30, 0.025), (30, -30, 0.025), (30, 30, 0.025), (-30, 30, 0.025)], [], [(0, 1, 2, 3)]
)
floor.materials.append(material("摄影台 / 暖灰", (0.39, 0.39, 0.35), 0.78))
photo.collection.objects.link(bpy.data.objects.new("背景纸", floor))
cam_data = bpy.data.cameras.new("产品摄影")
cam = bpy.data.objects.new("斜输送带 / 摄影机", cam_data)
photo.collection.objects.link(cam)
photo.camera = cam
cam_data.clip_start = 0.001


def view_at(aim, offset, lens):
    cam_data.lens = lens
    cam.location = aim + offset
    cam.rotation_euler = (-offset).to_track_quat("-Z", "Y").to_euler()
    bpy.context.view_layer.update()


def fit(pts, aim, vec):
    d = 2.0
    vec = vec.normalized()
    for _ in range(6):
        view_at(aim, vec * d, 68)
        co = [world_to_camera_view(photo, cam, v) for v in pts]
        x0, x1 = min(v.x for v in co), max(v.x for v in co)
        y0, y1 = min(v.y for v in co), max(v.y for v in co)
        shift = cam.rotation_euler.to_quaternion()
        scale_x = d * cam_data.sensor_width / cam_data.lens
        scale_y = scale_x * photo.render.resolution_y / photo.render.resolution_x
        aim = aim + shift @ Vector(
            (((x0 + x1) / 2 - 0.5) * scale_x, ((y0 + y1) / 2 - 0.5) * scale_y, 0)
        )
        d *= max((x1 - x0) / 0.90, (y1 - y0) / 0.83)
    view_at(aim, vec * d, 68)
    return cam.matrix_world.copy()


pts = [ob.matrix_world @ Vector(x) for ob in parts for x in ob.bound_box]
matrix_main = fit(pts, centre, -t * 0.63 - lat * 1.74 + n * 1.45)


def render(path):
    if args.anchors_only:
        return
    photo.render.filepath = str(path)
    bpy.ops.render.render(scene=photo.name, write_still=True)
    if not args.preview and denoiser:
        import numpy as np
        from PIL import Image

        with TemporaryDirectory() as folder:
            rgb = np.asarray(Image.open(path).convert("RGB"), dtype="float32") / 255
            pfm = Path(folder) / "raw.pfm"
            filtered = Path(folder) / "clean.pfm"
            height, width = rgb.shape[:2]
            with pfm.open("wb") as f:
                f.write(f"PF\n{width} {height}\n-1.0\n".encode())
                np.flipud(rgb).astype("<f4").tofile(f)
            subprocess.run(
                [
                    denoiser,
                    "--ldr",
                    str(pfm),
                    "--srgb",
                    "-o",
                    str(filtered),
                    "--threads",
                    "3",
                    "--affinity",
                    "0",
                ],
                check=True,
            )
            with filtered.open("rb") as f:
                assert f.readline().strip() == b"PF"
                assert tuple(map(int, f.readline().split())) == (width, height)
                sg = float(f.readline())
                a = np.fromfile(f, dtype="<f4" if sg < 0 else ">f4").reshape(height, width, 3)
            v = np.clip(0.93 * np.flipud(a) + 0.07 * rgb, 0, 1)
            Image.fromarray(np.uint8(255 * v + 0.5)).save(path, quality=96, subsampling=0)


def section(idx):
    ob = base.objects[RIB + str(idx)]
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    m = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(m)
    ev.to_mesh_clear()
    bm.transform(ob.matrix_world)
    pts = [(v.co - near_m).dot(t) * 1000 for v in bm.verts]
    mid = (min(pts) + max(pts)) / 2
    cut = bmesh.ops.bisect_plane(
        bm,
        geom=bm.verts[:] + bm.edges[:] + bm.faces[:],
        dist=1e-8,
        plane_co=(0, 0.031, 0),
        plane_no=(0, 1, 0),
    )
    edges = set()
    for e in cut["geom_cut"]:
        if not isinstance(e, bmesh.types.BMEdge):
            continue
        uv = [
            (
                round((v.co - near_m).dot(t) * 1000 - mid, 3),
                round((v.co - near_m).dot(n) * 1000 - r, 3),
            )
            for v in e.verts
        ]
        if uv[0] != uv[1]:
            edges.add(tuple(sorted(uv)))
    bm.free()
    polygon = []
    while edges:
        if not polygon:
            polygon.extend(edges.pop())
            continue
        tail = polygon[-1]
        match = next((seg for seg in edges if tail in seg), None)
        if match is None:
            break
        edges.remove(match)
        polygon.append(match[0] if match[1] == tail else match[1])
    if edges or len(polygon) < 4 or polygon[-1] != polygon[0]:
        raise RuntimeError("Open rib profile " + str(idx))
    return polygon, mid


def write_spread(old, new, macro, s0, s1, out):
    svg = ET.Element(
        "svg",
        xmlns="http://www.w3.org/2000/svg",
        viewBox="0 0 1600 1170",
        width="360mm",
        height="263.25mm",
    )
    paper = "#f6f3e9"
    ink = "#1d302d"
    sand = "#ab6239"
    green = "#235c53"

    def add(tag, **attrs):
        return ET.SubElement(svg, tag, {k.replace("_", "-"): str(v) for k, v in attrs.items()})

    def text(x, y, word, px, fill=ink, weight=400):
        e = add(
            "text",
            x=x,
            y=y,
            fill=fill,
            font_size=px,
            font_family="Noto Sans CJK SC, sans-serif",
            font_weight=weight,
        )
        e.text = word

    def line(x, y, X, Y, color, width=1):
        add(
            "path",
            d=f"M{x:.2f} {y:.2f} L{X:.2f} {Y:.2f}",
            fill="none",
            stroke=color,
            stroke_width=width,
        )

    def shot(src, x, y, w, h):
        ob = add("image", x=x, y=y, width=w, height=h, preserveAspectRatio="xMidYMid meet")
        ob.set("href", "data:image/jpeg;base64," + b64encode(src.read_bytes()).decode())

    add("rect", x=0, y=0, width=1600, height=1170, fill=paper)
    text(50, 51, "叶巡   /   传动机构设计", 21, green, 650)
    text(47, 127, "斜输送带的横挡条", 67, ink, 700)
    text(1037, 61, "承载面以上的高度", 20, ink)
    text(1033, 131, f"{max(y for x,y in s0):.1f} → {HEIGHT:.1f} mm", 56, green, 650)
    line(50, 156, 1550, 156, "#b8bbae")
    text(52, 203, "原方案  /  高挡条", 31, sand, 650)
    text(820, 203, "改型  /  共硫化低筋", 31, green, 650)
    shot(old, 50, 221, 735, 471)
    shot(new, 815, 221, 735, 471)
    text(52, 736, "直立挡条沿带宽贯通，承载段两端形成突出的端面。", 23, ink)
    text(817, 736, "筋与带基共硫化；两侧收薄，筋端逐渐回到带面。", 23, ink)
    line(50, 768, 1550, 768, "#b8bbae")
    text(50, 820, "同尺度截面", 32, ink, 650)
    text(52, 852, "沿带长剖切，同一水平基线为承载面。", 19, "#56675d")
    sc = 4.8
    base_y = 1090
    for poly, xc, col, label in [(s0, 245, sand, "原挡条"), (s1, 531, green, "新低筋")]:
        xy = [(xc + x * sc, base_y - y * sc) for x, y in poly]
        path = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in xy) + " Z"
        add("rect", x=xc - 97, y=base_y, width=194, height=11, fill="#acb4aa")
        add("path", d=path, fill=col, stroke=ink, stroke_width=1.35)
        high = max(y for x, y in poly)
        ex = xc + 63
        line(ex, base_y, ex, base_y - high * sc, ink)
        line(ex - 5, base_y, ex + 5, base_y, ink)
        line(ex - 5, base_y - high * sc, ex + 5, base_y - high * sc, ink)
        text(ex + 10, base_y - high * sc / 2 + 4, f"{high:.1f}", 19, ink, 550)
        text(xc - 31, 1130, label, 19, ink, 600)
    text(754, 820, "筋端收边", 32, ink, 650)
    text(757, 860, "中段根宽 14 mm，冠宽 6 mm。", 21, ink)
    text(757, 901, "根部 R1.2，冠部 R0.8。", 21, ink)
    text(757, 942, "末端 12 mm 内平顺收薄。", 21, ink)
    text(757, 995, "新截面和端部过渡为设计假设，", 18, "#58685e")
    text(757, 1027, "湿叶输送与胶料疲劳待试验。", 18, "#58685e")
    shot(macro, 1110, 803, 440, 282)
    line(50, 1148, 1550, 1148, "#b8bbae")
    ET.ElementTree(svg).write(out, encoding="utf-8", xml_declaration=True)


def camera_anchors(macro):
    import json

    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    observed = {}
    goal = {"筋冠": (0.35, 0.43), "渐薄端部": (0.70, 0.45), "带面": (0.38, 0.71)}
    ranges = cam.data.view_frame(scene=photo)
    xlo, xhi = min(p.x for p in ranges), max(p.x for p in ranges)
    ylo, yhi = min(p.y for p in ranges), max(p.y for p in ranges)
    for j in range(49):
        v = (j + 0.5) / 49
        for i in range(81):
            u = (i + 0.5) / 81
            framepoint = Vector((xlo + u * (xhi - xlo), yhi - v * (yhi - ylo), ranges[0].z))
            direction = cam.matrix_world.to_quaternion() @ framepoint.normalized()
            hit, pos, _, _, surf, _ = photo.ray_cast(dg, cam.location, direction, distance=2.0)
            if not hit:
                continue
            key = None
            if surf.name == BASE:
                key = "带面"
            elif surf.name.startswith(RIB):
                yy = pos.y * 1000
                hi = (pos - near_m).dot(n) * 1000 - r
                if -270.5 < yy < -261:
                    key = "渐薄端部"
                elif yy > -257 and hi > 6.42:
                    key = "筋冠"
            if key:
                score = (u - goal[key][0]) ** 2 + (v - goal[key][1]) ** 2
                if key not in observed or score < observed[key][0]:
                    observed[key] = (
                        score,
                        [round(u, 6), round(v, 6)],
                        surf.name,
                        [round(c, 6) for c in pos],
                    )
    assert set(observed) == set(goal), observed
    result = {
        "图像": macro.name,
        "锚点": {k: v[1] for k, v in observed.items()},
        "实物射线首交": {k: {"零件": v[2], "世界坐标_m": v[3]} for k, v in observed.items()},
        "说明": "左上为原点的归一化像面；筋端最末12mm渐薄区域及平冠均由照片视线在真实网格上的首交筛选。",
    }
    (args.output / "输送带低筋端部标注.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


with TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    s0, um = section(8)
    render(tmp / "before.jpg")
    bpy.context.window.scene = base
    install(base)
    bpy.context.window.scene = photo
    bpy.context.view_layer.update()
    s1, _ = section(8)
    cam.matrix_world = matrix_main
    cam.data.lens = 68
    render(tmp / "after.jpg")
    # Isolate the actual belt and its ribs from the adjacent metalwork for this macro.
    for ob in list(photo.collection.objects):
        if ob in parts and not (ob.name == BASE or ob.name.startswith(RIB)):
            photo.collection.objects.unlink(ob)
    aim = near_m + t * um * 0.001 + n * r * 0.001 - lat * 0.222
    view_at(aim, -t * 0.31 - lat * 0.245 + n * 0.218, 77)
    cam.matrix_world = cam.matrix_world @ Matrix.Rotation(radians(-11), 4, "Z")
    # A narrow grazing highlight reveals the shallow moulded ends on the rubber.
    for ob in photo.objects:
        if ob.type == "LIGHT":
            ob.data.energy *= 0.22
    bg.inputs[1].default_value = 0.12
    lamp("微距掠光", -t * 0.69 + lat * 0.10 + n * 0.19, 0.72, 0.08, 22, (1, 0.94, 0.83))
    macro = args.output / "输送带低筋端部近景.jpg"
    render(macro)
    camera_anchors(macro)
    if args.anchors_only:
        sys.exit(0)
    out = args.output / "输送带横挡条改型对照.svg"
    write_spread(tmp / "before.jpg", tmp / "after.jpg", macro, s0, s1, out)
    png = tmp / "board.png"
    subprocess.run(
        ["inkscape", str(out), "-w", str(1550 if args.preview else 2260), "-o", str(png)],
        check=True,
    )
    jpg = args.output / "输送带横挡条改型对照.jpg"
    try:
        from PIL import Image

        Image.open(png).convert("RGB").save(jpg, quality=94, subsampling=0)
    except ImportError:
        subprocess.run(
            ["magick", str(png), "-sampling-factor", "4:4:4", "-quality", "95", str(jpg)],
            check=True,
        )
    print(
        "Belt comparison:",
        out,
        jpg,
        "section heights",
        max(q[1] for q in s0),
        max(q[1] for q in s1),
        flush=True,
    )
