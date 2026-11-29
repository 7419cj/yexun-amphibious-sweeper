"""Replay the inherited planner, ranging/anti-jam cases and mecanum checks without writing to Rev G/L."""
from pathlib import Path
import tempfile,sys,shutil,subprocess,json,os
M=Path(__file__).resolve().parents[1];G=M.parent/'RevG';V=M/'工程验证'
with tempfile.TemporaryDirectory() as d:
    r=Path(d)/'RevG'
    for name in ('app','firmware','planning'):
        shutil.copytree(G/name,r/name)
    (r/'checks').mkdir()
    for f in [r/'planning/coverage.py',r/'app/around_check.py']:
        subprocess.run([sys.executable,str(f)],check=True)
    for src,name in [(r/'planning/navigation.json','导航回放.json'),(r/'checks/around.json','十向防堵回放.json')]:
        shutil.copyfile(src,V/name)
a=subprocess.run([sys.executable,str(M.parent/'RevL/mecanum.py')],capture_output=True,text=True,check=True)
(V/'四轮运动学.txt').write_text(a.stdout)
