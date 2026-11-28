from pathlib import Path
import bpy as b, sys, json
P=Path('/workspace/RevK');W=P.parent;D=P/'views';s=b.context.scene
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
palettes={'porcelain':('DED3BE','333039','B85A31'),'ochre':('B36E42','302E37','F4B952'),'pewter':('999B9B','3D3241','D98532')}
def rgb(h):
 return tuple((v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4) for v in [int(h[i:i+2],16)/255 for i in (0,2,4)])+(1.,)
def surf(name,h,metal,rough):
 m=b.data.materials.new(name);m.use_nodes=True;m.diffuse_color=rgb(h)
 nt=m.node_tree;bs=nt.nodes.get('Principled BSDF')
 bs.inputs['Base Color'].default_value=rgb(h);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=rough
 bs.inputs['Coat Weight'].default_value=.12;bs.inputs['Coat Roughness'].default_value=.35
 tc=nt.nodes.new('ShaderNodeTexCoord');q=nt.nodes.new('ShaderNodeVectorMath');q.operation='MULTIPLY';q.inputs[1].default_value=(82,520,300)
 noise=nt.nodes.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=3;noise.inputs['Detail'].default_value=1.7
 bump=nt.nodes.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.08;bump.inputs['Distance'].default_value=.000055
 for a,z in [(tc.outputs['Object'],q.inputs[0]),(q.outputs[0],noise.inputs['Vector']),(noise.outputs['Fac'],bump.inputs['Height']),(bump.outputs['Normal'],bs.inputs['Normal'])]:nt.links.new(a,z)
 return m
def put(o,m):
 if len(o.data.materials):o.data.materials[0]=m
 else:o.data.materials.append(m)
def cmf(style):
 main,lower,accent=palettes[style]
 top=surf('CMF / 01 主壳 '+main,main,.39,.32)
 low=surf('CMF / 02 石墨 '+lower,lower,.29,.39)
 copper=surf('CMF / 03 操作件 '+accent,accent,.46,.3)
 letters=surf('CMF / 04 标识','27242C',.13,.43)
 cover=top.copy();cover.name='CMF / 主壳双色遮蔽喷涂'
 nt=cover.node_tree;bs=nt.nodes.get('Principled BSDF')
 # The body mesh is built in metres in local assembly coordinates. An object-space cut remains glued to it during motion.
 sep=nt.nodes.new('ShaderNodeSeparateXYZ');tex=next(n for n in nt.nodes if n.type=='TEX_COORD')
 nt.links.new(tex.outputs['Object'],sep.inputs[0])
 ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.label='机壳局部坐标 Z / m';r=ramp.color_ramp;r.interpolation='CONSTANT'
 r.elements.remove(r.elements[1]);r.elements[0].color=rgb(lower)
 for h,c in [(.484,accent),(.501,main)]:r.elements.new(h).color=rgb(c)
 nt.links.new(sep.outputs['Z'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
 for o in s.objects:
  if o.type not in ('MESH','FONT'):continue
  n=o.name
  if n=='continuous_body_skin':put(o,cover)
  elif n.startswith(('flush_service_panel','panel_landing')):put(o,top)
  elif n in ('bonnet_front','bonnet_rear','nav_housing','scanner_cap','bow_trim') or n.startswith(('wheel_face_','Dock.charger_and_station_controls')):put(o,low)
  elif n.startswith('Body mark '):put(o,letters)
  elif n in ('rear_pull_handle','bin_handle') or n.startswith(('Dock.powered_hook','Dock.clearable_catch','wheel_rim_mark_')):put(o,copper)
  elif n=='Dock.cabinet_access_panel':put(o,top)
def view(name):
 exec(b.data.texts['结构视图.py'].as_string().replace("view = 'frame'","view = "+repr(name)),{})
def shot(name,path,width=None,height=None,samples=24):
 view(name);s.cycles.samples=samples;s.cycles.use_denoising=False;s.render.resolution_percentage=100
 if width:s.render.resolution_x=width;s.render.resolution_y=height
 s.render.film_transparent=True;s.render.filepath=str(path)
 b.ops.render.render(write_still=True)
if not args or args[0]=='test':
 for key in palettes:
  cmf(key);shot('front3q',P/(key+'.png'),680,445,7)
else:
 key=args[0];cmf(key);view('docked')
 s.cycles.samples=40;s.cycles.use_denoising=False;s.render.filepath='//Yexun_render.png'
 b.context.preferences.filepaths.save_version=0
 b.ops.wm.save_as_mainfile(filepath=str(P/'Yexun_K_Master.blend'),compress=True)
 for name in ['front3q','side','front','plan','rear3q','docked','station','lock','withdraw','tip']:
  if name=='front3q':shot(name,D/(name+'.png'),2000,1312,30)
  else:shot(name,D/(name+'.png'),samples=18)
 # Independent water scene from this same material and body/parts.
 view('rear3q')
 w=(W/'RevF/release/water.py').read_text().replace("p=Path(__file__).parent;","p=Path('/workspace/RevK/views');").replace("(p/'stability.json')","Path('/workspace/RevF/release/stability.json')").replace("sc.cycles.samples=14","sc.cycles.samples=24")
 exec(compile(w,'water_scene','exec'),{'__file__':str(P/'water_scene.py')})
