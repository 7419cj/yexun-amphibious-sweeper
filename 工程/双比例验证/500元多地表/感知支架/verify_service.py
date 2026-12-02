"""Test a staged basket removal: lift, slide the free basket toward the nose, continue lifting."""
import json
import cadquery as cq
from sensor_bridge import ROOT,build
from verify_sight import hits
bridge,_=build()
results={}
def check(path,prefixes,height,final,starts):
    ass=cq.Assembly.importStep(str(path))
    comps={n:o.toCompound() for n,o in ass.traverse() if o.obj is not None}
    basket=cq.Compound.makeCompound([s for n,s in comps.items() if n.startswith(prefixes)])
    fixed={k:v for k,v in comps.items() if not k.startswith(prefixes)}
    # The head clamp is the only stationary component in the land module.
    if height:
        fixed={k:v.translate((0,0,0 if k.startswith('L01_') else height)) for k,v in fixed.items()}
    vehicle={}
    for fpath in [ROOT.parent/'车端/车架与行走浮舱_占位总装.step',ROOT.parent/'干舱/干舱_托盘与元件包络.step']:
        frame=cq.Assembly.importStep(str(fpath))
        vehicle.update({k:o.toCompound() for k,o in frame.traverse() if o.obj is not None})
    targets={**bridge,**fixed,**vehicle}
    blocked={}
    def collision(dx,dz):
        if (dx,dz) not in blocked:
            q=basket.moved(cq.Location(cq.Vector(dx,0,dz+height)))
            blocked[(dx,dz)]=[k for k,v in targets.items() if hits(q,v)>1e-4]
        return blocked[(dx,dz)]
    trials=[]
    for transition in starts:
        for dx in (20,24,18,16,14,12,10,8):
            test=[(0,j) for j in range(transition+1)]+[(-j,transition) for j in range(1,dx+1)]+[(-dx,j) for j in range(transition+1,final+1)]
            bad=next(((x,z,collision(x,z)) for x,z in test if collision(x,z)),None)
            if not bad:
                trials.append({'先上提_mm':transition,'再向前平移_mm':dx,'最终上提_mm':final,'1mm采样姿态数':len(test),'检测交叠':[]})
                results[f"{path.stem} +{height}mm"]=trials
                return
            trials.append({'先上提_mm':transition,'向前平移_mm':dx,'首次交叠姿态及件名':bad})
    results[f"{path.stem} +{height}mm"]=trials
check(ROOT.parent/'水用/前置水面撇叶头_毫米.step',('Basket','Flexible_gate'),0,105,(18,20,21,22,16))
for file,delta in [('陆用_硬地总装.step',0),('陆用_短草总装.step',0),('陆用_短草总装.step',4)]:
    check(ROOT.parent/'陆用/CAD'/file,('L14_','L15_','L16_','L17_'),delta,140,(52,50,54,56))
(ROOT/'原位转向抽篮轨迹.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(results)
