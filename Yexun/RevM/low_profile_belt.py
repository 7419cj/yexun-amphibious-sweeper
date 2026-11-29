"""Interchangeable moulded low-rib conveyor belt for the installed RevM conveyor.

install(scene) and restore(scene) exchange complete bill-of-material configurations, preserving
the original mesh datablocks. Base and ribs are contact-mesh partitions of one vulcanised belt.
All profile dimensions are design assumptions in mm. This script does not save the assembly.
"""

import math
import bpy
from mathutils import Vector

PREFIX = "Paved.Belt."
BASE = PREFIX + "闭环输送带"
RIB = PREFIX + "横挡板."
OLD = "M04_高挡条版本原网格"
LOW = "M04_共硫化低筋版本网格"
PART = "M04_低筋整带"
HEIGHT = 6.5
ROOT_WIDTH = 14.0
TOP_WIDTH = 6.0
HEEL_RADIUS = 1.2
CROWN_RADIUS = 0.8
END_RUN = 12.0
REVISION = 2


def profile():
    """Closed XZ profile, beginning at the tangent point of the left concave root fillet."""
    dx = (ROOT_WIDTH - TOP_WIDTH) / 2
    dz = HEIGHT - CROWN_RADIUS - HEEL_RADIUS
    alpha = math.atan2(dz, dx) + math.asin((CROWN_RADIUS + HEEL_RADIUS) / math.hypot(dx, dz))
    half = [
        (
            -ROOT_WIDTH / 2 + HEEL_RADIUS * math.sin(alpha * i / 12),
            HEEL_RADIUS * (1 - math.cos(alpha * i / 12)),
        )
        for i in range(13)
    ]
    for i in range(13):
        angle = alpha * (1 - i / 12)
        half.append(
            (
                -TOP_WIDTH / 2 - CROWN_RADIUS * math.sin(angle),
                HEIGHT - CROWN_RADIUS + CROWN_RADIUS * math.cos(angle),
            )
        )
    return half + [(-x, z) for x, z in reversed(half)]


def objects(scene):
    return [scene.objects[BASE]] + [scene.objects[RIB + str(i)] for i in range(17)]


def vertices_mm(obj):
    return [obj.matrix_world @ v.co * 1000 for v in obj.data.vertices]


def frame(scene):
    def centre(n):
        o = scene.objects[PREFIX + n]
        return sum((o.matrix_world @ Vector(v) for v in o.bound_box), Vector()) * 125

    tail, head = centre("从动鼓.筒体"), centre("主动鼓.筒体")
    tangent = (head - tail).normalized()
    normal = Vector((-tangent.z, 0, tangent.x))
    band = scene.objects[BASE]
    outer = max((v - tail).dot(normal) for v in vertices_mm(band))
    return tail, head, tangent, normal, outer


def rubber():
    """Shared, dielectric matte rubber. Noise is defined in object-space metres."""
    name = "M04 整带 / 模压哑光耐水橡胶（选型待定）"
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    graph = mat.node_tree
    shader = graph.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (0.035, 0.038, 0.034, 1)
    shader.inputs["Roughness"].default_value = 0.71
    shader.inputs["Metallic"].default_value = 0
    shader.inputs["Specular IOR Level"].default_value = 0.29
    shader.inputs["Coat Weight"].default_value = 0
    texture = graph.nodes.new("ShaderNodeTexNoise")
    texture.inputs["Scale"].default_value = 1200
    texture.inputs["Detail"].default_value = 2
    coords = graph.nodes.new("ShaderNodeTexCoord")
    graph.links.new(coords.outputs["Object"], texture.inputs["Vector"])
    rough = graph.nodes.new("ShaderNodeMapRange")
    rough.inputs["To Min"].default_value = 0.64
    rough.inputs["To Max"].default_value = 0.76
    graph.links.new(texture.outputs["Fac"], rough.inputs["Value"])
    graph.links.new(rough.outputs["Result"], shader.inputs["Roughness"])
    bump = graph.nodes.new("ShaderNodeBump")
    bump.inputs["Distance"].default_value = 0.00005
    bump.inputs["Strength"].default_value = 0.10
    graph.links.new(texture.outputs["Fac"], bump.inputs["Height"])
    graph.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    return mat


def tapered_rib(section, ymin, ymax):
    """Closed triangle/quad skin. Tip and underface lie exactly on the belt surface.

    A quarter ellipse rounds each end in plan. Smoothstep preserves zero slope both at the
    central crest and at the tip. Shared tip vertices avoid zero-area caps.
    """
    stages = (0.05, 0.10, 0.16, 0.23, 0.31, 0.39, 0.48, 0.57, 0.66, 0.75, 0.84, 0.92, 1.0)
    samples = [(ymin + END_RUN * s, s) for s in stages]
    samples.extend((ymax - END_RUN * s, s) for s in reversed(stages))
    vertices = [(0, ymin, 0)]
    faces = []
    count = len(section)
    prev = None

    def face(indices, edge):
        faces.append((indices, edge != count - 1))

    for y, s in samples:
        width = math.sqrt(s * (2 - s))
        height = s * s * (3 - 2 * s)
        first = len(vertices)
        vertices.extend((width * x, y, height * z) for x, z in section)
        for j in range(count):
            k = (j + 1) % count
            if prev is None:
                face((0, first + k, first + j), j)
            else:
                face((prev + j, prev + k, first + k, first + j), j)
        prev = first
    tip = len(vertices)
    vertices.append((0, ymax, 0))
    for j in range(count):
        face((prev + j, prev + (j + 1) % count, tip), j)
    return vertices, faces


def install(scene):
    items = objects(scene)
    if all(ob.get(PART) for ob in items):
        if all(ob.data.get("M04_筋型修订") == REVISION for ob in items):
            return
        restore(scene)
    if any(ob.get(PART) for ob in items):
        raise ValueError("Partial low-rib belt assembly")
    tail, head, t, n, outer = frame(scene)
    section = profile()
    mat = rubber()
    for i, ob in enumerate(items):
        if OLD not in ob:
            ob[OLD] = ob.data
        if LOW in ob and ob[LOW].get("M04_筋型修订") == REVISION:
            ob.data = ob[LOW]
            ob[PART] = True
            continue
        if i == 0:
            mesh = ob.data.copy()
            mesh.name = "M04 低筋整带 / 承载基层"
        else:
            points = vertices_mm(ob)
            along = [(p - tail).dot(t) for p in points]
            u = (min(along) + max(along)) / 2
            ymin, ymax = min(p.y for p in points), max(p.y for p in points)
            centre = tail + u * t + outer * n
            inv = ob.matrix_world.inverted()
            xyz, patches = tapered_rib(section, ymin, ymax)
            verts = [inv @ ((centre + t * x + n * z + Vector((0, y, 0))) * 0.001) for x, y, z in xyz]
            mesh = bpy.data.meshes.new("M04 低筋整带 / 两端渐薄横筋 " + str(i - 1))
            mesh.from_pydata(verts, [], [idx for idx, _ in patches])
            mesh.update()
            for poly, (_, smooth) in zip(mesh.polygons, patches):
                poly.use_smooth = smooth
            ob["M04_筋中心距尾鼓切点_mm"] = round(u, 4)
        mesh.materials.clear()
        mesh.materials.append(mat)
        mesh["BOM"] = "一件共硫化成形低筋闭环带；计算模型沿硫化面分区"
        mesh["M04_筋型修订"] = REVISION
        mesh["M04_假设截面_mm"] = (
            "中央筋高6.5，根部切点宽14，顶部切点宽6，根R1.2，冠R0.8。每侧端部12渐薄至带面。"
        )
        mesh["M04_假设收头_mm"] = END_RUN
        mesh["M04_换带检修"] = (
            "电源隔离、托住带鼓、左右张紧座同步释张；根筋与带基整体更换，外侧拆卸通道与复张待样机。"
        )
        ob[LOW] = mesh
        ob.data = mesh
        ob[PART] = True
    bpy.context.view_layer.update()


def restore(scene):
    for ob in objects(scene):
        if ob.get(PART):
            ob.data = ob[OLD]
            ob[PART] = False
    bpy.context.view_layer.update()
