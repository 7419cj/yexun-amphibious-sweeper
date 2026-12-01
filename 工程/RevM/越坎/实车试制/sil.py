"""Run the field supervisor against four unequal-rate axes and discrete end switches."""
from dataclasses import replace
from pathlib import Path
import csv
from field import Supervisor,Sample

def run(case):
    now=0.; pos=[0.]*4; plant=Supervisor(lambda:now); history=[]; travel=0.
    for step in range(1600):
        now=step*.02
        obs=pos.copy()
        if case=='skew' and 2<now<3: obs[2]+=3
        if case=='open_loop' and now>2: obs[1]=float('nan')
        s=Sample(tuple(obs),tuple(v>=39.0 for v in pos),tuple(v<=1 for v in pos),
                 True,True,True,travel==0 or travel>=.20,True,True,travel>=.20,
                 .3<now<.5,.06<now<.12)
        if case=='estop' and now>2:s=replace(s,power_ok=False)
        if case=='water' and now>2:s=replace(s,dry_land=False)
        if case=='stale' and now>2:s=replace(s,fresh=False)
        if case=='bad_limit' and now>2:s=replace(s,top=(True,)*4)
        if case=='obstacle' and .035<travel<.15 and now<10:s=replace(s,path_clear=False)
        cmd=plant.scan(s)
        assert not any(a and b for a,b in zip(cmd.extend,cmd.retract))
        assert not cmd.creep or (all(s.top) and s.path_clear and s.brush_stopped)
        if any(cmd.extend+cmd.retract): assert s.stopped and s.brush_stopped
        rates=[7,7.8,8,7.5]
        if case=='stall':rates=[0]*4
        for i in range(4):
            pos[i]+=rates[i]*.02*(int(cmd.extend[i])-int(cmd.retract[i]))
        if cmd.creep: travel+=.001
        history.append([case,round(now,2),cmd.phase,*[round(v,3) for v in pos],round(travel,3)])
    good=case in ('nominal','obstacle')
    if good:assert cmd.phase=='ready' and travel>=.20 and max(pos)<=1
    else:assert not plant.armed and not cmd.creep and not any(cmd.extend+cmd.retract)
    return history
if __name__=='__main__':
    with Path(__file__).with_name('SIL.csv').open('w') as f:
        w=csv.writer(f);w.writerow(['case','time_s','phase','FL_mm','FR_mm','RL_mm','RR_mm','travel_m'])
        for case in ('nominal','obstacle','skew','open_loop','estop','water','stale','bad_limit','stall'):
            history=run(case);w.writerows(history[::10]);print(case,history[-1][2])
