"""Build the two self-contained Blender assemblies and printable protective panels.

Run with Blender 4.3 from the RevM multi-surface release scene. World units of
the Blender files are metres; STL exports are millimetres.
"""

from collections import defaultdict
from itertools import product
import json
import math
import os
from pathlib import Path
import struct
import sys

import bpy
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import convex_hull_2d
import numpy as np

if geometry_path := os.environ.get("YEXUN_MANIFOLD_PATH"):
    sys.path.insert(0, geometry_path)
from manifold3d import Error, Manifold, Mesh64

sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import DESIGNS, PRIMARY, audit

OUTPUT = Path(os.environ["YEXUN_OUTPUT"])
ORIGIN = bpy.context.scene
PALE = (0.79, 0.76, 0.67, 1)
GRAPHITE = (0.12, 0.17, 0.21, 1)
METAL = (0.45, 0.53, 0.55, 1)
ORANGE = (0.87, 0.31, 0.11, 1)
BLUE = (0.13, 0.49, 0.64, 1)
TEAL = (0.13, 0.52, 0.43, 1)
SAND = (0.81, 0.57, 0.24, 1)
RED = (0.63, 0.13, 0.11, 1)
MATERIALS = {}

SHELLS = ("Flow.M.Skin.nose", "M.Skin.service", "Flow.M.Skin.aft")
REFERENCES = {
    "M02 车架": ("rail_", "rear_rail", "crossmember_", "rear_wheel_outrigger",
                "rear_wheel_mount", "chassis_shelf_", "float_crossarm_",
                "hull_load_spreader_"),
    "M02 独立浮舱": ("cell_bulkhead_", "cell_cap_", "M.CAD.reserve_block_",
                    "internal_tank_", "cell_probe_", "cell_aft_ring_"),
    "M03 四轮驱动": ("wheel_", "L.Wheel.", "M.CAD.wheel_carrier_", "M.Wheel.motor_cable_gland"),
    "M04 清扫与输送": ("Paved.", "PVBrush.", "PVSide.", "pickup_drum", "roller_strip_", "R / "),
    "M05 吹吸头": ("Intake.", "blower_", "狭缝气刀壁", "吸口上导流面", "沉砂抽屉底板", "偏置上升管", "下唇", "进气下唇", "气刀端盖", "沉降挡壁"),
    "M06 浮堰与推进": ("bin", "weir", "guarded_water_thruster", "receiver_roller_track"),
    "M07 电池": ("battery_48V", "sealed_pack_enclosure", "pack_", "tray_foot"),
    "M08 电控": ("power_housing", "power_mounting_plate", "power_seal", "M.PDU.DDR480C24",
                  "M.PDU.EV200", "M.PDU.aux_tray", "M.PDU.aux_logic", "M.PDU.fuse_body",
                  "power_shelf_", "power_feed_", "power_gland_"),
    "M10 车端充电": ("inductive_receiver_face",),
    "M12 感知": ("camera_foot_", "Flow.M2.camera", "M2.sensor", "camera_head", "oak_pro_poe", "贴体测距"),
}


def collection(scene, name):
    group = bpy.data.collections.new(name)
    scene.collection.children.link(group)
    return group


def material(color):
    if color not in MATERIALS:
        item = bpy.data.materials.new(str(color))
        item.diffuse_color = color
        MATERIALS[color] = item
    return MATERIALS[color]


def mesh_object(name, verts, faces, group, color):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([tuple(n / 1000 for n in v) for v in verts], [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    obj.data.materials.append(material(color))
    return obj


def box(name, lo, hi, group, color):
    vs = list(product(*zip(lo, hi)))
    faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
             (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
    return mesh_object(name, vs, faces, group, color)


def mirrored(lo, hi):
    return (lo[0], -hi[1], lo[2]), (hi[0], -lo[1], hi[2])


def line_object(name, points, radius, group, color):
    curve = bpy.data.curves.new(name, "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = radius / 1000
    curve.bevel_resolution = 2
    spline = curve.splines.new("POLY")
    spline.points.add(len(points) - 1)
    for node, point in zip(spline.points, points):
        node.co = (*(n / 1000 for n in point), 1)
    obj = bpy.data.objects.new(name, curve)
    group.objects.link(obj)
    curve.materials.append(material(color))
    return obj


def assert_closed(bm, name):
    bad = sum(not e.is_manifold or not e.is_contiguous for e in bm.edges)
    volume = bm.calc_volume(signed=True)
    if bad or volume <= 0:
        problems = [(len(e.link_faces), [tuple(round(k * 1000, 4) for k in v.co) for v in e.verts]) for e in bm.edges if not e.is_manifold or not e.is_contiguous]
        raise ValueError(f"{name}: {bad} open/non-oriented edges, volume {volume}: {problems[:8]}")
    return volume


def shell_solid(obj):
    obj.data.calc_loop_triangles()
    verts = np.array([tuple(obj.matrix_world @ v.co) for v in obj.data.vertices], dtype=np.float64)
    tris = np.array([tuple(f.vertices) for f in obj.data.loop_triangles], dtype=np.uint64)
    solid = Manifold(Mesh64(verts, tris)).set_tolerance(0.00010)
    if solid.status() != Error.NoError:
        raise ValueError(f"{obj.name}: {solid.status()}")
    return solid


def cut_body(solid, limits):
    for axis, bound, is_lower in limits:
        if solid.is_empty():
            return []
        direction = 1 if is_lower else -1
        bbox = solid.bounding_box()
        limit = bound / 1000
        if (is_lower and bbox[axis] >= limit - 1e-6) or (not is_lower and bbox[axis + 3] <= limit + 1e-6):
            continue
        if (is_lower and bbox[axis + 3] <= limit + 1e-6) or (not is_lower and bbox[axis] >= limit - 1e-6):
            return []
        normal = tuple(direction if i == axis else 0 for i in range(3))
        solid = solid.trim_by_plane(normal, direction * limit)
        if solid.status() != Error.NoError:
            raise ValueError((limits, axis, bound, solid.status()))
    trimmed = solid.set_tolerance(0.00013)
    return sorted(trimmed.decompose(), key=lambda part: part.volume(), reverse=True)


def to_bmesh(solid):
    bm = bmesh.new()
    data = solid.to_mesh64()
    verts = [bm.verts.new(v[:3]) for v in data.vert_properties]
    for tri in data.tri_verts:
        bm.faces.new([verts[k] for k in tri])
    return bm


def binary_stl(mesh, path):
    """Write STL with a part-local corner origin, keeping the joint assembly origin in the CSV."""
    lows = [min(v.co[axis] * 1000 for v in mesh.vertices) for axis in range(3)]
    mesh.calc_loop_triangles()
    with path.open("wb") as fp:
        fp.write(path.stem.encode("ascii").ljust(80))
        fp.write(struct.pack("<I", len(mesh.loop_triangles)))
        for tri in mesh.loop_triangles:
            vertices = [[mesh.vertices[idx].co[axis] * 1000 - lows[axis] for axis in range(3)]
                        for idx in tri.vertices]
            fp.write(struct.pack("<12fH", *tri.normal, *sum(vertices, []), 0))
    return lows


def printable(bm, name, group, design, output):
    volume = assert_closed(bm, name)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    group.objects.link(obj)
    obj.data.materials.append(material(PALE))
    lows = binary_stl(mesh, output / (name + ".stl"))
    highs = [max(v.co[axis] * 1000 for v in mesh.vertices) for axis in range(3)]
    size = [hi - lo for lo, hi in zip(lows, highs)]
    assert all(a <= b for a, b in zip(size, design.print_box)), (name, size)
    return obj, {
        "part": name, "origin_mm": [round(v, 3) for v in lows],
        "size_mm": [round(v, 3) for v in size], "volume_mm3": round(volume * 1e9, 3),
        "triangles": len(mesh.loop_triangles),
    }


def full_panels(group, design, output):
    bounds_x = ((-1220, -710.8), (-709.2, -250), (-248, 205), (207, 669.2), (670.8, 974))
    bounds_y = ((-1144, -568), (-566, -1), (1, 566), (568, 1144))
    bounds_z = ((180, 460.37), (462.37, 870))
    solids = [shell_solid(ORIGIN.objects[name]) for name in SHELLS]
    rows = []
    omitted = []
    for i, j, k in product(range(5), range(4), range(2)):
        old_shell = i if i == 0 else 1 if i < 4 else 2
        xyz = (bounds_x[i], bounds_y[j], bounds_z[k])
        limit = [(axis, bound, lower == 0) for axis, limits in enumerate(xyz)
                 for lower, bound in enumerate(limits)]
        components = cut_body(solids[old_shell], limit)
        for j_part, comp in enumerate(components):
            name = f"F01-{i + 1}{j + 1}{k + 1}"
            if j_part:
                name += f"-{j_part + 1}"
            if comp.volume() * 1e9 < 100:
                omitted.append({"part": name, "volume_mm3": round(comp.volume() * 1e9, 3)})
                continue
            bm = to_bmesh(comp)
            obj, row = printable(bm, name, group, design, output)
            rows.append(row)
            obj["来源"] = SHELLS[old_shell]
            bm.free()
    return rows, omitted


# M2 profile simplified only for the 1:10 functional model. Design points give top/shoulder width and Z.
MODEL_PROFILES = [
    (-121.5, 38, 53, 49, 24),
    (-109, 60, 76, 65, 28),
    (-92, 82, 103, 76, 35),
    (-71, 92, 113, 85, 43),
    (-43, 96, 113, 86.5, 46),
    (0, 96, 113, 86.5, 47),
    (45, 94, 111, 86, 46),
    (67, 88, 106, 85, 48),
    (83, 78, 100, 83, 53),
    (97, 65, 88, 80, 64),
]


def model_panels(group, design, output):
    rows = []
    ranges = ((0, 4), (4, 7), (7, 9))
    for i, (a, b) in enumerate(ranges, 1):
        for side in (-1, 1):
            vv = []
            for j in range(a, b + 1):
                x, top, mid, z, bottom = MODEL_PROFILES[j]
                x += (design.shell_gap / 2 if j == a and a else 0)
                x -= (design.shell_gap / 2 if j == b and b < len(MODEL_PROFILES) - 1 else 0)
                y = design.shell_gap / 2
                vv.extend(((x, side * y, z), (x, side * top, z - 1.2),
                           (x, side * mid, z - 6), (x, side * mid, bottom)))
            ff = []
            for j in range(b - a):
                for k in range(3):
                    f = (j * 4 + k, (j + 1) * 4 + k, (j + 1) * 4 + k + 1, j * 4 + k + 1)
                    ff.append(f if side < 0 else tuple(reversed(f)))
            name = f"M01-{i}{'L' if side > 0 else 'R'}"
            template = mesh_object(name + "-surface", vv, ff, group, PALE)
            solid = template.modifiers.new("1.2 mm 壁厚", "SOLIDIFY")
            solid.thickness = 0.0012
            solid.offset = -1
            solid.use_even_offset = True
            dep = bpy.context.evaluated_depsgraph_get()
            evaluated = bpy.data.meshes.new_from_object(template.evaluated_get(dep), depsgraph=dep)
            bm = bmesh.new()
            bm.from_mesh(evaluated)
            bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
            bmesh.ops.triangulate(bm, faces=list(bm.faces), ngon_method="EAR_CLIP")
            _, row = printable(bm, name, group, design, output)
            rows.append(row)
            bm.free()
            bpy.data.objects.remove(template, do_unlink=True)
    return rows


def model_interior(groups):
    # Activity envelopes use native millimetres of the 1:10 version.
    for side in (-1, 1):
        def side_box(name, lo, hi, key, color):
            if side < 0:
                lo, hi = mirrored(lo, hi)
            return box(name + (" 左" if side > 0 else " 右"), lo, hi, groups[key], color)

        side_box("薄壁浮舱包络", (-100, 76, 21.2), (93, 109, 80.7), "M02 独立浮舱", TEAL)
        for x in (-28.2, 66.4):
            side_box(f"轮驱盒 X{x:g}", (x - 11, 38, 10), (x + 11, 52, 22), "M03 四轮驱动", METAL)
        side_box("有护网的微型推进盒", (-85, 59, 26.7), (-66, 76.1, 44.3), "M06 浮堰与推进", BLUE)
    box("电池电芯候选外包络", (-40.5, -17, 13.5), (3.5, 17, 25.5), groups["M07 电池"], SAND)
    box("托盘底板", (-44, -22.5, 12), (6, 22.5, 13.5), groups["M07 电池"], METAL)
    for lo, hi in [((-44, -22.5, 13.5), (6, -21, 28)), ((-44, 21, 13.5), (6, 22.5, 28)),
                   ((-44, -21, 13.5), (-42.5, 21, 28)), ((4.5, -21, 13.5), (6, 21, 28))]:
        box("可拆电池托盘壁", lo, hi, groups["M07 电池"], METAL)
    box("MCU 与驱动板包络", (-22, 37, 63), (19, 66, 77), groups["M08 电控"], TEAL)
    box("状态灯与轻型定位相机包络", (26, -17, 108), (47, 17, 135.1), groups["M12 感知"], GRAPHITE)
    box("小风机模块包络", (-61, -31, 35), (-41, -14, 53), groups["M05 吹吸头"], METAL)
    box("快拆吹吸头安装包络", (-66, -36, 5), (-43, 36, 10), groups["M05 吹吸头"], PALE)


def added_modules(scene, design):
    key = design.label
    s = design.scale
    bags = collection(scene, "M09 气囊盒与软管")
    deploy = collection(scene, "M09 气囊展开包络（默认隐藏）")
    deploy.hide_viewport = True
    deploy.hide_render = True
    for side in (-1, 1):
        lo, hi = design.air_box
        if side < 0:
            lo, hi = mirrored(lo, hi)
        label = "左" if side > 0 else "右"
        air_shell = box("折叠盒外包络 " + label, lo, hi, bags, ORANGE)
        air_shell["检查对象"] = "盒体包络。泵、阀、软管和囊体以供应件试装确认。"
        for x in (-390, 550):
            # Proposed over-deck supports avoid drilling through the sealed float compartments.
            y0 = side * 702
            y1 = side * 1267
            box(f"气囊跨肩支座 X{x:g} " + label, ((x - 22) * s, min(y0, y1) * s, 897 * s),
                ((x + 22) * s, max(y0, y1) * s, 921 * s), bags, METAL)
            yz0, yz1 = sorted((side * 738, side * 760))
            box(f"跨肩支座安装腿 X{x:g} " + label, ((x - 22) * s, yz0 * s, 734 * s),
                ((x + 22) * s, yz1 * s, 897 * s), bags, METAL)
            box(f"外侧落脚 X{x:g} " + label, ((x - 22) * s, min(side * 1243, y1) * s, 825 * s),
                ((x + 22) * s, max(side * 1243, y1) * s, 897 * s), bags, METAL)
        line_object("高位气管 " + label, [(-410 * s, side * 1230 * s, 810 * s),
                    (-360 * s, side * 1230 * s, 810 * s),
                    (-328 * s, side * 1220 * s, 735 * s)], max(0.65, 4 * s), bags, BLUE)
        lo, hi = design.airbag
        if side < 0:
            lo, hi = mirrored(lo, hi)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24)
        sphere = bpy.context.object
        sphere.name = "充气外形包络 " + label
        sphere.location = [(a + b) / 2000 for a, b in zip(lo, hi)]
        sphere.scale = [(b - a) / 2000 for a, b in zip(lo, hi)]
        for parent in list(sphere.users_collection):
            parent.objects.unlink(sphere)
        deploy.objects.link(sphere)
        sphere.data.materials.append(material(ORANGE))

    station = collection(scene, "M10 岸站浮动充电盒与 M11 换仓基准")
    x, y, z = design.charge_face
    w, h, depth = (247, 251, 66) if s == 1 else (28, 28, 13)
    tx = x + design.charge_gap
    tx_obj = box("发射端密封盒包络", (tx, y - w / 2, z - h / 2),
        (tx + depth, y + w / 2, z + h / 2), station, BLUE)
    front = tx + depth
    box("止挡支架包络", (front + 22 * s, y - w / 2 - 18 * s, z - h / 2 - 15 * s),
        (front + 38 * s, y + w / 2 + 18 * s, z + h / 2 + 15 * s), station, METAL)
    for ys, zs in product((-1, 1), repeat=2):
        yy, zz = y + ys * w * .38, z + zs * h * .38
        pts = [(front + 22 * s * k / 32, yy + 5 * s * math.sin(k * math.pi / 4),
                zz + 5 * s * math.cos(k * math.pi / 4)) for k in range(33)]
        line_object("浮动座弹性导向参考", pts, 1.4 * s, station, METAL)
    tx_obj["X / Y / Z 可调及角度（图纸候选）"] = list(design.charge_travel)
    tx_obj["端面间隙 mm"] = design.charge_gap
    if s != 1:
        box("车端密封接收盒", (x - 7, y - 14, z - 14), (x, y + 14, z + 14), station, TEAL)
    for y_start in (-1540, 1540):
        line_object("站口导向基准", [(a * s, y_start * s, 50 * s) for a in (-1750, 2350)], 4 * s, station, METAL)
    for jy in (0, 1050):
        box("托辊工作面包络", (950 * s, (jy - 200) * s, 282 * s),
            (2065 * s, (jy + 200) * s, 304 * s), station, METAL)

    routes = collection(scene, "M12 线束示意（可独立显示）")
    for name, points in PRIMARY["electrical"].items():
        if name == "power_shell":
            continue
        rgba = RED if name in ("battery_loom", "power_trunk") else BLUE
        line_object(name, [[a * s for a in p] for p in points],
                    max(0.6, 4 * s), routes, rgba)
    routes.hide_render = True


def project(obj, axes):
    points = set()
    for part in obj:
        if part.type != "MESH":
            continue
        world = part.matrix_world
        for v in part.data.vertices:
            w = world @ v.co
            points.add(tuple(round(w[axis] * 1000, 2) for axis in axes))
    vs = sorted(points)
    if len(vs) < 3:
        return vs
    return [vs[k] for k in convex_hull_2d([Vector(v) for v in vs])]


def projection_data(groups, tile_group):
    all_groups = groups | {"M01 外壳": tile_group}
    result = {}
    for name, group in all_groups.items():
        objects = group.objects
        if name == "M03 四轮驱动":
            by_quadrant = defaultdict(list)
            for item in objects:
                c = item.matrix_world @ (sum((Vector(v) for v in item.bound_box), Vector()) / 8)
                by_quadrant[str((c.x > 0, c.y > 0))].append(item)
        elif name == "M02 独立浮舱":
            by_quadrant = defaultdict(list)
            for item in objects:
                c = item.matrix_world @ (sum((Vector(v) for v in item.bound_box), Vector()) / 8)
                by_quadrant[str(c.y > 0)].append(item)
        else:
            by_quadrant = {name: objects}
        result[name] = [{axis: project(items, ab) for axis, ab in
                         (("top", (0, 1)), ("side", (0, 2)), ("front", (1, 2)))}
                        for items in by_quadrant.values()]
    return result


def check_full_battery():
    lo, hi = DESIGNS[0].battery
    skips = ("pack_", "battery_48V", "sealed_pack_enclosure", "power_feed_", "STAGE ")
    bounds = [Vector(tuple(v / 1000 for v in point)) for point in (lo, hi)]
    counts = defaultdict(list)
    # Conservative tray envelope swept from its datum to the service-trolley clearance.
    for obj in ORIGIN.objects:
        if obj.type != "MESH" or obj.hide_render or obj.name.startswith(skips):
            continue
        coords = [obj.matrix_world @ Vector(v) for v in obj.bound_box]
        low, high = [Vector([fn(v[k] for v in coords) for k in range(3)]) for fn in (min, max)]
        if not (low.x < bounds[1].x and high.x > bounds[0].x and
                low.y < bounds[1].y and high.y > bounds[0].y and
                low.z < bounds[1].z and high.z > -0.130):
            continue
        ev = obj.evaluated_get(ORIGINAL_DEPS)
        mesh = ev.to_mesh()
        tree = BVHTree.FromPolygons([obj.matrix_world @ v.co for v in mesh.vertices],
                                    [p.vertices[:] for p in mesh.polygons])
        for drop in range(0, 261, 2):
            vs = [Vector((x, y, z - drop / 1000))
                  for x, y, z in product(*zip(*bounds))]
            faces = ((0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1),
                     (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3))
            if BVHTree.FromPolygons(vs, faces).overlap(tree):
                counts[obj.name].append(drop)
        ev.to_mesh_clear()
    return {name: [steps[0], steps[-1]] for name, steps in counts.items()}


def set_view(scene):
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "MILLIMETERS"
    scene.world = bpy.data.worlds.new("Engineering studio")
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.clip_end = 250
                space.shading.type = "SOLID"
                space.shading.color_type = "MATERIAL"
                rv = space.region_3d
                rv.view_perspective = "ORTHO"
                rv.view_distance = 4.5 if scene.name.startswith("1:1 ") else .45
                rv.view_location = (0, 0, .43 if scene.name.startswith("1:1 ") else .043)
                rv.view_rotation = Vector((1.5, -2, 1.4)).to_track_quat("Z", "Y")


ORIGINAL_DEPS = bpy.context.evaluated_depsgraph_get()
bpy.context.view_layer.update()
source_battery = check_full_battery()
reference_meshes = {}
for name, prefixes in REFERENCES.items():
    reference_meshes[name] = [o for o in ORIGIN.objects
                              if o.type == "MESH" and not o.hide_render
                              and o.name.startswith(prefixes)]
print("Mechanical source objects:", {n: len(v) for n, v in reference_meshes.items()}, flush=True)
# Linked source objects can only be evaluated while the original scene is active.
for key, objects in reference_meshes.items():
    reference_meshes[key] = [(o.name, bpy.data.meshes.new_from_object(
        o.evaluated_get(ORIGINAL_DEPS), depsgraph=ORIGINAL_DEPS), o.matrix_world.copy()) for o in objects]

report = {}
for design, directory in zip(DESIGNS, ("F_1to1", "M_1to10")):
    root = OUTPUT / directory
    stl = root / "STL_mm"
    stl.mkdir(parents=True, exist_ok=True)
    scene = bpy.data.scenes.new(design.label + " 叶巡｜模块装配")
    bpy.context.window.scene = scene
    omitted = []
    tile_group = collection(scene, "M01 打印外罩（切换此组查看内部）")
    groups = {name: collection(scene, name) for name in REFERENCES}
    for key, meshes in reference_meshes.items():
        for name, mesh, world in meshes:
            if design.scale < 1 and (key in ("M02 独立浮舱", "M05 吹吸头", "M07 电池", "M08 电控", "M10 车端充电", "M12 感知")
                    or (key == "M06 浮堰与推进" and name.startswith("guarded_water"))
                    or (key == "M03 四轮驱动" and ("carrier" in name or "cable" in name))):
                continue
            if design.scale < 1 and key in ("M03 四轮驱动", "M04 清扫与输送") and len(mesh.vertices) < 160:
                continue
            target = mesh.copy()
            diffuse = [tuple(ma.diffuse_color) for ma in target.materials if ma]
            target.materials.clear()
            for rgba in diffuse:
                target.materials.append(material(rgba))
            if not diffuse:
                target.materials.append(material(METAL))
            target.transform(world)
            for v in target.vertices:
                v.co *= design.scale
            obj = bpy.data.objects.new(name, target)
            groups[key].objects.link(obj)
    if design.scale == 1:
        tiles, omitted = full_panels(tile_group, design, stl)
    else:
        model_interior(groups)
        tiles = model_panels(tile_group, design, stl)
    for group in groups.values():
        for item in group.objects:
            item["来源或用途"] = "RevM 几何或试制选型包络，详见图纸"
    added_modules(scene, design)
    bpy.context.view_layer.update()
    set_view(scene)
    report[directory] = {"尺寸和逻辑": audit(design), "打印件": tiles,
                         "正投影视图": projection_data(groups, tile_group),
                         "切分时剔除的微小碎片": omitted}
    if design.scale == 1:
        report[directory]["RevM 电池外包络下移的相交零件与下移区间_mm"] = source_battery
    # Save only the new scene in each deliverable so referenced original meshes do not travel.
    library_path = root / (directory + "_Yexun.blend")
    bpy.data.libraries.write(str(library_path), {scene}, fake_user=True, compress=True)

(OUTPUT / "geometry.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
