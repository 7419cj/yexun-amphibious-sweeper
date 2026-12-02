"""Blender 4.3.2. Sweep the rigid charging cartridge from both A0 assemblies, mm."""
import csv
import itertools
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

out = Path(__file__).resolve().parent
scene = bpy.context.scene
full = scene.name.startswith("1:1 ")
prefix = "整机" if full else "模型"
def lookup(names):
    return next(obj for obj in scene.objects if obj.name.startswith(names))
def points(obj):
    return [tuple(q * 1000 for q in obj.matrix_world @ v.co) for v in obj.data.vertices]

tx = lookup("发射端密封盒包络")
rx = lookup(("inductive_receiver_face", "车端密封接收盒"))
vertices = points(tx)
rverts = points(rx)
plane_x = max(x for x, y, z in rverts)
front = min(x for x, y, z in vertices)
cy, cz = [sum(p[k] for p in vertices)/len(vertices) for k in (1,2)]
face = [p for p in vertices if abs(p[0] - front) < .01]
assert len(face) == 4
# Rotation axes intersect at the centre of the transmitter face (zero coupling-plane displacement).
# Signed distance to the infinite receiver plane is a conservative corner clearance.
# With normal approaches through +/-3 or +/-0.8 and combined pitch and yaw, evaluate all limits.
ranges = (("A0", 3, 3), ("候选", 2, 1.5)) if full else (("A0", .8, 4), ("候选", .5, 1.5))
summary = {}
with (out / (prefix+"充电姿态扫掠.csv")).open("w", encoding="utf-8-sig",newline="") as stream:
    writer = csv.writer(stream)
    writer.writerow(("工况","轴向位移_mm","俯仰_deg","偏航_deg","最近角点至接收平面_mm","最远角点至接收平面_mm"))
    for name, dx, angle in ranges:
        low, high = math.inf, -math.inf
        count = 0
        for delta, pitch, yaw in itertools.product((-dx, 0, dx), range(-10,11), range(-10,11)):
            a,b = math.radians(pitch*angle/10), math.radians(yaw*angle/10)
            gaps = [front-plane_x+delta + math.cos(b)*math.sin(a)*(z-cz) - math.sin(b)*(y-cy) for x,y,z in face]
            low, high = min(low,min(gaps)), max(high,max(gaps))
            writer.writerow((name,delta,pitch*angle/10,yaw*angle/10,round(min(gaps),4),round(max(gaps),4)))
            count += 1
        summary[name] = {"姿态数":count, "轴向止边_mm":dx, "双轴各自角度止边_deg":angle,
                         "最小角隙_mm":round(low,4), "最大角隙_mm":round(high,4)}
assert summary["候选"]["最小角隙_mm"] > summary["A0"]["最小角隙_mm"]
summary.update({"名义中心面距_mm":round(front-plane_x,4),
                "车端接收盒下缘Z_mm":round(min(p[2] for p in rverts),4),
                "发射盒实际面宽高_mm":[round(max(p[k] for p in face)-min(p[k] for p in face),3) for k in (1,2)],
                "基准文件":Path(bpy.data.filepath).name,
                "边界":"在角度轴交于发射端面中心、刚体无变形的假设下，扫掠角点至无限平面有符号距离；未覆盖偏心时侧框、弹性座全行程干涉、耦合效率、磁通、异物和发热。"})
(out/(prefix+"充电几何.json")).write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(summary)
