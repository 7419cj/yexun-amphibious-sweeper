import json,sys
from pathlib import Path
from ring import SECTORS,gate
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'firmware'))
from gap_core import Gap
good={s:(.255 if s=='down' else 2.4,10) for s in SECTORS}
out={};assert gate(good,10,.255)=='CLEAR'
for n in SECTORS:
 for typ,v in [('near',(.05,10)),('missing',None),('stale',(1,4))]:
  sample=dict(good);sample[n]=v;ans=gate(sample,10,.255);assert ans!='CLEAR';out[n+'_'+typ]=ans
sample=dict(good);sample['down']=(.85,10);assert gate(sample,10,.255)=='STOP_EDGE'
def sim(case):
 g=Gap(.25,45);mm=18.;trace=[];prev=None
 for t in range(0,18000,25):
  active=case!='encoder' and (1500<t<3000 or (case=='persistent' and t>3000)) and g.state in ('VERIFY','RUN')
  rpm,current=(13,.32) if active else (86,.11)
  if g.state in ('WAIT_OPEN','WAIT_CLOSE','OPEN','CLOSE','SET','IDLE'):rpm=0
  if case=='encoder':rpm=0
  jammed_axis=(case=='axis')
  state,roller,axis=g.step(t,True,current,rpm,mm,False,False)
  if prev!=state:trace.append([t,state,round(mm,2)]);prev=state
  if not jammed_axis:mm+=axis*.025*10
 return trace
traces={k:sim(k) for k in ['recover','persistent','axis','encoder']}
assert [r[1] for r in traces['recover']]==['RUN','WAIT_OPEN','OPEN','VERIFY','WAIT_CLOSE','CLOSE','RUN']
for k in ['persistent','axis','encoder']:assert traces[k][-1][1]=='FAULT'
for args in [(60,True,True),(18,True,True)]:
 g=Gap(.25,45);assert g.step(0,True,.1,50,*args)[0]=='FAULT'
(ROOT/'checks/around.json').write_text(json.dumps({'channels':out,'down_drop':'STOP_EDGE','gap_simulation':traces},indent=2));print('10 x 3 channel cases and four gap histories passed')
