"""CuraEngine 5.0 profile for independent PETG dry-bay material accounting.
python slice_drybox.py /path/to/CuraEngine /path/to/Cura/definitions
"""
from pathlib import Path
from tempfile import TemporaryDirectory
import csv,hashlib,os,sys,subprocess
import numpy as np
P=Path(__file__).resolve().parent
def main():
    engine,defs=map(Path,sys.argv[1:3])
    m=P.parents[1]/'轻量化'
    sys.path.insert(0,str(m))
    from slice_review import orient,read_moves,setting
    config={'center_object':'true','machine_width':210,'machine_depth':210,'machine_height':210,
            'machine_nozzle_size':.4,'layer_height':.2,'layer_height_0':.2,'line_width':.45,
            'wall_line_width':.45,'wall_line_width_0':.45,'wall_line_width_x':.45,
            'skin_line_width':.45,'infill_line_width':.45,'support_line_width':.45,
            'infill_line_distance':1.8,'infill_sparse_density':25,'wall_line_count':3,'top_layers':5,'bottom_layers':5,
            'support_enable':'true','support_angle':50,'support_line_distance':3,'support_z_distance':.2,
            'adhesion_type':'none','material_diameter':1.75,'speed_print':50,'speed_wall_0':26,'speed_wall_x':40,
            'speed_topbottom':32,'speed_infill':50,'speed_support':45}
    rows=[]
    for src in sorted((P.parent/'干舱').glob('D0*.stl')):
        with TemporaryDirectory() as temp:
            d=Path(temp); orient(src,d/'part.stl',False)
            cmd=[str(engine.resolve()),'slice','-j',str((defs/'fdmprinter.def.json').resolve())]
            setting(cmd,config);cmd+=['-e0','-j',str((defs/'fdmextruder.def.json').resolve())]
            setting(cmd,{k:config[k] for k in ('material_diameter','machine_nozzle_size')})
            cmd+=['-l',str(d/'part.stl'),'-o',str(d/'out.gcode')]
            env=os.environ.copy();env.update(CURA_ENGINE_SEARCH_PATH=str(defs.resolve()),OMP_NUM_THREADS='2')
            subprocess.run(cmd,check=True,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            body,support,minutes=read_moves(d/'out.gcode') # shared function uses density 1.20
            rows.append({'件':src.stem,'SHA256':hashlib.sha256(src.read_bytes()).hexdigest(),
                'PETG车载本体_g':round(body*1.27/1.20,3),'PETG丢弃支撑_g':round(support*1.27/1.20,3),
                '刀路时间_min':minutes})
    assert len(rows)==3
    with (P/'干舱三件切片.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,rows[0]);w.writeheader();w.writerows(rows)
    print(rows)
if __name__=='__main__':main()
