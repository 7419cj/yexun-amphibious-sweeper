"""Model wheel support static load, dry-geometry envelope and unit tests."""
import json, math
from pathlib import Path
root=Path(__file__).resolve().parent
wheel_radius=.0155
inner_y, outer_y, contact_y=45.425,47.75,54.50
span=outer_y-inner_y
overhang=contact_y-outer_y
journal_speed=.08 / wheel_radius * .0025
section_modulus=math.pi*(5**4-3.06**4)/(32*5)
rows=[]
for factor in (1,3):
    load=.520*9.81/4*factor
    outer=load*(1+overhang/span)
    inner=load-outer
    assert abs(inner+outer-load)<1e-9
    assert abs(outer*span-load*(contact_y-inner_y))<1e-9
    pressure_out=outer/(5*1.9)
    rows.append({'假设整车质量kg':.520,'垂向动载倍数':factor,'单轮垂载_N':load,'内衬套反向反力_N':inner,
                 '外衬套反力_N':outer,'内外衬套投影平均压强_MPa':[abs(inner)/(5*1.75),pressure_out],
                 '轮速0.08m_s时轴颈速度_m_s':journal_speed,'外衬套PV_MPa_m_s':pressure_out*journal_speed,
                 '外支点轴截面名义弯应力_MPa':load*overhang/section_modulus})
(root/'模型轮驱支承预算.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
