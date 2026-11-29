"""Build an independent Rev M master from Rev L, using original assembly coordinates."""
from pathlib import Path
import bpy as b,bmesh,sys,math,json,os
import numpy as np
from mathutils import Vector as V, Matrix
from math import sin,cos,pi
M=Path(__file__).resolve().parents[1]; L=M.parent/'RevL'; s=b.context.scene;s.frame_set(1)
if Path(b.data.filepath).name!='Yexun_L_Master.blend':
    raise RuntimeError('Start Blender with ../RevL/Yexun_L_Master.blend')
original=b.data.texts['结构视图.py'].as_string()
exec(original,{})
new=b.data.collections.new('Rev M | production design');s.collection.children.link(new)
# Reuse the established millimetre-based part builder without executing Rev L modifications.
src=(L/'build.py').read_text()
exec(src[src.index('def v(a)'):src.index('new=b.data.collections')])
exec(src[src.index('def hexrgb'):src.index('iv=mat(')].replace("'L | '","'M | '"))
st=None
exec(src[src.index('def link('):src.index('# Preserve the below-chassis')])
X=(1,0,0);Y=(0,1,0);Z=(0,0,1);NX=(-1,0,0);NY=(0,-1,0)
iv=mat('warm porcelain powder coat','DED3BE',.39,.31)
gr=mat('graphite satin coating','38343B',.48,.38)
cu=mat('copper orange trim','B85A31',.58,.32)
al=mat('brushed aluminium','ABB3B4',.81,.30)
st=mat('passivated stainless','B8BDBB',.84,.25)
blk=mat('EPDM and cable jacket','25252A',.02,.56)
pcb=mat('safety PCB','244E45',.13,.48)
red=mat('power / emergency','9E362D',.09,.4)
yellow=mat('warning and HV marking','EDB44D',.10,.44)
white=mat('identification print','F6E9D5',.04,.42)
blue=mat('instrument cable','405A71',.12,.43)
def finish(ma,stretch,rough,amplitude):
    nt=ma.node_tree;bs=nt.nodes.get('Principled BSDF');tex=nt.nodes.new('ShaderNodeTexCoord')
    q=nt.nodes.new('ShaderNodeVectorMath');q.operation='MULTIPLY';q.inputs[1].default_value=stretch
    nt.links.new(tex.outputs['Generated'],q.inputs[0]);noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=24
    nt.links.new(q.outputs[0],noise.inputs['Vector']);r=nt.nodes.new('ShaderNodeValToRGB')
    r.color_ramp.elements[0].color=(rough*.65,)*3+(1,);r.color_ramp.elements[1].color=(rough*1.25,)*3+(1,)
    nt.links.new(noise.outputs['Fac'],r.inputs[0]);nt.links.new(r.outputs[0],bs.inputs['Roughness'])
    bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.10;bump.inputs['Distance'].default_value=amplitude
    nt.links.new(noise.outputs['Fac'],bump.inputs['Height']);nt.links.new(bump.outputs[0],bs.inputs['Normal'])
for ma,stretch,r,a in [(iv,(3,3,3),.32,.00011),(al,(1,37,22),.28,.00009),(gr,(7,6,6),.4,.0001),(st,(2,28,21),.24,.00005)]:finish(ma,stretch,r,a)
materials={'iv':iv,'gr':gr,'cu':cu,'st':st,'al':al,'blk':blk}
# Split the real outer skin into manufacturing sections. Clip in world space, bound and cap section edges.
skin=b.data.objects['continuous_body_skin']
def clip_panel(name,minimum,maximum):
    o=skin.copy();o.data=skin.data.copy();new.objects.link(o);o.name='M.Skin.'+name
    bm=bmesh.new();bm.from_mesh(o.data)
    for x,sign in [(minimum,1),(maximum,-1)]:
        if x is None:continue
        world=o.matrix_world;pt=world.inverted()@V((x*.001,0,0));nr=world.to_3x3().transposed()@V((sign,0,0))
        r=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0000001,plane_co=pt,plane_no=nr.normalized(),clear_inner=True)
        edges=[e for e in r['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and e.is_boundary]
        if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
    bm.to_mesh(o.data);bm.free();o.data.update()
    for ms in o.material_slots:
        if ms.material:ms.material=iv
    return o
nose=clip_panel('nose',None,-710.8);mid=clip_panel('service',-709.2,669.2);tail=clip_panel('aft',670.8,None)
b.data.objects.remove(skin,do_unlink=True)
prefix='M.Skin.'
# Wet-jacket louver openings through the side skin; independent float walls remain sealed.
for k in (-1,1):
    cut(mid,block('forming_tool',(-465,k*1130,699),(190,55,35),blk,2))
    for i in range(8):
        xx=-545+i*23
        plate('louver_blade'+str(k)+'_'+str(i),(xx,1135*k,700),X,Z,(0,k,0),[(-8,-11),(-5,-15),(8,12),(6,16)],7,al,1)
    for xx,zz in [(-829,623),(-607,696),(-335,704),(254,675)]:bolt('cheek_fix'+str(k)+'_'+str(xx),(xx,1136*k,zz),(0,k,0),4,st)
    cable('shoulder_coachline'+str(k),[(-942,1136*k,552),(-789,1136*k,614),(-611,1136*k,677),(-360,1136*k,689),(232,1136*k,669)],1.8,cu)
    pad('data_plate'+str(k),(420,k*1131.5,652),X,Z,(0,k,0),158,55,5,2.2,gr,.7)
    label('side_identity'+str(k),'YEXUN   /   M',(420,k*1133.2,660),(1 if k<0 else -1,0,0),Z,13,white)
    label('side_legend'+str(k),'AMPHIBIOUS SERVICE UNIT',(420,k*1133.2,641),(1 if k<0 else -1,0,0),Z,5.5,white)
    for xx in (-390,550):
        cut(mid,block('eye_opening',(xx,k*702,866),(56,19,18),blk,2))
        # Split seal around the through-eye on the non-pressure outer jacket.
        seal=pad('eye_boot'+str(k)+str(xx),(xx,k*702,866),X,Y,Z,75,36,8,4,blk,.5)
        cut(seal,block('eye_slot',(xx,k*702,866),(52,12,14),blk,1))
        for dx in (-26,26):
            for dy in (-22,22):bolt('foot_fastener'+str((k,xx,dx,dy)),(xx+dx,k*702+dy,743),Z,5.5,st)
    # Flush deck pull over the existing service lid, with a shrouded finger recess.
    pad('pull_well'+str(k),(115,934*k,866.3),X,Y,Z,163,46,15,3.3,gr,.7)
    cable('folding_pull'+str(k),[(55,934*k,869),(65,934*k,879),(165,934*k,879),(175,934*k,869)],4,al)
    label('bay_title'+str(k),'FLOAT   /   SERVICE',(300,934*k,867),X,Y,13,gr)
# CAD interfaces with analytic STEP, independent parts in Blender.
cache=np.load(M/'_cache/interfaces.npz');names=json.loads((M/'制造接口/零部件清单.json').read_text())
for n,r in names.items():
    prefix='M.CAD.';me=b.data.meshes.new(n);me.from_pydata((cache[n+'v']*.001).tolist(),[],cache[n+'f'].tolist());me.update()
    obj=link(n,me,materials[r['material']]);obj['module']=r['group']
    me.set_sharp_from_angle(angle=.58)
    for f in me.polygons:f.use_smooth=True
prefix='M.Wheel.'
for x in (-282,664):
    for k in (-1,1):
        for dist in (61,75):
            for i in range(10):
                ang=2*pi*i/10
                p=(x+21.8*cos(ang),k*(545-dist),155+21.8*sin(ang))
                cylinder('rolling_element'+str((x,k,dist,i)),p,Y,2.05,7,st,.35,12)
        # Bulkhead connector and strain-relieved lead attached to the rear end of each fixed motor.
        cylinder('motor_cable_gland'+str((x,k)),(x+29,k*(545-211),181),(1,0,0),7,13,al,1,16)
        cable('traction_harness'+str((x,k)),[(x+33,k*334,181),(x+58,k*327,198),(x+65,k*346,256),(x+40,k*350,322)],3.8,blk)
# Power centre. Benchmarks distinguish vendor outline dimensions from project mounting assumptions.
prefix='M.PDU.'
remove(('power_contactor_envelope','power_stud_','power_driver_envelope','power_driver_fin_','power_fuse_envelope'))
pad('contactor_foot',(-59,458,643),X,Y,Z,84,58,7,5,gr)
lathe('EV200_reference_body',(-59,458,645),Z,[(1,0),(25.97,0),(25.97,43),(23,50),(23,53),(1,53)],gr,72)
for j,xx in enumerate((-80,-38)):
    cylinder('actuator_insulator'+str(j),(xx,458,699),Z,10,12,blk,2)
    cylinder('M8_power_terminal'+str(j),(xx,458,710),Z,4,18,st,.65)
    cylinder('nut'+str(j),(xx,458,708),Z,7.3,6,st,.7,6)
    bolt('contactor_foot_fix'+str(j),(-59+(-1 if j==0 else 1)*34.14,458,647),Z,4.5,st)
label('K1_id','K1   EV200',(-59,458,701),X,Y,5,white)
# Independent near-source main fuse remains required at battery output. F2 shown is a branch fuse.
pad('fuse_base',(6,468,647),X,Y,Z,41,66,5,13,blk)
pad('fuse_link',(6,468,657),X,Y,Z,15,42,4,3,st)
block('fuse_body',(6,468,660),(17,19,7),cu,2)
for y in (453,483):
    cylinder('fuse_stud'+str(y),(6,y,664),Z,3,12,st,.4,24)
    cylinder('fuse_nut'+str(y),(6,y,665),Z,5.1,4.5,st,.5,6)
label('F2','F2',(6,468,664),X,Y,5,white)
block('switching_stage',(76,456,659),(76,69,23),gr,3)
for j in range(13):
    block('cold_fin'+str(j),(42+j*5.65,455,678),(2.0,60,16),al,.8)
for xx in (39,113):
    for yy in (423,489):bolt('plate_screw'+str((xx,yy)),(xx,yy,647),Z,3.9,st)
# Conductive link reaches box floor and a gasketed outer heat sink. No coolant crosses dry enclosure.
block('heat_spreader',(92,465,637),(55,46,7),al,2)
pad('outer_sink',(80,463,627),X,Y,Z,96,79,6,6,al)
for j in range(11):block('outer_rib'+str(j),(40+j*8,463,619),(2.8,70,11),al,.8)
# Insulated power leads terminate in lug eyes at screw terminals. CAN pair separate from power trunk.
for n,pts,ma,r in [
 ('bat_in',[(-146,470,640),(-146,469,686),(-131,433,720),(-103,435,715),(-80,458,708)],red,3.9),
 ('precharge_bypass',[(-80,458,705),(-81,406,689),(-45,400,682),(-38,458,705)],cu,1.4),
 ('K1_F2',[(-38,458,707),(-32,433,700),(-6,432,681),(6,453,665)],red,3.7),
 ('F2_out',[(6,483,665),(24,499,680),(59,499,682),(72,484,664)],red,3),
 ('return_bus',[(-114,470,640),(-119,478,670),(-106,510,690),(92,511,689),(100,485,663)],blk,3.6),
 ('logic_CAN',[(46,504,659),(41,517,674),(-73,517,684),(-115,500,675)],blue,1.6)]:
    cable(n,pts,r,ma)
for xx in (-80,-38):ring('lug_eye'+str(xx),(xx,458,705),Z,7.2,4.1,1.6,cu)
for yy in (453,483):ring('lug_eye'+str(yy),(6,yy,663),Z,5.8,3.2,1.3,cu)
for xx in (-110,-55,30,85):pad('loom_clip'+str(xx),(xx,510,691),X,Y,Z,5,11,2,3,blk)
pad('precharge_resistor',(-56,408,651),X,Y,Z,51,15,2,16,cu)
for j in range(7):block('resistor_fin'+str(j),(-77+j*7,408,659),(2,14,4),al,.5)
pad('current_shunt',(-120,437,654),X,Y,Z,45,21,3,4,cu)
# Separate protected dry bay for control electronics and DIN DC/DC, outside the original PDU envelope.
bx,by=-286,454
shell=block('aux_tray',(bx,by,699),(117,158,152),al,5)
cut(shell,block('aux_void',(bx,by,705),(109,150,155),blk,3))
pad('aux_lid',(bx,by,778),X,Y,Z,117,158,5,6,gr)
block('DIN35',(bx,by+57,695),(100,4,35),st,.8)
block('DDR480C24_reference',(bx,by,698),(85.5,128.5,125.2),gr,2)
for jj in range(11):block('DDR_face_fin'+str(jj),(bx-38+jj*7.2,by-64.5,694),(2.1,1,94),al,.4)
pad('DDR_label',(bx,by,761.1),X,Y,Z,68,56,2,1,iv)
label('DDR_print','DDR-480C-24',(bx,by,762),X,Y,7.1,gr)
for jj in range(6):
    x=bx-32+jj*12.4
    block('terminal_'+str(jj),(x,by-47,760.5),(10,18,5),blk,.7)
    cylinder('terminal_head_'+str(jj),(x,by-47,764),Z,2.5,2,st,.4)
cable('aux_power_link',[(-171,413,711),(-206,410,722),(-225,415,719),(-228,421,704)],3.1,blk)
for x in (-188,-227):cylinder('link_compression_'+str(x),(x,414,713),X,7,8,gr,.8,6)
# Service breather terminates high, above calm waterline, outside splash path.
cable('breather_tube',[(120,485,742),(145,485,745),(148,511,781),(132,524,815)],3.3,blk)
lathe('membrane_vent',(132,524,815),Z,[(2,0),(7,0),(8,4),(9,5),(9,8),(2,8)],gr,32)
# Guard doors / stops are in the shore station coordinate system and fixed to ground.
prefix='Dock.M.'
for k in (-1,1):
    for x in (1135,2280,3390):
        block('upright'+str((x,k)),(x,k*905,577),(35,35,1128),gr,3)
        pad('post_cap'+str((x,k)),(x,k*905,1144),X,Y,Z,39,39,4,6,cu)
    for j,(lo,hi) in enumerate(((1158,2256),(2304,3365))):
        # First panel on service side forms a swing gate; all sections have real wire lattices.
        for zz in (201,1070):block('mesh_rail'+str((k,j,zz)),((lo+hi)/2,k*905,zz),(hi-lo,22,24),gr,2)
        for xx in (lo,hi):block('mesh_stile'+str((k,j,xx)),(xx,k*905,637),(21,22,895),gr,2)
        cr=b.data.curves.new('wire panel','CURVE');cr.dimensions='3D';cr.bevel_depth=.0019;cr.bevel_resolution=1
        for xx in range(lo+18,hi-10,50):
            sp=cr.splines.new('POLY');sp.points.add(1)
            for pt,zz in zip(sp.points,(210,1060)):pt.co=(xx*.001,k*.905,zz*.001,1)
        for zz in range(231,1060,74):
            sp=cr.splines.new('POLY');sp.points.add(1)
            for pt,xx in zip(sp.points,(lo+7,hi-7)):pt.co=(xx*.001,k*.907,zz*.001,1)
        link('weldmesh'+str((k,j)),cr,gr)
    for zz in (350,954):cylinder('gate_hinge'+str((k,zz)),(1150,k*920,zz),Z,8.4,68,st,1)
    block('guard_interlock'+str(k),(2264,k*919,1002),(49,25,77),gr,4)
    pad('gate_warning'+str(k),(2010,k*919,974),X,Z,(0,k,0),227,79,5,3,yellow)
    label('keep_clear'+str(k),'TILT  /  KEEP CLEAR',(2010,k*921,974),(1 if k<0 else -1,0,0),Z,15,gr)
# Fixed far end barrier, operator entry is through an interlocked side door.
for h in (330,720,1090):block('rear_bar'+str(h),(3390,0,h),(32,1810,32),gr,3)
for yy in range(-800,880,120):rod('rear_spindle'+str(yy),(3390,yy,335),(3390,yy,1085),3.5,gr)
cylinder('lock_pin',(1962,591,786),Y,9.6,43,st,.8)
block('lock_prox',(1978,607,786),(18,32,18),gr,1.8)
for x in (1160,2160):
    block('travel_switch'+str(x),(x,-482,531),(38,22,35),blk,2)
    rod('limit_lever'+str(x),(x,-482,550),(x+18,-482,578),2.1,st)
    cylinder('limit_roller'+str(x),(x+18,-482,578),Y,5.8,9,blk,1)
exec(compile((M/'源程序/surface.py').read_text(),'surface.py','exec'))
exec(compile((M/'源程序/auxiliary.py').read_text(),'auxiliary.py','exec'))
# Bridging elastomer under each separated exterior panel edge follows the same original reference skin.
# Camera presets share a sensor width and controlled perspective, with no station geometry moved for framing.
shots={}
def camera(n,at,direction,width,lens=64,frame=1):
    at=V(at);dr=V(direction).normalized();data=b.data.cameras.new('M '+n)
    o=b.data.objects.new('M.View.'+n,data);new.objects.link(o);data.type='PERSP';data.sensor_width=36;data.lens=lens
    o.location=at+dr*width*lens/36;o.rotation_euler=(-dr).to_track_quat('-Z','Y').to_euler()
    data.clip_start=.008;data.clip_end=220;shots[n]=[o.name,frame]
camera('hero',(-.07,0,.60),(-3,-4.2,2.25),4.32,62)
camera('water',(.02,0,.55),(3.8,-4.8,2.7),3.6,70)
camera('exploded',(.02,.01,1.10),(-3.4,-5.8,3.65),5.18,68)
camera('pdu',(-.10,.46,.70),(-.27,-.60,2.4),.68,72)
camera('frame',(.00,0,.43),(-3.7,5.4,3.0),2.98,64)
camera('wheel',(-.282,-.515,.22),(-3,-4.3,1.6),.79,78)
camera('dock',(2.14,0,.58),(-4.5,-5.9,3.7),3.95,60)
for n,fr in [('lock',1),('withdraw',36),('tip',82)]:
    camera(n,(1.13,0,.59),(-.85,-6.3,2.65),5.37,72,fr)
camera('fov',(.03,0,.53),(-1.0,-2.2,5.3),5.40,67)
camera('side',(-.05,0,.63),(0,-8,.55),2.89,80)
camera('flank',(-.25,-.91,.68),(-1.3,-4.2,2.20),1.56,75)
# Movement staging is evaluated relative to a single saved home matrix; resetting restores the assembly.
for o in s.objects:
    if o.type in ('MESH','FONT','CURVE'):
        o['M_rest_location']=list(o.location)
        o['M_enabled']=bool(o.get('base_visible',True))
s['RevM_cameras']=json.dumps(shots,ensure_ascii=False)
bt=b.data.texts.new('RevM_views.py');bt.write((M/'源程序/views.py').read_text())
s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False
s.render.film_transparent=True;s.render.resolution_percentage=100;s.render.resolution_x=1200;s.render.resolution_y=800
s.camera=b.data.objects[shots['hero'][0]]
b.context.preferences.filepaths.save_version=0
exec(bt.as_string(),{'selected_view':'hero'})
s.render.filepath='//hero.png'
b.ops.wm.save_as_mainfile(filepath=str(M/'Yexun_M_Master.blend'),compress=True)
print('M_MASTER',len(new.objects),flush=True)
