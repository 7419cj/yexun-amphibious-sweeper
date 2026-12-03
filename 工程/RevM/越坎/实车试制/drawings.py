"""Metric drawings. STEP geometry and projected views share the same B-rep."""
from pathlib import Path
import fitz
import cadquery as cq
from cadquery import exporters
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.lib.colors import HexColor
ROOT=Path(__file__).resolve().parent
pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
paper=(842,595)
blue='#174865'
documents=[]
def label(c,x,y,s,size=12):
    import re
    c.setFillColor(HexColor(blue))
    for part in re.findall(r'[ -~Ø±×°–≤≥²³•]+|[^ -~Ø±×°–≤≥²³•]+',s):
        latin=all(ord(ch)<128 or ch in 'Ø±×°–²³•' for ch in part)
        font='Helvetica' if latin else 'STSong-Light'
        c.setFont(font,size);c.drawString(x,y,part);x+=pdfmetrics.stringWidth(part,font,size)
def page(c,title,sub):
    c.setFillColor(HexColor('#edf4f5'));c.rect(0,535,842,60,fill=1,stroke=0)
    label(c,32,557,title,22);label(c,32,541,sub,10)
    c.setStrokeColor(HexColor(blue));c.line(32,36,810,36)
    label(c,32,20,'叶巡 RevM  /  越坎轮端   •   陆上台架试制   •   尺寸 mm   •   以标注和 STEP 为准',10)
def lines(c,text,start=485,step=22,x=35,size=12):
    for i,t in enumerate(text):label(c,x,start-i*step,t,size)
def node(c,x,y,w,t):
    c.roundRect(x,y,w,35,4);label(c,x+5,y+12,t,11)
def diagram(c,nodes):
    x=36
    for i,(w,t) in enumerate(nodes):
        node(c,x,425,w,t)
        if i:c.line(x-16,442,x,442)
        x+=w+16
meta={
'P01':('上承力横梁','6082-T6，硬质阳极氧化，孔位遮蔽','1','212 × 90 × 20；双耳由整料铣出，沿 X 居中。','双耳内距 30 +0.10/0，耳厚 10；销孔 Ø12.1 H9，配钻同轴 0.03。','销中心至梁顶 46；耳宽 40。两端各 2-M8×1.25 深 16，Y=±30，高度居梁中。'),
'P02':('导柱上座','6082-T6，硬质阳极氧化，孔位遮蔽','1','212 × 90 × 20；中央通孔 Ø62。导柱孔中心 X=±72，Y=0。','导柱端座 Ø25 H7 深 4，下表面加工；同轴通孔 Ø9。','两端各 2-M8×1.25 深 16，Y=±30，高度居中。左右座孔距 144±0.03。'),
'P03':('导柱下座','6082-T6，硬质阳极氧化，孔位遮蔽','2','58 × 90 × 20；上表面 Ø25 H7 深 4，贯穿 Ø9。','导柱孔中心距外侧面 34、距前后端各 45。外侧面 2-M8×1.25 深 16，Y=±30。','安装时两件绕 Z 轴相对旋转 180°。'),
'P04':('固定侧板','6082-T6，阳极氧化','2','551 × 90 × 10。以最下端为高度基准，以宽度中心为 Y=0。','六个 Ø9 通孔，Z=10、239、541；每排 Y=±30。','四个 Ø11 装架孔，Z=93、175；每排 Y=±28。安装孔位置度 Ø0.20。'),
'P05':('移动滑座','6082-T6，硬质阳极氧化，孔位遮蔽','1','178 × 90 × 92，双耳整体加工；Y=0 对称。两衬套孔 Ø32 H7，X=±72。','上下基面平行 0.03；两导孔轴线平行度 0.03/100；孔距 144±0.03。','下表面 4-M8×1.25 有效深 15，矩形孔距 64 × 62；销轴中心距底面 118。','双耳内距 30 +0.10/0，耳厚 10、宽 40；Ø12.1 H9，同轴 0.03。'),
'P06':('导柱','17-4PH H900，精磨、钝化','2','Ø25 h6 × 217；两端中心 M8×1.25，有效深 16。两端倒角 0.5×45°。','工作面 Ra≤0.4，直线度 0.03/200。端面垂直度 0.02。'),
'P07':('滑动衬套','CuSn12','2','外径 Ø32 p6 × 91。压入 P05 后两孔一起精加工至 Ø25.06 +0.03/0。','入口倒角 0.5；单件长向居中。用兼容水环境的润滑脂，样件测摩擦。'),
'P08':('执行器销轴','17-4PH H1150，钝化','2','Ø12 h6 × 52；两端中心 M5×0.8，有效深 8；圆角或倒钝 0.3。','两端大垫圈 Ø20×2 配 M5 锁固。上端眼宽名义 25.2，下端 27.8，按实件配垫。'),
'P09':('偏置转接板','6082-T6，硬质阳极氧化，孔位遮蔽','1','厚 20。外形 XY 顶点相对滑座孔组中心，见本页及 STEP。','(-102,-145)、(-8,-145)、(50,-45)、(50,40)、(-50,40)、(-102,-56)。','滑座侧 4-Ø9、底面 Ø15 沉孔深 8.5，孔距 64×62。轮座侧同孔距、底攻 M8 深 15。','轮座孔组相对滑座中心 (-55,-100)；避导柱圆弧 Ø30，中心 X=±72，Y=0。','另一侧按 Y 镜像；左右件各两块。原轮座孔位须用通止样板确认。')}
def datum(c,key):
    # Datum view is drawn at a common scale per page, dimensions are in mm.
    specs={
      'P01':(212,20,[]),'P02':(212,90,[(-72,0,25),(72,0,25),(0,0,62)]),
      'P03':(58,90,[(-5,0,25)]),
      'P04':(551,90,[(z-275.5,y,9) for z in (10,239,541) for y in (-30,30)]
                         +[(z-275.5,y,11) for z in (93,175) for y in (-28,28)]),
      'P05':(178,90,[(x,0,32) for x in (-72,72)]+[(x,y,6.8) for x in (-32,32) for y in (-31,31)]),
      'P06':(217,25,[]),'P07':(91,32,[]),'P08':(52,12,[]),
      'P09':(152,185,[(x+26,y+52.5,9) for x in (-32,32) for y in (-31,31)]+
                       [(x-29,y-47.5,6.8) for x in (-32,32) for y in (-31,31)])}
    w,h,holes=specs[key];scale=min(180/w,144/h)
    cx,cy=675,354
    x0,y0=cx-w*scale/2,cy-h*scale/2
    c.setStrokeColor(HexColor(blue));c.setLineWidth(.8)
    if key=='P09':
        poly=[(-102,-145),(-8,-145),(50,-45),(50,40),(-50,40),(-102,-56)]
        path=c.beginPath()
        for n,(x,y) in enumerate(poly):
            (path.moveTo if n==0 else path.lineTo)(cx+(x+26)*scale,cy+(y+52.5)*scale)
        path.close();c.drawPath(path)
    else:c.rect(x0,y0,w*scale,h*scale)
    for x,y,d in holes:
        xx,yy=cx+x*scale,cy+y*scale;r=d*scale/2
        c.circle(xx,yy,r);c.setLineWidth(.25)
        c.line(xx-r-2,yy,xx+r+2,yy);c.line(xx,yy-r-2,xx,yy+r+2);c.setLineWidth(.8)
    line_y=y0-13;line_x=x0+w*scale+11
    c.line(x0,line_y,x0+w*scale,line_y);c.line(line_x,y0,line_x,y0+h*scale)
    for xx in (x0,x0+w*scale):c.line(xx,line_y-3,xx,line_y+5)
    for yy in (y0,y0+h*scale):c.line(line_x-4,yy,line_x+4,yy)
    label(c,cx-6,line_y-13,str(w),10);label(c,line_x+3,cy,str(h),10)
    label(c,590,455,'基准尺寸 / mm',11)

draw=ROOT/'加工与装配.pdf'
c=canvas.Canvas(str(draw),pagesize=paper)
page(c,'M-00  轮端升降模块装配图','总装坐标   •   原位与抬升位 STEP 均随包交付')
lines(c,['装配原点为滑座工作位底面中心，X 沿车长，Y 指向车外，Z 向上。','固定两侧板内距 212。上下导座孔装配后同轴 0.05；两端导柱各进入座孔 4。','P01 上销 Z=418，P05 下销 Z=118 → 78，两销中心距 300 → 340。','P05 底面 Z=0 → -40，P09 位于其下方；在负载架上固定两块 P04 的 Ø11 孔。','先合装导柱与衬套，松开执行器测全程阻力，再装执行器、垫片、销和保持垫圈。','配平垫片使每端眼轴向总游隙 0.2–0.5。实测 0、20、40 mm 三点四角高度。'],start=205,step=22)
documents.append(('assy_0mm',[(30,75,405,350,(1,-2,1)),(425,75,810,350,(0,-1,0))]))
c.showPage()
for k,(name,material,qty,*notes) in meta.items():
    page(c,k+'  '+name,material+'   •   每轮数量 '+qty+'   •   单位 mm')
    lines(c,notes+['普通机加工尺寸 ±0.2，去毛刺；未单列的孔中心依 STEP，螺纹模型显示底孔。'],start=185,step=23,size=11)
    datum(c,k)
    direction=(1,0,0) if k=='P04' else (0,-1,0)
    documents.append((k,[(28,68,297,375,(1,-1.6,1)),(304,68,548,375,direction)]))
    c.showPage()
c.save()
pdf=fitz.open(draw)
for i,(key,views) in enumerate(documents):
    obj=cq.importers.importStep(str(ROOT/'CAD'/(key+'.step'))).val()
    for x,y,x2,y2,d in views:
        svg=exporters.getSVG(obj,dict(width=360,height=280,marginLeft=9,marginTop=9,showAxes=False,
                                        showHidden=False,projectionDir=d,strokeWidth=.22))
        with fitz.open(stream=svg.encode(),filetype='svg') as src:
            with fitz.open(stream=src.convert_to_pdf(),filetype='pdf') as vec:
                pdf[i].show_pdf_page(fitz.Rect(x,y,x2,y2),vec,0)
out=ROOT/'_draw.pdf';pdf.save(out,garbage=4,deflate=True);pdf.close();out.replace(draw)
elect=ROOT/'电气原理与端子.pdf'
c=canvas.Canvas(str(elect),pagesize=paper)
page(c,'E-01  动力、抱闸与控制电源','四轮陆上试制   •   动力和逻辑独立供电   •   急停继电器独立于软件')
diagram(c,[(86,'48 V 电池'),(97,'QS1 隔离开关'),(79,'F1 40 A'),(113,'48→24 V / 60 A'),(114,'K1、K2 串联'),(133,'F11～14 → LA36')])
lines(c,['48 V 牵引支路沿用原四驱架构。越坎时四驱仅接收低速正向预设及使能；制动与急停使用硬线。','动力变换器输入须覆盖电池满充/欠压；40 A DC 熔断器按电池短路电流核分断能力。','24 V / 60 A（持续 1.44 kW）；四支路各 15 A 延时 DC 熔断器，24 V 主馈 16 mm²、分支 2.5 mm²。','分支按单程≤3 m；24 V 额定载流按 8 A/轴，四轴 32 A；核对起动峰值、线束成束降额、保险 I²t。','控制电源从 QS1 后独立熔断至 48→24 V / 5 A，供 IPC/EtherCAT、传感器和安全继电器。','S0 双通道常闭急停 → 安全继电器双输入；手动复位+K1、K2 镜像常闭反馈构成 EDM。','两独立安全输出驱动串联直流接触器 K1/K2；辅助触点回 DI。牵引 STO 双通道与失电制动同步。','选 K1/K2 ≥60 A DC（24 V 带载断开）；保护器件须按所选电池短路电流和接触器 DC 曲线配合。','维护或台下作业用独立承载支撑；推杆保持力和软件状态不能替代维修撑架。'],start=383,step=30,size=12)
c.showPage()
page(c,'E-02  四路执行器接线','LINAK LA36 F3   •   9 芯信号插头 + 独立电源插头   •   四路端子相同')
lines(c,['电源端 2 棕 ← 本轴 F11～14 输出 +24 V；电源端 1 蓝 → 动力 0 V。逻辑与动力按柜内星点共参考。','信号端 5 红 ← EL2008 伸出，4 黑 ← EL2008 缩回，配置高有效 standard run；禁用脉冲自保持。','信号端 1 橙 ← 回路 +24 V，6 浅蓝 → EL3154 对应电流输入。4–20 mA 为吸收型回路。','EL3154 模块 CH1/2/3/4 输入端子依次为 1/5/3/7；回路供电端 2/6/4/8；公共 0 V。','信号端 2 黄、3 绿为内部端点输出，预留测试；7 紫、8 白并机线逐根绝缘；灰线留空。','用 Actuator Connect 将外向虚拟端点设 44 mm，反馈缩放到 0–44 mm；20 mA 丢位会超出 41 mm 门限。','外部到位传感器每轮两只，PNP NO，24 V，金属靶设在 0～1 和 39～40 mm 窗口。独立于模拟反馈。','DI 正常为 24 V 许可；丢信号撤许可。八路信号电缆与动力分开布线；屏蔽进柜做 360° 接地。','F3 外壳动态防护 IP66，使用位置须高于实测水线或置于验证过的干舱；压盖、杆端和线束需单独防水验证。'],start=480,step=42,size=12)
c.showPage()
page(c,'E-03  EtherCAT I/O 与车辆接口','机柜顺序  EK1100 / 3 × EL1008 / EL3154 / 2 × EL2008 / EL9011')
lines(c,['DI-A 通道 1–8：安全继电器就绪、干地模式、脱离岸站、四轮零速、滚刷零速、前方通畅、尾部清坎、越坎请求。','DI-B 通道 1–4：FL / FR / RL / RR 上到位；5–8：相同顺序下到位。','DI-C 通道 1：手动复位；2：双接触器吸合反馈；3–8 备用。保留急停硬件复位与软件复位的先后顺序。','AI 通道 1–4：FL / FR / RL / RR 位置。读 PDO 状态位、断线、过量程、错误；每台用量块核 0/20/40 mm。','DO-A 通道 1/2：FL 伸/缩；3/4：FR；5/6：RL；7/8：RR。DO-B 1：正向低速许可，2：正常清扫许可。','车控器仅在低速许可有效时执行预设 0.05 m/s；四轮约 +0.323 rad/s；前方障碍撤许可后受控制动。','上层清扫请求与清扫许可串联。零速、尾端完全清坎和无障碍均由独立实际反馈提供，不能用定时模拟。','设置输出终端通讯看门狗 100 ms，丢主站时清零，断线后须人工复位。上电输出为零。','双通道急停、驱动 STO、制动回路的器件端子依所订型号逐线核对；本图未作功能安全等级认证。'],start=480,step=43,size=11.5)
c.showPage();c.save()
