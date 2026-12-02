"""求整车升沉、横倾、纵倾、浮唇摆角。调用水头实际 CAD，各实体只计算浸没部分。"""
import csv
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
from scipy.optimize import brentq,least_squares

from trim_budget import (BASE_MASS,BASE_CG,DAMAGE,DIR,LEAF_CG,load_baseline,save_table,
                         water_depth,TRAVEL,TARGET)
from hydro import integrate,matrix
sys.path.insert(0,str(DIR.parent/'水用'))
import skimmer as cad

PIVOT=np.array([cad.XH,0.,cad.ZH])
P_ROLL=np.eye(3)[1]
TIPS=[] # Read the actual front-edge lip vertices (x, y, z) from the CAD.
MOVING=('Lip','Port_float','Starboard_float')


def ry(angle):
    c=math.cos(angle);s=math.sin(angle)
    return np.array([[c,0,s],[0,1,0],[-s,0,c]])


def mass_cad(parts,moving):
    shapes=[(n,sh,mat) for n,sh,mat in parts if (n in MOVING)==moving]
    tri=[];moment=np.zeros(3);mass=0.
    for nm,shape,material in shapes:
        verts,idx=shape.tessellate(.07,.15)
        t=np.array([tuple(v.toTuple()) for v in verts])[np.array(idx)]
        measure=integrate(t,200)[0]*1000 # physical mm vertices: kg of freshwater to g of freshwater
        exact=shape.Volume()/1000.
        assert abs(measure-exact)<max(.015,.003*exact),(nm,measure,exact)
        tri.append(t)
        g=exact*cad.RHO[material];mass+=g;moment+=g*np.array(shape.Center().toTuple())
    return np.concatenate(tri),mass,moment/mass


def main():
    cad_digest=hashlib.sha256(Path(cad.__file__).read_bytes()).hexdigest()
    craft,surfaces=load_baseline()
    parts=cad.pieces()[0]
    shape=next(p[1] for p in parts if p[0]=='Lip')
    verts=np.array([v.Center().toTuple() for v in shape.Vertices()])
    face=verts[np.isclose(verts[:,0],verts[:,0].min(),atol=.0001)]
    crest=face[np.isclose(face[:,2],face[:,2].max(),atol=.0001)]
    assert len(crest)==2 and abs(np.ptp(crest[:,1])-68)<.001
    middle=shape.intersect(cad.box((-220,-.05,20),(-140,.05,85)))
    mid_points=np.array([v.Center().toTuple() for v in middle.Vertices()])
    trailing=mid_points[np.isclose(mid_points[:,0],mid_points[:,0].max(),atol=.0001)]
    rear_x,rear_z=trailing[0,0],trailing[:,2].max()
    nose_x,nose_z=crest[0,0],crest[0,2]
    # Extract the highest fixed apron at the basket FRONT section. Side and rear walls sit outside the opening.
    basket=next(p[1] for p in parts if p[0]=='Basket')
    entrance=basket.intersect(cad.box((-165.,-.05,51.5),(-158.,.05,85)))
    apron=entrance.BoundingBox()
    apron_x=(apron.xmin,apron.xmax);apron_z=apron.zmax
    rail=basket.intersect(cad.box((-156.1,-.05,51),(-154.94,.05,57))).BoundingBox()
    rail_x=(rail.xmin,rail.xmax);rail_z=rail.zmax
    assert 50<apron_z<60 and 50<rear_z<62 and 52<rail_z<56
    TIPS[:]=[crest[crest[:,1].argmin()],crest[crest[:,1].argmax()]]
    ftri,fmass,fcg=mass_cad(parts,False);mtri,mmass,mcg=mass_cad(parts,True)
    ftri=ftri*10
    base_hull={k:np.concatenate([v,ftri]) for k,v in surfaces.items()}
    raw_rows=[]
    attachments={}
    @lru_cache(maxsize=None)
    def scenario(leaf,case,base_mass,shift,extra,leaf_x,disable_reserve=False,custom_cg=None,add_geometry=None,full_metrics=True):
        # Rows for a fixed head/attached payload; do not add the previous four-wheel gross mass.
        total=base_mass+fmass+mmass+leaf+extra
        fixed_moment=base_mass*(BASE_CG if custom_cg is None else np.array(custom_cg))+fmass*fcg+leaf*np.array([leaf_x,0.,61])+extra*np.array([-120.,0.,48.])+[shift,0.,0.]
        hull=base_hull[case]
        if disable_reserve:
            retained=[s for s in parts if s[0] in MOVING or not ('float' in s[0].lower() or s[2]=='EPP')]
            tri2,g2,c2=mass_cad(retained,False)
            # Keep actual mass unchanged to isolate the effect of losing buoyancy.
            hull=np.concatenate([surfaces[case],tri2*10])
        if add_geometry is not None:
            floating_shapes=attachments[add_geometry]
        else:
            floating_shapes=[]
        def quantities(u):
            roll,trim,h,a=u
            R=matrix(roll,trim)
            ma=ry(a)
            cur=(mtri-PIVOT)@ma.T+PIVOT
            gcur=ma@(mcg-PIVOT)+PIVOT
            gbody=(fixed_moment+mmass*gcur)/total
            g=R@gbody
            Vs,bS=integrate(hull@R.T,h*10)
            Vm,bM=integrate((cur*10)@R.T,h*10)
            # Normalized solver units: displaced 'kg' are physical g, xyz are x10 mm.
            V=Vs+Vm
            moment=bS*Vs+bM*Vm
            for atri,weight in floating_shapes:
                Va,ba=integrate(atri@R.T,h*10)
                V+=Va*weight;moment+=Va*weight*ba
            b=moment/(10*V) if V>0 else np.zeros(3)
            pivot_world=R@PIVOT; axis=R@P_ROLL
            def tau(m,center):
                v=center-pivot_world
                return m*(axis[0]*v[1]-axis[1]*v[0])
            tq=tau(Vm,bM/10)-tau(mmass,R@gcur)
            return np.array([(V-total)/total,(b[0]-g[0])/90,(b[1]-g[1])/90,tq/70]),gbody,Vm
        def fixed(a,guess):
            ang=math.radians(a)
            ans=least_squares(lambda u:quantities([*u,ang])[0][:3],guess,
                              bounds=([-.52,-.45,14],[.52,.45,97]),gtol=2e-10,xtol=1e-10,ftol=1e-10)
            vec=np.r_[ans.x,ang]
            residual=quantities(vec)[0]
            return vec,residual
        mid=least_squares(lambda v:quantities(v)[0],[0,0,64,0],
                          bounds=([-.52,-.45,14,math.radians(TRAVEL[0])],[.52,.45,97,math.radians(TRAVEL[1])]),
                          gtol=3e-10,xtol=1e-10,ftol=1e-10,max_nfev=80)
        vec=mid.x;res=quantities(vec)[0];mode='自由浮唇'
        if np.max(abs(res))>1.5e-5:
            ends=[]
            for index,a in enumerate(TRAVEL):
                v,e=fixed(a,vec[:3])
                valid_torque=e[3]<=2e-5 if index==0 else e[3]>=-2e-5
                if valid_torque and max(abs(e[:3]))<2e-5:ends.append((v,e,index))
            if ends:
                vec,res,idx=ends[0]; mode='下限位' if idx==0 else '上限位'
            else:mode='平衡未解'
        roll,trim,h,a=vec;R=matrix(roll,trim)
        _,gbody,lift=quantities(vec)
        r={'额外前篮等效湿载_g':leaf,'舱况':case,'不含新头基车_g':base_mass,
           '另加胶件螺钉_g':extra,'向后转移质量矩_gmm':shift,'总质量_g':round(total,3),
           '部件浮力':('去固定储备块浮力、保留其质量' if disable_reserve else '实际CAD水头及泡材'),
           '湿叶重心X_mm':leaf_x,'浮唇状态':mode,'位姿残差':round(float(np.max(abs(res[:3]))),8)}
        if mode=='平衡未解':return r
        w=lambda p:water_depth(p,h,R)
        body_water=lambda x,y:(h-R[2,0]*x-R[2,1]*y)/R[2,2]
        ma=ry(a); depth=[w(ma@(p-PIVOT)+PIVOT) for p in TIPS]
        tail=[w(ma@(np.array([rear_x,y,rear_z])-PIVOT)+PIVOT) for y in (-34,34)]
        apron=[w([x,y,apron_z]) for x in apron_x for y in (-34,34)]
        gate=[w([x,y,rail_z]) for x in rail_x for y in (-34,34)]
        min_free=min(-w([x,y,80.7]) for x in (-100,93) for y in (-109,109))
        ox,oy,oz=gbody
        # Derivative of generalized restoring moment at free heave and free (or stopped) hinge.
        nudge=np.array([math.radians(.04),math.radians(.04),.025,math.radians(.08)])
        if not full_metrics:
            nudge=None
        if full_metrics:
            J=np.column_stack([(quantities(vec+v)[0]-quantities(vec-v)[0])/(2*step)
                           for v,step in zip(np.diag(nudge),nudge)])
            cols=[2,3] if mode=='自由浮唇' else [2]
            constraints=[0,3] if mode=='自由浮唇' else [0]
            response=J[:,:2]-J[:,cols]@np.linalg.solve(J[np.ix_(constraints,cols)],J[constraints,:2])
            righting=90*np.array([math.cos(trim)*response[2],response[1]])
            principal=np.linalg.eigvalsh((righting+righting.T)/2)
            hinge_stability=-70*(J[3,3]-J[3,:3]@np.linalg.solve(J[:3,:3],J[:3,3]))
    
        else:
            righting=np.zeros((2,2));principal=[0];hinge_stability=0
        # Upper blade tips of twin props: mock Ø24; motor envelope 30 x 10 x 12, bottom Z85.
        motorxy=[(x,y) for x in (-83,-71) for y in (-44,-14,14,44)]
        r.update({'CG_X_mm':round(ox,3),'CG_Y_mm':round(oy,3),'CG_Z_mm':round(oz,3),
                  '横倾_deg':round(math.degrees(roll),3),'纵倾正为尾沉_deg':round(math.degrees(trim),3),
                  '世界水线Z_mm':round(h,3),'最低浮舱顶角干舷_mm':round(min_free,3),
                  '前接口Z48中心露出_mm':round(-w([-120,0,48]),3),
                  '铰轴处局部水线车身Z_mm':round(body_water(PIVOT[0],0),3),
                  '前唇处局部水线车身Z_mm':round(body_water(-185,0),3),
                  '浮唇角_deg':round(math.degrees(a),3),'浮唇自身排水_g':round(lift,3),
                  '活动唇后缘最浅浸深_mm':round(min(tail),3),'固定篮前坎最浅浸深_mm':round(min(apron),3),
                  '挡返下横梁最浅浸深_mm':round(min(gate),3),'前唇至篮坎通路最浅水深_mm':round(min(depth+tail+apron+gate),3),
                  '浮唇最浅浸深_mm':round(min(depth),3),'浮唇最深浸深_mm':round(max(depth),3),
                  '全宽唇浸深1至3mm':min(depth)>=TARGET[0] and max(depth)<=TARGET[1],
                  '人工可定位达到1至3mm': lip_manual(h,R),
                  '高置电机底Z85最小净空_mm': round(min(-w([x,y,85]) for x,y in motorxy),3),
                  '两桨顶Z49最小浸深_mm':round(min(w([100,y,49]) for y in (-55,55)),3),
                  '横向复原系数_mm每弧度':(round(righting[0,0],3) if full_metrics else ''),'纵向复原系数_mm每弧度':(round(righting[1,1],3) if full_metrics else ''),
                  '耦合最小复原系数_mm每弧度':(round(principal[0],3) if full_metrics else ''), '浮唇力矩斜率取负_gmm每弧度':(round(hinge_stability,3) if full_metrics else ''),
                  '限位承受的有符号力矩_gmm':round(res[3]*70,3)})
        return r
    if '--ledger' in sys.argv:
        from budget_float import evaluate
        evaluate(scenario,attachments,parts)
        return
    for leaf in (0,2,5,10,15,20):
        for case in DAMAGE:
            raw_rows.append(scenario(leaf,case,BASE_MASS,0,1.0,LEAF_CG[0]))
    save_table(DIR/'实际水头_整车浮态与唇联解.csv',raw_rows)
    variants=[]
    for base,shift,ext,leafx,tag,loss in (
            (BASE_MASS,0,1.0,LEAF_CG[0],'继承基线',False),
            (500.,0,1.0,LEAF_CG[0],'基车轻46g、同CG',False),
            (470.,0,1.0,LEAF_CG[0],'基车轻76g、同CG',False),
            (BASE_MASS,37*15,1.0,LEAF_CG[0],'37g电池额外后移15mm',False),
            (BASE_MASS,-37*15,1.0,LEAF_CG[0],'37g电池前移15mm',False),
            (BASE_MASS,0,1.0,0,'湿载收至车身中心',False),
            (BASE_MASS,0,1.0,LEAF_CG[0],'固定泡块失去全部排水、保留自重',True),
            (BASE_MASS,0,4.0,LEAF_CG[0],'固定件另多3g',False)):
        for leaf in (0,5,10):
            for case in ('完好','前格破损','后格破损'):
                variants.append({'改动':tag,**scenario(leaf,case,base,shift,ext,leafx,loss)})
    save_table(DIR/'实际水头_质量及配平迭代.csv',variants)
    assert hashlib.sha256(Path(cad.__file__).read_bytes()).hexdigest()==cad_digest, '水头CAD在求解过程中发生变化，请重新运行'
    meta={'水头CAD脚本_SHA256':cad_digest,
          '实体名':[p[0] for p in parts],'固定件实际体积材料计重_g':fmass,'活动件实际体积材料计重_g':mmass,
          '全头零位重心_mm':((fcg*fmass+mcg*mmass)/(fmass+mmass)).tolist(),
          '前唇两端最高点_mm':[v.tolist() for v in TIPS], '胶、绑带等未建模净增预算_g':1.0,'水头极位_度':TRAVEL,
          '中心流道后缘与固定坎XZ_mm':[[rear_x,rear_z],[apron_x[0],apron_z],[rail_x[0],rail_z]],'主工况数':len(raw_rows),'变更对照数':len(variants),
          '主工况未收敛数':sum(r['浮唇状态']=='平衡未解' for r in raw_rows),
          '质量矩含义':'以A1历史模型减去旧件后的等效裸车质量、重心为输入；若实车基重已经含头或重复计量，必须替换实称值。'}
    (DIR/'实件联解记录.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(meta,ensure_ascii=False))

def lip_manual(h,R):
    def edges(a):
        m=ry(math.radians(a))
        d=[water_depth(m@(p-PIVOT)+PIVOT,h,R) for p in TIPS]
        return min(d),max(d)
    lo,hi=TRAVEL;e0,e1=edges(lo),edges(hi)
    if e0[0]<TARGET[0] or e1[1]>TARGET[1]:return False
    ang=lo if e0[1]<=TARGET[1] else brentq(lambda t:edges(t)[1]-TARGET[1],lo,hi)
    return bool(edges(ang)[0]>=TARGET[0]-1e-6)


if __name__=='__main__':main()
