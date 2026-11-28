from pathlib import Path
import bpy as b,math,json,sys
from mathutils import Vector as V, Matrix
from math import sin,cos,pi
P=Path(__file__).resolve().parent;s=b.context.scene;s.frame_set(1)
def v(a):return V(a)
def m(a):return v(a)*.001
new=b.data.collections.new('L | 产品化组件');s.collection.children.link(new)
def hexrgb(h):return tuple(((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in (0,2,4))+(1,)
def mat(n,h,me,rough,coat=.1):
 z=b.data.materials.new('L | '+n);z.use_nodes=True;z.diffuse_color=hexrgb(h);bs=z.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=z.diffuse_color;bs.inputs['Metallic'].default_value=me;bs.inputs['Roughness'].default_value=rough;bs.inputs['Coat Weight'].default_value=coat;return z
iv=mat('矿物白外罩','DCD1BD',.4,.32);gr=mat('石墨细砂漆','393941',.46,.34);al=mat('机加工铝','999FA4',.82,.26);st=mat('不锈钢','C4C2BB',.88,.24);blk=mat('嵌件与密封圈','181B20',.04,.53);rub=mat('橡胶滚子','292B2F',.035,.55);cu=mat('铜橙附件','C16F41',.52,.33);glass=mat('光窗镀层','102835',.4,.15,.6);iris=mat('收发光学件','31545D',.55,.13,.65);rice=mat('字标','F2DEC2',.08,.38);blue=mat('工作指示','76C9B9',.16,.21);red=mat('急停','BF382F',.13,.34);pcb=mat('电路板','304F47',.15,.41);mag=mat('磁芯','46414A',.11,.51)
def link(name,data,ma):
 o=b.data.objects.new(prefix+name,data);new.objects.link(o);o.data.materials.append(ma);o['base_visible']=True;return o
def mesh(n,pts,faces,ma,smooth=False):
 me=b.data.meshes.new(n);me.from_pydata([m(p) for p in pts],[],faces);me.update();o=link(n,me,ma)
 if smooth:
  me.set_sharp_from_angle(angle=.62)
  for p in me.polygons:p.use_smooth=True
 return o
def bevel(o,w):
 if w:
  mo=o.modifiers.new('加工圆角','BEVEL');mo.width=w*.001;mo.segments=3;mo.limit_method='ANGLE';mo.harden_normals=True
  mn=o.modifiers.new('面法线','WEIGHTED_NORMAL');mn.keep_sharp=True
 return o
def block(n,c,d,ma,r=0):
 x,y,z=d;pts=[v(c)+v((i*x/2,j*y/2,k*z/2)) for i,j,k in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
 return bevel(mesh(n,pts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],ma),r)
def basis(a):
 a=v(a).normalized();u=(v((0,0,1)) if abs(a.z)<.92 else v((1,0,0))).cross(a).normalized();return u,a.cross(u),a
def lathe(n,c,axis,profile,ma,N=64):
 u,w,a=basis(axis);pts=[];fs=[]
 for radius,h in profile:
  for j in range(N):
   t=2*pi*j/N;pts.append(v(c)+a*h+(u*cos(t)+w*sin(t))*max(radius,.006))
 for k in range(len(profile)):
  k2=(k+1)%len(profile)
  for j in range(N):j2=(j+1)%N;fs.append((k*N+j,k*N+j2,k2*N+j2,k2*N+j))
 return mesh(n,pts,fs,ma,True)
def cylinder(n,c,a,r,h,ma,round=0,N=48):
 rr=min(round,h*.3,r*.3);return lathe(n,c,a,[(.01,-h/2),(r-rr,-h/2),(r,-h/2+rr),(r,h/2-rr),(r-rr,h/2),(.01,h/2)] if rr else [(.01,-h/2),(r,-h/2),(r,h/2),(.01,h/2)],ma,N)
def ring(n,c,a,R,r,h,ma,N=64):return lathe(n,c,a,[(r,-h/2),(R,-h/2),(R,h/2),(r,h/2)],ma,N)
def rod(n,fr,to,r,ma):
 fr,to=v(fr),v(to);return cylinder(n,(fr+to)/2,to-fr,r,(to-fr).length,ma,.35,24)
def plate(n,c,u,w,normal,profile,thick,ma,r=0):
 # centred extrusion from 2D outline; normals recalculated after mirroring.
 u,w,a=v(u),v(w),v(normal);nn=len(profile);pts=[v(c)+u*x+w*y+a*h for h in [-thick/2,thick/2] for x,y in profile]
 fs=[tuple(reversed(range(nn))),tuple(range(nn,2*nn))]+[(i,(i+1)%nn,(i+1)%nn+nn,i+nn) for i in range(nn)]
 if u.cross(w).dot(a)<0:fs=[tuple(reversed(f)) for f in fs]
 return bevel(mesh(n,pts,fs,ma),r)
def rr(dx,dy,r,steps=5):
 out=[]
 for cx,cy,st0 in [(dx/2-r,dy/2-r,0),(-dx/2+r,dy/2-r,90),(-dx/2+r,-dy/2+r,180),(dx/2-r,-dy/2+r,270)]:
  for i in range(steps+1):
   t=math.radians(st0+i*90/steps);out.append((cx+r*cos(t),cy+r*sin(t)))
 return out
def pad(n,c,u,w,a,dx,dy,r,t,ma,bv=.4):
 return plate(n,c,u,w,a,rr(dx,dy,r),t,ma,bv)
def cut(o,tool):
 b.context.view_layer.objects.active=o;mo=o.modifiers.new('开孔','BOOLEAN');mo.operation='DIFFERENCE';mo.object=tool;mo.solver='EXACT';b.ops.object.modifier_apply(modifier=mo.name);b.data.objects.remove(tool,do_unlink=True)
def cable(n,ps,r,ma):
 cr=b.data.curves.new(n,'CURVE');cr.dimensions='3D';cr.resolution_u=9;cr.bevel_depth=r*.001;cr.bevel_resolution=3;sp=cr.splines.new('BEZIER');sp.bezier_points.add(len(ps)-1)
 for bp,p in zip(sp.bezier_points,ps):bp.co=m(p);bp.handle_left_type=bp.handle_right_type='AUTO'
 return link(n,cr,ma)
def bolt(n,c,a,r,ma=st):
 # recessed hexagonal drive in a separate cylindrical head.
 u,w,ax=basis(a);N=24;pts=[];fs=[]
 for sc,h,hexagon in [(1,-r*.43,False),(1,r*.14,False),(.91,r*.28,False),(.44,r*.28,True),(.44,-r*.14,True)]:
  for j in range(N):
   t=2*pi*j/N;q=sc*r*(cos(pi/6)/cos((t+pi/6)%(pi/3)-pi/6) if hexagon else 1);pts.append(v(c)+ax*h+(u*cos(t)+w*sin(t))*q)
 for kk in range(4):
  for j in range(N):fs.append((kk*N+j,kk*N+(j+1)%N,(kk+1)*N+(j+1)%N,(kk+1)*N+j))
 fs.append(tuple(range(4*N,5*N)));return mesh(n,pts,fs,ma,True)
def label(n,string,c,u,up,size,ma):
 cu0=b.data.curves.new(n,'FONT');cu0.body=string;cu0.size=size*.001;cu0.space_character=1.12;cu0.align_x='CENTER';cu0.align_y='CENTER'
 o=link(n,cu0,ma);u,up=v(u).normalized(),v(up).normalized();o.rotation_euler=Matrix((u,up,u.cross(up))).transposed().to_euler();o.location=m(c);return o
def remove(names):
 for o in list(s.objects):
  if o.name.startswith(names):b.data.objects.remove(o,do_unlink=True)
# Preserve the below-chassis tenth head of the prior assemblies; only replace the old crown and original bridge.
import bmesh
for key in ('G10_Crown','G10_Optics'):
 o=b.data.objects[key];bm=bmesh.new();bm.from_mesh(o.data)
 bmesh.ops.delete(bm,geom=[q for q in bm.verts if (o.matrix_world@q.co).z>.8],context='VERTS');bm.to_mesh(o.data);bm.free()
X=(1,0,0);Y=(0,1,0);Z=(0,0,1);NX=(-1,0,0);NY=(0,-1,0)
prefix='L.Top.'
# Compact neck with factory lid mount axes, relieved bridge cheeks and cable exit.
for k in [-1,1]:
 pad('foot'+str(k),(620,k*46,1266),X,Y,Z,75,18,8,4,gr)
 outline=[(-35,-16),(35,-16),(32,-10),(18,13),(-2,17),(-17,9),(-23,-3)]
 plate('formed_neck_cheek'+str(k),(634,k*42,1283),X,Z,Y,outline,6,al,2)
 bolt('foot_screw'+str(k),(597,k*46,1269),Z,4.3)
ring('neck_collar',(646,0,1296),Z,40,29,12,gr)
lathe('lower_bowl',(646,0,1300),Z,[(28,-5),(41,-5),(53,-2),(67,2),(77,9),(80,12),(78,15),(72,15),(69,12),(52,6),(29,3)],iv)
ring('bowl_seal',(646,0,1314),Z,77,72,2.2,blk)
wall=lathe('optics_drum',(646,0,1325),Z,[(69,-10),(77.5,-10),(78.5,-8),(78.5,8),(76.5,11),(69,11)],gr,112)
for i in range(8):
 a=2*pi*i/8;ax=v((cos(a),sin(a),0));u=v((-sin(a),cos(a),0));ctr=v((646,0,1324));p=ctr+ax*75
 tool=pad('port-cut',p,u,Z,ax,25,13,3.5,19,blk,0);cut(wall,tool)
 pad('pocket_'+str(i),ctr+ax*70.1,u,Z,ax,24.5,12.4,3.3,1.4,blk,.2)
 for j,shift in enumerate([-4.4,4.4]):
  cylinder('opto_'+str(i)+'_'+str(j),ctr+ax*71.85+u*shift,ax,3.4,1.5,iris,.4)
 # optical insert, with a recess behind the outer barrel; open aperture, isolated optics
 o=pad('window_'+str(i),ctr+ax*75.25,u,Z,ax,24.6,12.8,3.2,1.25,glass,.25)
ring('upper_seal',(646,0,1336),Z,77,68,2,blk)
lathe('crown_cap',(646,0,1337),Z,[(11,0),(72,0),(78,1),(80,3),(79,5.5),(73,8),(62,10.5),(45,12),(23,13),(11,13)],iv,112)
ring('zenith_window_seal',(646,0,1350),Z,12,8.8,1.7,blk)
cylinder('zenith_optical_window',(646,0,1350.5),Z,8.7,1.7,glass,.45)
for i in range(3):
 a=i*2*pi/3+.34;bolt('cap_fastener'+str(i),(646+62*cos(a),62*sin(a),1347.6),Z,3,gr)
cable('neck_cable',[(646,0,1293),(635,0,1281),(615,-15,1274),(601,-33,1268),(581,-42,1262)],3.3,blk)
for j in range(4):ring('strain_relief'+str(j),(644-j*1.4,0,1292-j*1.8),(1,0,1.4),5,3,1.7,blk,32)
# Make the previously plain front scanner optically legible.
remove(('scanner_pedestal','scanner_band','scanner_cap'))
prefix='L.Scan.'
lathe('scanner_pedestal',(220,0,1150),Z,[(20,-18),(58,-18),(68,-8),(66,-2),(54,5),(53,13),(61,16),(61,20),(47,20),(45,0),(20,0)],gr)
lathe('scan_window',(220,0,1182),Z,[(46,-12),(61,-12),(61,10),(59,15),(48,15)],glass)
lathe('protective_cap',(220,0,1198),Z,[(1,-2),(60,-2),(65,0),(65,3),(62,6),(45,9),(1,10)],iv)
for j in range(3):
 a=2*pi*j/3;bolt('retainer'+str(j),(220+48*cos(a),48*sin(a),1205.5),Z,3,gr)
# Side acoustic cassettes use the existing side panel penetrations. Membrane stays uncovered and nearly flush.
remove(('outer_sonar_',))
for k in [-1,1]:
 prefix='L.Side.'+('L.' if k<0 else 'R.');ax=v((0,k,0));u=v((1,0,0));base=v((587,k*1130,687))
 def at(h,x=0,z=0):return base+ax*h+u*x+v(Z)*z
 shape=[(-63,-8),(-49,-23),(-36,-28),(35,-26),(61,-14),(68,-4),(64,10),(49,20),(30,25),(-34,26),(-53,20),(-64,9)]
 backing=plate('carrier',at(3),u,Z,ax,shape,6,gr,2)
 cut(backing,cylinder('bore',at(3),ax,11.3,16,blk,N=64))
 face=pad('faceplate',at(7),u,Z,ax,107,37,17,3.4,iv,.8);cut(face,cylinder('bore',at(7),ax,12.6,16,blk,N=64))
 ring('bulkhead_sleeve',at(-7),ax,13.4,10.7,24,al)
 ring('retaining_nut',at(-11),ax,18,13.5,5,al,6)
 ring('silicone_isolator',at(7),ax,12.4,7.2,6,blk)
 cylinder('transducer',at(4.3),ax,7.05,10.2,al,.65)
 cylinder('exposed_membrane',at(9.65),ax,6.6,.7,st,.15)
 bolt('left_fix',at(9,-42),ax,3.4);bolt('right_fix',at(9,42),ax,3.4)
 label('channel','US / '+('L' if k<0 else 'R'),at(8.81,24),u if k<0 else -u,Z,5.2,gr)
 # pigtail and short gland inside the existing 28.5 mm opening.
 cable('pigtail',[at(-5),at(-18),at(-21,5,7),at(-20,28,12)],2,blk)
# Fixed-axis mecanum wheels. X+-handed rollers are assigned by the contact kinematics, not duplicated as four identical wheels.
remove(('rubber_tire_','traction_hub_','hub_cap_','steering_yoke_','wheel_face_','wheel_rim_mark_','wheel_screw_','yoke_bridge_','slewing_bearing_','steer_drive_rotary_feed_'))
wheel_tags={}
for i,xc in enumerate([-282,664]):
 for k in [-1,1]:
  tag=('F' if i==0 else 'R')+('L' if k<0 else 'R');prefix='L.Wheel.'+tag+'.';wheel_tags[tag]=prefix
  c=v((xc,545*k,155));a=v((0,k,0));hand= k*(1 if i==0 else -1)
  # Rotating alloy hub and two open side spiders. The bell arm is fixed and sits on the inboard face.
  lathe('hub',c,Y,[(16,-51),(45,-51),(54,-45),(56,-38),(44,-33),(42,33),(56,38),(54,45),(45,51),(16,51)],al)
  for sign in (-1,1):
   pc=c+v(Y)*sign*45
   ring('spider_rim'+str(sign),pc,Y,99,91,6,gr)
   for j in range(6):
    t=j*pi/3;rad=v((sin(t),0,cos(t)));tan=v((cos(t),0,-sin(t)))
    plate('swept_spoke'+str(sign)+'_'+str(j),pc,tan,rad,Y,[(-13,38),(4,38),(19,90),(18,96),(4,96),(-1,76)],6,gr,2)
   ring('machined_lip'+str(sign),pc+v(Y)*sign*3.2,Y,99,96.6,.7,al)
  cylinder('axle_cap',c+a*52,a,43,7,gr,2)
  for j in range(6):
   t=j*pi/3;bolt('hub_screw'+str(j),c+a*56+v((31*sin(t),0,31*cos(t))),a,4,st)
  for j in range(9):
   t=j*2*pi/9;rad=v((sin(t),0,-cos(t)));tan=v((cos(t),0,sin(t)));q=(tan+v(Y)*hand).normalized()
   p=c+rad*126
   # Continuous crowned tread with mould grooves. Nominal maximum radius 126+29=155 mm.
   profile=[(14,-62),(15.8,-62),(19.6,-59)]
   for ss in [-56,-47,-37,-34.1,-33.2,-32.3,-19,-9,0,10,22,31.7,32.6,33.6,43,52,56]:
    rad0=29-.00257*ss*ss-(1.0 if ss in [-33.2,32.6] else 0);profile.append((rad0,ss))
   profile +=[(19.6,59),(15.8,62),(14,62)]
   lathe('tread_'+str(j),p,q,profile,rub,40)
   lathe('bonded_core_'+str(j),p,q,[(10,-62),(14,-62),(14,62),(10,62),(10,52),(9,52),(9,-52),(10,-52)],gr,40)
   cylinder('roller_pin_'+str(j),p,q,4.9975,144,al,.3,24)
   for side in (-1,1):
    end=p+q*side*66.8
    # Pin/bushing eye with load transferred to a web and open spider rim.
    ring('bearing_eye_'+str(j)+'_'+str(side),end,q,13.5,5.15,6,gr,32)
    ring('end_bush_'+str(j)+'_'+str(side),p+q*side*62.8,q,11,5.1,1.3,cu,32)
    ring('journal_bush_'+str(j)+'_'+str(side),p+q*side*57,q,10,5.10,10,cu,40)
    plate('support_web_'+str(j)+'_'+str(side),end,rad,q.cross(rad).normalized(),q,[(-43,-4.8),(-8,-6.2),(-8,6.2),(-43,4.8)],5.2,gr,.7)
    cylinder('keeper_'+str(j)+'_'+str(side),p+q*side*71.5,q,6.1,1.7,al,.35,24)
  inn=c-a*91
  # Outboard-hub wheel; fixed motor mount cantilevers from the existing chassis mounting plate.
  bracket=plate('fixed_drop_arm',inn+v(Z)*94,X,Z,a,[(-47,100),(-47,12),(-37,-71),(-28,-98),(24,-99),(39,-72),(39,43),(45,98)],15,gr,5)
  cut(bracket,cylinder('axle_bore',inn,a,21,35,blk,N=40))
  block('mount_bridge',c-a*48+v(Z)*206,(92,106,23),gr,5)
  block('fixed_mount_adapter',c+v(Z)*219,(99,101,9),al,2)
  for sx in (-32,32):
   for sy in (-31,31):bolt('mount_bolt'+str(sx)+'_'+str(sy),c+v((sx,sy,230)),Z,5.4,st)
  cylinder('axle',c-a*63,a,16,87,al,.5)
  cylinder('bearing_cartridge',inn-a*9,a,39,12,al,1.2)
  cylinder('planetary_housing',inn-a*35,a,45,41,gr,4)
  cylinder('drive_motor',inn-a*87,a,40,66,gr,3)
  for j in range(12):
   t=j*pi/6;rad=v((sin(t),0,cos(t)));tng=v((cos(t),0,-sin(t)))
   plate('motor_fin'+str(j),inn-a*87+rad*40,tng,rad,a,[(-1,0),(1,0),(1,4),(-1,4)],48,al,.45)
  cylinder('brake_endcap',inn-a*125,a,37,11,al,2)
# Dock. Full fabricated hopper, integrated shoulder panels, replaceable bumper guides and enclosed charging cartridge.
remove(tuple('Dock.'+n for n in ['receiving_skip','rear_skip_wall','skip_cheek','tilt_worm_gear_brake','inductive_transmitter','cabinet_access_panel','station_stop','dock_fiducial_plate']))
prefix='Dock.L.'
def panel_y(n,x,y,z,coords,th,ma,r=0):return plate(n,(x,y,z),X,Z,Y,coords,th,ma,r)
def rounded_poly(ps,rad,steps=6):
 pts=[]
 for i,p in enumerate(ps):
  p=v((*p,0));pa=v((*ps[i-1],0));pb=v((*ps[(i+1)%len(ps)],0));r=min(rad,(pa-p).length*.28,(pb-p).length*.28)
  e=p+(pa-p).normalized()*r;f=p+(pb-p).normalized()*r
  for k in range(steps+1):
   t=k/steps;q=(1-t)**2*e+2*t*(1-t)*p+t*t*f;pts.append((q.x,q.y))
 return pts
# The receiving basin stays open to the bin throughout tipping. Side skins rise aft to contain wet leaves.
for k in (-1,1):
 pts=[(1946,72),(3360,72),(3440,139),(3440,613),(3371,653),(3200,619),(2440,470),(2120,364),(1946,240)]
 panel_y('formed_hopper_wall'+str(k),0,k*469,0,rounded_poly(pts,39),10,iv,1)
 for j in [0,1]:
  p0,p1=[((2110,k*477,210),(2481,k*477,395)),((2670,k*477,258),(3127,k*477,510))][j]
  cable('pressed_rib_'+str(k)+str(j),[p0,(p0[0]+48,k*478,p0[2]+19),p1],4.4,iv)
 cable('rolled_rim_'+str(k),[(1960,k*470,244),(2130,k*470,364),(2450,k*470,469),(3165,k*470,611),(3371,k*470,649),(3435,k*470,613)],7,al)
 # Chassis side protection aft of the actuator; a longitudinal shoulder cut follows the rising hopper rim.
 outline=[(1100,45),(3040,45),(3105,92),(3115,167),(3050,196),(2425,194),(2205,250),(2072,337),(1982,379),(1852,369),(1590,228),(1191,170),(1098,121)]
 panel_y('lower_sill'+str(k),0,k*609,0,rounded_poly(outline,39),30,gr,3)
 shoulder=[(1126,100),(1225,148),(1576,198),(1795,315),(1895,349),(1944,332),(1801,265),(1585,173),(1252,126)]
 panel_y('sill_inlay'+str(k),0,k*626,0,rounded_poly(shoulder,20),3,cu,1)
 for x,z in [(1230,92),(1660,131),(1935,244),(2370,144),(2980,128)]:bolt('sill_bolt'+str(k)+'_'+str(x),(x,k*627,z),(0,k,0),5.3,st)
 # Soft taper and lower compliant bumper around alignment post; no extensions into the central extraction corridor.
 postprof=[(1005,115),(1124,98),(1164,141),(1154,512),(1118,615),(1066,674),(1018,680),(1006,635)]
 panel_y('guide_fairing'+str(k),0,k*506,0,rounded_poly(postprof,23),28,iv,2)
 for h in (380,589):bolt('guide_fastener'+str(k)+str(h),(1054,k*521,h),(0,k,0),4.9)
 flange=lathe('locator_cone'+str(k),(1009,k*444,492),X,[(25,-24),(38,-24),(41,-20),(39,-13),(34,-5),(31,19),(24.8,19),(24.8,-14)],blk,64)
# Bottom and back with folded hem. Preserve intake lip and throat of the original receiving skip.
block('hopper_floor',(2691,0,67),(1492,933,15),iv,5)
pad('hopper_tail',(3433,0,349),Y,Z,X,945,568,32,14,iv,2)
rod('back_top_hem',(3431,-449,632),(3431,449,632),7,al)
# Slotted removable drain basket, a real through opening in the thin liner above the shell.
floor=block('removable_drain_cover',(3224,0,77),(154,255,4),gr,1)
for j in range(8):cut(floor,block('drain_cut',(3224,-102+j*29,77),(112,9,14),blk,0))
fl=b.data.objects['Dock.L.hopper_floor'];cut(fl,block('floor_outlet',(3224,0,67),(131,229,29),blk,0))
for x in (3156,3292):
 for y in (-118,118):bolt('screen_bolt'+str(x)+str(y),(x,y,80),Z,4)
# Fixed worm gear reducer and motor outboard of the rotating cradle, coaxial with the old pivot.
cy0=v((1962,-613,805))
cylinder('worm_case',cy0,Y,91,113,gr,9,72)
cylinder('output_flange',(1962,-674,805),Y,83,11,al,2);ring('labyrinth_seal',(1962,-681,805),Y,62,49,4,blk)
cylinder('inspection_cover',(1962,-684,805),Y,48,6,iv,2)
for j in range(8):
 t=j*pi/4;bolt('gearcase_stud'+str(j),(1962+69*cos(t),-682,805+69*sin(t)),NY,6)
block('worm_lower_casting',(1961,-613,743),(135,92,98),gr,13)
cylinder('motor_adapter',(2052,-613,747),X,54,41,al,4)
cylinder('braked_motor',(2143,-613,747),X,49,141,gr,5)
for j in range(14):
 t=2*pi*j/14;ar=v((0,cos(t),sin(t)));u=v((0,-sin(t),cos(t)))
 plate('motor_cooling_rib'+str(j),v((2146,-613,747))+ar*47,u,ar,X,[(-2,0),(2,0),(2,9),(-2,9)],104,al,.6)
cylinder('motor_brake_shroud',(2228,-613,747),X,51,31,gr,5);block('motor_terminal_housing',(2151,-611,801),(67,59,35),gr,5)
cable('gear_motor_conduit',[(2170,-629,814),(2202,-651,803),(2214,-655,725),(2223,-639,384),(2281,-613,166)],6,blk)
# Faceted embossed service guards leave the centre clear. Panel around the fixed pivot, not floating.
for k in [-1,1]:
 side_outline=[(1870,105),(2043,105),(2086,150),(2064,735),(2025,844),(1963,874),(1909,850),(1870,763)]
 panel_y('pivot_column_skin'+str(k),0,k*539,0,rounded_poly(side_outline,25),16,iv,2)
 for x,z in [(1910,199),(2017,199),(1927,702),(2017,702)]:bolt('pillar_screw'+str(k)+str(x)+str(z),(x,k*548,z),(0,k,0),4.6)
# Charging cassette: stationary outer datum x=1002.5 (19.5 mm to the original receiver face).
co=v((1002.5,-590,757));u=v(Y);up=v(Z);ax=v(X)
pad('pad_rear_pan',co+ax*30,u,up,ax,274,278,42,6,gr,1.2)
def frameplate(n,ctr,du,dv,r,t,innerx,innery,ri,ma):
 outer=rr(du,dv,r,8);inside=rr(innerx,innery,ri,8);N=len(outer);pts=[]
 for off,path in [(-t/2,outer),(t/2,outer),(t/2,inside),(-t/2,inside)]:
  for x,z in path:pts.append(ctr+ax*off+u*x+up*z)
 fs=[(i+j*N,(i+1)%N+j*N,(i+1)%N+((j+1)%4)*N,i+((j+1)%4)*N) for j in range(4) for i in range(N)]
 return mesh(n,pts,fs,ma,True)
frameplate('pad_perimeter_housing',co+ax*16,277,280,40,29,245,249,32,gr)
pad('pad_polymer_face',co+ax*2,u,up,ax,247,251,32,4,blk,.8)
# recessed alignment print confined to the nonmetal face
for sx in [-1,1]:
 for sz in [-1,1]:
  cable('alignment_tick'+str(sx)+str(sz),[co+v((-.15,sx*68,sz*78)),co+v((-.15,sx*78,sz*78)),co+v((-.15,sx*78,sz*68))],.65,rice)
label('pad_ident','INDUCTIVE   /   TX',co+v((-.2,0,-86)),NY,Z,8.5,rice)
# Flat winding and segmented ferrite backing are individually selectable through rear service view.
cr=b.data.curves.new('flat_winding','CURVE');cr.dimensions='3D';cr.bevel_depth=.00155;cr.bevel_resolution=2;sp=cr.splines.new('POLY');N=630;sp.points.add(N-1)
for j,q in enumerate(sp.points):
 t=j/(N-1);phi=12*2*pi*t;r=37+60*t;pt=m(co+v((8,r*cos(phi),r*sin(phi))));q.co=(*pt,1)
link('flat_winding',cr,cu)
for i in range(4):
 for j in range(4):pad('ferrite_'+str(i)+str(j),co+v((14,-76+i*51,-76+j*51)),u,up,ax,49.5,49.5,3,4,mag,.45)
cable('pad_winding_lead',[(1010.5,-493,757),(1024,-489,745),(1025,-498,696),(1025,-512,671)],1.6,cu)
for sy in (-118,118):
 for sz in (-119,119):bolt('pad_retainer'+str(sy)+str(sz),co+v((3,sy,sz)),NX,3.75,al)
cable('pad_power_feed',[(1037,-568,644),(1064,-569,605),(1079,-552,536),(1106,-536,264),(1173,-544,146)],7,blk)
# Automatic station cabinet with wrap-around rain visor, gasket seam, service door, handle, E-stop and status panel.
pad('cabinet_door_seal',(1510,853,492),X,Z,Y,573,718,32,5,blk,.8)
pad('cabinet_door',(1510,860,492),X,Z,Y,565,708,31,9,iv,1.5)
pad('cabinet_canopy',(1510,739,922),X,Y,Z,670,252,33,15,iv,2)
pad('cabinet_status_glass',(1538,868,735),X,Z,Y,315,86,23,6,glass,1)
for i in range(3):pad('status_lamp'+str(i),(1638-i*24,872,753),X,Z,Y,17,5,2.4,1.2,blue if i==0 else al,.15)
label('cabinet_readout','YEXUN  /  D-01',(1521,871.4,731),NX,Z,17,rice)
cylinder('estop_collared',(1319,875,709),Y,34,17,cu,3);cylinder('red_stop',(1319,890,709),Y,24,19,red,5)
pad('lock_escutcheon',(1722,868,474),X,Z,Y,43,140,17,5,gr,1)
cable('door_handle',[(1722,869,426),(1722,899,440),(1722,901,504),(1722,870,521)],6.4,gr)
for j in range(5):pad('door_louver'+str(j),(1445,865,294+j*15),X,Z,Y,181,7,3,4,gr,.75)
for zz in (240,745):cylinder('door_hinge'+str(zz),(1232,853,zz),Z,8,70,al,1.4)
# Fiducial mounted on a standoff, 120 mm square code with white quiet zone. Correct 36h11 code 7 from the project.
pad('tag_frame',(1003,398,708),Y,Z,X,154,156,12,6,gr,1.5)
tagmat=mat('站点七号定位标识','FFFFFF',0,.63)
tagim=b.data.images.load(str(P/'station-tag.png'));tagim.pack();tex=tagmat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=tagim;tex.interpolation='Closest';tagmat.node_tree.links.new(tex.outputs['Color'],tagmat.node_tree.nodes['Principled BSDF'].inputs['Base Color'])
center=v((999.9,398,708));ob=mesh('station_07', [center+v(NY)*x+v(Z)*z for x,z in [(-70,-70),(70,-70),(70,70),(-70,70)]],[(0,1,2,3)],tagmat)
uv=ob.data.uv_layers.new(name='print');uvpts=[(0,0),(1,0),(1,1),(0,1)]
for loop in ob.data.loops:uv.data[loop.index].uv=uvpts[loop.vertex_index]
# Optical windows have separate smoked cover material; the upward and scanning windows use the same optical finish.
for o in list(s.objects):
 if o.name.startswith(('L.Top.window_','L.Top.zenith_optical_window')):
  gg=b.data.materials.get('L | 测距罩窗') or glass.copy();gg.name='L | 测距罩窗';bs=gg.node_tree.nodes['Principled BSDF'];bs.inputs['Transmission Weight'].default_value=.62;bs.inputs['IOR'].default_value=1.48;bs.inputs['Base Color'].default_value=hexrgb('A8BAC2');o.data.materials[0]=gg
def attach(o,parent):
 old=o.matrix_world.copy();o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted();o.matrix_world=old
def empty(n,p):
 o=b.data.objects.new(n,None);new.objects.link(o);o.location=m(p);o.empty_display_size=.025;return o
# Expose a manually operable axle per wheel; stage is parked at the charging station by default.
b.context.view_layer.update()
for i,xc in enumerate([-282,664]):
 for k in [-1,1]:
  tag=('F' if i==0 else 'R')+('L' if k<0 else 'R');pref=wheel_tags[tag];c=v((xc,545*k,155))
  rotating=empty('轮轴 / '+tag,c);b.context.view_layer.update()
  for o in list(s.objects):
   if o.name.startswith(pref) and o.name[len(pref):].startswith(('hub','spider','swept_','machined_','tread','bonded_core','journal_bush','roller_pin','bearing_eye','end_bush','support_web','keeper')):attach(o,rotating)
# Named cameras and visibility presets. No components are moved for a detail drawing.
def camera(name,target,direction,width,w,h):
 target=v(target);eye=v(direction);cam=b.data.objects.new('视图 / '+name,b.data.cameras.new(name));new.objects.link(cam);cam.location=m(target)+eye
 cam.rotation_euler=(-eye).to_track_quat('-Z','Y').to_euler();cam.data.type='ORTHO';cam.data.ortho_scale=width;return [cam.name,1,[w,h]]
old=json.loads((P.parent/'RevI/views/views.json').read_text())
shots={n:[q['camera'],q['frame'],q['raster']] for n,q in old.items()}
for rec in [('neck',(637,-2,1311),(-1.8,-3,1.38),.258,900,610),('sonar',(592,-1131,686),(-.28,-2,.47),.206,900,560),('wheel',(-282,-504,172),(-1.8,-2.9,1.38),.535,990,760),('drive',(-282,-500,198),(-2,2.8,1.25),.56,850,620),('dockhero',(2090,5,467),(-3.6,-4.3,2.65),3.45,1390,790),('cabinet',(1510,778,540),(1.3,3.8,1.4),1.26,860,760),('powerpad',(1020,-590,755),(-3.1,-1.8,1.1),.435,850,650),('winding',(1020,-590,755),(-3.6,-1.5,1.2),.415,780,640),('gearbox',(2071,-606,792),(.9,-3.2,1.5),.58,890,650),('headset',(482,-1,1244),(-1.5,-3.4,1.5),.79,1080,690),('axleframe',(-20,0,337),(-2.8,4.5,3.6),2.75,1190,785)]:
 n,*q=rec;shots[n]=camera(n,*q)
# Clear inherited viewport local hide states; the filter always re-establishes the requested assembly.
script="""import bpy
s=bpy.context.scene
view='docked'
shots=SHOTS
name,frame,(w,h)=shots[view]
s.camera=bpy.data.objects[name];s.frame_set(frame)
s.render.resolution_x=w;s.render.resolution_y=h;s.render.resolution_percentage=100
frame_parts=('rail_','crossmember_','lower_rear_rail','rear_rail_drop','chassis_shelf','float_crossarm','welded_upright','side_tie','gusset','tray_','pack_tray','battery_48V','power_feed','power_housing','power_mounting_plate','power_contactor','power_driver','power_fuse','power_current','power_terminal','power_shelf','wheel_mount','L.Wheel.')
for o in s.objects:
 if o.type not in ('MESH','CURVE','FONT'):continue
 n=o.name
 if view in ('frame','axleframe'): show=n.startswith(frame_parts)
 elif view=='electric':show=n.startswith('power_') and not n.startswith(('power_shelf','power_cover','power_seal','power_feed'))
 elif view in ('station','dockhero','cabinet','gearbox'):show=n.startswith('Dock.')
 elif view in ('powerpad','winding'):show=n.startswith(('Dock.L.pad_','Dock.L.flat_winding','Dock.L.ferrite_','Dock.L.alignment_tick','Dock.L.inductive_','Dock.coil_bracket')) and (view!='winding' or not n.startswith(('Dock.L.pad_polymer_face','Dock.L.alignment_tick','Dock.L.pad_ident')))
 elif view in ('drive','wheel'):show=n.startswith('L.Wheel.FL.')
 elif view=='neck':show=n.startswith(('L.Top.','nav_housing','nav_cover','rear_bridge','nav_gasket','nav_lid_screw'))
 elif view=='sonar':show=n.startswith('L.Side.L.')
 elif view=='headset':show=n.startswith(('L.Top.','L.Scan.','nav_','oak_','camera_foot','roof_screw','gnss_','cam_barrel','cam_window'))
 else:show=(view in ('lock','withdraw','tip','docked') or not n.startswith('Dock.'))
 show=show and o.get('base_visible',True);o.hide_render=not show;o.hide_set(not show)
""".replace('SHOTS',repr(shots))
bt=b.data.texts.get('结构视图.py');bt.clear();bt.write(script)
def view(n):exec(script.replace("view='docked'","view="+repr(n)),{})
view('docked')
b.context.preferences.filepaths.save_version=0
s.cycles.samples=32;s.cycles.use_denoising=False;s.render.film_transparent=True;s.render.filepath='//叶巡.png'
s.render.threads_mode='FIXED';s.render.threads=4
b.ops.wm.save_as_mainfile(filepath=str(P/'Yexun_L_Master.blend'),compress=True)
(P/'shots.json').write_text(json.dumps(shots,ensure_ascii=False,indent=2))
print('MODEL_SAVED',len(new.objects),flush=True)
