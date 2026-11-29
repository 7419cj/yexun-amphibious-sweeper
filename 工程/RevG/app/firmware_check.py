"""Execute unmodified main.py with simulated Pico pins/UART and a deterministic clock."""
import sys,types,runpy,json
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'firmware'))
now=0;pins={};uarts={};trace={};answers=[]
class Pin:
    OUT=1;IN=0;PULL_UP=2
    def __init__(self,n,*_,value=0):self.n=n;pins[n]=value
    def value(self,v=None):
        if v is None:return pins[self.n]
        pins[self.n]=v
class PWM:
    def __init__(self,p):pass
    def freq(self,v):pass
    def duty_u16(self,v):pass
class WDT:
    def __init__(self,timeout):pass
    def feed(self):pass
class UART:
    def __init__(self,n,*args,**kw):self.n=n;self.data=b'';uarts[n]=self
    def any(self):return len(self.data)
    def read(self):v=self.data;self.data=b'';return v
    def write(self,v):answers.append(v.decode().strip())
def packet(mm):
    a,b=divmod(mm,256);return bytes([255,a,b,(255+a+b)&255])
class Done(Exception):pass
def nap(dt):
    global now
    trace[now]=pins[5];now+=dt
    if now>=1300:raise Done()
    if now%90==5:uarts[1].data+=packet(750 if 640<=now<=775 else 2400)
    if now in (30,510,800,1010):uarts[0].data+=b'Q 3\n'
    if now in (40,520,810,1020):uarts[0].data+=b'C 3 SWEEP\n'
    if now==1030:pins[6]=1
M=types.SimpleNamespace(Pin=Pin,UART=UART,PWM=PWM,WDT=WDT)
import time
with patch.dict(sys.modules,{'machine':M}),patch.object(time,'ticks_ms',lambda:now,create=True),patch.object(time,'ticks_diff',lambda a,b:a-b,create=True),patch.object(time,'sleep_ms',nap,create=True):
    try:runpy.run_path(str(root/'firmware/main.py'))
    except Done:pass
assert trace[0]==0 and trace[50]==1 and trace[405]==0 and trace[535]==1 and trace[735]==0 and trace[820]==0 and trace[1025]==1 and trace[1035]==0
assert pins[5]==0 and 'R 3 2400' in answers
(root/'checks/firmware.json').write_text(json.dumps({'execution':'main.py with simulated pins and UART','time_ms_to_enable':40,'checks':['boot off','matching command enables','350 ms command expiry','fresh command resumes','short range stops','no restart until fresh range','held enable released stops','finally drops STBY'],'uart_responses':answers},indent=2))
print('firmware state sequence passed')
