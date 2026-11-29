"""Create an assembly variant without modifying either authoring library."""
import bpy
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
original=bpy.context.scene
assembly=bpy.data.scenes.new('叶巡 / 多地表吹吸总装');assembly.world=original.world
assembly.unit_settings.system='METRIC'
vehicle=bpy.data.collections.new('01 整车 / 原侧吸渐变段和直管已拆下')
head=bpy.data.collections.new('02 土面适配件 / 罩板闭合')
assembly.collection.children.link(vehicle);assembly.collection.children.link(head)
for o in original.objects:
    if o.name in ('straight_riser','slot_transition'):continue
    if o.hide_render:continue
    vehicle.objects.link(o)
assembly.camera=original.camera;assembly.render.engine='CYCLES'
with bpy.data.libraries.load(str(root/'土面吹吸头.blend'),link=True) as (src,dst):
    dst.collections=[n for n in src.collections if n.startswith(('01 ','02 '))]
for col in dst.collections:
    for o in col.objects:
        instance=o.copy();head.objects.link(instance);instance.hide_render=False
bpy.context.window.scene=assembly
bpy.data.scenes.remove(original)
sys.path.insert(0,str(root))
from stream_form import replace_parts
replace_parts(assembly)
from cassette_interfaces import fit_vehicle
fit_vehicle(assembly)
from paved_brush import fit_vehicle as fit_main_brush
from paved_side import install as fit_side_brushes
from paved_belt import install as fit_conveyor
from paved_intake import install as fit_intake_joint
from low_profile_belt import install as fit_moulded_belt
from pickup_shoe import install as fit_pickup_guides

for group, build in [('主滚刷',fit_main_brush),('侧刷',fit_side_brushes),
                     ('斜输送带',fit_conveyor),('可拆吸头',fit_intake_joint),
                     ('斜输送带', fit_moulded_belt), ('斜输送带', fit_pickup_guides)]:
    previous=set(assembly.objects)
    build(assembly)
    for part in set(assembly.objects)-previous:
        if part.library is None:
            part['paved_group']=group
bpy.context.view_layer.update()
from hull_and_sensor import install as fit_hull_and_sensor
fit_hull_and_sensor(assembly)
from pdu_lid_seals import install as fit_lid_seals
fit_lid_seals(assembly)
bpy.context.preferences.filepaths.save_version=0
for lib in bpy.data.libraries:
    if Path(lib.filepath).name=='土面吹吸头.blend':
        lib.filepath='//土面吹吸头.blend'
    else:
        lib.filepath=bpy.path.relpath(bpy.path.abspath(lib.filepath),start=str(root))
bpy.ops.wm.save_as_mainfile(filepath=str(root/'叶巡_多地表清扫总装.blend'),compress=True,relative_remap=False)
