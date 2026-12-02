"""Conservative gross-versus-net drive-interface mass sensitivity for the A1 model."""
from pathlib import Path
import csv

import numpy as np

from hydro import equilibrium, hydrostatics, prism, tris

root=Path(__file__).resolve().parent
craft=hydrostatics()[1]
blocks=[prism((a+10,772,224),(b-10,1067,782)) for a,b in zip(craft.ends,craft.ends[1:])]
with (root/"浮态工况.csv").open(encoding="utf-8-sig") as src:
    prev=[r for r in csv.DictReader(src) if r["case"].startswith("实施候选泡材宽29.5mm_后移25mm") and r["pre_change_mass_g"]=="520"]
assert len(prev)==3
# The hydro solver uses x10 lengths, full-scale-equivalent kg (numerically same as physical grams).
# Match the stated 34.625g total, preserving front/rear mass ratio at the STEP readback precision.
per_corner=np.array([9.6230,7.6893])
mass_pair=2*per_corner*(34.625/(2*sum(per_corner)))
baseline_g=float(prev[0]["mass_kg"])*1000
cg0=np.array([float(prev[0]["cg_"+axis+"_mm"]) for axis in "xyz"])
combined=baseline_g+sum(mass_pair)
moment_xyz=mass_pair@np.array([[-28.2,0,15.5],[66.4,0,15.5]])
cg=(baseline_g*cg0+moment_xyz)/combined
output=[]
for idx,loc in enumerate(("前","中","后")):
    flooded=[craft.intact[1]]+[q for j,q in enumerate(craft.cells) if idx!=j]+[tris(blocks[idx])]
    surf=np.concatenate(flooded)
    check=equilibrium(craft,surf,baseline_g,cg0*10,loc)
    original=float(next(row["min_ref_dry_mm"] for row in prev if "单格"+loc in row["case"]))
    assert abs(check["min_ref_dry_mm"]-original)<.003
    row=equilibrium(craft,surf,combined,cg*10,loc)
    assert row["converged"]
    r={"进水格":loc,"起始整车质量_g":baseline_g,"原最低干舷_mm":original,
       "四角毛质量假设_g":34.625,"两前角合计_g":round(mass_pair[0],6),"两后角合计_g":round(mass_pair[1],6),
       "核算总质量_g":round(combined,6),"新重心X_mm":round(cg[0],5),"新重心Y_mm":round(cg[1],5),
       "新重心Z_mm":round(cg[2],5),"横倾_deg":row["roll_deg"],"纵倾_deg":row["trim_deg"],
       "新最低干舷_mm":row["min_ref_dry_mm"],"干舷变化_mm":round(row["min_ref_dry_mm"]-original,3),
       "归一化最大残差":row["res_max"],"边界":"双气囊收拢、淡水静水；四角接口毛重全部未进原预算，实物应改用替换净重。"}
    output.append(r)
with (root/"模型四角轮驱毛重上界_单格破损.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.DictWriter(f,output[0])
    writer.writeheader()
    writer.writerows(output)
print([(r["进水格"],r["核算总质量_g"],r["新最低干舷_mm"]) for r in output],flush=True)
