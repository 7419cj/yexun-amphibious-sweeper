"""Replay a recoverable wet-load injection. Requires ffmpeg. No measured vehicle telemetry."""
from pathlib import Path
import subprocess,sys,json
from PIL import Image,ImageFont,ImageDraw
p=Path(__file__).resolve().parents[1];sys.path.insert(0,str(p/'firmware'))
from gap_core import Gap
names={'RUN':'正常清扫','WAIT_OPEN':'停刷，等待转速归零','OPEN':'推杆打开喉口','VERIFY':'低速试转','WAIT_CLOSE':'停刷，准备恢复间隙','CLOSE':'闭环回到工作间隙','FAULT':'故障锁止'}
d=p/'checks';g=Gap(.25,45);mm=18.;samples=[];angles=[];turns=0.
for t in range(0,10501,25):
    active=(1500<t<3000) and g.state in ('RUN','VERIFY')
    rpm,amps=(13,.32) if active else (86,.11)
    if g.state in ('WAIT_OPEN','WAIT_CLOSE','OPEN','CLOSE','SET','IDLE'):rpm=0;amps=.02
    st,speed,axis=g.step(t,True,amps,rpm,mm,False,False);samples.append((t,mm,amps,rpm,st,axis))
    turns+=rpm/60*.025;angles.append(turns*6.283185307179586)
    mm+=axis*.025*10
F='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
f={i:ImageFont.truetype(F,i,index=2) for i in [16,19,23,28,36]}
def frame(i):
    t,gap,amps,rpm,state,axis=samples[i];im=Image.new('RGB',(960,540),'#101922');r=ImageDraw.Draw(im)
    def tx(x,y,v,sz=19,col='#dfe9eb'):r.text((x,y),v,font=f[sz],fill=col)
    tx(29,17,'叶巡  /  滚刷防堵回放',28);tx(732,28,'软件注入工况',19,'#8bdcdd')
    r.line((28,72,932,72),fill='#425561',width=2)
    tx(29,91,names[state],36,'#ff8a53');tx(696,102,f'时间    {t/1000:4.2f} s',23)
    cx,cy,rad=203,318,68;by=cy-rad-gap*1.7
    r.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),outline='#a9cdd0',width=6)
    import math
    for j in range(12):
        ang=j*math.tau/12+angles[i];ux,uy=math.sin(ang),math.cos(ang)
        r.line((cx+ux*(rad-12),cy+uy*(rad-12),cx+ux*(rad-2),cy+uy*(rad-2)),fill='#5e8b90',width=3)
    r.rounded_rectangle((80,by-11,327,by),4,fill='#c6d9d8')
    r.line((347,by,347,cy-rad),fill='#ff9b62',width=2);r.line((338,by,356,by),fill='#ff9b62',width=2);r.line((338,cy-rad,356,cy-rad),fill='#ff9b62',width=2)
    tx(45,408,'导流板与滚刷剖面示意',16,'#a6b7bc')
    tx(425,170,f'喉口间隙     {gap:4.1f} mm',28,'#90e4dc')
    tx(425,223,f'驱动电流     {amps:.2f} A',23);tx(690,223,f'转速   {rpm} rpm',23)
    rect=(428,303,922,401);r.rectangle(rect,outline='#415463')
    for gy in [18,30,42]:
        y=397-(gy-14)*3;r.line((429,y,921,y),fill='#293e49');tx(429,y-22,str(gy),16,'#a0b1b7')
    pts=[(428+494*(a/10500),397-(b-14)*3) for a,b,*_ in samples[:i+1:2]]
    if len(pts)>1:r.line(pts,fill='#65d4cd',width=3)
    tx(425,410,'反馈间隙  /  mm',16,'#a6b7bc')
    r.line((28,460,932,460),fill='#425561');tx(29,482,'测试设定：过流且低转速持续 350 ms；开口后试转，稳定 900 ms 再闭口。',16)
    return im
def make(out):
    proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','960x540','-r','20','-i','-','-an','-vcodec','libx264','-preset','veryfast','-pix_fmt','yuv420p','-movflags','+faststart',str(out)],stdin=subprocess.PIPE)
    for i in range(0,len(samples),2):proc.stdin.write(frame(i).tobytes())
    proc.stdin.close()
    if proc.wait():raise RuntimeError('ffmpeg failed')
if __name__=='__main__':make(Path(sys.argv[1]) if len(sys.argv)>1 else d/'jam_replay.mp4')
