"""Lay out two like-for-like studio renders. Camera, image size, lights and surface are identical."""
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import subprocess
R=Path(__file__).resolve().parents[1];D=R/'图解';D.mkdir(exist_ok=True)
def font(name,sz):
    path=subprocess.check_output(['fc-match','-f','%{file}',name],text=True).strip()
    return ImageFont.truetype(path,sz)
w,h=1800,800;im=Image.new('RGB',(w,h),'#f6f0e4');d=ImageDraw.Draw(im)
d.rectangle((0,0,w,98),fill='#152523')
d.text((35,14),'前罩与侧舷分色',font=font('Noto Sans CJK SC:style=Bold',48),fill='#fff1dc')
d.text((1235,37),'同镜头  /  同灯光  /  同尺度',font=font('Noto Sans CJK SC',25),fill='#c6cfc3')
for i,(n,t,note) in enumerate([('before','Rev M','连续暖白前罩，细线划分上下层。'),('after','M.2 外观迭代','石墨护片包住迎叶侧，铜橙标示边缘。')]):
    x=32+i*885;p=Image.open(R/'渲染'/(n+'.jpg'));p.thumbnail((852,570));im.paste(p,(x,118))
    d.line((x,687,x+844,687),fill='#ad8467',width=2)
    d.text((x,704),t,font=font('Noto Sans CJK SC:style=Bold',29),fill='#263733')
    d.text((x+205,710),note,font=font('Noto Sans CJK SC',23),fill='#4b5752')
im.save(D/'同条件外观对照.jpg',quality=94)
