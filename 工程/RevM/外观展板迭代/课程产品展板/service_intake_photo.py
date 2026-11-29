"""Produce the fixed-camera service sequence, plus native, half-sectioned coupling insets."""
from pathlib import Path
import json
import hashlib
import math
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

def photograph(original,model,states,groups,motions,spring_points,parts,out):
    import bpy
    from mathutils import Vector
    from bpy_extras.object_utils import world_to_camera_view
    graph=bpy.context.evaluated_depsgraph_get()
    copies=[]
    for name,ob in parts.items():
        if not (name.startswith('Intake.') or any(c.name.startswith('02 土面适配件') for c in ob.users_collection)):continue
        m=bpy.data.meshes.new_from_object(ob.evaluated_get(graph),depsgraph=graph);m.transform(ob.matrix_world)
        copies.append((name,m))
    studio=bpy.data.scenes.new('维修操作 / 固定机位')
    bpy.context.window.scene=studio
    main=bpy.data.collections.new('装配关系');detail=bpy.data.collections.new('气动接头剖切')
    studio.collection.children.link(main);studio.collection.children.link(detail)
    product={};section={}
    keep=('快接','滑套复位','弹簧止推圈','母座沟槽止挡卡环')
    bpy.ops.mesh.primitive_cube_add(size=1,location=(-.458,-.626,.139))
    cutter=bpy.context.object;cutter.dimensions=(.16,.10,.22)
    bpy.context.view_layer.objects.active=cutter;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    for name,mesh in copies:
        ob=bpy.data.objects.new('总装摄影 / '+name,mesh);main.objects.link(ob);product[name]=ob
        short=name.removeprefix('Intake.')
        if not short.startswith(keep) or (short.startswith('快接锁珠') and short!='快接锁珠1'):continue
        obj=bpy.data.objects.new('剖切摄影 / '+short,mesh.copy());detail.objects.link(obj);section[name]=obj
        if short=='快接锁珠1':continue
        modifier=obj.modifiers.new('半剖 / 保留内侧半部','BOOLEAN')
        modifier.object=cutter;modifier.operation='INTERSECT';modifier.solver='EXACT'
        dg=bpy.context.evaluated_depsgraph_get()
        cut_mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(dg),depsgraph=dg)
        obj.modifiers.clear();obj.data=cut_mesh
    bpy.data.objects.remove(cutter,do_unlink=True)
    studio.render.engine='CYCLES';studio.cycles.samples=36;studio.cycles.use_denoising=False
    if sys.platform=='darwin':
        cp=bpy.context.preferences.addons['cycles'].preferences
        try:
            cp.compute_device_type='METAL';cp.get_devices()
            for device in cp.devices:device.use=device.type=='METAL'
            if any(device.use for device in cp.devices):studio.cycles.device='GPU'
        except TypeError:pass
    studio.render.resolution_percentage=100;studio.render.image_settings.file_format='JPEG'
    studio.render.image_settings.quality=95;studio.view_settings.view_transform='AgX';studio.view_settings.exposure=-.42
    world=bpy.data.worlds.new('深青灰摄影棚');world.use_nodes=True;studio.world=world
    bg=world.node_tree.nodes.get('Background');bg.inputs[0].default_value=(.105,.131,.128,1);bg.inputs[1].default_value=.65
    def facing(o,pt):o.rotation_euler=(pt-o.location).to_track_quat('-Z','Y').to_euler()
    origin=Vector((-.510,-.560,.13))
    for n,v,power,size,color in [('顶侧软箱',(.025,-.25,.37),8,.32,(1,.93,.83)),('侧缘',(.27,.11,.13),4,.23,(.72,.87,1)),('软白反光',(-.29,-.08,.11),6,.33,(.94,1,.97))]:
        lamp=bpy.data.lights.new(n,'AREA');lamp.shape='DISK';lamp.energy=power;lamp.size=size;lamp.color=color
        ob=bpy.data.objects.new(n,lamp);studio.collection.objects.link(ob);ob.location=origin+Vector(v);facing(ob,origin)
    camera=bpy.data.objects.new('维修视点',bpy.data.cameras.new('维修摄影'));studio.collection.objects.link(camera);studio.camera=camera
    camera.data.clip_start=.001
    selections=[('锁紧',states[0][1]),('退锁',next(st for role,st in states if role=='托架下移、公插解锁' and abs(st['drop']-2.)<1e-4)),('分离',next(st for role,st in states if role=='托架下移' and abs(st['drop']-52)<1e-4))]
    coord={'总装SHA256':hashlib.sha256(model.read_bytes()).hexdigest()}
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        spring_refs={ob:[v.co.copy() for v in ob.data.vertices] for subset in (product,section) for n,ob in subset.items() if groups[n]=='spring'}
        for index,(phase,st) in enumerate(selections):
            trans=motions(st)
            for subset in (product,section):
                for n,ob in subset.items():
                    if groups[n]=='spring':
                        for v,p in zip(ob.data.vertices,spring_points(spring_refs[ob],st['lift'])):v.co=p
                    else:ob.matrix_world=trans[groups[n]]
            # Section picture and action picture use the same group transforms.
            for view in ('总装','球锁剖视'):
                main.hide_render=view!='总装';detail.hide_render=view!='球锁剖视'
                if view=='总装':
                    target=Vector((-.505,-.556,.103))
                    camera.location=target+Vector((1,-1.05,.73)).normalized()*.64
                    facing(camera,target);camera.data.type='PERSP';camera.data.lens=80
                    studio.render.resolution_x=840;studio.render.resolution_y=520
                else:
                    target=Vector((-.458,-.576,.145));camera.location=target+Vector((0,.22,.007))
                    facing(camera,target);camera.data.type='ORTHO';camera.data.ortho_scale=.046
                    studio.render.resolution_x=340;studio.render.resolution_y=295
                bpy.context.view_layer.update()
                if view=='总装':
                    points={'螺母':('外nut',(-.529,-.583,.1475)),'套筒':('sleeve',(-.447,-.588,.141)),
                            '公插':('head',(-.458,-.585,.121))}
                else:
                    points={'球':('ball1',(-.458+.009922,-.576,.1389))}
                coords={}
                for key,(g,q) in points.items():
                    uv=world_to_camera_view(studio,camera,trans[g]@Vector(q));coords[key]=[uv.x,1-uv.y]
                coord[f'{index}_{view}']=coords
                studio.render.filepath=str(root/f'{index}_{view}.jpg');bpy.ops.render.render(write_still=True)
        (root/'layout.json').write_text(json.dumps(coord,ensure_ascii=False))
        subprocess.run(['python3',str(Path(__file__).resolve()),'--compose',str(root),str(out)],check=True)

def compose(root,out):
    from PIL import Image,ImageDraw,ImageFont
    root=Path(root);out=Path(out)
    coords=json.loads((root/'layout.json').read_text())
    oidn=os.environ.get('OIDN_DENOISE') or shutil.which('oidnDenoise')
    if oidn:
        import cv2
        import numpy as np
        for f in root.glob('*.jpg'):
            raw=cv2.imread(str(f)).astype(np.float32)/255;src=root/'r.pfm';dst=root/'c.pfm'
            cv2.imwrite(str(src),raw)
            subprocess.run([oidn,'--ldr',str(src),'--srgb','-o',str(dst),'--threads','4','--affinity','0'],check=True,stdout=subprocess.DEVNULL)
            clean=cv2.imread(str(dst),cv2.IMREAD_UNCHANGED)
            cv2.imwrite(str(f),np.uint8(np.clip(clean*.93+raw*.07,0,1)*255+.5),[cv2.IMWRITE_JPEG_QUALITY,95])
    regular=next(p for p in [Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'),Path('/System/Library/Fonts/PingFang.ttc')] if p.is_file())
    bold=regular.with_name('NotoSansCJK-Bold.ttc');bold=bold if bold.is_file() else regular
    def font(n,b=False):return ImageFont.truetype(str(bold if b else regular),n)
    img=Image.new('RGB',(1890,886),'#f7f3ea');draw=ImageDraw.Draw(img)
    ink='#182e29';gray='#405246';orange='#ac4f29';light='#cad2c8'
    def text(x,y,st,size,color=ink,b=False):draw.text((x,y),st,font=font(size,b),fill=color,anchor='lt')
    text(44,25,'侧吸模块的拆装',51,ink,True);text(46,103,'车辆停机、断能、泄压后上维修架，移动托台承住吸头。',25,gray)
    draw.line((44,153,1846,153),fill=ink,width=2)
    panel=[('01   识别操作件','铜橙色环套位于回风母座。','两边星形螺母把下法兰压在固定叉口。','闭锁时，滑套内壁限制钢球外移。'),
           ('02   松栓、上提锁套','从螺柱端看，手拧螺母逆时针退五圈。','将两侧摆栓外翻，朝车体上提铜套。','保持上提，公插肩部把钢球顶入让位槽。'),
           ('03   托住下移','托台带动公插与吸头下移，脱开后外移。','复装先上提套、顶升吸头，再放套、锁栓。','弹簧使套筒复位，缩口使钢球留在母座。')]
    for i,item in enumerate(panel):
        x=44+605*i;w=588;y=228;h=364
        text(x,175,item[0],31,ink,True)
        main=Image.open(root/f'{i}_总装.jpg').convert('RGB').resize((w,h),Image.Resampling.LANCZOS)
        img.paste(main,(x,y));points=coords[f'{i}_总装']
        key=('螺母','套筒','公插')[i];cx=x+points[key][0]*w;cy=y+points[key][1]*h
        draw.ellipse((cx-8,cy-8,cx+8,cy+8),outline='#ffeccc',width=3)
        text(x,617,item[1],22,ink);text(x,657,item[2],21,gray)
        thumbnail=Image.open(root/f'{i}_球锁剖视.jpg').convert('RGB').resize((135,117),Image.Resampling.LANCZOS)
        tx,ty=x,712;img.paste(thumbnail,(tx,ty))
        u,v=coords[f'{i}_球锁剖视']['球'];gx=tx+135*u;gy=ty+117*v
        draw.ellipse((gx-6,gy-6,gx+6,gy+6),outline='#ffd383',width=2)
        text(x+148,726,'球锁纵剖',20,orange,True)
        # Leave enough width to use two lines at a phone-readable size.
        line=item[3];pivot=13 if i==2 else 12
        text(x+148,762,line[:pivot],19,ink);text(x+148,792,line[pivot:],19,ink)
    text(45,850,'名义装配动作  ·  指腹和工具空间、解锁力、压紧力及密封均需样机复核。',19,gray)
    meta=Image.Exif();meta[270]='Yexun RevM service sequence. Native assembly SHA256 '+coords['总装SHA256']
    img.save(out/'吸头快拆操作三步.jpg',quality=94,subsampling=0,exif=meta)
if __name__=='__main__' and len(sys.argv)>1 and sys.argv[1]=='--compose':compose(sys.argv[2],sys.argv[3])
