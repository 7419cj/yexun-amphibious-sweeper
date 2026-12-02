"""Service travel of both baskets with ToF bridge in place, using real STEP shapes."""
import json
import cadquery as cq
from sensor_bridge import ROOT,build
from verify_sight import hits
parts,_=build()
results={}
def check(path,names,heights,max_lift):
    ass=cq.Assembly.importStep(str(path))
    children={k:o.toCompound() for k,o in ass.traverse() if o.obj is not None}
    basket=cq.Compound.makeCompound([s for n,s in children.items() if n.startswith(names)])
    assert basket.Volume()>0
    for height in heights:
        for dx in (0,-8,-16,-20,-24):
            data=[]
            for dz in range(max_lift+1):
                q=basket.moved(cq.Location(cq.Vector(dx,0,dz+height)))
                if any(hits(q,v)>1e-4 for v in parts.values()):
                    data.append(dz)
            results[f'{path.stem} 档位加高{height} 头前移{-dx}']={'上提终点':max_lift,'相交行程整数mm':data}
            if not data:break
check(ROOT.parent/'陆用/CAD/陆用_硬地总装.step',('L14_','L15_','L16_','L17_'),(0,4,8),65)
check(ROOT.parent/'水用/前置水面撇叶头_毫米.step',('Basket','Flexible_gate'),(0,),45)
(ROOT/'抽篮维护空间.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(results)
