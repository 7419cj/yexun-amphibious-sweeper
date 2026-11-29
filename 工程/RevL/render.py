from pathlib import Path
import bpy as b,sys
P=Path(__file__).resolve().parent;(P/'views').mkdir(exist_ok=True);s=b.context.scene;txt=b.data.texts['结构视图.py'].as_string()
names=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for name in names:
 exec(txt.replace("view='docked'","view="+repr('rear3q' if name=='water' else name)),{})
 if name=='water':
  w=(P.parent/'RevF/release/water.py').read_text().replace("p=Path(__file__).parent;",f"p=Path({str(P/'views')!r});").replace("(p/'stability.json')",f"Path({str(P.parent/'RevF/release/stability.json')!r})").replace("sc.cycles.samples=14","sc.cycles.samples=12")
  exec(compile(w,'water_scene','exec'),{'__file__':str(P/'water_scene.py')});continue
 if name=='front3q':s.render.resolution_x=1750;s.render.resolution_y=1148
 s.cycles.samples=16 if name in ('neck','wheel','front3q','dockhero','powerpad','gearbox','sonar') else 10
 s.render.filepath=str(P/'views'/(name+'.png'));b.ops.render.render(write_still=True);print('VIEW_DONE',name,flush=True)
