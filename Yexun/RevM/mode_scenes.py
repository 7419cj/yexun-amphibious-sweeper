"""Product photographs of three working media. All product parts come from the assembled Blender model."""
from pathlib import Path
import math,random,sys,bpy
from mathutils import Vector
root=Path(__file__).resolve().parent
scene=bpy.context.scene
mode=sys.argv[-1]
asset_root=next(base for base in (root.parents[1],root.parent) if (base/'源程序/render.py').is_file())
recipe=asset_root/'源程序/render.py'
ctx={'__file__':str(recipe)}
sys.argv=['blender','--','final']
exec(compile(recipe.read_text().split('for name in args[1:]:')[0],str(recipe),'exec'),ctx)
stage,ground,poly,material=[ctx[k] for k in ('stage','ground','poly','material')]
stage('water' if mode=='water' else 'hero')
rng=random.Random({'water':217,'stone':352,'soil':419}[mode])
def scatter_leaves(positions):
    # Each lamina has a raised midrib, curved edges and a separate slender petiole.
    verts=[];faces=[];shade=[]
    materials=[material('fallen alder / '+str(i),c,.42,130,.001) for i,c in enumerate(((.36,.078,.014),(.48,.20,.022),(.20,.055,.018),(.48,.32,.071),(.24,.126,.025)))]
    for x,y,z in positions:
        l=rng.uniform(.067,.145);w=l*rng.uniform(.21,.32);a=rng.uniform(-math.pi,math.pi)
        curl=rng.uniform(.002,.009);k=rng.randrange(len(materials));start=len(verts)
        for u,half in [(0,.018),(.13,.40),(.29,.83),(.48,1),(.69,.86),(.85,.51),(1,.009)]:
            for side in (-1,0,1):
                v=w*half*side
                verts.append((x+u*l*math.cos(a)-v*math.sin(a),y+u*l*math.sin(a)+v*math.cos(a),
                              z+.001+(1-abs(side))*curl*half+curl*(u-.44)**2+abs(side)*.001))
        for j in range(6):
            for h in (0,1):
                p=start+j*3+h;faces.append((p,p+1,p+4,p+3));shade.append(k)
        base=len(verts)
        for u,v in ((-.16,0),(.15,-.009),(.72,0),(.15,.009)):
            verts.append((x+u*l*math.cos(a)-v*l*math.sin(a),y+u*l*math.sin(a)+v*l*math.cos(a),
                          z+.0016+curl*max(0,1-abs(u-.45)*2)))
        faces.append((base,base+1,base+2,base+3));shade.append(3)
    obj=poly('seasonal leaves',verts,faces,materials[0])
    for m in materials[1:]:obj.data.materials.append(m)
    for f,k in zip(obj.data.polygons,shade):f.material_index=k
def look(pos,point,lens):
    c=scene.camera;c.location=pos;c.rotation_euler=(Vector(point)-c.location).to_track_quat('-Z','Y').to_euler();c.data.lens=lens
def earth_material():
    m=material('compacted loam',(.19,.116,.064),.91,180,.007)
    nt=m.node_tree;shader=nt.nodes.get('Principled BSDF');tex=nt.nodes.new('ShaderNodeTexNoise')
    coord=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(coord.outputs['Object'],tex.inputs[0]);tex.inputs['Scale'].default_value=21
    ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].color=(.045,.036,.021,1);ramp.color_ramp.elements[1].color=(.27,.168,.071,1)
    nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs[0],shader.inputs['Base Color']);return m
if mode=='water':
    for o in list(scene.objects):
        if o.name.startswith('STAGE far bank'):bpy.data.objects.remove(o,do_unlink=True)
    ground('far water',-160,160,3.799,160,.62157,ctx['water'])
    pts=[(rng.uniform(1.06,3.8),rng.gauss(.05,.43),.624) for i in range(64)]
    pts.extend((rng.uniform(.93,1.17),rng.uniform(-.15,.20),.6235) for i in range(9))
    scatter_leaves(pts)
    look((5.45,-4.28,3.18),(.35,.01,.69),65)
    title='工况_水面迎叶'
else:
    for o in list(scene.objects):
        if o.name.startswith(('STAGE quay','STAGE lake','STAGE curb','STAGE autumn leaf')):bpy.data.objects.remove(o,do_unlink=True)
    if mode=='stone':
        ground('bedding',-65,65,-65,65,-.011,ctx['stone'])
        slabs=[material('honed granite '+str(i),c,.81,240,.0038) for i,c in enumerate(((.256,.248,.222),(.277,.272,.245),(.244,.241,.222),(.267,.255,.233)))]
        for i in range(-10,11):
            for j in range(-7,8):
                xx=1.16*j+(i%2)*.58;yy=.52*i
                ground('paving joint',xx+.004,xx+1.156,yy+.004,yy+.516,-.002,rng.choice(slabs))
        pts=[(rng.uniform(-2.75,-1.02),rng.gauss(-.12,.57),.001) for k in range(44)]
        look((-4.12,-4.46,2.48),(-.26,-.06,.47),59)
        title='工况_铺装刷吸'
    else:
        soil=earth_material();ground('bare ground',-65,65,-65,65,-.004,soil)
        verts=[];faces=[]
        for _ in range(930):
            x=rng.uniform(-4.2,4.2);y=rng.uniform(-3.7,3.7);r=rng.uniform(.003,.018);n=len(verts)
            for a in range(5):
                v=math.tau*a/5;verts.append((x+r*math.cos(v),y+.67*r*math.sin(v),-.003))
            verts.append((x+.12*r,y+.09*r,-.002+.65*r));faces.extend((n+j,n+(j+1)%5,n+5) for j in range(5))
        poly('soil aggregate',verts,faces,material('fine gravel',(.19,.165,.124),.84))
        verts=[];faces=[];shades=[]
        for k in range(8400):
            x=rng.uniform(-7,7);y=rng.uniform(1.26+.15*math.sin(x*2),4.8)
            w=rng.uniform(.002,.0055);h=rng.uniform(.028,.073);p=len(verts)
            verts.extend(((x-w,y,-.002),(x+w,y,-.002),(x+rng.uniform(-.019,.019),y+.014,h)))
            faces.append((p,p+1,p+2));shades.append(rng.randrange(3))
        obj=poly('verge',verts,faces,material('late grass',(.12,.14,.038),.81))
        for c in ((.156,.162,.054),(.075,.104,.035)):obj.data.materials.append(material('field grass',c,.87))
        for face,i in zip(obj.data.polygons,shades):face.material_index=i
        pts=[(rng.uniform(-2.54,-.96),rng.uniform(-1.14,.91),.0014) for k in range(52)]
        look((-4.27,-3.95,2.44),(-.25,-.05,.47),60)
        title='工况_裸土吹吸'
    scatter_leaves(pts)
scene.cycles.samples=22;scene.view_settings.exposure=-.42
scene.render.resolution_x=1500;scene.render.resolution_y=920
scene.render.filepath=str(root/(title+'.jpg'));bpy.ops.render.render(write_still=True)
