"""Cycles product photography. Run with RevM master, -- preview|final shot names."""
from pathlib import Path
from math import sin,cos,pi
import bpy as b,sys,math,random,json
from mathutils import Vector
M=Path(__file__).resolve().parents[1];s=b.context.scene
args=sys.argv[sys.argv.index('--')+1:];preview=args[0]=='preview';out=M/('预览' if preview else '终图');out.mkdir(exist_ok=True)
s.render.engine='CYCLES';s.cycles.device='CPU'
device='CPU'
if sys.platform=='darwin':
    cp=b.context.preferences.addons['cycles'].preferences
    try:
        cp.compute_device_type='METAL';cp.get_devices()
        for dev in cp.devices:dev.use=dev.type=='METAL'
        if any(dev.use for dev in cp.devices):s.cycles.device='GPU';device='Metal'
    except TypeError:pass
s.view_settings.view_transform='AgX';s.view_settings.exposure=0.1;s.view_settings.gamma=1
s.cycles.max_bounces=4;s.cycles.diffuse_bounces=2;s.cycles.glossy_bounces=2;s.cycles.samples=3 if preview else 22
s.cycles.use_denoising=False;s.render.film_transparent=False
s.render.image_settings.file_format='JPEG';s.render.image_settings.color_mode='RGB';s.render.image_settings.quality=94
s.render.resolution_percentage=100
for o in s.objects:
    if o.type=='LIGHT':o.hide_render=True
world=b.data.worlds.new('M day / neutral stage');world.use_nodes=True;s.world=world;wn=world.node_tree
env=wn.nodes.new('ShaderNodeTexEnvironment');env.image=b.data.images.load(str(M/'素材/autumn_park_1k.hdr'))
back=wn.nodes.get('Background')
def material(name,col,rough,scale=0,depth=.005,metal=0):
    ma=b.data.materials.new(name);ma.use_nodes=True;nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal
    if scale:
        tex=nt.nodes.new('ShaderNodeTexCoord');noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=scale
        nt.links.new(tex.outputs['Object'],noise.inputs[0]);bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.27;bump.inputs['Distance'].default_value=depth
        nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    return ma
stone=material('fine basalt path',(.23,.215,.19),.84,245,.004)
curb=material('granitic kerb',(.36,.34,.29),.7,130,.005)
water=material('lake / reflection',(.023,.097,.104),.155,23,.022,.42)
floor=material('matte warm studio',(.72,.71,.67),.74)
leaves=[material('litter '+str(i),c,.48,130,.001) for i,c in enumerate(((.44,.14,.021),(.28,.062,.014),(.66,.32,.045),(.18,.07,.023)))]
def poly(n,vs,fs,ma):
    me=b.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update();o=b.data.objects.new('STAGE '+n,me);s.collection.objects.link(o);me.materials.append(ma);return o
def ground(n,x0,x1,y0,y1,z,ma):
    return poly(n,[(x0,y0,z),(x1,y0,z),(x1,y1,z),(x0,y1,z)],[(0,1,2,3)],ma)
def area(n,pos,aim,size,power,color):
    lamp=b.data.lights.new(n,'AREA');o=b.data.objects.new(n,lamp);s.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector(aim)-o.location).to_track_quat('-Z','Y').to_euler();lamp.shape='DISK';lamp.size=size;lamp.energy=power;lamp.color=color
area('M softbox key',(-3,-4,5),(0,0,.5),5,590,(1,.91,.8));area('M rim',(1,3,4),(0,0,.6),4,760,(.82,.91,1));area('M longbox',(4,-2,3),(1,0,.4),4,310,(1,.96,.9))
def leafmesh(seed,z_fn):
    rng=random.Random(seed)
    for j in range(75):
        x=rng.uniform(-3.5,3.5);y=rng.uniform(-2.8,3.0);z=z_fn(x,y)
        if z is None:continue
        sz=rng.uniform(.026,.064);a=rng.uniform(-pi,pi);curl=rng.uniform(.001,.008);vs=[]
        for u,half in [(0,0),(.23,.19),(.52,.24),(.78,.16),(1,0)]:
            for h in (-half,0,half):
                xx=(u-.5)*sz*2;yy=h*sz*2;vs.append((x+xx*cos(a)-yy*sin(a),y+xx*sin(a)+yy*cos(a),z+.0015+curl*(u-.3)**2+abs(h)*.008))
        faces=[(i*3+j,i*3+j+1,i*3+j+4,i*3+j+3) for i in range(4) for j in (0,1)]
        poly('autumn leaf',vs,faces,rng.choice(leaves))
def wet_coating(n):
    ma=b.data.materials.get('M | warm porcelain powder coat')
    if not ma:return
    nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');rough=bs.inputs['Roughness']
    if not nt.nodes.get('waterline roughness'):
        base=rough.links[0].from_socket
        geo=nt.nodes.new('ShaderNodeNewGeometry');sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Position'],sep.inputs[0])
        noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=85;nt.links.new(geo.outputs['Position'],noise.inputs[0])
        mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.024;nt.links.new(noise.outputs['Fac'],mul.inputs[0])
        add=nt.nodes.new('ShaderNodeMath');add.operation='ADD';nt.links.new(sep.outputs['Z'],add.inputs[0]);nt.links.new(mul.outputs[0],add.inputs[1])
        gate=nt.nodes.new('ShaderNodeMath');gate.name='waterline roughness';gate.operation='LESS_THAN';nt.links.new(add.outputs[0],gate.inputs[0])
        mix=nt.nodes.new('ShaderNodeMixRGB');nt.links.new(gate.outputs[0],mix.inputs[0]);nt.links.new(base,mix.inputs[1]);mix.inputs[2].default_value=(.115,.115,.115,1);nt.links.new(mix.outputs[0],rough)
    nt.nodes['waterline roughness'].inputs[1].default_value=.655 if n=='water' else -1
def stage(n):
    wet_coating(n)
    for o in list(s.objects):
        if o.name.startswith('STAGE '):b.data.objects.remove(o,do_unlink=True)
    for l in list(back.inputs['Color'].links):wn.links.remove(l)
    if n in ('hero','water'):
        wn.links.new(env.outputs[0],back.inputs['Color']);back.inputs['Strength'].default_value=.45
    else:
        back.inputs['Color'].default_value=(.78,.80,.83,1);back.inputs['Strength'].default_value=.54
    if n=='hero':
        ground('quay',-170,170,-160,1.65,-.003,stone);ground('lake',-170,170,1.65,170,-.115,water)
        ground('curb',-160,160,1.56,1.7,.0,curb);leafmesh(76,lambda x,y: -.001 if y<1.54 else -.114)
    elif n=='water':
        ground('lake',-160,160,-160,3.8,.62158,water);ground('far bank',-160,160,3.8,170,.68,stone)
        leafmesh(32,lambda x,y: .622 if abs(y)>1.12 or abs(x)>1.3 else None)
    elif n not in ('exploded','pdu','wheel','fov'):
        ground('product sweep',-150,150,-150,150,-.008,floor)
    else:ground('product sweep',-150,150,-150,150,{'pdu':.59,'wheel':-.01,'exploded':-.15,'fov':-.10}[n],floor)
for name in args[1:]:
    exec(b.data.texts['RevM_views.py'].as_string(),{'selected_view':name})
    stage(name)
    s.render.resolution_x=(640 if preview else (1664 if name in ('hero','water','exploded') else 1136))
    s.render.resolution_y=int(s.render.resolution_x*(.86 if name=='exploded' else .73 if name in ('wheel','fov') else .64 if name not in ('lock','withdraw','tip') else .47))
    s.render.filepath=str(out/(name+'.jpg'));b.ops.render.render(write_still=True)
    print('M_SHOT',device,name,s.cycles.samples,s.render.resolution_x,flush=True)
