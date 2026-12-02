"""Read the Blender assemblies back without the original asset libraries.

Run as a Blender background script on each exported .blend.
"""

import json
from pathlib import Path

import bpy
from mathutils import Vector


def bounds_mm(obj):
    points = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    return [[round(1000 * limit(p[i] for p in points), 3) for i in range(3)]
            for limit in (min, max)]


bpy.context.view_layer.update()
scene = bpy.context.scene
path = Path(bpy.data.filepath)
assert scene.name.startswith(("1:1 ", "1:10 ")), scene.name
assert not bpy.data.libraries
assert all(not obj.library for obj in scene.objects)
report = json.loads((path.parents[1] / "geometry.json").read_text())[path.parent.name]
stl_parts = {row["part"] for row in report["打印件"]}
actual_parts = {obj.name for group in scene.collection.children if "打印外罩" in group.name
                for obj in group.objects}
assert stl_parts == actual_parts

tx = next(obj for obj in scene.objects if obj.name.startswith("发射端密封盒包络"))
rx = next(obj for obj in scene.objects if obj.name.startswith(("inductive_receiver_face", "车端密封接收盒")))
gap = round(bounds_mm(tx)[0][0] - bounds_mm(rx)[1][0], 3)
expected = 19.5 if scene.name.startswith("1:1 ") else 3.0
assert abs(gap - expected) < .001, (gap, expected)

bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(path), compress=True)
output = {"场景": scene.name, "物件数": len(scene.objects), "外部资源库数": len(bpy.data.libraries),
          "充电窗端面间隙_mm": gap, "装配中的打印件数": len(actual_parts)}
path.with_name("Blender_重开核对.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n")
print(output)
