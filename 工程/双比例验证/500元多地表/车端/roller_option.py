"""Removable 30-mm trailing roller; the metal sleeve is clamped, the PETG wheel runs on it."""
from pathlib import Path
import json
import cadquery as cq
from build_carrier import ROOT, PRINT,block,cyl,fixed_parts,outlines,mt_solution


def roller_parts():
    fork=block(48,50.3,-11.2,11.2,20,25)
    for sign in (-1,1):
        def radial(x0,x1,y0,y1,z0,z1):
            lo,hi=sorted((sign*y0,sign*y1))
            return block(x0,x1,lo,hi,z0,z1)
        fork=fork.fuse(radial(48,77,4.6,11.2,20,25))
        fork=fork.fuse(radial(60,72,3.6,6.6,11,21))
        fork=fork.cut(cyl(66,sign*7.366,19.9,1.2,5.3,(0,0,1)))
    fork=fork.cut(cyl(66,-7,15,1.7,14,(0,1,0))).clean()
    wheel=cyl(66,-3,15,15,6,(0,1,0)).cut(cyl(66,-3.2,15,2.15,6.4,(0,1,0)))
    for i in range(5):
        import math
        t=math.radians(i*72)
        wheel=wheel.cut(cyl(66+8*math.cos(t),-3.2,15+8*math.sin(t),2.7,6.4,(0,1,0)))
    sleeve=cyl(66,-3.6,15,2,7.2,(0,1,0)).cut(cyl(66,-3.65,15,1.6,7.3,(0,1,0)))
    return {'后固定叉':fork,'Ø30滚轮':wheel,'4mm外径金属定距套':sleeve}


def run():
    folder=ROOT/'后滚轮选装';folder.mkdir(exist_ok=True)
    kit=roller_parts()
    ass=cq.Assembly(name='option_roller')
    for i,(key,p) in enumerate(kit.items(),1):ass.add(p,name=f'R{i}')
    path=folder/'Ø30后滚轮替换盒.step';ass.export(str(path))
    reopened=cq.importers.importStep(str(path)).solids().vals()
    assert len(reopened)==3 and all(p.isValid() for p in reopened)
    base={k:v for k,v in {**fixed_parts(),**outlines()}.items() if '后滚珠' not in k}
    for name,shape in list(kit.items())[:2]:
        local=shape.rotate((0,0,0),(1,0,0),180 if name=='后固定叉' else 90)
        b=local.BoundingBox()
        local=local.translate((-b.xmin,-b.ymin,-b.zmin))
        cq.exporters.export(local,str(folder/(name+'.stl')),tolerance=.03,angularTolerance=.12)
    for group,path in [('干舱',ROOT.parent/'干舱/干舱_托盘与元件包络.step'),
                       ('传动',ROOT.parent/'传动/传动装车_毫米.step'),
                       ('感知',ROOT.parent/'感知支架/共用感知桥_含部件包络.step'),
                       ('S浮条',ROOT.parent/'配载/舷侧可拆闭孔浮条_S.step')]:
        assembly=cq.Assembly.importStep(str(path))
        base.update({group+'_'+n:o.toCompound() for n,o in assembly.traverse() if o.obj is not None})
    sweep=cyl(66,-3,15,15,6,(0,1,0)).cut(cyl(66,-3.1,15,2.15,6.2,(0,1,0)))
    for name,part in {**base,**kit}.items():
        if name=='Ø30滚轮':continue
        a,b=sweep.BoundingBox(),part.BoundingBox()
        if any(min(getattr(a,k+'max'),getattr(b,k+'max'))<=max(getattr(a,k+'min'),getattr(b,k+'min'))+1.e-6 for k in 'xyz'):continue
        assert sweep.intersect(part).Volume()<1.e-5,('车轮整周扫掠',name)
    rows=[]; bad=[]
    for key,shape in kit.items():
        for other,obj in {**base,**kit}.items():
            if key==other:continue
            a,b=shape.BoundingBox(),obj.BoundingBox()
            if any(min(getattr(a,c+'max'),getattr(b,c+'max'))-max(getattr(a,c+'min'),getattr(b,c+'min'))<-1e-5 for c in 'xyz'):continue
            volume=shape.intersect(obj).Volume()
            if volume>1e-5:bad.append([key,other,volume])
            if shape.distance(obj)<1e-6:rows.append([key,other,volume])
    assert not bad,bad
    weights={name:round(p.Volume()*(.00127 if i<2 else .0085),3) for i,(name,p) in enumerate(kit.items())}
    result={'零件质量_g_两打印件取实心PETG_金属套取黄铜':weights,'零位实体体积穿入':bad,'名义接触':rows,'整轮360度回转物质外包与车架及新驱动、干舱、感知、泡条正体积交叠':0,
            '自保持轮轴':'X66 Y0 Z15；Ø30滚轮宽6、孔Ø4.3、定距套外径4内径3.2长7.2，左右转动余量各0.6',
            '增配硬件':'1根M3×18或20贯穿轴螺钉、1个M3防松螺母与2片垫圈、1根金属定距套、2个M2×12装架螺钉与螺母垫圈。'}
    (folder/'替换件校核.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
if __name__=='__main__':run()
