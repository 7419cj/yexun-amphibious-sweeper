from pathlib import Path
import subprocess,sys,shutil,json
import numpy as np
from PIL import Image,ImageOps,ImageDraw,ImageFont
import fitz
p=Path(__file__).parent;dest=p.parents[1]/'shared/downloads'
for n in ['hero','oldshot','joint','frame','water','side','front','top']:
 subprocess.run([sys.executable,str(p/'finish_renders.py'),n],check=True)
im=Image.open(p/'hero.png').convert('RGB');q=np.asarray(im);q=np.pad(q,((0,0),(88,88),(0,0)),mode='edge');Image.fromarray(q[86:904]).save(p/'hero_board.png')
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
f=lambda n:ImageFont.truetype(font,n,index=2)
canvas=Image.new('RGB',(1624,810),'#f7f5ee');pen=ImageDraw.Draw(canvas)
pen.text((40,26),'叶巡   /   两侧浮舱连接修订',font=f(38),fill='#18362e')
for x,n,title,desc in [(40,'oldshot','原连接','直臂露在前罩两侧'),(827,'hero','修订后','前接点后移，曲面肩罩衔接浮舱与车身')]:
 pic=Image.open(p/(n+'.png')).convert('RGB');pic=ImageOps.fit(pic,(757,463));canvas.paste(pic,(x,113))
 pen.text((x,593),title,font=f(26),fill='#18362e');pen.text((x,640),desc,font=f(23),fill='#495e54')
pen.line((40,706,1584,706),fill='#a3b0a5',width=2)
pen.text((40,732),'同一相机、相同照明。肩罩下的前后支点由纵梁相连，各横臂下设两片渐变腹板。',font=f(24),fill='#345345')
canvas.save(dest/'Yexun_RevE_Compare.jpg',quality=93)
shutil.copy2(p/'hero.png',dest/'Yexun_RevE_Render.png')
for script in ['boards.py','report.py','pack.py']:subprocess.run([sys.executable,str(p/script)],check=True)
for n in ['Yexun_RevE_A3','Yexun_RevE_Engineering']:
 doc=fitz.open(dest/(n+'.pdf'));assert len(doc)==2
 ims=[]
 for page in doc:
  assert len(page.get_text())>380 and len(page.get_images())>=1
  pix=page.get_pixmap(matrix=fitz.Matrix(.53,.53));ims.append(Image.frombytes('RGB',(pix.width,pix.height),pix.samples))
 proof=Image.new('RGB',(ims[0].width*2,ims[0].height),'white')
 for i,im in enumerate(ims):proof.paste(im,(i*im.width,0))
 proof.save('/tmp/'+n+'.jpg')
