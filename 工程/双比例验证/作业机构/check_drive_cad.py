"""Open the exported STEP assemblies, verify solids and detect positive-volume collisions."""
from pathlib import Path
from itertools import combinations
import cadquery as cq
import json
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.XCAFApp import XCAFApp_Application
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool as XCAFDoc
from OCP.TDF import TDF_Label,TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
root=Path(__file__).resolve().parent
def get_parts(path):
    doc=TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    reader=STEPCAFControl_Reader();reader.SetNameMode(True)
    reader.ReadFile(str(path));assert reader.Transfer(doc)
    st=XCAFDoc.ShapeTool_s(doc.Main())
    labels=TDF_LabelSequence();st.GetFreeShapes(labels)
    original=labels.Value(1)
    children=TDF_LabelSequence();st.GetComponents_s(original,children,False)
    pieces={}
    for j in range(1,children.Length()+1):
        comp=children.Value(j)
        ref=TDF_Label()
        assert st.GetReferredShape_s(comp,ref)
        title=TDataStd_Name();ref.FindAttribute(TDataStd_Name.GetID_s(),title)
        name=title.Get().ToExtString()
        pieces[name]=cq.Shape.cast(st.GetShape_s(comp))
    return pieces
# Candidate material densities in g/cm³. Exclude the shaft delivered as part of the motor.
density={'motor-D':('随电机已计',0),'spindle':('钢',7.85),'wheel-hub':('PA12',1.02),
         'hub-washer':('钢',7.85),'hub-M2':('钢',7.85),'bush-in':('工程聚合物假设',1.40),
         'bush-out':('工程聚合物假设',1.40),'front-cap':('铝',2.68),'cap-lugs':('铝',2.68),
         'cap-screws':('钢',7.85),'torque-cradle':('PA12',1.02)}
summary={}
for end in ('front','rear'):
    p=root/'CAD'/'M03'/('M03-'+end+'.step')
    parts=get_parts(p)
    assert len(parts)==14,parts.keys()
    clashes={}
    for (a,first),(b,second) in combinations(parts.items(),2):
        ba=first.BoundingBox();bb=second.BoundingBox()
        if any(min(getattr(ba,axis+'max'),getattr(bb,axis+'max'))-max(getattr(ba,axis+'min'),getattr(bb,axis+'min'))<.001 for axis in 'xyz'):
            continue
        overlap=first.intersect(second).Volume()
        if overlap>1e-6:
            clashes[a+' × '+b]=round(overlap,6)
    density.update({'hanger-'+end:('铝',2.68),'stud-'+end:('钢',7.85),'nut-'+end:('钢',7.85)})
    weights={name:{'材质假设':density[name][0],'几何质量_g':round(shape.Volume()/1000*density[name][1],5)}
             for name,shape in parts.items()}
    summary[end]={'零件组质量预算':weights,'每角质量_g':round(sum(d['几何质量_g'] for d in weights.values()),4),
                  'STEP构件组':list(parts),'零件实体数':sum(len(s.Solids()) for s in parts.values()),
              '实体有效':all(s.isValid() and all(t.isValid() for t in s.Solids()) for s in parts.values()),
              '正体积干涉_mm3':clashes}
(root/'模型轮驱STEP回读.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n')
print(summary)
