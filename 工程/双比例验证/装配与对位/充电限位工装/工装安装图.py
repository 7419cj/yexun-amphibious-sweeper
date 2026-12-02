"""Draw A3 passive four-fork docking fixture assembly sections. Python / Inkscape / PyMuPDF."""
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from fixture import FULL as SOURCE_FULL, MODEL as SOURCE_MODEL

import fitz

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'汇总'/'装配图源'))
from make_sheets import Page, rect, center, transform, BLACK, GREY, LINE, LIGHT, TEAL, BLUE, GOLD, RED, TINT, ICE, SAND


@dataclass(frozen=True)
class Fixture:
    name:str
    code:str
    face:tuple
    plate:tuple
    x_base:float
    x_follow:float
    thickness:float
    arm:float
    width:float
    lever:float
    root:float
    gap:float
    upper:float
    pad:float
    front_ratio:float
    section_ratio:float
    detail_ratio:float
    old_x:float


def adapt(v,is_full):
    return Fixture('全尺寸整机' if is_full else '十分之一模型','F' if is_full else 'M',
                   (v.w,v.h,v.d),(v.mount_y,v.mount_z,v.mount_t),v.base,v.sheet_x,v.sheet_t,
                   v.reach,v.arm_w,v.lever,v.post_r,v.gap,v.gap+v.tolerance,v.pad_t,
                   2 if is_full else .25,1.25 if is_full else .2,.25 if is_full else 1/30,v.dx_target)


FULL,MODEL=adapt(SOURCE_FULL,True),adapt(SOURCE_MODEL,False)


def circle(p,view,x,y,d,ratio,color):
    u,v=view(x,y)
    p.content.append(f'<circle cx="{u}" cy="{v}" r="{d/2/ratio}" fill="white" stroke="{color}" stroke-width=".27"/>')



def fmt(x):return f'{x:g}'


class FixturePage(Page):
    def __init__(self,s):
        self.content=['<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">']
        self.box(0,0,420,297,'white','none');self.box(9,9,402,279,'none',BLACK,.45)
        self.word(16,19,s.code+'-M10-J01',4.1,TEAL,True)
        self.word(72,21,'浮动充电双向限位工装  /  '+s.name,6.4,BLACK,True)
        self.word(403,19,'无源岸站台架',4,BLACK,True,'end')
        self.line(9,27,411,27,BLACK,.45)
        self.word(16,34,'局部坐标 X0 取发射假体耦合面，+X 朝岸站后方。前、后向贴垫分别由独立固定叉承托。',3.3,GREY)
        self.line(9,274,411,274,BLACK,.45)
        self.word(16,283,'A1  试制与调隙',3.55,TEAL,True)
        self.word(82,283,'单位 mm  /  尺寸取实际工装  /  A3 原幅打印',3.25,GREY)
        self.word(280,283,'断电装夹与手动推偏测量',3.25,GREY)
        self.word(403,283,'1 / 2' if s.code=='F' else '2 / 2',3.4,BLACK,True,'end')


def rear_view(p,s):
    cad=SOURCE_FULL if s.code=='F' else SOURCE_MODEL
    boxw,boxh,_=s.face; w,h,_=s.plate
    x=99;y=129
    f=transform(x,y,s.front_ratio)
    p.title(16,45,'沿耦合面法线的后视投影   YZ   '+('1∶2' if s.code=='F' else '4∶1'),169)
    rect(p,f,-w/2,-h/2,w/2,h/2,'none',BLUE,.45)
    rect(p,f,-boxw/2,-boxh/2,boxw/2,boxh/2,'none',GREY,.3,'1.7,.85')
    a=s.arm;b=s.width/2
    polygon=[(b,b),(a,b),(a,-b),(b,-b),(b,-a),(-b,-a),(-b,-b),(-a,-b),(-a,b),(-b,b),(-b,a),(b,a)]
    p.poly([f(*v) for v in polygon],TINT,TEAL,.38)
    for yb in (-cad.bolt_span,cad.bolt_span):
        for zb in (-cad.bolt_span,cad.bolt_span):circle(p,f,yb,zb,cad.shaft,s.front_ratio,TEAL)
    center(p,f,-w*.56,0,w*.56,0);center(p,f,0,-h*.56,0,h*.56)
    for dy,dz,tag in ((1,0,'P1'),(-1,0,'P2'),(0,1,'P3'),(0,-1,'P4')):
        pos=f(dy*s.lever,dz*s.lever);root=f(dy*s.root,dz*s.root)
        p.line(*pos,*root,GOLD,.8)
        for sign in (-1,1):
            circle(p,f,dy*s.root+dz*sign*cad.screw_gap,dz*s.root+dy*sign*cad.screw_gap,cad.base_hole,s.front_ratio,BLUE)
        for xy in (pos,root):p.box(xy[0]-1,xy[1]-1,2,2,GOLD,GOLD,.15)
        p.word(pos[0]+2,pos[1]-2,tag,3.15,GOLD,True)
    p.dim(f,(-w/2,-h/2),(w/2,-h/2),6,fmt(w))
    p.word(16,220,'绿色为随动十字板，橙线为固定叉中线。方点分别为触点与根部。',3.07,GREY)
    p.word(16,226,'蓝线为基板外廓，灰虚线为无源盒体外廓。叉的两面贴垫在此视图重合。',3.07,GREY)
    p.lines(16,238,[f'四臂半长 {fmt(s.arm)}、臂宽 {fmt(s.width)}。P1/P2 沿 ±Y，P3/P4 沿 ±Z。',f'触点半径 L = {fmt(s.lever)}，固定叉根半径 {fmt(s.root)}；四个位置均独立用塞尺调隙。'])


def section_view(p,s):
    cad=SOURCE_FULL if s.code=='F' else SOURCE_MODEL
    p.title(199,45,'通过 P1 的纵剖与装配尺寸   XY   '+('1∶1.25' if s.code=='F' else '5∶1'),204)
    reached=json.loads((HERE/'限位范围验证.json').read_text())[cad.title]
    travel=reached['纯轴向已达到区间_mm'][1]
    angle=reached['零轴移纯俯仰已达到区间_deg'][1]
    limit=reached['最松设置下的连续几何上界']
    p.word(199,55,f'早期设计外包络 |X| ≤ {s.old_x:g}、两轴各 ±1.5°。名义叉隙下测试 {reached["采样姿态总数"]:,} 个离散姿态。',3.12,GREY)
    p.word(199,61,f'居中独立运动的已达样点为轴移 ±{travel:g}、纯俯仰 / 偏航各 ±{angle:g}°，角网格步长 0.125°。',3.12,GREY)
    p.word(199,67,f'最松调整的连续外界限为 |X| ≤ {limit["中心轴向绝对位移保守上界_mm"]:.3f}、各轴 |角度| ≤ {limit["双轴各自转角绝对上界_deg"]:.3f}°。',3.12,GREY)
    p.word(199,73,f'角隙下界 {limit["试验面相对无限接收平面角隙保守区间_mm"][0]:.3f}。机械触点决定实际终点，连续外界限仅用于包络复核。',3.12,GREY)
    # Partial section in +Y; the moving plate and both stop faces retain their actual X coordinates.
    f=transform(210,145+s.lever/s.section_ratio,s.section_ratio)
    w,h,depth=s.face;bw,bh,bt=s.plate
    rlo=s.lever*(.68 if s.code=='F' else .6); rhi=s.plate[0]/2
    frem=s.x_follow-s.thickness/2; back=s.x_follow+s.thickness/2
    f0=frem-s.gap;f1=back+s.gap
    rect(p,f,0,rlo,depth,w/2,ICE,BLUE,.35)
    rect(p,f,0,rlo,depth-cad.dummy_wall,w/2-cad.dummy_wall,'white',BLUE,.24)
    rect(p,f,s.x_base,rlo,s.x_base+bt,rhi,LIGHT,GREY,.35)
    rect(p,f,frem,rlo,back,s.arm,TINT,TEAL,.32)
    front_arm=f0-s.pad-cad.jaw_t
    rear_arm=f1+s.pad
    # Actual cross-sections of both cantilever legs, pads and the rear bridge.
    rect(p,f,front_arm,s.root-cad.post_w/2,s.x_base,s.root+cad.post_w/2,SAND,GOLD,.32)
    for contact,inner,outer in ((f0,f0-s.pad,front_arm),(f1,f1+s.pad,rear_arm+cad.jaw_t)):
        rect(p,f,min(inner,outer),s.lever-cad.pad_w/2,max(inner,outer),s.root+cad.post_w/2,SAND,GOLD,.30)
        rect(p,f,min(contact,inner),s.lever-cad.pad_w/2,max(contact,inner),s.lever+cad.pad_w/2,'#dcab64',GOLD,.20)
    center(p,f,-1,s.lever,s.x_base+bt+1,s.lever)
    p.label(f,(0,rlo+1),(207,181),'X0',BLUE)
    p.label(f,(s.x_base+bt,s.root),(332,77),'固定基板',GREY)
    p.label(f,(s.x_follow,s.arm*.92),(334,91),'随动十字板',TEAL)
    p.label(f,(s.face[-1],s.lever*.91),(332,105),'无源发射盒',BLUE)
    p.label(f,(f1,s.lever),(332,120),'P1 后贴垫',GOLD)
    p.word(332,133,'双面局部放大   '+('4∶1' if s.code=='F' else '30∶1'),3.35,TEAL,True)
    q=transform(365,151,s.detail_ratio)
    t=s.thickness/2; r=cad.pad_w/2
    rect(p,q,-t,-r*1.16,t,r*1.16,TINT,TEAL,.32)
    for sign in (-1,1):
        a=sign*(t+s.gap);b=sign*(t+s.gap+s.pad);c=sign*(t+s.gap+s.pad+cad.jaw_t)
        rect(p,q,min(a,b),-r,max(a,b),r,'#dcab64',GOLD,.25)
        rect(p,q,min(b,c),-r,max(b,c),r,SAND,GOLD,.30)
    p.word(332,173,'左右白缝各 '+fmt(s.gap)+'，依次独立测量。',3.12,GREY)
    p.title(199,190,'轴向尺寸链与台架调节',204)
    rows=[['轴向基准','X 坐标 / 距离','装配读数'],['盒后面',fmt(depth),'从耦合面 X0 起测'],['随动板中心 / 厚度',fmt(s.x_follow)+' / '+fmt(s.thickness),'四螺钉加隔柱随盒运动'],['固定板前面 / 厚度',fmt(s.x_base)+' / '+fmt(bt),'基板外廓 '+fmt(bw)+' × '+fmt(bh)],['名义前隙 / 后隙',fmt(s.gap)+' / '+fmt(s.gap),'每侧调节上限 '+fmt(s.upper)],['贴垫厚 / 盒后净空',fmt(s.pad)+' / '+fmt(s.x_base-depth),'无预压调节，逐面记录']]
    p.table(199,200,[62,60,81],rows,gap=7)
    p.lines(199,249,['先固定无源假体、隔柱和随动板，再安装基板和四叉；以共面基准归零。','逐面调隙锁定 → 手动推移 / 偏转 → 记录首触点与姿态 → 卸载复测。'])


def create(s):
    p=FixturePage(s);rear_view(p,s);section_view(p,s)
    v=SOURCE_FULL if s.code=='F' else SOURCE_MODEL
    p.word(16,249,f'十字板 4 孔 Ø{v.shaft:g}，Y、Z 均 ±{v.bolt_span:g}；固定板 8 孔 Ø{v.base_hole:g}，各叉沿切向 ±{v.screw_gap:g}。',3.06,GREY)
    if s.code=='M':p.word(16,256,'基板 39 × 39，大于原止挡 31.6 × 31，须用独立外置台架。',3.15,RED,True)
    else:p.word(16,256,'四组固定叉由独立岸站基板承载，端面测量不需给线圈通电。',3.15,TEAL,True)
    p.word(16,262,'原四弹性导向参考与工装占位相交。工装在外置无源台架上安装。',3.02,GREY)
    p.word(16,267,'轴移叠加双轴偏转会提前触止；与展开气囊的共存及原站安装须另行核对。',3.02,GREY)
    return p


def main():
    with tempfile.TemporaryDirectory() as cache:
        tmp=Path(cache); out=fitz.open()
        for spec in (FULL,MODEL):
            page=create(spec);svg=tmp/(spec.code+'.svg');pdf=svg.with_suffix('.pdf'); page.dump(svg)
            subprocess.run(['inkscape',str(svg),f'--export-filename={pdf}'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            with fitz.open(pdf) as source:out.insert_pdf(source)
        out.set_metadata({'title':'双比例充电机械限位工装安装图 / A3','subject':'独立无源台架四叉剖面与调隙'})
        path=HERE/'双比例充电机械限位工装安装图.pdf';out.save(path,garbage=4,deflate=True);out.close()
        with fitz.open(path) as result:assert len(result)==2 and all('M10-J01' in pg.get_text() for pg in result)
        print(path)


if __name__=='__main__':main()
