"""M.2 art direction. Reuse the M projector, material library and repeatable light rig."""
from pathlib import Path
import sys,math,random,json
import bpy as b
from mathutils import Vector as V
R=Path(__file__).resolve().parents[1];base=R.parent
old=(base/'源程序/render.py').read_text()
# Initialise the established photographic rig only; output and camera choices below are local to this edition.
old=old[:old.index('for name in args[1:]:')].replace("out=M/('预览' if preview else '终图')","out=R/('预览' if preview else '渲染')")
old=old.replace("ma=b.data.materials.get('M | warm porcelain powder coat')","ma=b.data.materials.get('M.2 / porcelain above graphite water jacket') or b.data.materials.get('M | warm porcelain powder coat')")
scope={'__file__':str(base/'源程序/render.py'),'R':R}
exec(compile(old,'RevM photographic library','exec'),scope)
globals().update({k:v for k,v in scope.items() if not k.startswith('__')})
rng=random.Random(1289)
def stonework():
    grout=material('expansion joints',(.057,.058,.052),.85)
    for j in range(-7,6):
        pos=j*.82
        if pos<1.50:ground('joint',-7,7,pos,pos+.005,-.0018,grout)
        for i in range(-4,6):
            x=(i+.5*(j%2))*1.45
            if pos<1.45:ground('staggered joint',x,x+.0045,pos,min(pos+.82,1.55),-.0017,grout)
def reeds():
    reed=material('copper reed stalk',(.18,.107,.044),.6)
    gold=material('reed plume',(.39,.25,.099),.83)
    vs=[];fs=[];pl=[];pf=[]
    for cluster in (-5,-3.7,2.8,4.4,6.8):
        for j in range(34):
            x=cluster+rng.gauss(0,.32);y=3.72+rng.gauss(0,.085);h=rng.uniform(.29,.77);dx=rng.uniform(-.07,.045)
            z0=.60
            idx=len(vs);vs.extend([(x-.002,y,z0),(x+.002,y,z0),(x+dx+.0015,y+.013,z0+h),(x+dx-.0015,y+.013,z0+h)]);fs.append(tuple(range(idx,idx+4)))
            idx=len(pl);pl.extend([(x+dx,y,z0+h-.02),(x+dx+.013,y,z0+h+.058),(x+dx-.027,y,z0+h+.15),(x+dx-.018,y,z0+h+.055)]);pf.append(tuple(range(idx,idx+4)))
    poly('reeds',vs,fs,reed);poly('plumes',pl,pf,gold)
def ripples():
    # Deform the actual surface normal with gently stretched waves superposed on wind ripples.
    nt=water.node_tree;bs=nt.nodes.get('Principled BSDF');norm=bs.inputs['Normal'];base_socket=norm.links[0].from_socket
    nt.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.023,.065,.063,1)
    wave=nt.nodes.new('ShaderNodeTexWave');wave.wave_type='BANDS';wave.bands_direction='Y';wave.inputs['Scale'].default_value=3.1;wave.inputs['Distortion'].default_value=7;wave.inputs['Detail Scale'].default_value=.8
    tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],wave.inputs['Vector'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.17;bump.inputs['Distance'].default_value=.009
    nt.links.new(base_socket,bump.inputs['Normal']);nt.links.new(wave.outputs['Color'],bump.inputs['Height']);nt.links.new(bump.outputs[0],norm)
ripples()
def litter():
    # Fallen lanceolate leaves gather along the expansion line and at the intake.
    rng=random.Random(6021)
    for j in range(110):
        x=rng.uniform(-3.7,2.4);y=rng.gauss(1.32,.24) if j<70 else rng.uniform(-1.46,.72)
        if j>=70:x=rng.uniform(-1.88,-1.32)
        if abs(x)<1.16 and abs(y)<1.14:continue
        angle=rng.uniform(0,math.tau);sz=rng.uniform(.052,.103);vs=[]
        for u,w in [(0,0),(.21,.115),(.48,.169),(.73,.129),(1,0)]:
            for v in (-w,0,w):
                a=(u-.5)*sz;d=v*sz
                vs.append((x+math.cos(angle)*a-math.sin(angle)*d,y+math.sin(angle)*a+math.cos(angle)*d,(.001 if y<1.55 else -.113)+.035*abs(d)+.0021*math.sin(u*2.4)))
        poly('windrow',vs,[(3*i+j,3*i+j+1,3*i+j+4,3*i+j+3) for i in range(4) for j in (0,1)],rng.choice(leaves))
for name in args[1:]:
    macro=name in ('nose_detail','deck_detail')
    comparison=name in ('before','after')
    exec(b.data.texts['RevM_views.py'].as_string(),{'selected_view':'hero' if comparison or macro else 'lakeside' if name=='studio' else name})
    if macro:
        at,dr,width=(((-1.11,-.73,.564),(-4.4,-3.1,2.2),.84) if name=='nose_detail' else ((.625,-.29,1.133),(-2.2,-3.9,3.9),.79))
        cam=s.camera.copy();cam.data=cam.data.copy();s.collection.objects.link(cam);cam.name='M2 camera '+name;cam.data.lens=82;direction=V(dr).normalized();cam.location=V(at)+direction*width*82/36;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler();s.camera=cam
    for lamp in list(s.objects):
        if lamp.name.startswith('M2 / '):b.data.objects.remove(lamp,do_unlink=True)
    stage('side' if comparison else 'hero' if name=='lakeside' else name)
    s.view_settings.exposure=.1
    for o in s.objects:
        if o.type=='LIGHT' and o.name in ('M softbox key','M rim','M longbox'):
            power={'M softbox key':590,'M rim':760,'M longbox':310}[o.name]
            o.data.energy=power
    if name=='lakeside':
        stonework();litter();s.view_settings.exposure=-.25
        back.inputs['Strength'].default_value=.72
        key=b.data.objects['M softbox key'];key.data.energy=320
        b.data.objects['M rim'].data.energy=580
    if name=='studio':
        # Graphite sweep with two long reflected strips, warm on the intake, cool on the far shoulder.
        for o in list(s.objects):
            if o.name.startswith('STAGE '):b.data.objects.remove(o,do_unlink=True)
        sweep=material('charcoal photographic sweep',(.019,.027,.028),.55,105,.0007)
        ground('graphite cyclorama',-160,160,-160,160,-.006,sweep)
        back.inputs['Color'].default_value=(.24,.27,.29,1);back.inputs['Strength'].default_value=.47
        for label,loc,aim,power,colour,length,height in [
            ('M2 / copper edge',(-2.8,2.1,2.95),(0,0,.48),520,(1,.69,.41),4.2,.43),
            ('M2 / white strip',(2.25,-2.75,3.8),(0,0,.7),610,(.78,.91,1),5.0,.26)]:
            area(label,loc,aim,length,power,colour);ob=b.data.objects[label];ob.data.shape='RECTANGLE';ob.data.size=length;ob.data.size_y=height
        s.view_settings.exposure=-.60
    if name=='water':reeds()
    s.cycles.samples=5 if preview else 24
    width=760 if preview else 2280 if name in ('lakeside','studio') else 1840 if name in ('hero','water','exploded') else 1200
    ratio=.56 if name in ('lakeside','studio') else .86 if name=='exploded' else .47 if name in ('lock','withdraw','tip') else .64
    s.render.resolution_x=width;s.render.resolution_y=int(width*ratio)
    s.render.filepath=str(out/(name+'.jpg'));b.ops.render.render(write_still=True)
    print('M2_SHOT',name,s.cycles.samples,width,s.render.resolution_y,flush=True)
