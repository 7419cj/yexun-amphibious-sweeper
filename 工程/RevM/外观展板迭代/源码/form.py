"""Build M.2 as an independent native Blender assembly from the tagged M master (metres)."""
from pathlib import Path
import bpy as b,json,math
from mathutils import Vector as V
R=Path(__file__).resolve().parents[1];base=R.parent;s=b.context.scene
if Path(b.data.filepath).name!='Yexun_M_Master.blend':raise ValueError('Open Rev M first')
source=b.data.texts['RevM_views.py'].as_string();exec(source,{'selected_view':'hero'})
col=b.data.collections.new('M.2 / replaceable fascia');s.collection.children.link(col)
def rgb(h):
    c=[int(h[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in c)+(1,)
def mat(n,h,metal,rough):
    m=b.data.materials.new('M.2 / '+n);m.diffuse_color=rgb(h);m.use_nodes=True;nt=m.node_tree;bs=nt.nodes['Principled BSDF'];bs.inputs['Base Color'].default_value=rgb(h);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
    tex=nt.nodes.new('ShaderNodeTexNoise');tc=nt.nodes.new('ShaderNodeTexCoord');nt.links.new(tc.outputs['Object'],tex.inputs['Vector']);tex.inputs['Scale'].default_value=1600
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.12;bump.inputs['Distance'].default_value=.00012;nt.links.new(tex.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
    return m
graph=mat('basalt powder coat','363b3c',.38,.31);copper=mat('satin copper-orange coating','bd683d',.58,.30);rub=mat('moulded elastomer','252c2c',.06,.58);letter=mat('ceramic identification','e3d9c7',.12,.39)
def new(n,data,ma,group='nose'):
    o=b.data.objects.new('M2.'+n,data);col.objects.link(o);data.materials.append(ma);o['M_enabled']=True;o['M_rest_location']=list(o.location);o['M2_panel']=group;return o
def grid(n,func,ma,nx,ny,thick=0,group='nose'):
    vs=[func(i/nx,j/ny) for j in range(ny+1) for i in range(nx+1)]
    fs=[(i+(nx+1)*j,i+1+(nx+1)*j,i+1+(nx+1)*(j+1),i+(nx+1)*(j+1)) for j in range(ny) for i in range(nx)]
    me=b.data.meshes.new(n);me.from_pydata(vs,[],fs);me.update()
    o=new(n,me,ma,group)
    for p in me.polygons:p.use_smooth=True
    if thick:
        mod=o.modifiers.new('Panel return','SOLIDIFY');mod.thickness=thick;mod.offset=0
        mod=o.modifiers.new('Edge break','BEVEL');mod.width=.0012;mod.segments=3
    return o
from mathutils.bvhtree import BVHTree
front=b.data.objects['M.Skin.nose'];mt=front.matrix_world.copy();surface=BVHTree.FromObject(front,b.context.evaluated_depsgraph_get())
def project(y,z,offset):
    p,n,_,distance=surface.ray_cast(mt.inverted()@V((-2,y,z)),mt.inverted().to_3x3()@V((1,0,0)))
    if p is None:raise ValueError((y,z))
    n=(mt.to_3x3().inverted().transposed()@n).normalized()
    if n.x>0:n=-n
    return mt@p+n*offset
# The finish boundary follows the shoulder, rises toward the rear and wraps across the low inlet.
original=b.data.objects['M.Skin.nose'].active_material
skin=original.copy();skin.name='M.2 / porcelain above graphite water jacket';nt=skin.node_tree;bs=nt.nodes.get('Principled BSDF')
geo=nt.nodes.new('ShaderNodeNewGeometry');se=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Position'],se.inputs[0])
def mathnode(op,a,bv):
    q=nt.nodes.new('ShaderNodeMath');q.operation=op
    for i,val in enumerate((a,bv)):
        if isinstance(val,(int,float)):q.inputs[i].default_value=val
        else:nt.links.new(val,q.inputs[i])
    return q.outputs[0]
height=mathnode('ADD',.431,mathnode('MULTIPLY',.054,se.outputs['X']))
height=mathnode('ADD',height,mathnode('MULTIPLY',.028,mathnode('ABSOLUTE',se.outputs['Y'],0)))
mask=mathnode('LESS_THAN',se.outputs['Z'],height)
mix=nt.nodes.new('ShaderNodeMixRGB');mix.inputs[1].default_value=rgb('e6dbca');mix.inputs[2].default_value=rgb('303637');nt.links.new(mask,mix.inputs[0]);nt.links.new(mix.outputs[0],bs.inputs['Base Color'])
for name in ('nose','service','aft'):
    o=b.data.objects['M.Skin.'+name]
    for ms in o.material_slots:ms.material=skin
for o in list(s.objects):
    if o.name.startswith(('M.Skin.service_id_band','M.Skin.front_code','M.Skin.direction_bar','M.Skin.application','M.Skin.model_family')):b.data.objects.remove(o,do_unlink=True)
def front_point(u,v,sgn,offset=0):
    t=u*u*(3-2*u);bottom=.471+.024*t;top=.567+.138*t
    y=.043+.97*u+(.037*(1-v)*(1-u))-.034*v*u
    return project(sgn*y,bottom+(top-bottom)*v,offset)
for side in (-1,1):
    grid('front guard '+str(side),lambda u,v:front_point(u,v,side,.0042+.0017*math.sin(math.pi*v)),graph,44,12,.003)
    # Three raised wear ribs at each shoulder are registered against the actual bent surface.
    for k in range(3):
        def rib(u,v):
            t=.66+k*.080+.032*u+.042*v
            return front_point(t,.14+.66*v,side,.007+.005*math.sin(math.pi*u)*math.sin(math.pi*v))
        grid('wear rib '+str((side,k)),rib,rub,8,12,.0017)
    grid('return highlight '+str(side),lambda u,v:front_point(.03+.9*u,.946+.025*v,side,.0066),copper,44,2,.0012)
# Side scuff panel conforming to the planar lower shoulder, with folded contour and trough.
for side in (-1,1):
    def flank(u,v):
        a=.04+.96*u;rise=math.sin(math.pi*u)**.7
        x=-.94+1.79*a+.035*v;z=.307+.053*u+(.038+.069*rise)*v
        return (x,side*(1.132+.008*math.sin(math.pi*v)*rise),z)
    grid('flank sacrificial strip '+str(side),flank,graph,55,9,.002,'service')
    def inset(u,v):
        x,y,z=flank(.14+.61*u,.52+.07*v);return(x,y+side*.0019,z)
    grid('flank copper index '+str(side),inset,copper,40,2,.001,'service')
def lettering(n,string,y,z,size,ma):
    c=b.data.curves.new(n,'FONT');c.body=string;c.size=size;c.align_x='CENTER';c.align_y='CENTER';c.space_character=1.10
    o=new(n,c,ma);p=project(y,z,.009);a=project(y+.001,z,.009)-p;a=-a.normalized()
    up=(project(y,z+.001,.009)-p).normalized()
    from mathutils import Matrix
    no=a.cross(up).normalized();up=no.cross(a).normalized()
    o.rotation_euler=Matrix((a,up,no)).transposed().to_euler();o.location=p;o['M_rest_location']=list(p)
lettering('nose designation','Y E X U N',-.39,.539,.045,letter)
lettering('classification','AMPHIBIOUS   /   M',.41,.539,.021,letter)
exec(compile((R/'源码/trim.py').read_text(),'trim.py','exec'))
# Exploded pose uses the same world translation as its parent shell section.
source=source.replace('if skin:delta=',"""if n.startswith('M2.'):
            show=o.get('M2_panel')!='bonnet'
            delta=(-.55,.45,1.04) if o.get('M2_panel')=='nose' else (0,.57,1.16)
        if skin:delta=""")
txt=b.data.texts['RevM_views.py'];txt.clear();txt.write(source)
cam=s.camera.copy();cam.data=cam.data.copy();col.objects.link(cam);cam.name='M2.View.lakeside'
target=V((-.04,0,.58));direction=V((-4.4,-5,1.98)).normalized()
cam.data.lens=70;cam.location=target+direction*4.75*70/36;cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
shots=json.loads(s['RevM_cameras']);shots['lakeside']=[cam.name,1];s['RevM_cameras']=json.dumps(shots)
exec(source,{'selected_view':'lakeside'})
s.render.engine='CYCLES';s.render.filepath='//lakeside.jpg';b.context.preferences.filepaths.save_version=0
b.ops.wm.save_as_mainfile(filepath=str(R/'Yexun_M2_Design.blend'),compress=True)
