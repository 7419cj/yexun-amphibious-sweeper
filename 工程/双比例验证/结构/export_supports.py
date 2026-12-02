"""Export A2 water-box brackets in original vehicle assembly coordinates, mm."""
import json
from pathlib import Path
import cadquery as cq

HERE=Path(__file__).resolve().parent


def tubing(bounds, axis, thickness):
    low,high = bounds
    lengths=[b-a for a,b in zip(low,high)]
    center=[(a+b)/2 for a,b in zip(low,high)]
    inside=[length + 2 if i==axis else length-2*thickness for i,length in enumerate(lengths)]
    base=cq.Workplane("XY").box(*lengths).val()
    bore=cq.Workplane("XY").box(*inside).val()
    return base.cut(bore).translate(cq.Vector(*center))


def export():
    fea=json.loads((HERE/"M09_三维支架有限元.json").read_text())["结果"]
    outputs={}
    for key,s in (("1比1",1),("1比10",.1)):
        design=fea[key]["A2_增高截面"]
        sections=design["截面参数_mm"]
        build=cq.Assembly(name="M09_saddles")
        solids=[]
        for x in (-390*s,550*s):
            for side in (-1,1):
                for kind in ("upright","beam","drop"):
                    w,h,t = [sections[kind][name] for name in ("width","depth","wall")]
                    if kind=="beam":
                        a,b=sorted((side*702*s,side*1267*s))
                        axis=1
                        low=(x-w/2,a,897*s)
                        high=(x+w/2,b,897*s+h)
                    else:
                        y=side*(749 if kind=="upright" else 1255)*s
                        bottom=(734 if kind=="upright" else 825)*s
                        axis=2
                        low=(x-w/2,y-h/2,bottom)
                        high=(x+w/2,y+h/2,897*s)
                    member=tubing((low,high),axis,t)
                    assert member.isValid() and member.Volume()>0
                    solids.append(member)
                    build.add(member, name=f"{kind}_{'L' if side>0 else 'R'}_{'F' if x<0 else 'A'}")
        path=HERE/("M09_A2_full.step" if s==1 else "M09_A2_model.step")
        build.export(str(path), "STEP")
        readback=cq.importers.importStep(str(path)).val()
        mass=readback.Volume()*2.70e-6
        reference=next(iter(design["工况"].values()))["四支架材料质量_kg"]
        assert len(readback.Solids())==12 and abs(reference-mass)<1e-6
        intersections=0
        for i,a in enumerate(solids):
            for b in solids[i+1:]:
                if a.BoundingBox().isInside(b.BoundingBox()) or a.distance(b)<.0001:
                    if a.intersect(b).Volume()>1e-7:
                        intersections+=1
        assert intersections==0
        outputs[key]={"STEP零件数":12,"同套支架内部实质交叉对":intersections,"体积换算质量_kg":mass,
                      "校核范围":"独立支架12根矩形管，端面接触。安装于全车时另核壳体、锁销及工具净空。"}
    (HERE/"M09_STEP复读.json").write_text(json.dumps(outputs,ensure_ascii=False,indent=2)+"\n")
    print(outputs)
    frame=cq.Assembly(name="RevM_A5_full_crossmembers")
    old_volume=0.
    for index,(x,top,depth,t) in enumerate(((-780,349,45,4), (40,349,64,3), (770,287,40,4))):
        extent=((x-29,-356.5,top-depth),(x+29,356.5,top))
        frame.add(tubing(extent,1,t),name=f"crossmember_{index}")
        old_volume+=713*(58*40-50*32)
    frame_path=HERE/"车架_A5_三根横梁候选.step"
    frame.export(str(frame_path),"STEP")
    imported=cq.importers.importStep(str(frame_path)).val()
    assert imported.isValid() and len(imported.Solids())==3
    delta=(imported.Volume()-old_volume)*2.70e-6
    print("A5 three solid CAD members vs 40-mm baseline tube proxy mass delta, kg:",delta)


if __name__=="__main__":
    export()
