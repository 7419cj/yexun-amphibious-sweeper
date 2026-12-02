"""Build the Chinese review report from the A1 validation studies. Chromium for PDF output."""
import base64
import html
import json
from playwright.sync_api import sync_playwright
import tempfile
from pathlib import Path

here=Path(__file__).resolve().parent
root=here.parent
def read(folder,name):
    return json.loads((root/folder/name).read_text())
def table(headers, rows):
    return '<table><thead><tr>'+''.join('<th>'+h+'</th>' for h in headers)+'</tr></thead><tbody>'+''.join('<tr>'+''.join('<td>'+str(c)+'</td>' for c in row)+'</tr>' for row in rows)+'</tbody></table>'
def paras(*paragraphs):
    return ''.join('<p>'+p+'</p>' for p in paragraphs)
def figure(path,caption):
    return '<figure><img src="'+path.resolve().as_uri()+'"><figcaption>'+caption+'</figcaption></figure>'
def src(name,url):
    return '<a href="'+url+'">'+name+'</a>'
pages=[]
def page(section,title,sub,content):
    n=len(pages)+1
    pages.append(f'<section><div class="top"><b>叶巡</b>　水陆两栖落叶清扫机<span>双比例试制　/　A1</span></div><p class="section">{section}</p><h1>{title}</h1><p class="sub">{sub}</p>{content}<footer>叶巡　·　工程验证记录<span>{n:02d}</span></footer></section>')

page('设计评审','两套装配与本轮结论','1∶1 整机　/　1∶10 功能模型　　｜　　图纸与数值验证版',
paras('本轮从项目 RevM 和双比例 A0 装配出发，重建承力件，核对新增几何，分别计算整机与模型的刚度、浮态、电热和联锁。两个设计共用作业流程。动力件、供电、浮舱结构与打印工艺按各自的尺寸和载荷选取。')+
table(['系统','1∶1 整机','1∶10 模型机'],[
('车架与气囊支座','采用前、中、后三根不同规格的横梁。四组空心支座和横梁的材料模型合计减重约 4.70 kg。','保留原等效车架；四组独立空心支座的假设铝材质量从 8.969 g 降至 6.522 g。'),
('轮驱与电池','575 kg、6°湿坡若只有两轮有效，每轮需要约 65.3 N·m，高于既有 60 N·m 短时目标。','按 32 mm 长候选电机重新排布。托盘后移 25 mm，与前驱动壳的纵向净距为 1.2 mm。'),
('进料与维护','恢复底筛和浮堰。侧筛可单独抽出，仓壁承压垫留在原位，名义直通面积为 41,000 mm²。','侧筛按 0.8 mm 槽宽设计。张紧极限的刷带参考净空仅 0.0675 mm，须用样件确定张紧范围。'),
('破舱浮稳','前后舱换装泡材并预算固定件后增重 2.405 kg。以原 575 kg 湿载测试点计算，单格破损的最小抽样干舷提升至 48.58 mm。','双舷各设三格并加入六块闭孔泡材。546.01 g 时后格进水干舷为 6.44 mm；若四角轮驱毛重均未进预算，580.63 g 时仅 1.71 mm。'),
('热与控制','任务模型用 40 A 启动预算与 0.17 K/W 冷板热阻，48 min 计算耗电约 665 Wh。','错峰启动后的模拟峰值为 2.90 A；9.5 min 任务计算耗电 1.40 Wh。')])+
'<h2>读图与试制顺序</h2>'+paras('A0 两本总图给出基础模块、打印分件和布线路径；本轮 A1 五页改版图、候选 Blender 总装及“最终罩片”文件夹给出更新后的几何。局部吊耳与外罩盲腔以独立试件交付。','实物试验记录表分别列出工况、量具、合格依据和数据栏。额定吊重、实车爬坡能力、整机 IP 等级和水上带电充电能力目前均待样机取证。'))

page('整机刚性与局部强度','车架、气囊支架与吊耳','载荷、边界与测点决定比较结果；所有应力均为假设材料的弹性解。',
table(['测量量与边界','基准 → 候选','对试制的意义'],[
('1∶1 车架，575 kg×1.5 倍重力，四个理想竖直吊点','名义应力 63.70 → 54.71 MPa；最大挠度 12.630 → 9.590 mm。','三根统一增高会碰前护件与后纵梁。改用 58×45×4、58×64×3、58×40×4 mm 方管，三根新增材料区复核均无网面交叉。'),
('后轮固定，前轮反向施力','1∶1，±500 N，1724.25 → 1819.14 N·m/°。1∶10，±0.5 N，原等效车架为 1.7242 N·m/°。','在前轮左右同时测垂向位移，按轮距换算扭角；记录夹具变形与卸载残余位移。'),
('M09 跨肩气囊支座，竖向刚度','1∶1，34.48 → 50.15 N/mm；1∶10，3.448 → 5.448 N/mm。','满浸浮力、湿盒惯性、维修侧推分别计算；1∶1 的最不利应力 39.85 MPa，1∶10 为 29.42 MPa。'),
('1∶1 吊耳板面内斜拉 30°，竖向分力 2148.59 N','根部以上 12 mm 截面 35.79 → 25.14 MPa；位移 0.02654 → 0.01949 mm；每耳增重 42.66 g。','四档平面应力网格。孔缘应力都约 35 MPa，差异在离散误差内。宽根吊耳仅作对比试件。'),
('1∶10 罩件，跨距 60 mm、中央加载 0.30 N','打印 0° 假设下，原板 → 浅腔试片，挠度 0.09874 → 0.12684 mm；应力 0.447 → 0.528 MPa。','从实际罩片截取 72×54 mm 试件。另有 90° 和等向材料场景；以同批实物三点加载校准。')])+
'<h2>缺轮与硬度</h2>'+paras('移除一个前轮支承后，另一轮出现负反力，计算所得的三点受压平衡不能成立。刚度改善后仍需验证重心与真实轮地接触。焊缝、螺栓、局部屈曲、疲劳及冲击另设实物工况。','金属母材、焊缝与热影响区按选定试验力测维氏硬度；硬质打印塑料可用 Shore D，弹性密封另按材质选标尺。记录样件方向、厚度、调湿、水浸、压头及保载时间。用同批试条做拉伸或弯曲，以载荷、位移、应变和破坏形态确定强度。'))

page('浮稳与水密','破舱、充放气和浮动充电座','淡水密度取 1000 kg/m³。浮态求解覆盖 81 个工况，其中 70 个达到力和力矩残差门槛。',
table(['工况','最低参考干舷或压差','工程处理'],[
('1∶1，前格破损，气囊收起','总重 520 / 540 / 550 kg 时，依次 +61.56 / +22.07 / −6.45 mm。','湿叶、仓内滞留水及装配附加质量均计入总重。前舱破损对几十千克的增载已敏感。'),
('1∶1，575 kg、后格进水','原泡材两囊收起 −33.25 mm；假设双囊全充 +64.22 mm。','每囊容积约 23.52 L。若目标为 15 s 充满，每舷需平均 94.1 L/min，必须验证背压下的泵阀能力。'),
('1∶1，A1 端舱泡材，两囊收起','总质量 577.405 kg。前 / 中 / 后格破损依次 +51.05 / +48.58 / +55.76 mm。','净增泡材 60.15 L、约 1.805 kg，另计安装件 0.600 kg。70 kg 湿叶向后、向破舱侧各偏 100 mm 后，后格仅余 25.52 mm。'),
('1∶10，单格进水','546.01 g，前 / 中 / 后格 +13.82 / +10.27 / +6.44 mm。若将新轮驱毛重全数计入，580.63 g 时降至 +9.33 / +5.58 / +1.71 mm。','以 520 g 为基线，计入泡材与隔板 26.01 g。轮驱毛重含替换下来的旧件，需按实称净增质量重算。分舱上盖沿周边和隔板顶边连续粘封。整舷可换，破胶开盖后须重封。'),
('电池舱与轮轴','520 kg 完整静水时轮轴 4.58 kPa、电池进线 4.23 kPa。520 g 模型轮轴约 0.46 kPa。','密封刚性舱从 45°C 冷到 15°C 时，无压差补偿可额外产生约 9.55 kPa 向内压差。两尺度都须试冷热循环。')])+
'<h2>充电接口离水面有多近</h2>'+paras('520 kg 平浮时全尺寸接收盒下缘 Z622.00 mm，仅比静水线 Z621.58 mm 高 0.42 mm。520 g 模型下缘 Z61.70 mm，低于本模型正浮水线 Z62.02 mm 约 0.32 mm。波动、倾斜、浸没和水膜均会影响防护。此版按岸站就位、驻车、窗面干燥、绝缘与 BMS 许可后送电。','概念止挡每种比例每版先扫 1323 个姿态。独立双向限位工装每比例再扫 185,625 个姿态，按最松间隙推得盒面边角间隙保守区间为整机 13.01–25.99 mm、模型 2.09–3.91 mm。工装的轴移与两轴转角互相约束。线圈埋深、耦合效率、温升、异物和撤电时间须在真实双窗上测。','整机进水点、喷淋与持续浸没接口按最终水头、时长和 IEC 60529 分项测试。11 个浮稳工况未求得有效平衡，原始表已保留。'))

page('动力与作业功能','供电、湿坡和收集能力','使用可复算的任务序列、热网络、几何抽取和故障注入，分别评估负载与动作。',
table(['项目','计算或回放结果','样件待核'],[
('全尺寸电源 / 散热','13S、48.1 V / 60 Ah 场景。0.17 K/W 冷板及 40 A 调度下，模拟板温 81.9 → 50.3°C，峰值电流 48.43 → 40.00 A。','测包内阻、实际冷板热阻、封舱温升与低电压上坡。44 V 开路电压的该起步工况需保持抱闸。'),
('湿坡与半浮','6° 下四轮均载每轮 32.6 N·m。湿地附着系数取 0.25，轮上只有 45% 法向载荷时，附着余量比为 0.897。','在系留坡道同步测轮荷、牵引力、轮端转矩、滑移、制动和失驱后的移动。'),
('模型动力与充电','2S、650 mAh；候选 6 V 微型编码减速电机。5 W 感应级按后级效率 85% 估算，电池端最多约 4.25 W。','模型四角新轮端接口毛重约 34.6 g，含被替换轮毂。D 轴咬合 7.05–8.05 mm。输出孔 Ø3.70 mm 尚缺旋转密封，需先完成密封与带载检漏，再做涉水通电测试。'),
('输送、筛分与水推进','两比例的侧筛各用 93 个抽出位置复核十个邻件。完整装机后名义直通面积分别为 41,000 和 393.6 mm²。','现有带尾落叶工况存在回程；定量测干叶、湿叶与成团叶留仓率、漏料、堵塞、流量及功耗。'),
('回站 / 联锁','合成场景每尺寸 72 项。整机标签 120→180 mm，识别 65→71 项；模型假设 12→30 mm，42→69 项。两尺度联锁参考逻辑各运行 189 项。','验证尾向相机视场、反光/污损、执行器断能及锁夹真实反馈。原程序的湿窗复许可、BMS 禁止时泵请求和旧翻倒流程已在参考逻辑中修正；实机控制器待联调。')])+
'<h2>采购和降本</h2>'+paras('全尺寸 24 V 控制支路若以 65 W 为实际负载，加 25% 余量需 81.25 W。120 W 导轨电源可节约 53.5 mm 导轨宽；须在封舱温度下确认降额后仍能输出，并逐点核对信号。推进电源另行配置。','对 A1 最终六片模型罩件分别正反切片。在相同 CuraEngine 配置下，翻面后总耗材 475.70 → 119.49 g，刀路工时 25.95 → 9.85 h。按耗材 60–110 元/kg，预计少用材料约 21–39 元/套。实际耗材、翘曲、装配工时和整车总重须由首件确认。'))

page('复算与交付','资料索引与验收边界','工程包按子系统保存输入脚本、原始工况、候选实体与实物试验记录。',
table(['资料','可回答的问题'],[
('装配与对位 / 装配','打开整机或模型 A1 Blender，可独立查看支座、筛板、车架、驱动、电池和线束。替换罩片 STL 使用 mm，CSV 提供回装世界原点。'),
('结构 / 局部力学 / 轻量化','车架 OpenSees 梁格、空间支架、吊耳孔板与模型罩片的模型和结果。支持读取 STEP、应力场、位移曲线及网格收敛记录。'),
('浮稳 / 电气 / 作业机构 / 控制','CSV 为逐工况浮态和压差、两机任务轨迹、湿坡和筛板、联锁注入及换仓时序。目录内说明文件列出假设和运行方法。'),
('汇总 / 双比例_部件与实测记录.xlsx','为两个比例分别登记实物型号、序列号、量具、测点、载荷、结果与复测。硬度、焊缝、波浪与水密须由持有样机的一方测得。')])+
'<h2>GitHub 能直接借鉴的技术</h2>'+
paras('沿用项目的 AprilTag 识别入口测试尺寸、距离和模糊。Nav2 Docking 的重试与等待确认可复用于回站，Collision Monitor 的过期输入测试可用于停机回归。　'+src('AprilTag','https://github.com/AprilRobotics/apriltag')+'　'+src('Nav2 Docking 测试','https://github.com/ros-navigation/navigation2/blob/514903dee228c32ccf4d0d980a296c649c9eeb5b/nav2_docking/opennav_docking/test/test_docking_server.py'),
'ros2_controllers 可复用麦克纳姆轮速度接口、编码器里程计与指令过期测试。VRX 可补充风浪航线与控制故障场景，本轮浮稳使用实际浮舱几何裁切和静力平衡。　'+src('ros2_controllers','https://github.com/ros-controls/ros2_controllers/tree/master/mecanum_drive_controller')+'　'+src('OSRF VRX','https://github.com/osrf/vrx'),
'车架材料硬度按实际牌号/热处理、密封材料按所选标尺与供应商范围验收，整机以测得载荷和位移验刚度。　'+src('ISO 6507-1 金属维氏硬度','https://www.iso.org/standard/83898.html')+'　'+src('ISO 868 塑料压痕硬度','https://www.iso.org/standard/34804.html')+'　'+src('IEC 60529 外壳防护','https://webstore.iec.ch/en/publication/2452')))

def miniature(file):
    encoded=base64.b64encode(file.read_bytes()).decode()
    return '<img src="data:image/png;base64,'+encoded+'">'
images='<div class="figures"><div>'+miniature(root/'局部力学/30度斜拉_应力与变形.png')+'整机吊耳　｜　两种板形的应力与变形</div><div>'+miniature(root/'轻量化/模型件加载/台架与加载曲线.png')+'模型罩片　｜　加载夹具与位移曲线</div></div>'
pages[1]=pages[1].replace('<footer>',images+'<footer>')
style=""".figures{display:flex;gap:6mm;margin:3mm 0 0;align-items:flex-end}.figures>div{width:50%;font-size:8pt;text-align:center;color:#34515a}.figures img{display:block;object-fit:contain;width:100%;height:47mm;margin-bottom:1mm}@page{size:A4;margin:0}*{box-sizing:border-box}body{margin:0;color:#182e35;font-family:'Noto Sans CJK SC',sans-serif}section{width:210mm;height:296.7mm;padding:13mm 16mm 16mm;position:relative;break-after:page}section:last-child{break-after:auto}.top{font-size:9pt;letter-spacing:.06em;border-bottom:1px solid #1c5b60;padding-bottom:3mm;color:#234950}.top span,footer span{float:right}.section{margin:7mm 0 1mm;color:#147263;font-size:10.5pt;font-weight:700}h1{font-size:23.5pt;line-height:1.35;letter-spacing:-.02em;margin:0 0 2.4mm;color:#132f35}.sub{font-size:10pt;color:#49616a;margin:0 0 5.2mm}p{font-size:10pt;line-height:1.65;margin:2.6mm 0}h2{font-size:14pt;line-height:1.35;color:#125b56;margin:5mm 0 1.5mm}table{border-collapse:collapse;width:100%;margin:4mm 0;font-size:9.5pt;line-height:1.5}th{background:#215851;color:white;text-align:left;font-weight:550}td,th{padding:2.5mm 2.8mm;vertical-align:top;border-bottom:.3mm solid #d3dedb}tr:nth-child(even){background:#f0f5f4}td:first-child{width:23%;font-weight:600;color:#224b4b}a{color:#095d77;text-underline-offset:2px}footer{position:absolute;bottom:8mm;left:16mm;right:16mm;border-top:.25mm solid #98aaa6;color:#58716b;font-size:9pt;padding-top:2mm}footer span{font-weight:700}"""
with tempfile.TemporaryDirectory() as work:
    pagepath=Path(work)/'report.html'
    pagepath.write_text('<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>叶巡双比例工程验证 A1</title><style>'+style+'</style>'+''.join(pages)+'</html>')
    with sync_playwright() as browser_api:
        browser=browser_api.chromium.launch(executable_path="/usr/bin/chromium",headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--no-proxy-server"])
        tab=browser.new_page()
        tab.set_content(pagepath.read_text(),wait_until="domcontentloaded")
        tab.evaluate("document.fonts.ready")
        tab.pdf(path=str(here/"叶巡_双比例验证总报告_A1.pdf"),print_background=True,prefer_css_page_size=True)
        browser.close()
