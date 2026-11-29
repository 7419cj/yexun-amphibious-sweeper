"""Assemble a close-up and dimensioned waterline profile from checked model output."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import json

folder=Path(__file__).resolve().parent
r=json.loads((folder/'水线与贴体承座复核.json').read_text())
page=Image.new('RGB',(1660,1000),'#f7f2e8')
draw=ImageDraw.Draw(page)
ink='#203730';muted='#58645b';orange='#a24726'
def label(x,y,text,size,colour=ink,serif=False):
    f='NotoSerifCJK-Bold.ttc' if serif else 'NotoSansCJK-Regular.ttc'
    face=ImageFont.truetype('/usr/share/fonts/opentype/noto/'+f,size,index=2)
    draw.text((x,y),text,fill=colour,font=face)
def picture(name,box):
    x,y,w,h=box
    with Image.open(folder/(name+'.jpg')) as im:
        page.paste(ImageOps.fit(im,(w,h),centering=(.5,.57)),(x,y))
label(52,28,'叶巡   /   机身外形',48,serif=True)
label(1174,55,'YEXUN    /    FORM STUDY',25,muted)
draw.line((54,118,1605,118),fill='#b8bbae',width=2)
picture('前缘导叶曲面',(55,145,776,413))
picture('深色测距护罩',(849,145,755,413))
label(54,576,'从前肩分流',34,serif=True)
label(850,576,'沿罩面支承',34,serif=True)
label(850,635,'导航盒壳底落在环形支承肩上。',27)
label(850,681,'下缘贴合检修罩曲面，四处定位件收在框内。',25,muted)
label(850,745,'5 处壳底抽样间隙均为 0.00 mm（名义计算）。',24)
label(850,799,'承座遮挡前扫描器部分后向视线。',24,muted)
label(850,840,'遮挡方位、后摄像窗视线和现场测距须分别核查。',24,muted)
ys=r['横向取样位置_mm']
old,new=r['车头外罩x_mm_修改前后']
x0,y0,scale=88,730,.65
# Plot the measured starboard half-section with equal horizontal and vertical scales.
for profile,col in [(old,'#87918a'),(new,orange)]:
    pts=[(x0+y*scale,y0+(v-new[0])*scale) for y,v in zip(ys,profile)]
    draw.line(pts,fill=col,width=4,joint='curve')
    for x,y in pts:draw.ellipse((x-4,y-4,x+4,y+4),fill=col)
label(60,655,'前罩水线截面 · 俯视',23,muted)
label(72,848,'中线',22)
label(578,848,'横向 1 000 mm',22)
draw.line((396,676,436,676),fill='#87918a',width=4)
label(448,655,'上一版',21,muted)
draw.line((585,676,625,676),fill=orange,width=5)
label(638,655,'本版',21,orange)
draw.line((54,910,1605,910),fill='#b8bbae',width=2)
label(55,929,'水线高度 621.58 mm。前缘纵向落差由 90.59 mm 增至 129.59 mm。减阻、堆叶通过性及连接强度待试验。',23)
page.save(folder/'水线与测距承座细节.jpg',quality=93,subsampling=0)
