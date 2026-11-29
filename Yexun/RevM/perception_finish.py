"""Composite feathered nominal FOVs from camera projections. Timing is illustrative."""
from pathlib import Path
import json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont

root=Path(__file__).resolve().parent
data=json.loads((root/'测距投影.json').read_text())
source=Image.open(root/'十向测距俯视.png').convert('RGBA')
teal=np.array([84,218,187]);amber=np.array([255,169,87])
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def prepare(size):
    w,h=size; yy,xx=np.mgrid[:h,:w].astype(np.float32);grid=np.stack((xx,yy),axis=-1)
    base=np.zeros((h,w,3),np.float32)+[23,51,49]
    glow=np.exp(-((xx-w*.46)/(w*.38))**2-((yy-h*.51)/(h*.43))**2)
    base+=glow[...,None]*np.array([2,12,11])
    body=np.array(source.resize(size,Image.Resampling.LANCZOS),dtype='float32')
    alpha=body[...,3:]/255.
    under=base*(1-alpha)+body[...,:3]*alpha
    items=[]
    for i,points in enumerate(data['rings']+[data['stereo']]):
        v=np.array(points)*[w,h];center=v[0];mid=v[10]-center;rad=np.linalg.norm(mid)
        half=math.acos(np.clip(np.dot(v[1]-center,mid)/(np.linalg.norm(v[1]-center)*rad),-1,1))
        cos,sin=mid/rad
        x0,y0=np.maximum(0,np.floor(v.min(axis=0)-8).astype(int));x1,y1=np.minimum([w,h],np.ceil(v.max(axis=0)+9).astype(int))
        reg=np.s_[y0:y1,x0:x1];dg=grid[reg]-center;px,py=dg[...,0],dg[...,1]
        ang=np.abs(np.arctan2(-px*sin+py*cos,px*cos+py*sin))/half
        r=(np.hypot(px,py)/rad).astype(np.float32)
        feather=(1-smooth((ang-.29)/.71))*smooth(r/.15)*(1-smooth((r-.64)/.36))
        # Fine light echoes soften in both dimensions, so no perimeter is stroked.
        echo=(1-smooth((ang-.33)/.67))*smooth(r/.19)*(1-smooth((r-.83)/.17))
        items.append((reg,r,feather.astype('float32'),echo.astype('float32'),amber if i==8 else teal,i))
    return under.astype('float32'),items
def compose(prep,t=None):
    base,items=prep;out=base.copy()
    for reg,r,feather,echo,color,index in items:
        if t is None:
            band=.25*np.exp(-((r-.64)/.026)**2)+.10*np.exp(-((r-.77)/.024)**2)
            k=1
        else:
            phase=(t-(.025*index if index<8 else .10))%1
            k=.35+.65*math.sin(math.pi*phase)**2
            band=.39*np.exp(-((r-(.12+.82*phase))/.047)**2)*math.sin(math.pi*phase)**2
        opacity=(.52*feather*k+echo*band)[...,None]
        out[reg]=out[reg]*(1-opacity)+color*opacity
    return Image.fromarray(np.uint8(np.clip(out,0,255)))
compose(prepare(source.size)).save(root/'感知光域.jpg',quality=96,subsampling=0)
def font(size):return ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size)
def frame_caption():
    panel=Image.new('RGB',(960,724),(23,51,49));draw=ImageDraw.Draw(panel)
    draw.text((42,17),'叶巡   /   车身感知',font=font(36),fill='#f4eee2')
    draw.text((690,34),'YEXUN   /   PERCEPTION',font=ImageFont.truetype('DejaVuSans.ttf',16),fill='#b8cbbf')
    draw.line((44,630,914,630),fill='#547069')
    draw.text((45,642),'环向测距',font=font(20),fill='#86d9c5');draw.text((165,642),'前向双目',font=font(20),fill='#ffac70')
    draw.text((45,681),'车头朝左。光域表示名义朝向，亮度与长度用于示意。',font=font(17),fill='#d4ddd2')
    return panel
if __name__=='__main__':
    # Keep the original camera aspect ratio inside the video canvas.
    size=(860,554);photo=prepare(size);panel=frame_caption();fps=20;count=80
    cmd=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x724','-r',str(fps),'-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',str(root/'感知光域.mp4')]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    for frame in range(count):
        panel.paste(compose(photo,frame/count),(50,69));proc.stdin.write(panel.tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('H.264 encoding failed')
