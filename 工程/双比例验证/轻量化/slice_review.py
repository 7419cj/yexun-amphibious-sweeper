"""Compare A0 and updated parts with CuraEngine 5.0; discard machine G-code after measuring.

Arguments: A0 root, A2 output root, CuraEngine executable, Cura 5.0 definitions directory.
"""
import argparse
import hashlib
import csv
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from panel_review import FULL, MODEL, PARTS, STL, DENSITY


def orient(source, target, inverted):
    raw = bytearray(source.read_bytes())
    records = np.frombuffer(raw, STL, offset=84)
    if inverted:
        records["tri"][:, :, 1:] *= -1
        records["normal"][:, 1:] *= -1
    records["tri"] -= np.min(records["tri"], axis=(0, 1))
    target.write_bytes(raw)


def read_moves(path):
    position = 0.
    support = False
    elapsed = 0.
    length = [0., 0.]
    in_layers = False
    for line in path.read_text().splitlines():
        if line.startswith(";TYPE:"):
            support = line.startswith(";TYPE:SUPPORT")
        elif line.startswith(";LAYER:"):
            in_layers = True
        elif line.startswith(";TIME_ELAPSED:"):
            elapsed = float(line.split(":")[1])
        elif line.startswith("G92 E"):
            position = float(line.split("E")[1].split()[0])
        elif line.startswith("G1 "):
            values = {word[0]:word[1:] for word in line.split(";")[0].split()[1:]}
            if "E" in values:
                final = float(values["E"])
                if in_layers and ("X" in values or "Y" in values) and final > position:
                    length[int(support)] += final-position
                position = final
    assert elapsed > 0 and length[0] > 0
    areas = np.pi*1.75**2/4
    return [round(value * areas * DENSITY, 3) for value in length] + [round(elapsed/60, 2)]


def setting(args, options):
    for k,v in options.items():
        args.extend(["-s",f"{k}={v}"])


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ["a0","a2","engine","definitions"]:
        ap.add_argument(name,type=Path)
    ap.add_argument("--a1-model",type=Path,help="Slice the six final A1 model panels in both orientations")
    args=ap.parse_args()
    rows=[]
    for variant in ((MODEL,) if args.a1_model else (FULL, MODEL)):
        nozzle,layer,flow_width,bed=(.6,.25,.65,600) if variant==FULL else (.4,.2,.45,210)
        options={
            "center_object":"true","machine_width":bed,"machine_depth":bed,"machine_height":bed,
            "machine_nozzle_size":nozzle,"layer_height":layer,"layer_height_0":layer,
            "line_width":flow_width,"wall_line_width":flow_width,"wall_line_width_0":flow_width,
            "wall_line_width_x":flow_width,"skin_line_width":flow_width,"infill_line_width":flow_width,
            "support_line_width":flow_width,"infill_line_distance":flow_width,"infill_sparse_density":100,
            "wall_line_count":3,"top_layers":5,"bottom_layers":5,"support_enable":"true",
            "support_angle":50,"support_line_distance":3,"support_z_distance":layer,
            "adhesion_type":"none","material_diameter":1.75,"speed_print":50,"speed_wall_0":26,
            "speed_wall_x":40,"speed_topbottom":32,"speed_infill":50,"speed_support":45,
        }
        with TemporaryDirectory() as folder:
            scratch=Path(folder)
            parts = PARTS[variant] if variant == FULL else sorted(p.stem for p in (args.a0/variant/"STL_mm").glob("*.stl"))
            if args.a1_model:
                parts=sorted(p.stem for p in args.a1_model.glob("M01-*.stl"))
                if set(parts)!={f"M01-{i}{side}" for i in range(1,4) for side in ("L","R")}:
                    raise ValueError("Expected six final panels, M01-1L to M01-3R")
            for part in parts:
                configurations=[("A0_装配姿态",False),("A0_翻面",True)]
                if args.a1_model:
                    configurations=[("最终A1_装配姿态",False),("最终A1_翻面",True)]
                elif part in PARTS[variant]:
                    configurations.append(("A2_翻面",True))
                for config, inv in configurations:
                    source=args.a0/variant/"STL_mm" if config.startswith("A0") else args.a2/variant
                    source_file=(args.a1_model or source)/(part+".stl")
                    orient(source_file,scratch/"part.stl",inv)
                    cmd=[str(args.engine.resolve()),"slice","-j",str((args.definitions/"fdmprinter.def.json").resolve())]
                    setting(cmd,options)
                    cmd.extend(["-e0","-j",str((args.definitions/"fdmextruder.def.json").resolve())])
                    setting(cmd,{k:options[k] for k in ("material_diameter","machine_nozzle_size")})
                    cmd.extend(["-l",str(scratch/"part.stl"),"-o",str(scratch/"trial.gcode")])
                    env=os.environ.copy()
                    env.update(CURA_ENGINE_SEARCH_PATH=str(args.definitions.resolve()),OMP_NUM_THREADS="2")
                    subprocess.run(cmd,env=env,check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
                    row=[variant,part,config,*read_moves(scratch/"trial.gcode")]
                    if args.a1_model:
                        row.append(hashlib.sha256(source_file.read_bytes()).hexdigest())
                    rows.append(row)
    filename="最终A1模型六片切片.csv" if args.a1_model else "切片比较.csv"
    with (args.a2/filename).open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.writer(fp)
        header=["比例","面板","工况","本体耗材_g","支撑耗材_g","Cura累计刀路估时_min"]
        w.writerow(header+(["输入STL_SHA256"] if args.a1_model else []))
        w.writerows(rows)


if __name__=="__main__":
    main()
