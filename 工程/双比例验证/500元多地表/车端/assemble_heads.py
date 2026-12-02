"""Integrate the actual land and water CAD with the bolted common vehicle carrier."""
from hashlib import sha256
import json
import argparse
from itertools import product
import cadquery as cq
from build_carrier import fixed_parts,outlines,block,ROOT
from fastener_fit import hardware


def nears(a,b,epsilon=2e-5):
    aa,bb=a.BoundingBox(),b.BoundingBox()
    return all(min(getattr(aa,k+'max'),getattr(bb,k+'max'))-
               max(getattr(aa,k+'min'),getattr(bb,k+'min'))>=-epsilon for k in 'xyz')


def place(only=None):
    files={'硬地':ROOT.parent/'陆用/CAD/陆用_硬地总装.step','短草':ROOT.parent/'陆用/CAD/陆用_短草总装.step',
           '水面':ROOT.parent/'水用/前置水面撇叶头_毫米.step'}
    folder=ROOT/'三工况整车STEP';folder.mkdir(exist_ok=True)
    dry_file=ROOT.parent/'干舱/干舱_托盘与元件包络.step'
    dry=cq.Assembly.importStep(str(dry_file))
    dry_parts={n:o.toCompound() for n,o in dry.traverse() if o.obj is not None}
    sensor_file=ROOT.parent/'感知支架/共用感知桥_含部件包络.step'
    sensor=cq.Assembly.importStep(str(sensor_file))
    sensor_parts={n:o.toCompound() for n,o in sensor.traverse() if o.obj is not None}
    chassis=fixed_parts()
    other={k:v for k,v in outlines().items() if k.startswith(('浮舱','后滚珠'))}
    drive_file=ROOT.parent/'传动/传动装车_毫米.step'
    drive=cq.Assembly.importStep(str(drive_file))
    drive_parts={n:o.toCompound() for n,o in drive.traverse() if o.obj is not None}
    vehicle={**chassis,**other}
    drive_touches=[]
    for (dn,ds),(vn,vs) in product(drive_parts.items(),vehicle.items()):
        if nears(ds,vs):
            volume=ds.intersect(vs).Volume()
            if ds.distance(vs)<1e-5:drive_touches.append([dn,vn,round(volume,5)])
    if any(t[2]>.0001 for t in drive_touches):raise RuntimeError(('driveline',drive_touches))
    vehicle={**vehicle,**drive_parts}
    sensor_touches=[]
    for (sn,ss),(vn,vs) in product(sensor_parts.items(),{**vehicle,**dry_parts}.items()):
        if not nears(ss,vs):continue
        vol=ss.intersect(vs).Volume()
        if ss.distance(vs)<1.e-5:sensor_touches.append([sn,vn,round(vol,6)])
    if any(t[2]>.0001 for t in sensor_touches):raise RuntimeError(('sensor',sensor_touches))
    dry_touches=[]
    for (dn,ds),(vn,vs) in product(dry_parts.items(),vehicle.items()):
        if not nears(ds,vs):continue
        volume=ds.intersect(vs).Volume()
        if ds.distance(vs)<1e-5:dry_touches.append([dn,vn,round(volume,5)])
    if any(t[2]>.0001 for t in dry_touches):raise RuntimeError(('dry_chassis',dry_touches))
    foam_file=ROOT.parent/'配载/舷侧可拆闭孔浮条_S.step'
    foam=cq.Assembly.importStep(str(foam_file))
    foam_parts={f'EPP_{n}':o.toCompound() for n,o in foam.traverse() if o.obj is not None}
    foam_touch=[]
    for (fn,fs),(vn,vs) in product(foam_parts.items(),{**vehicle,**dry_parts,**sensor_parts}.items()):
        if nears(fs,vs):
            v=fs.intersect(vs).Volume()
            if fs.distance(vs)<1e-5:foam_touch.append([fn,vn,round(v,5)])
    if any(t[2]>.0001 for t in foam_touch):raise RuntimeError(('foam',foam_touch))
    summary_file=ROOT/'三工况装配干涉.json'
    result=json.loads(summary_file.read_text()) if only and summary_file.exists() else {}
    for title,source in files.items():
        if only and title!=only:continue
        head=cq.Assembly.importStep(str(source))
        head_parts={name:o.toCompound() for name,o in head.traverse() if o.obj is not None}
        pairs=[]
        all_parts={**chassis,**other}
        scenario_foam=foam_parts if title=='水面' else {}
        # In the load-carrying bridge, only the two supporting
        # ledges protrude 3.8 mm. Their swept volumes in the head coordinates give
        # a continuous check between the zero and fully disengaged states.
        for part in head_parts.values():
            assert part.BoundingBox().xmax<=-119.999
            for y in (-45,45):
                swept=block(-123.8,-116.2,y-4,y+4,37.2,40)
                if nears(swept,part):assert swept.intersect(part).Volume()<1e-5

        for dx in (0,-2,-8,-20):
            hits=[]
            for (name,part),(cn,cs) in product(head_parts.items(),{**all_parts,**dry_parts,**sensor_parts,**drive_parts,**scenario_foam}.items()):
                part=part.translate((dx,0,0)) if dx else part
                if not nears(part,cs):continue
                volume=part.intersect(cs).Volume()
                gap=part.distance(cs)
                if dx==0 and gap<1e-5:
                    pairs.append([name,cn,round(volume,5)])
                if volume>1e-4:hits.append([name,cn,round(volume,5)])
            if hits:raise RuntimeError((title,dx,hits))
        ass=cq.Assembly(name='Budget_sweeper')
        for i,(key,shape) in enumerate(all_parts.items(),1):
            ass.add(shape,name=f'chassis_P{i:02}',color=cq.Color('#438494' if key in chassis else '#bd9967'))
        if scenario_foam:ass.add(foam,name='removable_S_floats')
        ass.add(drive,name='installed_driveline')
        ass.add(dry,name='electronics_compartment')
        ass.add(sensor,name='range_sensors')
        ass.add(head,name='interchangeable_head')
        # These screws are removed for the extraction sweep. The nuts and bent-end
        # retention wire stay on the vehicle; only the straight wire span is modelled.
        steel=cq.Assembly(name='M3_head_interface')
        for side in (-1,1):
            for tag,part in zip(('nut','wire','washer','screw'),hardware(side*45,2.4 if title=='水面' else 4.0)):
                for cn,cs in {**vehicle,**sensor_parts,**dry_parts,**head_parts}.items():
                    if nears(part,cs):assert part.intersect(cs).Volume()<1e-4,(title,tag,cn)
                steel.add(part,name=f'{tag}_{side}',color=cq.Color('#69797d'))
        ass.add(steel,name='quick_change_fasteners')
        target=folder/(title+'_整车配置.step')
        staging=target.with_name('.'+target.stem+'.writing.step')
        ass.export(str(staging))
        reopened=cq.importers.importStep(str(staging)).solids().vals()
        expected=8+len(all_parts)+len(dry_parts)+len(sensor_parts)+len(drive_parts)+len(scenario_foam)+sum(len(p.Solids()) for p in head_parts.values())
        assert len(reopened)==expected and all(p.isValid() for p in reopened)
        staging.replace(target)
        b=ass.toCompound().BoundingBox()
        result[title]={'作业头源文件':source.name,'作业头源SHA256':sha256(source.read_bytes()).hexdigest(),
                       '干舱源SHA256':sha256(dry_file.read_bytes()).hexdigest(),'干舱与载体相接':dry_touches,
                       '传动源SHA256':sha256(drive_file.read_bytes()).hexdigest(),'传动与载体相接':drive_touches,
                       '感知源SHA256':sha256(sensor_file.read_bytes()).hexdigest(),'感知与载体相接':sensor_touches,
                       'S外置浮条SHA256_水用':sha256(foam_file.read_bytes()).hexdigest() if scenario_foam else None,
                       '水面示例S泡条接触':foam_touch if scenario_foam else [],
                       '示例S泡条X范围_mm':([round(getattr(foam.toCompound().BoundingBox(),k),3) for k in ('xmin','xmax')] if scenario_foam else None),'作业头实体数':sum(len(t.Solids()) for t in head_parts.values()),'整车装配回读闭合实体':len(reopened),
                       '整车外廓XY_Zmm':[[round(getattr(b,k+f),3) for k in 'xyz'] for f in ('min','max')],
                       '名义实接触或重合件及其相交体积_mm3':pairs,
                       '头轴向抽出位置_mm':[0,-2,-8,-20],'核查到的穿入对':0,'两托肩0至3.8mm初始拆装连续扫掠实体交叠':0}
    summary_file.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(result)
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--only',choices=('硬地','短草','水面'))
    place(parser.parse_args().only)
