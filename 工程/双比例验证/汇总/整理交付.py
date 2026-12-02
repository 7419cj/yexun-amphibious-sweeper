"""Create two unambiguous A1 shell sets and an offline A0+A1 project archive."""
import argparse
import csv
import hashlib
import json
import shutil
import struct
from collections import Counter
from pathlib import Path
from zipfile import ZIP_DEFLATED,ZipFile

root=Path(__file__).resolve().parents[3]
study=root/"工程/双比例验证"
parser=argparse.ArgumentParser()
parser.add_argument("a0",type=Path)
parser.add_argument("dest",type=Path)
args=parser.parse_args()
a0=args.a0.resolve()
dest=args.dest.resolve()
dest.mkdir(parents=True,exist_ok=True)
drawings=study/"汇总"
integrated=study/"装配与对位/装配"
model=integrated/"模型_替换罩片_STL_mm"
shutil.copy2(drawings/"使用顺序.txt",dest/"使用顺序.txt")
record={}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def stl_info(file):
    raw=file.read_bytes()
    size,=struct.unpack_from("<I",raw,80)
    assert len(raw)==84+50*size
    edges=Counter()
    volume6=0
    adj={}
    for values in struct.iter_unpack("<12fH",raw[84:]):
        a,b,c=[tuple(values[k:k+3]) for k in (3,6,9)]
        assert len(set((a,b,c)))==3,file
        for i,j in [(a,b),(b,c),(c,a)]:
            edges[i,j]+=1
            adj.setdefault(i,set()).add(j)
        x,y,z=a
        volume6+=x*(b[1]*c[2]-b[2]*c[1])+y*(b[2]*c[0]-b[0]*c[2])+z*(b[0]*c[1]-b[1]*c[0])
    assert all(n==edges[j,i]==1 for (i,j),n in edges.items()) and volume6>0,file
    todo=[a]
    seen=set()
    while todo:
        k=todo.pop()
        if k in seen:continue
        seen.add(k);todo.extend(adj[k]-seen)
    assert len(seen)==len(adj),file
    return size,round(volume6/6,3)
def include(archive,folder,prefix):
    for path in sorted(folder.rglob("*")):
        if path.is_file() and "__pycache__" not in path.parts and not path.name.endswith((".pyc",".blend1")):
            archive.write(path,str(Path(prefix)/path.relative_to(folder)))

for scale,cn,ct in [("F_1to1","整机",32),("M_1to10","模型",6)]:
    folder=dest/"最终罩片"/scale
    folder.mkdir(exist_ok=True,parents=True)
    replacements=integrated/(cn+"_替换罩片_STL_mm")
    loc={r["零件"]:[float(r["装配原点 "+d]) for d in "XYZ"] for r in csv.DictReader((a0/scale/"M01_打印件坐标与包络_mm.csv").open(encoding="utf-8-sig"))}
    for r in list(csv.reader((replacements/"装配原点与开口.csv").open(encoding="utf-8-sig")))[1:]:
        loc[r[0]]=list(map(float,r[1:4]))
    manifest=[]
    for file in sorted((a0/scale/"STL_mm").glob("*.stl")):
        chosen=replacements/file.name
        updated=chosen.is_file()
        source=chosen if updated else file
        target=folder/file.name
        shutil.copy2(source,target)
        n,v=stl_info(target)
        manifest.append([file.stem,*loc[file.stem],n,v,"A1" if updated else "沿用A0",sha(target)])
    assert len(manifest)==ct
    with (folder/"罩片清单与世界坐标_mm.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(("件号","STL原点在总装X","Y","Z","三角面数","体积_mm3","版本","SHA256"))
        w.writerows(manifest)
    record[cn]={"单连通定向闭合罩片":len(manifest),"更改罩片":sum(r[-2]=="A1" for r in manifest)}
for rel in ["汇总/叶巡_双比例验证总报告_A1.pdf","汇总/A1_双比例改版装配图.pdf","汇总/双比例_部件与实测记录.xlsx",
            "装配与对位/装配/整机_A1候选.blend","装配与对位/装配/模型_A1候选.blend"]:
    p=study/rel
    shutil.copy2(p,dest/p.name)

for scale in ["F_1to1","M_1to10"]:
    p=next((a0/scale).glob("*.pdf"))
    shutil.copy2(p,dest/p.name)
(dest/"可交付文件复核.json").write_text(json.dumps(record,ensure_ascii=False,indent=2))
zip_path=dest.parent/"叶巡_双比例图纸与验证_A1.zip"
with ZipFile(zip_path,"w",compression=ZIP_DEFLATED,compresslevel=4) as z:
    z.write(dest/"使用顺序.txt","使用顺序.txt")
    z.write(dest/"可交付文件复核.json","可交付文件复核.json")
    include(z,dest/"最终罩片","最终罩片")
    include(z,a0,"A0基础图纸")
    include(z,study,"工程/双比例验证")
    for f in ["工程/双比例试制/源程序/design.py","工程/RevM/源程序/interlocks.py","工程/RevM/源程序/water_mission.py","工程/RevG/app/perception.py","工程/RevM/RevM_机电接口与试制.xlsx"]:
        z.write(root/f,f)
with ZipFile(zip_path) as z:
    assert not z.testzip()
    assert len(z.namelist())==len(set(z.namelist()))
print(json.dumps({"记录":record,"压缩包":str(zip_path),"文件数":len(z.namelist()),"字节":zip_path.stat().st_size},ensure_ascii=False))
