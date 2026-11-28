"""Create a lightweight F12-ready photographic scene with a relative link to the M.2 master."""
from pathlib import Path
import bpy as b,sys
R=Path(__file__).resolve().parents[1];C=R/'_cache';C.mkdir(exist_ok=True)
master=R/'Yexun_M2_Design.blend'
if Path(b.data.filepath)!=master:raise ValueError('Open the M.2 master before building the linked rig')
recipe=(R/'源码/studio.py').read_text().replace('b.ops.render.render(write_still=True)','None')
args=sys.argv[:];sys.argv=['blender','--','final','studio']
ctx={'__file__':str(R/'源码/studio.py')};exec(compile(recipe,'Studio setup','exec'),ctx);sys.argv=args
s=b.context.scene
visible={o.name for o in s.objects if o.type in ('MESH','CURVE','FONT') and o.get('M_enabled',False) and not o.hide_render}
rig=[s.camera]+[o for o in s.objects if (o.type=='LIGHT' and not o.hide_render) or o.name.startswith('STAGE ')]
names=[o.name for o in rig];cam=s.camera.name;world=s.world.name
# The graphite stage uses a constant world; remove the disconnected HDRI node to keep this studio portable.
for nd in list(s.world.node_tree.nodes):
    if nd.type=='TEX_ENVIRONMENT' and not nd.outputs[0].is_linked:s.world.node_tree.nodes.remove(nd)
properties=(s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure)
rigfile=C/'studio_rig.blend';b.data.libraries.write(str(rigfile),set(rig+[s.world]),compress=True)
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.name='叶巡 M.2 · 产品摄影'
with b.data.libraries.load(str(rigfile),link=False) as (src,dst):
    dst.objects=names;dst.worlds=[world]
for o in dst.objects:s.collection.objects.link(o)
s.camera=b.data.objects[cam];s.world=b.data.worlds[world]
with b.data.libraries.load(str(master),link=True) as (src,linked):
    linked.objects=[n for n in src.objects if n in visible]
assembly=b.data.collections.new('总装引用 / M.2');s.collection.children.link(assembly)
for o in linked.objects:assembly.objects.link(o)
for lib in b.data.libraries:
    if Path(lib.filepath).name==master.name:lib.filepath='//'+master.name
s.render.engine='CYCLES';s.render.resolution_x,s.render.resolution_y,s.cycles.samples,s.view_settings.view_transform,s.view_settings.look,s.view_settings.exposure=properties
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.use_denoising=False
s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.filepath='//M2_Studio.png';s.frame_set(1)
s['用途']='F12 直接渲染。产品几何引用同目录 Yexun_M2_Design.blend。'
for screen in b.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA'
b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(R/'Yexun_M2_Studio.blend'),compress=True,relative_remap=False)
print('STUDIO_LINKED',len(visible),[lib.filepath for lib in b.data.libraries],flush=True)
