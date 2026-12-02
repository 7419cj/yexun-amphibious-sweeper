"""RevF/RevM compartment B-reps, candidate wet mass and coupled roll/trim/heave."""
import csv
import json
from pathlib import Path
import sys

import cadquery as cq
import numpy as np

ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(ROOT.parent))
from hydro import equilibrium, hydrostatics, prism, tris
from reserve import blocks
from bodywork import tank

bounds=((-1004,-393),(-387,307),(313,930))
probe_x=(-520,-53,562)
zone=("前","中","后")
density=30.0     # assumed same density for old and revised cut closed-cell foam
hardware=.6      # both pontoons together, assumed restraint/installation allowance
fills={"端舱A":0.,"端舱25%":.25,"端舱40%":.4,"端舱50%":.5,"端舱B":1.}
original={(j,side):shape for j,side,shape in blocks()}
inside=tank(5)
craft,_=hydrostatics()

def inserts(version):
    if version=="原件":
        return original
    a=np.array([10.,17.,150.,9.,228.,794.])
    b=np.array([8.,9.,157.,8.,224.,797.])
    t,inner_y,outer_y,dx,z0,z1=a+(b-a)*fills[version]
    boundary=tank(t)
    components={}
    for (j,side),old in original.items():
        # Original mid bay remains for both candidates, as this is the least limiting damage case.
        if j==1:
            components[j,side]=old
            continue
        a,b=bounds[j]
        y,z=sorted((side*inner_y,side*outer_y))
        shape=boundary.intersect(prism((a+dx,y,z0),(b-dx,z,z1)))
        # The original 58-mm central well is retained next to the sensor wiring and access cap.
        x=probe_x[j]
        shape=shape.cut(prism((x-60,-29,100),(x+60,29,900)))
        if j==2:
            shape=shape.cut(prism((542,-200,100),(558,200,900)))
        # New shape contains old foam: there is no assumption that overlapping occupied space is gained.
        assert old.cut(shape).Volume()<.02
        assert shape.cut(inside).Volume()<.02
        components[j,side]=shape
    return components

def quantified(components):
    vol=sum(q.Volume() for q in components.values())
    moment=sum(q.Volume()*np.array(q.Center().toTuple()) for q in components.values())
    moment[1]=0
    return vol*2/1e6,moment*2/1e6

def write_csv(name,rows):
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with (ROOT/name).open("w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fields)
        writer.writeheader()
        writer.writerows(rows)

def main():
    old_l,old_moment=quantified(original)
    rows=[]
    spaces=[]
    geometries={}
    for version in ("原件",*fills):
        parts=inserts(version)
        geometries[version]=parts
        volume,moment=quantified(parts)
        extra_l=volume-old_l
        foam_kg=extra_l*density/1000
        increment=0 if version=="原件" else foam_kg+hardware
        # Symmetric fastening allowance at z=510, x=-37 (+/- side members cancel).
        dm=(moment-old_moment)*density/1000+np.array([-37,0,510])*(increment-foam_kg)
        for j,(a,b) in enumerate(bounds):
            cavity=inside.intersect(prism((a,-200,100),(b,200,900)))
            solids=[parts[j,s] for s in (-1,1)]
            cv=cavity.Volume()/1e6
            filled=sum(p.Volume() for p in solids)/1e6
            spaces.append(dict(方案=version,每舷分格=zone[j],原五毫米壁内腔毛容积_L=round(cv,3),
                               泡材体积_L=round(filled,3),净新增泡材_L=round(filled-sum(original[j,s].Volume() for s in (-1,1))/1e6,3),
                               毛余容积_L=round(cv-filled,3),毛余容积率=round((cv-filled)/cv,4),
                               到实际舱壁几何边界最近mm=round(min(p.distance(inside.outerShell() if hasattr(inside,'outerShell') else inside.Shells()[0]) for p in solids),3)))
        for baseline in ([575] if version!="端舱B" else [575,585]):
            total=baseline+increment
            cg=(craft.cg*baseline+dm)/total
            for j in range(3):
                lost=[craft.intact[1]]+[mesh for idx,mesh in enumerate(craft.cells) if idx!=j]
                damaged=lost+[tris(parts[j,s],(0,934,0)) for s in (-1,1)]
                row=equilibrium(craft,np.concatenate(damaged),total,cg,zone[j])
                row.update({"方案":version,"基线kg":baseline,"双舷泡材升":round(volume,4),"净增泡材升":round(extra_l,4),
                            "净增泡材kg":round(foam_kg,4),"附件假设kg":round(increment-foam_kg,4)})
                rows.append(row)
                print(version,baseline,zone[j],total,row.get("min_ref_dry_mm"),flush=True)
    write_csv("整机端舱破损工况.csv",rows)
    write_csv("逐格储备与保留空腔.csv",spaces)
    aggregate={k:min(r["min_ref_dry_mm"] for r in rows if r["方案"]==k and r["基线kg"]==575) for k in fills}
    chosen=max(aggregate,key=aggregate.get)
    for version,p in geometries.items():
        if version!=chosen:continue
        asm=cq.Assembly(name="Yexun_F_A1_end_bay_reserve_replacement")
        for bank in (-1,1):
            for (j,s),shape in p.items():
                if j==1:continue
                # Aft ring divides each aft half-bin into two distinct solids.
                for piece_no,solid in enumerate(sorted(shape.Solids(),key=lambda q:q.Center().x)):
                    asm.add(solid.translate((0,bank*934,0)),name=f"float_{bank}_cell_{j}_bank_{s}_piece_{piece_no+1}",
                            color=cq.Color(.83,.65,.32))
        path=ROOT/"整机两舷前后舱_替换泡材.step"
        asm.save(str(path))
        read=cq.importers.importStep(str(path)).val()
        net=sum(shape.Volume()*2 for (j,s),shape in p.items() if j!=1)
        assert len(read.Solids())==12 and abs(read.Volume()-net)/net<1e-5
        meshes={}
        for i,solid in enumerate(read.Solids()):
            vertices,facets=solid.tessellate(.38,.11)
            meshes["v"+str(i)]=np.array([v.toTuple() for v in vertices])
            meshes["f"+str(i)]=np.array(facets)
        np.savez_compressed(ROOT/"整机两舷前后换装网格_mm.npz",**meshes)
        # Local packaging and obstacles in RevF. Nominal solids in each compartment's own (y=0) axes.
        fit=[]
        for j,(a,b) in enumerate(bounds):
            sx=probe_x[j]
            sensor=prism((sx-16,-12.5,217),(sx+16,12.5,247))
            lead=cq.Solid.makeCylinder(2.5,586,cq.Vector(sx+12,0,247))
            keepout=sensor.fuse(lead)
            hardware_shapes=[sensor,lead]
            clearance_plate=inside.intersect(prism(((-393 if j==0 else 307),-200,180),((-387 if j==0 else 313),200,880)))
            hardware_shapes.append(clearance_plate)
            if j==2:
                ring=inside.intersect(prism((547,-200,200),(553,200,840)))
                ring=ring.cut(prism((543,-109,315),(557,109,715)))
                ring=ring.cut(cq.Solid.makeCylinder(83,175,cq.Vector(562,0,712.5)))
                keepout=keepout.fuse(ring)
                hardware_shapes.append(ring)
            else:ring=None
            midparts=[p[j,side] for side in (-1,1)]
            cavity=inside.intersect(prism((a,-200,100),(b,200,900)))
            clearance=[min(q.distance(item) for q in midparts) for item in hardware_shapes]
            assert min(clearance)>0.1
            fit.append({"仓":zone[j],"探头外包络最短距mm":round(clearance[0],3),"探头引线最短距mm":round(clearance[1],3),
                        "选定隔板最短距mm":round(clearance[2],3),"后加强圈最短距mm":round(clearance[3],3) if ring else "",
                        "扣除已知探头线与后加强圈后余腔L":round((cavity.Volume()-cavity.intersect(keepout).Volume()-sum(q.Volume() for q in midparts))/1e6,3)})
        write_csv("候选舱内硬件与剩余空间.csv",fit)
        netL,new_moment=quantified(p)
        # Sensitivity to 10 kg extra retained water, an aft/off-side wet mass shift, and reserve foam uptake.
        sens=[]
        for name,base,added_kg,shift in (("基线",575,0,[0,0,0]),("多10kg中心湿载",585,0,[0,0,0]),
                    ("70kg湿叶向后向破舱侧各移100mm",575,0,[7000,7000,0]),
                    ("换装端泡材按自身体积1%吸入淡水",575,net/1e6*.01,[0,0,0])):
            dm_foam=(new_moment-old_moment)*density/1000
            inc=(netL-old_l)*density/1000+hardware+added_kg
            centres=np.array([sum(sh.Volume()*sh.Center().x for (i,_),sh in p.items() if i!=1)*2/net,0,
                              sum(sh.Volume()*sh.Center().z for (i,_),sh in p.items() if i!=1)*2/net])
            cg=(craft.cg*base+dm_foam+hardware*np.array([-37,0,510])+added_kg*centres+shift)/(base+inc)
            for j in range(3):
                damaged=[craft.intact[1]]+[mesh for idx,mesh in enumerate(craft.cells) if idx!=j]
                damaged += [tris(p[j,k],(0,934,0)) for k in (-1,1)]
                row=equilibrium(craft,np.concatenate(damaged),base+inc,cg,zone[j])
                row["假设"]=name
                sens.append(row)
        write_csv("候选湿载偏移与吸水敏感性.csv",sens)
        data={"样本中最优候选":chosen,"575kg三格最小抽样干舷mm":aggregate,"STEP读回实体数":len(read.Solids()),"读回体积差百分比":round((read.Volume()/net-1)*100,8),"前后舱换装成品总泡材_L":round(net/1e6,4),
              "总原泡材_L":round(old_l,4),"泡材假设密度kg_m3":density,"双舷安装附件估计_kg":hardware}
        (ROOT/"回读核对.json").write_text(json.dumps(data,ensure_ascii=False,indent=2))
    assert rows[0]["converged"] is False
    assert abs(rows[2]["min_ref_dry_mm"]+33.253)<.2

if __name__=="__main__":main()
