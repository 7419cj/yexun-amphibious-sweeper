"""Additional fixed-interface checks, distinct from the 35 legacy-regression and motion groups."""
from pathlib import Path
import numpy as np,csv,json
M=Path(__file__).resolve().parents[1];L=M.parent/'RevL';tmp=M/'_cache'
src=(L/'clearance.py').read_text().split('rows=[]')[0].replace('P=Path(__file__).resolve().parent','P=tmp')
exec(compile(src,'distance utilities','exec'))
rows=[]
def measure(key,group,against):
    assert group and against
    v=dist(co(group),co(against));rows.append((key,len(group),len(against),round(max(0,v),4),'需核实际接触/穿透' if v<.01 else '名义网格表面分离'))
for k in (-1,1):
    ks=str(k)
    foam=grab('M.CAD.reserve_block_'+ks+'_')
    measure('浮材 / 隔板与后加强圈 '+ks,foam,grab('cell_bulkhead_'+ks+'_','cell_aft_ring_'+ks))
    measure('浮材 / 探水探头 '+ks,foam,grab('cell_probe_'+ks+'_'))
    measure('浮材 / 舱壁 '+ks,foam,('internal_tank_'+ks,))
    for j in range(3):
        p='M.CAD.reserve_block_'+ks+'_'+str(j)+'_'
        measure('探水井两侧块体 '+ks+' / '+str(j),grab(p+'-1'),grab(p+'1'))
measure('DC/DC 外形 / 辅助干舱',grab('M.PDU.DDR480C24_reference'),grab('M.PDU.aux_tray','M.PDU.aux_lid'))
measure('电源盒 / 集污箱体',grab('M.PDU.aux_tray'),('bin',))
measure('主接触器外壳 / 熔断座',grab('M.PDU.EV200_reference_body'),grab('M.PDU.fuse_base'))
measure('独立逻辑板 / 预充电阻本体',grab('M.PDU.aux_logic_board'),grab('M.PDU.precharge_resistor'))
with (M/'工程验证/新增接口核查.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['测对','组A件数','组B件数','计算表面距离_mm','状态']);w.writerows(rows)
print(rows)
