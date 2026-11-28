from pathlib import Path
import sys,json,time,threading,pty,os
import numpy as np,cv2 as cv
from perception import *
from live import pipeline,bench_sample
sys.path.insert(0,str(ROOT/'firmware'))
from bench_core import Sonar,allow
import serial
def perform():
    tests=[]
    def verify(n,b):
        if not b:raise AssertionError(n)
        tests.append(n)
    path=np.ones((360,640),'uint8');r=(path,[(311,300)]*8,[],[],[])
    for n,args,expected in [('clear',(2,.1,False),'FOLLOW'),('close',(.8,.1,False),'STOP_SONAR'),('missing',(None,.1,False),'HOLD_RANGE'),('nan',(float('nan'),.1,False),'HOLD_RANGE'),('stale',(2,.9,False),'HOLD_STALE'),('depth void',(2,.1,None),'HOLD_DEPTH'),('depth occupied',(2,.1,True),'STOP_OBJECT')]:
        verify(n,decide(r,*args)==expected)
    verify('water gated',decide(r,2,.1,False,'water')=='HOLD_MODE')
    verify('no path',decide((path,[],[],[],[]),2,.1,False)=='HOLD_PATH')
    verify('station ID',decide((path,r[1],[],[],[(7,[])]),2,.1,False)=='STOP_STATION')
    S=Sonar();msg=bytes([255,9,96,(255+9+96)&255])
    verify('broken sonar checksum',S.feed(bytes([255,9,96,14])) is None)
    verify('split frame',S.feed(msg[:2]) is None and S.feed(msg[2:])==2400)
    verify('bench held',allow('C 6 SWEEP','6',10,2400,10,True))
    for nm,seq,qage,dist,age,button in [('old ID','7',5,2400,10,True),('late command','6',350,2400,10,True),('invalid sonar','6',10,-1,15,True),('old echo','6',10,2400,550,True),('deadman','6',10,2400,10,False)]:
        verify(nm,not allow('C 6 SWEEP',seq,qage,dist,age,button))
    K=np.array([[400,0,320],[0,400,180],[0,0,1.]])
    d=np.zeros((360,640),'uint16');verify('blank depth',depth_hazard(d,K,1.30,0,1.575) is None)
    d[:]=5200;verify('far depth',depth_hazard(d,K,1.30,0,1.575)==False)
    d[150:240,250:350]=2350;verify('depth block',depth_hazard(d,K,1.30,0,1.575)==True)
    master,slave=pty.openpty()
    try:
        with serial.Serial(os.ttyname(slave),115200,timeout=.25) as port:
            def echo():
                s=os.read(master,64).strip();os.write(master,b'R '+s.split()[1]+b' 2400\n')
            th=threading.Thread(target=echo);th.start();v=bench_sample(port,14);th.join();verify('serial PTY request and range',v==2.4)
    finally:os.close(master);os.close(slave)
    p=pipeline();verify('DepthAI graph created',len(p.getAllNodes())>=6)
    photos=json.loads((ROOT/'checks/photos.json').read_text())
    lookup={r['input']:r for r in photos};verify('photo path',lookup['avenue']['center_points']>=4)
    verify('portrait person',lookup['person']['with_test_range']=='STOP_OBJECT')
    verify('blurred path abstains',lookup['park']['with_test_range']=='HOLD_PATH')
    verify('projective tag decode',lookup['projected_tag_on_avenue']['tags']==[7])
    print(len(tests),'passed');(ROOT/'checks/tests.json').write_text(json.dumps(tests,indent=2))
if __name__=='__main__':perform()
