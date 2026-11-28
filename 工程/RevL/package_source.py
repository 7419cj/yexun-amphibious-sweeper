from pathlib import Path
import zipfile,sys
P=Path(__file__).resolve().parent;W=P.parent;D=W/'shared/downloads'
out=D/'Yexun_L_Project.zip'
if '--final' not in sys.argv:
 with zipfile.ZipFile(P/'project_base.tmp','w',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  def add(f,p=None):
   if f.is_file():z.write(f,p or ('工程/'+str(f.relative_to(W))))
  for f in ['Machine_K.step','Dock_K.step','Yexun_K_Master.blend','前期推导与选型.txt','cad_finish.py','color.py']:add(W/'RevK'/f)
  for f in ['LeafFlow_Research.txt','Yexun_J_References.pdf','Yexun_RevF_Engineering.pdf','Yexun_G_Engineering.pdf','Yexun_G_Jam.mp4','Yexun_K_CMF.jpg']:add(D/f,'参考与前期验证/'+f)
  for f in ['fieldbook.py','stock.jpg','research/brush.ttf']:add(W/'RevH'/f)
  for f in ['支臂位移场.png','fea_plot.py']:add(W/'RevJ'/f)
  for f in ['views.json','electric_tone.png','electric_lines.svg']:add(W/'RevI/views'/f)
  for f in ['navigation.json']:add(W/'RevC'/f)
  for f in (W/'RevG/design').glob('*'):
   if f.suffix in ['.py','.json'] or f.name in ['OAK.stp','Throat.step','VisionHead.step']:add(f)
  for f in (W/'RevF/release').glob('*'):
   if f.suffix.lower() in ['.py','.json','.vtk','.dxf','.xlsx','.csv','.txt'] or f.name in ['gill_floor.step','Buoyancy_bay.step']:add(f)
  for n in ['RevD','RevE']:
   for f in (W/n).rglob('*'):
    if f.is_file() and f.suffix.lower() in ('.py','.json','.csv','.vtk','.inp','.xlsx','.txt') and '__pycache__' not in f.parts:add(f)
  add(W/'RevG/CAD使用说明.txt');add(W/'RevG/assets/jaw.png')
  with zipfile.ZipFile(D/'Yexun_G_Software.zip') as sub:
   for n in sub.namelist():
    if not n.endswith('/'):z.writestr('工程/RevG/'+n,sub.read(n))
  for f in (W/'RevG/sources').glob('*'):
   name='工程/'+str(f.relative_to(W))
   if name not in z.namelist():add(f)
  src=Path('/tmp/codex-remote-attachments')
  for f in src.rglob('*') if src.exists() else []:
   if not f.is_file():continue
   if f.suffix=='.pdf':add(f,'任务书与参考/期末作业.pdf')
   elif '照片' in f.name:add(f,'任务书与参考/用户展板参考/'+f.name)
   elif f.parent.name.startswith('0D073'):add(f,'任务书与参考/补充参考1.jpg')
   else:add(f,'任务书与参考/补充参考2.jpg')
else:
 import shutil,os
 stage=D/'Yexun_L_Project.zip.part';shutil.copyfile(P/'project_base.tmp',stage)
 with zipfile.ZipFile(stage,'a',zipfile.ZIP_DEFLATED,compresslevel=4) as z:
  for f in sorted(P.iterdir()):
   if f.suffix.lower() in ['.blend','.py','.svg','.csv','.json','.xlsx','.txt'] and f.name not in ['mesh_names.json']:
    z.write(f,'工程/RevL/'+f.name)
  z.write(P/'station-tag.png','工程/RevL/station-tag.png')
  for f in sorted((P/'clean_views').glob('*.png')):z.write(f,'工程/RevL/clean_views/'+f.name)
  for src,name in [('Yexun_L_A3.pdf','01_叶巡_A3展板.pdf'),('Yexun_L_Details.jpg','02_产品细节.jpg'),('Yexun_L_Fit.pdf','03_装配间隙与配合.pdf')]:z.write(D/src,name)
  z.write(P/'阅读说明.txt','00_先读我.txt')
 with zipfile.ZipFile(stage) as z:
  assert len(z.namelist())==len(set(z.namelist()))
  assert z.testzip() is None
  print(len(z.namelist()),'entries',stage.stat().st_size,flush=True)
 os.replace(stage,out)
