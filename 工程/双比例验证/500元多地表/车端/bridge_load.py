"""1-D overhanging bridge arms with two pin supports; virtual work and joint check (N, mm)."""
from pathlib import Path
import json
import numpy as np
ROOT=Path(__file__).resolve().parent


def solve(version,dx=.025,vertical=5,drag=5):
    # All forces in the adverse combined sense; conservative outboard lateral load.
    xc,zc,yc=-224.,0.,55.
    tip,first,last=-120.,-77.,-52.
    # Share statically resolved about the 66.4-mm spacing of the two bridge arms.
    share=.5+yc/(2*33.2)
    f=vertical*share
    end_m=(vertical*(tip-xc)+drag*(46-zc))*share
    def moment(x,force,torque):
        m0=torque+force*(first-tip)
        return np.where(x<=first,torque+force*(x-tip),m0*(last-x)/(last-first))
    grid=np.arange(tip,last,dx)+dx/2
    h=np.full_like(grid,14.)
    b=np.full_like(grid,10.)
    if version==0:
        h=np.minimum(14,np.maximum(4,14-(grid+85)*10/12))
    else:
        b[grid>=-90]=14
        h=np.minimum(14,np.maximum(4,14-(grid+73)*10/18))
    full_b=b.copy()
    for xp in (first,last):
        chord=2*np.sqrt(np.maximum(1.7**2-(grid-xp)**2,0))
        b-=chord
    if version==0:
        # Actual baseline net cross-section: lower 4-mm web minus through hole;
        # material above that level retains its side strips outside the counterbore.
        upper=full_b.copy()
        for xp in (first,last):
            upper-=2*np.sqrt(np.maximum(3.7**2-(grid-xp)**2,0))
        upper_h=h-4
        area0,area1=b*4,upper*upper_h
        area=area0+area1
        centroid=(area0*2+area1*(4+upper_h/2))/area
        inertia=b*4**3/12+area0*(centroid-2)**2
        inertia+=upper*upper_h**3/12+area1*(4+upper_h/2-centroid)**2
        edge=np.maximum(centroid,h-centroid)
    else:
        area=b*h
        inertia=b*h**3/12
        edge=h/2
    # Ignore the front plate's extra stiffness over its own 4-mm thickness.
    E=1200.      # trial effective wet printed PETG stiffness, not bulk material spec
    EI=E*inertia
    m=moment(grid,f,end_m)
    nominal=np.abs(m)*edge/inertia+abs(drag*share)/area
    tip_disp=np.sum(m*moment(grid,1,0)/EI)*dx
    theta=np.sum(m*moment(grid,0,1)/EI)*dx
    max_i=int(np.argmax(nominal))
    r_rear=-(end_m+f*(first-tip))/(last-first)
    r_front=f-r_rear
    return {'悬臂纵向载荷系数':share,'最不利边单臂端部竖向外力_N':f,'折至桥接口的单臂端矩_Nmm':end_m,
            '包络峰值名义正应力_MPa':float(nominal[max_i]),'峰值截面X_mm':float(grid[max_i]),
            '安装面弹性竖移_mm':tip_disp,'安装面弹性转角_deg':float(np.degrees(theta)),
            '外部作用点仅桥臂弯曲导致的竖向位移估计_mm':tip_disp+theta*(tip-xc),
            '前后桥脚竖向反力_N':[r_front,r_rear]}


def main():
    old,new=solve(0),solve(1)
    check=solve(1,dx=.0125)
    assert abs(new['安装面弹性竖移_mm']/check['安装面弹性竖移_mm']-1)<.001
    assert old['包络峰值名义正应力_MPa']>new['包络峰值名义正应力_MPa']
    # Adverse absolute sum. Entire pitch couple allowed to act on just one steel nut.
    mx,my,mz=55*5,5*(224-120)+5*48,55*5
    pull=my/8+5+mz/90
    area=5.5**2*np.sqrt(3)/2-np.pi*3.4**2/4
    edge_load=2.5+mx/90
    contact={'头部俯仰扭矩_Nmm':my,'单颗头部M3估算拉力上沿_N':pull,'M3钢牙拉应力_MPa':pull/5.03,
             'PETG螺母平面平均压应力_MPa':pull/area,'单处承托受力上沿_N':edge_load,
             '2.8mm止肩根名义弯应力_MPa':6*edge_load*3.8/(8*2.8**2),
             '车架两前脚或后脚中最不利绝对力_N':max(abs(x) for x in new['前后桥脚竖向反力_N'])}
    output={'载荷接触点XYZ_mm':[-224,55,0],'逆向纵阻与竖向力_N':[5,5],'模量假设_MPa':1200,
            '全实体理想连接假设':'薄层局部屈曲、集中力点、韧性和疲劳未标定；两螺钉处理想竖向支承、桥外侧1臂承载系数1.328；车架纵梁视作刚性。',
            '前版浅沉孔脚':old,'最终加宽保高脚':new,'积分加密结果':check,'接口接合':contact,
            '轻触比较_水平和竖向各1N':solve(1,vertical=1,drag=1)}
    (ROOT/'换头桥力学校核.json').write_text(json.dumps(output,ensure_ascii=False,indent=2)+'\n')
    print(old,new,contact)
if __name__=='__main__':main()
