"""新车现实配载与可更换舷侧浮条；通过 head_coupled.py --ledger 运行。"""
from pathlib import Path
import sys,csv,math,json
from functools import lru_cache
import numpy as np
import cadquery as cq
from hydro import prism,tris
from trim_budget import DIR, save_table
from built_mass import meshes
P=DIR.parent
def block(lo,hi):
    return tris(prism(np.array(lo)*10.,np.array(hi)*10.))
def foam(x0,x1,b,z0,z1):
    return [(block((x0,109,z0),(x1,109+b,z1)),1.),
            (block((x0,-109-b,z0),(x1,-109,z1)),1.)]
def evaluate(scenario,attachments,parts):
    frame=meshes(P/'车端/车架与快换桥_安装.step')
    frame_g=[35.403,50.807,15.754,15.754,1.216]
    assert len(frame)==len(frame_g)
    chassis=[]
    # Use each printed item's actual center and bound heights. Below the waterline all resin
    # counts by its volume. No credit for sealed infill. Only partially submerged items
    # use a uniform rectangular distribution around the measured CAD center.
    for s,g in zip(frame,frame_g):
        bb=s.BoundingBox();c=np.array(s.Center().toTuple())
        dz=2*max(bb.zmax-c[2],c[2]-bb.zmin); dx=bb.xlen
        dy=g/1.27*1000/(dx*dz)
        lo=c-np.array([dx,dy,dz])/2;hi=2*c-lo
        chassis.append((block(lo,hi),1.))
    dryvol=[(block((-43,-35,39),(72,35,96)),1.)]
    sysargs=sys.argv
    options={'无附条':None,
             'S短后条':(0,82,18,47,77),
             'M中后条':(-53,85,30,38,75),
             'L长后条':(-65,93,45,32,76),
             'L偏尾条':(-40,110,50,32,76),
             'S2跨两杆':(-50,82,15,48,78),
             'M2跨两杆':(-50,82,27,38,78),
             'L2跨两杆':(-60,93,40,32,77)}
    rows=list(csv.DictReader((DIR/'从零质量合计与重心.csv').open(encoding='utf-8-sig')))
    if '--qualify' in sysargs:
        qualify(scenario,attachments,rows,chassis,dryvol)
        return
    results=[]
    for boundary,struct in [('保守双舱',[]),('密闭干舱加树脂支架',chassis+dryvol)]:
        for label,opt in options.items():
            tag=boundary+label;additional=[] if opt is None else foam(*opt)
            attachments[tag]=struct+additional
            for tier in ('轻','初装','重'):
                q=next(r for r in rows if r['情景']==tier and r['模式']=='裸基车' and r['装饰外罩']=='False')
                m=float(q['质量_g']);mom=np.array([float(q['重心'+k+'_mm']) for k in 'XYZ'])*m
                if opt is not None:
                    x0,x1,w,z0,z1=opt;vol=2*(x1-x0)*w*(z1-z0)/1000.;g=vol*.03+2
                    m+=g;mom+=g*np.array([(x0+x1)/2,0,(z0+z1)/2])
                for wet in (0,10):
                    rr=scenario(wet,'完好',m,0,1.,-146.,False,tuple(mom/m),tag,False)
                    results.append({'浮力口径':boundary,'浮条':label,'整车称量情景':tier,**rr})
    save_table(DIR/'浮条_试配筛选.csv',results)
    print('trial done',len(results),flush=True)

def qualify(scenario,attachments,rows,chassis,dryvol):
    choices={'无浮条':None,'S':(-142,48,15,48,78),'L':(-84,69,40,32,77)}
    stats=[]
    for name,x in choices.items():
        if x is None:continue
        x0,x1,b,z0,z1=x
        parts=[prism((x0,109 if y>0 else -109-b,z0),(x1,109+b if y>0 else -109,z1)) for y in (-1,1)]
        asm=cq.Assembly(name='strap_float_'+name)
        for side,sh in zip(('starboard','port'),parts):asm.add(sh,name=side)
        path=DIR/('舷侧可拆闭孔浮条_'+name+'.step')
        def ends(sh):
            box=sh.BoundingBox();return tuple(round(v,3) for v in (box.xmin,box.xmax,box.ymin,box.ymax,box.zmin,box.zmax))
        if not path.exists() or sorted(ends(s) for s in meshes(path))!=sorted(ends(s) for s in parts):
            asm.export(str(path))
        r=meshes(path); vol=sum(s.Volume() for s in r)/1000
        assert len(r)==2 and abs(vol-2*(x1-x0)*b*(z1-z0)/1000)<.001
        stats.append({'尺寸级':name,'单件长宽高_mm':f'{x1-x0} × {b} × {z1-z0}','两件体积_mL':round(vol,2),
             '两件泡材质量_g':round(vol*.03,3),'额外四绑带及胶预算_g':5,'外宽_mm':2*(109+b),
             '一件范围_XY绝对值Z':str(x),'位置':f'X {x0}…{x1}，|Y| 109…{109+b}，Z {z0}…{z1}'})
    save_table(DIR/'舷侧浮条尺寸.csv',stats)
    full=[]
    @lru_cache(maxsize=None)
    def one(name,bound,qm,qx,qy,qz,leaf,case):
        spec=choices[name];key=(name,bound);m=qm;mom=qm*np.array([qx,qy,qz])
        attach=[] if bound=='双舱' else chassis+dryvol
        if spec:
            x0,x1,b,z0,z1=spec;vol=2*(x1-x0)*b*(z1-z0)/1000;g=.03*vol+5
            m+=g;mom+=g*np.array([(x0+x1)/2,0,(z0+z1)/2])
            attach=attach+foam(*spec)
        attachments[key]=attach
        return scenario(leaf,case,m,0,1.,-146.,False,tuple(mom/m),key,False)
    if '--geometry' in sys.argv:return
    if '--mark' in sys.argv:
        out=[]
        q=next(r for r in rows if r['情景']=='初装' and r['模式']=='裸基车' and r['装饰外罩']=='False')
        cg=np.array([float(q['重心'+k+'_mm']) for k in 'XYZ']);m=float(q['质量_g'])
        choices['L初装位']=(-94,59,40,32,77)
        # Lower both motor envelopes, the V cradles and attached ties. Side mount screws stay in the chassis.
        cg[2]-=(36+19.2946+1.2)*8/m
        for leaf in (0,10,20):
            for bound in ('双舱','计密闭干舱与底架'):
                for case in ('完好','前格破损','中格破损','后格破损'):
                    rr=dict(one('L初装位',bound,m,*cg,leaf,case))
                    cc=math.cos(math.radians(rr['横倾_deg']))*math.cos(math.radians(rr['纵倾正为尾沉_deg']))
                    rr['Z29实际选档桨顶浸深_mm']=round(rr['两桨顶Z49最小浸深_mm']+8*cc,3)
                    out.append({'L安装前端X_mm':-94,'L安装后端X_mm':59,'浮力口径':bound,**rr})
        save_table(DIR/'L初装位含低桨实际重心及破舱.csv',out)
        return
    if '--Lmid' in sys.argv:
        out=[]
        q=next(r for r in rows if r['情景']=='初装' and r['模式']=='裸基车' and r['装饰外罩']=='False')
        for dx in (-2,-4,-6,-8,-10,2,4):
            n='Lmid'+str(dx);choices[n]=(-84+dx,69+dx,40,32,77)
            for leaf in (0,10,20):
                for bound in ('双舱','计密闭干舱与底架'):
                    rr=one(n,bound,float(q['质量_g']),*(float(q['重心'+k+'_mm']) for k in 'XYZ'),leaf,'完好')
                    out.append({'浮条前移负_mm':dx,'口径':bound,**rr})
        save_table(DIR/'L初装量水标记筛选.csv',out);return
    if '--assembly' in sys.argv:
        results=[]
        for tier in ('轻','初装','重'):
            q=next(r for r in rows if r['情景']==tier and r['模式']=='裸基车' and r['装饰外罩']=='False')
            for nm in ('S','L'):
                for leaf in (0,10,20):
                    for bound in ('双舱','计密闭干舱与底架'):
                        rr=one(nm,bound,float(q['质量_g']),*(float(q['重心'+k+'_mm']) for k in 'XYZ'),leaf,'完好')
                        results.append({'档':tier,'浮条':nm,'口径':bound,**rr})
        save_table(DIR/'两档实装工况快速回读.csv',results)
        return
    if '--length' in sys.argv:
        out=[]
        q=next(r for r in rows if r['情景']=='初装' and r['模式']=='裸基车' and r['装饰外罩']=='False')
        cg=[float(q['重心'+k+'_mm']) for k in 'XYZ'];m=float(q['质量_g'])
        for x0 in (-96,-106,-116,-126,-136,-142,-148):
            for x1 in (48,58):
                n=f'S{x0}_{x1}';choices[n]=(x0,x1,15,48,78)
                for wet in (0,10,20):
                    for bound in ('双舱','计密闭干舱与底架'):
                        rr=one(n,bound,m,*cg,wet,'完好')
                        out.append({'前缘X':x0,'后缘X':x1,'浮力口径':bound,**rr})
        save_table(DIR/'S长度与两端位置筛选.csv',out)
        return
    if '--shift' in sys.argv:
        out=[]
        for name,tier in [('S','初装'),('L','重')]:
            orig={'S':(-50,82,15,48,78),'L':(-60,93,40,32,77)}[name];q=next(r for r in rows if r['情景']==tier and r['模式']=='裸基车' and r['装饰外罩']=='False')
            cg=[float(q['重心'+k+'_mm']) for k in 'XYZ'];m=float(q['质量_g'])
            for drift in (-12,-16,-20,-24,-28,-32,-36,-40,-44):
                x0,x1,w,a,b=orig;n=f'{name}{drift}';choices[n]=(x0+drift,x1+drift,w,a,b)
                for wet in (0,10,20):
                    for bound in ('双舱','计密闭干舱与底架'):
                        rr=one(n,bound,m,*cg,wet,'完好')
                        out.append({'浮条':name,'位置平移_mm':drift,'浮力口径':bound,**rr})
        save_table(DIR/'前后配平位置筛选.csv',out)
        return
    for tier in (() if '--gates' in sys.argv else ('轻','初装','重')):
        for cover in (False,True):
            q=next(r for r in rows if r['情景']==tier and r['模式']=='裸基车' and r['装饰外罩']==str(cover))
            qm=float(q['质量_g']); c=[float(q['重心'+k+'_mm']) for k in 'XYZ']
            for name in (choices if not cover else ('L',)):
                for boundary in ('双舱','计密闭干舱与底架'):
                    for leaf in (0,10,20):
                        for case in ('完好','前格破损','中格破损','后格破损'):
                            rr=dict(one(name,boundary,qm,*c,leaf,case))
                            if name=='无浮条':
                                expected=next(float(r['质量_g']) for r in rows if r['情景']==tier and r['模式']=='水面' and r['装饰外罩']==str(cover))+leaf
                                assert abs(rr['总质量_g']-expected)<.035,(rr['总质量_g'],expected)
                            if rr['浮唇状态']!='平衡未解':
                                # A lowered prop apex at Z41, h-world difference includes cos(roll)*cos(trim).
                                cc=math.cos(math.radians(rr['横倾_deg']))*math.cos(math.radians(rr['纵倾正为尾沉_deg']))
                                rr['降档Z29两桨尖最小浸深_mm']=round(rr['两桨顶Z49最小浸深_mm']+8*cc,3)
                            full.append({'质量情景':tier,'外罩':str(cover),'浮条配置':name,'浮力口径':boundary,**rr})
    if full:save_table(DIR/'实称总账与舷侧浮条_运行矩阵.csv',full)
    print('final matrix done',len(full),flush=True)
    # For a gross allowable limit, hold the intact budget's bare CG and apply additional
    # trim ballast at that CG; single breached chamber is recovery only. Use 10g wet load.
    # Both bounding buoyancy assumptions must leave >=10mm intact and >=5mm when breached.
    lines=[]
    for name,tier in [('S','初装'),('L','重')]:
        q=next(r for r in rows if r['情景']==tier and r['模式']=='裸基车' and r['装饰外罩']=='False')
        cg=[float(q['重心'+k+'_mm']) for k in 'XYZ']
        spec=choices[name];x0,x1,b,z0,z1=spec;grams=2*(x1-x0)*b*(z1-z0)*.00003+5
        water_r=next(r for r in rows if r['情景']==tier and r['模式']=='水面' and r['装饰外罩']=='False')
        head=float(water_r['质量_g'])-float(q['质量_g'])
        def margins(gross,active=None):
            remaining=gross-10-head-grams
            values=[]
            for bound in ('双舱','计密闭干舱与底架'):
                for case in ('完好','前格破损','中格破损','后格破损'):
                    if active and (bound,case)!=active:continue
                    rr=one(name,bound,remaining,*cg,10,case)
                    values.append((rr.get('最低浮舱顶角干舷_mm',-999.)-(10 if case=='完好' else 5),bound,case))
            return min(values)
        # The strongest gating mechanism at high gross mass is limited reserve after damage.
        low,high=((590.,840.) if name=='S' else (770.,1050.))
        assert margins(low)[0]>=0,('门槛搜索起点已经越界',name,low)
        while margins(high)[0]>=0 and high<1500:high+=50
        assert margins(high)[0]<0,('无法夹住上限',name)
        active=margins(high)[1:]
        initial_low=low
        while high-low>1.:
            mid=(low+high)/2
            if margins(mid,active)[0]>=0:low=mid
            else:high=mid
        if margins(low)[0]<0:
            high,low=low,initial_low
            while high-low>1.:
                mid=(high+low)/2
                if margins(mid)[0]>=0:low=mid
                else:high=mid
        v,bound,case=margins(low)
        assert v>=0 and margins(high)[0]<0
        lines.append({'浮条配置':name,'给定裸车重心_mm':str(cg),'10g前篮已计入':True,'通过的最高搜索下界_g':round(low,2),
                      '首次越界相邻上界_g':round(high,2),'按5g向下取整的静水试验上限_g':math.floor(low/5)*5,
                      '控制部位':case,'控制浮力口径':bound,'边界':'完好顶角>=10mm、破任一格>=5mm；还需复核入口、桨尖与实测漏水。'})
    save_table(DIR/'按称重和重心的静水下水门槛.csv',lines);print(lines,flush=True)
