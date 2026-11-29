"""Build a before/after design review plate from the matched-camera Cycles photographs."""
from io import BytesIO
from pathlib import Path
import json,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps
p=Path(__file__).resolve().parent
repo=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=p,text=True).strip())
relative=(p/'多地表整机主视觉.png').relative_to(repo).as_posix()
old=Image.open(BytesIO(subprocess.check_output(['git','show','531b8c2:'+relative],cwd=repo))).convert('RGBA')
new=Image.open(p/'多地表整机主视觉.png').convert('RGBA')
data=json.loads((p/'导叶外形与光窗复核.json').read_text())
sheet=Image.new('RGB',(1280,980),'#f7f3e9');d=ImageDraw.Draw(sheet)
def title(x,y,t,size=28,color='#203e38',weight='Regular'):
    font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-'+weight+'.ttc',size,index=2)
    d.text((x,y),t,font=font,fill=color,anchor='lt')
title(45,35,'叶巡  /  导叶外罩与扫描头防护',48,weight='Bold')
title(46,102,'同一镜头、灯光与观察角度',23)
bb=(140,180,1690,1215)
for x,im,legend in [(44,old,'原外形'),(653,new,'浅 V 形前罩与深色环窗')]:
    im=im.crop(bb).resize((580,388),Image.Resampling.LANCZOS)
    d.rectangle((x,158,x+580,546),fill='#ccd1c4')
    sheet.paste(im,(x,158),im)
    title(x,560,legend,26,weight='Bold')
d.line((44,615,1234,615),fill='#b3b4a7',width=2)
head=ImageOps.fit(Image.open(p/'深色测距护罩.jpg'),(530,250),centering=(.55,.43))
sheet.paste(head,(44,644))
title(44,911,'冠顶压盖、近红外环窗及包覆式颈座',23)
title(625,644,'前罩水线截面',30,weight='Bold')
title(625,690,'取自原静水工况的 621.58 mm 高度，示右半幅。',21)
ys=data['前罩截面_横向y_mm'];xs=data['前罩截面_新x_mm'];prev=data['前罩截面_原x_mm']
def pt(y,x):return (int(690+y*.47),int(824+(x+1066)*.87))
for curve,col in [(prev,'#717975'),(xs,'#ae552f')]:
    pts=[pt(y,x) for y,x in zip(ys,curve)];d.line(pts,fill=col,width=4)
    for u,v in pts:d.ellipse((u-4,v-4,u+4,v+4),fill=col)
title(625,739,'新',22,'#a65432');title(625,807,'原',22,'#57615c')
title(663,848,'中线',19);title(1088,848,'距中线 1 m',19)
title(625,911,'中心领先肩部约 91 mm（模型计算）。',23)
sheet.save(p/'外形改型对照.jpg',quality=94,subsampling=0)
