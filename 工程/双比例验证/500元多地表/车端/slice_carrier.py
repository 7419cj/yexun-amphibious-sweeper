"""Invoke CuraEngine using supplied Cura 5 definitions. Discard the machine-specific toolpath."""
import argparse,csv,os,subprocess,hashlib
from math import pi
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT=Path(__file__).resolve().parent


def evaluate(path):
    length=[0.,0.];in_layers=False;support=0;old=0.;seconds=0
    with path.open() as fp:
        for ln in fp:
            if ln.startswith(';TYPE:'):support=int(ln.startswith(';TYPE:SUPPORT'))
            elif ln.startswith(';LAYER:'):in_layers=True
            elif ln.startswith(';TIME_ELAPSED:'):seconds=float(ln.split(':')[-1])
            elif ln.startswith('G92 E'):old=float(ln.split('E',1)[1])
            elif ln.startswith('G1 '):
                words={w[0]:w[1:] for w in ln.split(';')[0].split()[1:]}
                if 'E' in words:
                    e=float(words['E'])
                    if e>old and in_layers and ('X'in words or 'Y'in words):length[support]+=e-old
                    old=e
    assert seconds>0 and length[0]>0
    return [l*pi*1.75**2/4*.00127 for l in length]+[seconds/60]


def main():
    ap=argparse.ArgumentParser();ap.add_argument('engine',type=Path);ap.add_argument('definitions',type=Path);a=ap.parse_args()
    rows=[]
    with TemporaryDirectory() as tmp:
        for file in sorted([*(ROOT/'打印STL_mm').glob('*.stl'),*(ROOT/'后滚轮选装').glob('*.stl')]):
            density=100 if '换桥' in file.name else 35
            qty=2 if '打印2件' in file.name else 1
            opts={'center_object':'true','machine_width':210,'machine_depth':210,'machine_height':210,
                  'machine_nozzle_size':.4,'layer_height':.20,'layer_height_0':.20,'material_diameter':1.75,
                  'line_width':.45,'wall_line_width':.45,'wall_line_width_0':.45,'wall_line_width_x':.45,
                  'skin_line_width':.45,'infill_line_width':.45,'support_line_width':.45,
                  'infill_pattern':'lines','infill_sparse_density':density,'infill_line_distance':.45*100/density,
                  'wall_line_count':4,'top_layers':5,'bottom_layers':5,'support_enable':'true',
                  'support_angle':50,'support_line_distance':3,'support_z_distance':.2,'adhesion_type':'none',
                  'speed_print':50,'speed_wall_0':26,'speed_wall_x':40,'speed_topbottom':32,'speed_infill':50,'speed_support':45}
            cmd=[str(a.engine.resolve()),'slice','-j',str(a.definitions.resolve()/'fdmprinter.def.json')]
            for k,v in opts.items():cmd+=['-s',f'{k}={v}']
            g=Path(tmp)/'trial.gcode'
            cmd+=['-e0','-j',str(a.definitions.resolve()/'fdmextruder.def.json'),'-s','machine_nozzle_size=0.4','-s','material_diameter=1.75','-l',str(file),'-o',str(g)]
            env=dict(os.environ,CURA_ENGINE_SEARCH_PATH=str(a.definitions.resolve()),OMP_NUM_THREADS='2')
            subprocess.run(cmd,env=env,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            rows.append([file.stem,qty,density,*[round(n,3) for n in evaluate(g)],hashlib.sha256(file.read_bytes()).hexdigest()])
    with (ROOT/'车端零件切片估算.csv').open('w',newline='',encoding='utf-8-sig') as out:
        wr=csv.writer(out);wr.writerow(('零件','件数','填充率%','每件成品耗材_g','每件支撑耗材_g','每件刀路估时_min','STL_SHA256'));wr.writerows(rows)
    print(rows)
if __name__=='__main__':main()
