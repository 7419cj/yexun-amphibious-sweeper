"""Blender 4.3 wheel module installer. install(scene) applies only to the model A1."""
from pathlib import Path
from math import pi
import bpy
from mathutils import Matrix, Vector
ROOT=Path(__file__).resolve().parent/'CAD'/'M03'
GROUP='M03 A1｜模型D轴与独立轮支承'
RESTORE=('swept_spoke','roller_pin_','bearing_eye_','end_bush_','support_web_','keeper_')
LABELS={'motor-D':'输出D轴参考','spindle':'双扁空心轮轴','wheel-hub':'双扁轮毂',
  'hub-washer':'端面垫片','hub-M2':'M2端面锁紧螺钉','bush-in':'内侧法兰衬套','bush-out':'外侧法兰衬套',
  'front-cap':'输出薄端盖','cap-lugs':'盒内四角连接座','cap-screws':'端盖M1螺钉','torque-cradle':'扭矩反力鞍座',
  'hanger':'轮轴支架','stud':'支架穿框拉杆','nut':'拉杆两端螺母'}
OLD={'hub','axle','axle_cap','bearing_cartridge','planetary_housing','drive_motor','brake_endcap','fixed_drop_arm'}
def make_library(scene):
    """Run on RevL to bundle the six omitted wheel-support part families at model scale."""
    group=bpy.data.collections.new('M03 RevL wheel supports')
    dg=bpy.context.evaluated_depsgraph_get()
    for tag in ('FL','FR','RL','RR'):
        for family in RESTORE:
            verts=[];faces=[]
            for obj in scene.objects:
                if not obj.name.startswith(f'L.Wheel.{tag}.'+family):
                    continue
                eval_obj=obj.evaluated_get(dg);m=eval_obj.to_mesh()
                offset=len(verts)
                verts.extend(tuple((obj.matrix_world@v.co)*.1) for v in m.vertices)
                faces.extend([i+offset for i in f.vertices] for f in m.polygons)
                eval_obj.to_mesh_clear()
            assert verts, (tag,family)
            m=bpy.data.meshes.new(tag+family);m.from_pydata(verts,[],faces);m.update()
            part=bpy.data.objects.new('M03 RevL '+tag+' '+family,m);group.objects.link(part)
    bpy.data.libraries.write(str(ROOT/'RevL-roller-support.blend'),{group},compress=True)
def bbox_mid(o):
    verts=[o.matrix_world@Vector(v)*1000 for v in o.bound_box]
    return [(min(v[i] for v in verts)+max(v[i] for v in verts))/2 for i in range(3)]
def frame_hole(frame,x,z,sign):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48,radius=.00091,depth=.027,
                 location=(x*.001,sign*.039,z*.001),rotation=(pi/2,0,0))
    cutter=bpy.context.object
    mod=frame.modifiers.new('A1 支承螺杆通孔','BOOLEAN');mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=frame
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
def install(scene):
    """Input is an A1 1:10 candidate with all four 5139 envelopes already located. Return collection."""
    if scene.collection.children.get(GROUP):
        return scene.collection.children[GROUP]
    motors=[o for o in scene.objects if o.name.startswith('5139本体包络')]
    if len(motors)!=4:
        raise ValueError('A1 1:10 scene must have four motor envelopes')
    group=bpy.data.collections.new(GROUP);scene.collection.children.link(group)
    for obj in list(scene.objects):
        if ((obj.name.startswith('L.Wheel.') and obj.name.split('.')[3] in OLD) or
            obj.name.startswith('输出轴外圆参考') or
            (obj.name.startswith('端盖毛坯待配孔') and abs(bbox_mid(obj)[1])>40)):
            bpy.data.objects.remove(obj,do_unlink=True)
    with bpy.data.libraries.load(str(ROOT/'RevL-roller-support.blend'),link=False) as (src,dst):
        dst.objects=[n for n in src.objects if n.startswith('M03 RevL ')]
    for obj in dst.objects:
        group.objects.link(obj);obj['用途']='继承轮辐、滚子销及支承的几何参考，须评估缩尺制造。'
    for motor in motors:
        cx,cy,cz=bbox_mid(motor)
        sign=1 if cy>0 else -1
        front=cx<0;kind='front' if front else 'rear'
        tag=('F' if front else 'R')+('R' if sign>0 else 'L')
        frame=next(o for o in scene.objects if o.name.startswith('rail_' if front else 'rear_wheel_mount_riser') and bbox_mid(o)[1]*sign>0)
        for dx in ((-3.35,3.35) if front else (-2.45,2.45)):
            frame_hole(frame,cx+dx,36.60 if front else 34.35,sign)
        frame['轮架安装孔']='M1.6 拉杆配 Ø1.82 通孔，实体孔；需量具复测边距'
        for key,title in LABELS.items():
            file=key+'-'+kind if key in ('hanger','stud','nut') else key
            bpy.ops.wm.stl_import(filepath=str(ROOT/(file+'.stl')),global_scale=.001,use_scene_unit=False,forward_axis='Y',up_axis='Z')
            obj=bpy.context.selected_objects[0]
            obj.name='M03 '+tag+' '+title
            obj.location.x+=cx*.001
            obj.data.transform(Matrix.Diagonal((1,sign,1,1)))
            if sign<0:
                obj.data.flip_normals()
            obj.data.materials.append(motor.active_material)
            obj['构件']=key;obj['轮位']=tag
            for parent in list(obj.users_collection):
                parent.objects.unlink(obj)
            group.objects.link(obj)
    bpy.context.view_layer.update()
    return group
if __name__=='__main__' and bpy.data.filepath.endswith('Yexun_L_Master.blend'):
    make_library(bpy.context.scene)
