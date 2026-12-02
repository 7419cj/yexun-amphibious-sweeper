"""In Blender run install(scene, 'F' or 'M') after opening either A0 assembly.
Restored vendor-independent geometry is loaded from one local, self-contained library.
"""
from pathlib import Path

import bpy
from mathutils import Matrix

ROOT = Path(__file__).resolve().parent
SOURCE_NAMES = ('washthrough_floor_screen','inlet_float_weir','side_grille_seal',
                'screen_rest_','screen_guide_','float_saddle_','dual_bay_partition',
                'floor_nut_', 'floor_fastener_')
MODULE = 'M06 A1｜侧筛、底筛与可动浮堰'


def make_library(scene):
    group=bpy.data.collections.new('M06 reference')
    dg=bpy.context.evaluated_depsgraph_get()
    for obj in scene.objects:
        if obj.hide_render or obj.type!='MESH' or not obj.name.startswith(SOURCE_NAMES):
            continue
        mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        mesh.transform(obj.matrix_world)
        mesh.materials.clear()
        item=bpy.data.objects.new('RevM-source-'+obj.name,mesh)
        group.objects.link(item)
    assert len(group.objects)>=10
    bpy.data.libraries.write(str(ROOT/'CAD'/'RevM-M06.blend'),{group},compress=True)


def install(scene, tag):
    """Return installed collection; call before saving the new assembly."""
    if tag not in ('F','M'):
        raise ValueError('scale tag must be F or M')
    existing=scene.collection.children.get(MODULE)
    if existing:
        return existing
    scale=1 if tag=='F' else .1
    group=bpy.data.collections.new(MODULE)
    scene.collection.children.link(group)
    with bpy.data.libraries.load(str(ROOT/'CAD'/'RevM-M06.blend'),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n.startswith('RevM-source-')]
    for obj in dst.objects:
        name=obj.name.removeprefix('RevM-source-')
        if any(member.name==name for member in scene.objects):
            bpy.data.objects.remove(obj,do_unlink=True)
            continue
        obj.name=name+'｜RevM'
        obj.data.transform(Matrix.Diagonal((scale,scale,scale,1)))
        group.objects.link(obj)
    for filename, name in [('side-screen','M06｜可抽侧筛 A1'),('bin-stops','M06｜固定仓壁支点 A1')]:
        bpy.ops.wm.stl_import(filepath=str(ROOT/'CAD'/(tag+'-M06-'+filename+'.stl')),global_scale=.001,
                              use_scene_unit=False,forward_axis='Y',up_axis='Z')
        part=bpy.context.selected_objects[0]
        part.name=name
        for parent in list(part.users_collection):
            parent.objects.unlink(part)
        group.objects.link(part)
        part['用途']='几何原型。压力、抽出、污堵需台架验证。'
    return group

if __name__=='__main__' and bpy.data.filepath.endswith('叶巡_多地表清扫总装.blend'):
    make_library(bpy.context.scene)
