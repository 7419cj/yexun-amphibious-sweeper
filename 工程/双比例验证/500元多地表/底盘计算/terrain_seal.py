"""Static sharp step and pressure sensitivities. SI inside calculations. No measured loads."""
import csv
from pathlib import Path
from math import radians, sin, cos, sqrt, inf
D=Path(__file__).resolve().parent

def save(name,rows):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)

def lever(r,h):
    return sqrt(2*r*h-h*h)

def compare(input_file=None):
    with (input_file or (D.parent/'配载/陆头三点轮荷.csv')).open(encoding='utf-8-sig') as f:
        load=list(csv.DictReader(f))
    with (D.parent/'配载/从零质量合计与重心.csv').open(encoding='utf-8-sig') as f:
        ledger=list(csv.DictReader(f))
    for entry in ledger:
        if entry['装饰外罩']!='False' or entry['模式']!='硬地':
            continue
        mass=float(entry['质量_g'])
        for leaves in (0.,10.,25.):
            total=mass+leaves
            x=(mass*float(entry['重心X_mm'])-156*leaves)/total
            y=mass*float(entry['重心Y_mm'])/total
            front=total*(66-x)/148
            # Moments about fore-aft axis account for lateral asymmetry.
            left=(front+total*y/64.5)/2
            load.append({'工况':'硬地刷头','来源':'低价模块独立合账_'+entry['情景'],'未装头基车_g':round(mass-96.32,3),
                         '叶仓额外载荷_g':leaves,'总质量_g':round(total,3),'左驱动轮静载_gf':left,
                         '右驱动轮静载_gf':front-left,'后随动轮静载_gf':total-front})
    rows=[]
    for row in load:
        if row['工况']!='硬地刷头':continue
        wheel=[float(row[k])*9.80665/1000 for k in ('左驱动轮静载_gf','右驱动轮静载_gf','后随动轮静载_gf')]
        mass=float(row['总质量_g'])/1000
        for deg in (0,3,6):
            for h,rr in ((h,rr) for h in (0,1,2,3,4,5,7) for rr in (.00635,.015)):
                rf=.0215
                front=sum(wheel[:2])*cos(radians(deg))
                passive=wheel[2]*cos(radians(deg))*lever(rr,h/1000)/(rr-h/1000) if h/1000<rr else inf
                f0=mass*9.80665*(.035*cos(radians(deg))+sin(radians(deg)))
                # Front axle encounter and trailing caster encounter occur successively.
                # Allow actual unequal front loads. No downstream drivetrain efficiency assumed.
                tau_front=max(wheel[:2])*cos(radians(deg))*lever(rf,h/1000)+rf*f0/2
                tau_rear=(f0+passive)*rf/2
                mu=(f0+passive)/front
                rows.append({'轮荷来源':row.get('来源','旧质量敏感性'),'基车参考_g':row['未装头基车_g'],'车头仓载_g':row['叶仓额外载荷_g'],'整车参考_g':row['总质量_g'],'坡度_deg':deg,'后支撑直径_mm':round(rr*2000,2),'直角台阶_mm':h,'后球爬坎水平力_N':round(passive,4),'含坡滚阻所需摩擦系数_后球过坎':round(mu,4),'前轮爬坎较重一侧输出要求_Nm':round(tau_front,5),'后球爬坎每台驱动输出要求_Nm':round(tau_rear,5),'摩擦系数0.55时后球牵引余量_N':round(.55*front-f0-passive,4),'摩擦系数0.25时后球牵引余量_N':round(.25*front-f0-passive,4)})
    save('轮系越坎与附着敏感性.csv',rows)
    rows=[]
    for h in (15,30,50,100,300):
        for hot in (20,30,40):
            hydro=998.2*9.80665*h/1000
            suction=101325*(1-293.15/(273.15+hot))
            rows.append({'淡水浸深_mm':h,'关盖时温度_C':hot,'水温_C':20,'静水压差_Pa':round(hydro,1),'冷却负压_Pa':round(suction,1),'总向内压差_kPa':round((hydro+suction)/1000,3),'每100平方厘米盖板合力_N':round((hydro+suction)*.01,2)})
    save('电气舱浸水与降温压差.csv',rows)

if __name__=='__main__':
    compare()
