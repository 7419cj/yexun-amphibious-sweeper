"""Plot signed static margins from the generated scenario table."""
from pathlib import Path
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties, fontManager

root=Path(__file__).resolve().parent
font=Path('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc')
if font.exists():
    fontManager.addfont(str(font))
    plt.rcParams['font.family']=FontProperties(fname=str(font)).get_name()
plt.rcParams['axes.unicode_minus']=False
with (root/'浮态工况.csv').open(encoding='utf-8-sig') as file:
    records=list(csv.DictReader(file))
fig, axes=plt.subplots(1,2,figsize=(13.4,5.1),layout='constrained')
colors=['#176091','#299173','#b85a30']
for location, color in zip(('前','中','后'),colors):
    full=[r for r in records if r['branch']=='整机' and r['case']==f'水上质量筛查_原泡材_单格{location}进水']
    model=[r for r in records if r['case'].startswith('迭代泡材') and r['case'].endswith(f'单格{location}进水') and r['pre_change_mass_g']=='520']
    axes[0].plot([float(r['mass_kg']) for r in full], [float(r['min_ref_dry_mm']) for r in full],'-o',
                 color=color,label=location+'格破损')
    axes[1].plot([float(r['foam_width_mm']) for r in model],[float(r['min_ref_dry_mm']) for r in model],'-o',
                 color=color,label=location+'格破损')
for ax,title, xlabel,ylabel in zip(axes,('1:1  气囊收拢，保留原储备泡材','1:10  基线 520 g，电芯后移 30 mm'),
                                   ('总质量（kg）','闭孔泡材宽（mm）'),
                                   ('四点舱肩最小干舷（mm）','矩形舱角最小干舷（mm）')):
    ax.axhline(0,color='#40332c',lw=1)
    ax.set_title(title,loc='left',fontsize=14)
    ax.set_xlabel(xlabel);ax.set_ylabel(ylabel)
    ax.grid(axis='y',alpha=.25)
    ax.spines[['top','right']].set_visible(False)
    ax.legend(frameon=False)
fig.suptitle('叶巡双比例静水破舱姿态筛查',fontsize=17)
fig.savefig(root/'破舱与配载比较.png',dpi=175)
