"""从 500 元版实物 CAD 和外购件分项重新开始记质量，不沿用 A1 预设整车质量。"""
from pathlib import Path
import json,csv,struct
import numpy as np
import cadquery as cq
from trim_budget import DIR,save_table
P=DIR.parent
RHO=1.27
def meshes(path):
    return cq.importers.importStep(str(path)).val().Solids()
def barycentric_stl(path):
    raw=path.read_bytes()
    a=np.frombuffer(raw,np.dtype([('n','<f4',3),('v','<f4',(3,3)),('att','<u2')]),offset=84)['v'].astype(float)
    v=np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2]))/6
    return abs(v.sum()),(a.sum(axis=1)*v[:,None]).sum(axis=0)/(4*v.sum())
def main():
    rows=[]
    def row(name,qty,g,c,reason,mode='基车'):
        rows.append({'模块':name,'模式':mode,'数量':qty,'轻量边界_g':round(float(g[0]),3),
                     '初装预算_g':round(float(g[1]),3),'重型预算_g':round(float(g[2]),3),
                     **{f'重心{k}_mm':round(float(v),3) for k,v in zip('XYZ',c)},'数量内含于质量':True,'依据与称量范围':reason})
    def sum_parts(items):
        gs=np.array([g for g,c in items]);cs=np.array([c for g,c in items]);return gs.sum(),gs@cs/gs.sum()
    # Carrier STEP contains exactly the five fabricated components in vehicle coordinates.
    frame_path=P/'车端/车架与快换桥_安装.step'
    raw=meshes(frame_path)
    assert len(raw)==5
    frame=[(s.Volume()/1000*RHO,np.array(s.Center().toTuple())) for s in raw]
    frame_solid,frame_c=sum_parts(frame)
    frame_meta=json.loads((P/'车端/几何回读.json').read_text())['打印零件']
    assert abs(frame_solid-sum(v['体积_mm3']*v['数量']*RHO/1000 for v in frame_meta))<.02
    # Slicer group may generate a newer estimate. Read the agreed attached/support-separated value if present.
    frame_csv=P/'车端/车端零件切片估算.csv'
    frame_rows=list(csv.DictReader(frame_csv.open(encoding='utf-8-sig')))
    selected=[r for r in frame_rows if r['零件'] not in ('Ø30滚轮','后固定叉')]
    assert sum(int(r['件数']) for r in selected)==5
    frame_print=sum(int(r['件数'])*float(r['每件成品耗材_g']) for r in selected)
    frame_centers={r['件名'].replace('_打印2件',''):np.array(r['车身坐标质心_mm']) for r in frame_meta}
    weighted=[]
    for r in selected:
        nm=r['零件'].replace('_打印2件','')
        c=frame_centers[nm].copy()
        if '承托' in nm:c[0]+=(40+39)/2
        weighted.append((int(r['件数'])*float(r['每件成品耗材_g']),c))
    _,frame_c=sum_parts(weighted)
    row('快换桥、梯架、两条横杆和后垫桥',5,[frame_print,frame_print,frame_solid],frame_c,
        '车端5实体；读车端35%切片，成件不含支撑，重型按满实体。随动轮O30候选另计。')
    # Actual dry-box STL are exported in vehicle coordinates. Slicer support is discarded.
    ds=list(csv.DictReader((DIR/'干舱三件切片.csv').open(encoding='utf-8-sig')))
    for e in ds:
        v,c=barycentric_stl(P/'干舱'/(e['件']+'.stl')); g=float(e['PETG车载本体_g'])
        row('干舱 '+e['件'],1,[g,g,max(g,v/1000*RHO)],c,'同一STL。成件切片PETG 1.27，重型取满实体与切片之大；不加打印支撑。')
    # All 14 solids are real architecture, not the two displacement-box placeholders in the chassis.
    pont=meshes(P.parent/'浮稳/模型左右浮舱_14件完整模块.step')
    foam=[];walls=[]
    for s in pont:
        b=s.BoundingBox();is_foam=28<b.ylen<30.5 and 53<b.zlen<57
        v=s.Volume()/1000; (foam if is_foam else walls).append((v,np.array(s.Center().toTuple())))
    assert len(foam)==6 and len(walls)==8
    v,c=sum_parts(walls);row('两舷壳、盖、四道隔板',8,[v*RHO]*3,c,'A1完整14件STEP的8个PETG壁件，1mm薄壁按满实体；替换车端两个实心长方占位。')
    v,c=sum_parts(foam);row('浮舱内六块闭孔泡材',6,[v*.020,v*.030,v*.045],c,'同一STEP内6块，物料假设20/30/45 kg/m³；不重复算进水头浮块。')
    row('GNB 2S650电池组',1,[35,37,39],[-22.5,.5,50.9],'厂家37±2 g；含自带端线，位置来自干舱电芯包络。')
    row('两套N20与Ø43轮',2,[54,60,68],[-80.30,0,45.239],'千水星#34整套约30g；两端用±约10%装车预算，轮胎和电机已一起计。按每侧10.2g电机高置Z91.321及19.8g车轮Z21.5加权。')
    row('后随动球及支架',1,[2,4,8],[66,0,10],'Pololu #952参考1.98g；4元采购尚未锁型号，加支架的4/8g为预留。后滚轮盒另算替换。')
    drive=list(csv.DictReader((P/'传动/分件质量.csv').open(encoding='utf-8-sig')))
    assert len(drive)==6
    drive_hw=list(csv.DictReader((P/'传动/装车增量质量.csv').open(encoding='utf-8-sig')))
    def hware(group):
        tab=[(float(e['两舷合计_g']),np.array([float(e['X_mm']),0.,float(e['Z_mm'])])) for e in drive_hw if e['组']==group and e['项']!='总计' and '最终CAD' not in e['口径']]
        return sum_parts(tab)
    g_land,c_land=hware('陆驱');g_tail,c_tail=hware('尾夹')
    for r in drive:
        g=float(r['g']);c=[float(r[k+'_mm']) for k in 'XYZ']
        row(r['件号'],1,[g]*3,c,'传动制造CAD件，PETG 1.27满实体；未以切片填充率折减。')
    row('两套湿轴、轴承、止环、带和带轮',2,[34,g_land,46],c_land,'含4带轮12g、4轴承6.52g、2轴6.55g、两外隔套0.792g、2带3.4g、4环4g、垫0.12g、张紧件3.8g、绑带0.8g、前桥螺钉加长净增1.2g。34/46为未实称偏差预算。')
    row('M398双水推含桨和自带短线',2,[18,36,70],[77,0,37],'实际水推未称；各9/18/35g工程占额；不得以CAD的两个实心桨盘作为实重。')
    row('两桨护网与水推独立绑紧件',2,[5,g_tail,12],c_tail,'已制W01托另计；专用五金绑固及护网，中心档6.4g，5/12g预留采购差异。')
    row('ESP32、两块H桥、UBEC、INA219、MOS',6,[17,29,48],[23,-4,66],'全部为板卡及原有排针；质量区间为工程占额，干舱内板件包络不计实体密度。')
    sensors_dir=P/'感知支架'
    for f,c in [('S01_ToF_bridge',[-91.509,0,110.206]),('S02_compass_saddle',[73.056,0,101.924])]:
        vol,c0=barycentric_stl(sensors_dir/(f+'.stl'))
        g=vol*RHO/1000;row(f,1,[g]*3,c,'最终感知支架STL满实体重量，机械CAD给定车身坐标质心；板件另计。')
    row('三测距、罗盘、双触须、漏水探针',1,[5,10,20],[-55,0,101],'仅板、探针与触须，不含上一行印件；工程占额。霍尔磁铁已计陆头。')
    row('主线束、电源开关、保险、插头、电缆固定头',1,[10,22,40],[0,0,61],'电池、M398自带线不重复；另配保险/开关、分支、固定穿舱和端接需称重。')
    row('密封圈、浮舱胶、车体固定绑带及M3紧固',1,[10,21,38],[-8,0,55],'包括六颗盖螺钉、车端桥／横杆／换头紧固和干舱绑带；不含水头1g小胶件及独立列出的传动专用绑固件、螺钉加长部分。')
    # Read actual decorative-panel shells and place via the A1 STL offsets.
    panels=P.parent/'装配与对位/装配/模型_替换罩片_STL_mm'
    origin=list(csv.DictReader((panels/'装配原点与开口.csv').open(encoding='utf-8-sig')))
    shell=[]
    for o in origin:
        v,c=barycentric_stl(panels/(o['零件']+'.stl')); shell.append((v/1000*RHO,c+[float(o[k]) for k in ('A0世界原点X_mm','Y_mm','Z_mm')]))
    v,c=sum_parts(shell)
    # Six printed net on A1 with same 100% toolpath; support buildup not carried.
    tool=P.parent/'轻量化/候选件/最终A1模型六片切片.csv'
    ext=sum(float(r['本体耗材_g']) for r in csv.DictReader(tool.open(encoding='utf-8-sig')) if r['工况']=='最终A1_翻面')*RHO/1.2
    row('选装六片A1外观罩',6,[min(v,ext),ext,max(v,ext)],c,'PETG由实际六片翻面本体挤出计，另有支撑在拆件后丢弃。现A1罩与新快换桥干涉，是附加质量情景。','装饰罩')
    wet=json.loads((P/'水用/三维回读与质量矩.json').read_text());g=float(wet['组件净估质量g'])
    cg=np.array(wet['干重心毫米']);row('水面换头及1g胶绑',1,[g+1]*3,(g*cg+np.array([-120.,0,48]))/(g+1),'自含2固定泡块、2活动泡块、摆唇、网篮、销。水面只装这只。','水头')
    land=json.loads((P/'陆用/实体与质量预算.json').read_text())
    for mode in ('hard','grass'):
        s=land[mode];row('陆硬地换头' if mode=='hard' else '陆短草换头',1,[s['质量预算_g']]*3,s['质心预算_mm'],'陆用本版并含刷电机和磁铁。水上移除，与另一档头互斥。','陆硬' if mode=='hard' else '陆草')
    save_table(DIR/'从零分项称重总账.csv',rows)
    sums=[]
    for name,key in [('轻','轻量边界_g'),('初装','初装预算_g'),('重','重型预算_g')]:
        for cover in (False,True):
            for mode in ('裸基车','水面','硬地','短草'):
                opts={'基车'}
                if cover:opts.add('装饰罩')
                if mode!='裸基车':opts.add({'水面':'水头','硬地':'陆硬','短草':'陆草'}[mode])
                vals=[(r[key],np.array([r['重心'+k+'_mm'] for k in 'XYZ'])) for r in rows if r['模式'] in opts]
                g,c=sum_parts(vals)
                sums.append({'情景':name,'装饰外罩':str(cover),'模式':mode,'质量_g':round(g,3),**{'重心'+k+'_mm':round(x,3) for k,x in zip('XYZ',c)},
                             '对546.009g差额_g':round(g-546.009,3)})
    save_table(DIR/'从零质量合计与重心.csv',sums)
    print([r for r in sums if r['模式']=='水面'])
if __name__=='__main__':main()
