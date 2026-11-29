from pathlib import Path
import json,shutil,subprocess
from PIL import Image,ImageDraw,ImageFont,ImageOps
p=Path(__file__).resolve().parent
exec((p/'boards.py').read_text().split("start()\ntx(39,48")[0])
shutil.copy2(p.parents[1]/'RevE/production/hero.png',p/'before.png')
shutil.copy2(p/'hero.png',dst/'Yexun_RevF_Render.png')
def heading(no,title,sub):
 start();tx(38,54,'叶巡   /   水陆两栖落叶清扫机',19,green,650);tx(1082,54,'设计校核     '+no,17,green,500,'end')
 line(38,79,1082,79);tx(36,155,title,46,dark,750);tx(39,203,sub,19,dim)
heading('01','把浮舱收进车身','轮廓变窄，浮舱仍能逐格打开。下图为两代实际模型的材质渲染。')
for x,n,title,cap in [(38,'before','E 版  /  外挂浮舱','侧浮舱与主机之间有独立过渡罩。'),(573,'hero','F 版  /  内置浮舱','圆角金属外壳连续包住机头和两舷。')]:
 photo(n,x,249,510,305,False,True);tx(x,599,title,25,green,650);tx(x,637,cap,18,dim)
line(38,681,1082,681)
photo('internal',32,730,535,292,True)
photo('service',600,738,455,250,True)
tx(39,1070,'去掉外罩，看内部布局',25,dark,700);tx(602,1070,'打开一侧的检修口',25,dark,700)
lines(39,1115,['左右浮舱中心距 1 868 mm，中央保留输送和抽箱通道。','每只舱的最大外包络为 1 934 × 332 × 598 mm，','前端削斜以顺应车壳。舱壁厚 5 mm，双横隔板分舱。'],17,31)
lines(602,1115,['每侧一片平齐检修盖，下面对应三个带垫圈圆盖。','每格设探头与密封穿线接头。外罩可进水、排水，','浮力由独立水密舱提供。'],17,31)
line(38,1240,1082,1240);tx(38,1291,'装配空间',25,dark,700)
lines(39,1340,['从交付 STEP 回读 528 个命名部件。核对整只浮舱位于外壳造型包络内，检查四轮转向包络、','两侧六个舱盖上方通道、抽箱 1 050 mm 空间和堰板五个角度。220 项指定几何配对均低于','0.15 mm³ 干涉判据。外壳、承力横臂和舱体可分别选择。'],18,32)
foot('1 / 2');save('Notes1')
h=json.loads((p/'stability.json').read_text());f=json.loads((p/'structure.json').read_text())
heading('02','收窄之后，浮稳余量有多大？','横剖面取自 CAD；按完整密封浮舱和淡水静平衡估算。')
photo('section',38,253,625,270)
tx(716,341,'161 mm',49,green,700);tx(719,389,'520 kg 偏载时低侧舱顶干舷',20,dark,650)
lines(719,438,['70 kg 湿载横移 350 mm。','重心高假定为 680 mm。'],17,30)
tx(38,560,'L、R 为浮舱。虚线为 520 kg 无偏载时的水线。',18,dim)
line(38,598,1082,598)
tx(39,651,'总质量与水线',25,dark,700)
headers=['总质量','平浮水线高度¹','平浮舱顶干舷','偏载横倾²','偏载低侧干舷²']
rows=[headers,['400 kg','527 mm','283 mm','—','—'],['460 kg','574 mm','236 mm','—','—'],['520 kg','622 mm','188 mm','1.44°','161 mm'],['575 kg','666 mm','144 mm','1.49°','116 mm']]
for i,row in enumerate(rows):
 y=712+48*i
 if not i:rect(38,y-32,1043,46,dark)
 for x,t in zip([54,240,474,704,891],row):tx(x,y,t,18,'#f9f7eb' if i==0 else dark,600 if i==0 else 450)
 if i:line(38,y+13,1082,y+13)
lines(39,968,['¹ 从路面基准量起。每侧浮舱全浸外形体积约 372 L。以上质量指整机含湿叶和设备的总质量。','² 假设无纵倾；偏载模型沿用同一湿载和位移。较上版窄 154 mm，同工况低侧干舷由 293 mm 减到 161 mm。'],16,28)
line(38,1031,1082,1031);tx(39,1086,'横臂的局部有限元',25,dark,700)
fine=f['gusseted_arm'][-1];med=f['gusseted_arm'][-2]
lines(39,1132,[f'按 575 kg、载荷系数 1.5、四臂均分，单臂端面载荷 {f["design_load_N"]:,.1f} N。端面均布向上力，车架端理想固接。','建模截面 80 × 48 × 5 mm，双腹板厚 6 mm，跨距 322 mm。弹性模量 69 GPa，泊松比 0.33。',f'中、细网格的加权端面位移分别为 {med["end_mm"]:.3f} 和 {fine["end_mm"]:.3f} mm。细网格含 {fine["cells"]:,} 个六面体单元。'],17,31)
line(38,1230,1082,1230);tx(39,1286,'样机上要测什么',25,dark,700)
lines(39,1334,['先称整机空载和湿载质量，逐格检漏；在系留静水池内横移已知砝码，实测两舷干舷、横倾与纵倾。','用相同叶料记录堰唇浸深、湿叶收集量和堵塞后的姿态，再做转弯、横浪和靠站试验。','横臂算例未覆盖焊缝疲劳、单舷冲击或整框扭转。外购件选型、公差和实测结果决定加工放行。'],17,30)
foot('2 / 2');save('Notes2')
subprocess.run(['pdfunite',str(p/'Notes1.pdf'),str(p/'Notes2.pdf'),str(dst/'Yexun_RevF_Engineering.pdf')],check=True)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
F=lambda n:ImageFont.truetype(font,n,index=2)
out=Image.new('RGB',(1700,730),bg);d=ImageDraw.Draw(out)
d.text((42,24),'叶巡  /  浮舱内置后的外观与内部结构',font=F(37),fill=dark)
for x,n,title,cap in [(42,'hero','一体金属外壳','两侧平齐检修盖沿车身纵向布置。'),(873,'internal','卸下外罩','中央是输送带，两侧是各分三格的水密舱。')]:
 im=Image.open(p/(n+'.png')).convert('RGBA')
 if n=='internal':im=im.crop(im.getchannel('A').getbbox())
 im.thumbnail((775,444));out.paste(im,(x+(780-im.width)//2,100+(447-im.height)//2),im)
 d.text((x,565),title,font=F(27),fill=green);d.text((x,620),cap,font=F(23),fill=dark)
out.save(dst/'Yexun_RevF_Inside.jpg',quality=93)
