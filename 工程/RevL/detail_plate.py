from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import subprocess
P=Path(__file__).resolve().parent;D=P.parent/'shared/downloads';C=P/'clean_views'
def font(name):return subprocess.check_output(['fc-match','-f','%{file}',name],text=True)
fonts=[font('Noto Sans CJK SC'),font('Noto Serif CJK SC:style=Bold'),font('DejaVu Sans Mono')]
S=2;im=Image.new('RGB',(1580*S,1110*S),'#f7f1e5');dr=ImageDraw.Draw(im)
def box(x,y,w,h,c):dr.rectangle(tuple(int(q*S) for q in (x,y,x+w,y+h)),fill=c)
def txt(x,y,v,z=17,col='#342b36',family=0):
 dr.text((x*S,y*S),v,font=ImageFont.truetype(fonts[family],z*S),anchor='lt',fill=col)
def photo(n,x,y,w,h):
 a=Image.open(C/(n+'.png')).convert('RGBA');bb=a.getchannel('A').getbbox();a=a.crop(bb)
 a.thumbnail((w*S,h*S),Image.Resampling.LANCZOS)
 im.paste(a,(round((x+w/2)*S-a.width/2),round((y+h/2)*S-a.height/2)),a)
def title(x,y,i,en,zh):
 txt(x,y,i+' / '+en,15,'#ae502d',2);txt(x,y+27,zh,30,'#312332',1)
box(0,0,1580,112,'#322636');box(37,28,5,53,'#ff8a3c')
txt(58,27,'叶巡  /  机电装配细节',43,'#fff6e7',1)
txt(1037,34,'YEXUN   /   COMPONENT STUDIES',22,'#f8c792',2);txt(1038,67,'同一 Blender 总装  ·  局部隔离视图',17,'#eddfd4')
box(35,133,942,505,'#e9e0d3');title(57,154,'01','DOCK ASSEMBLY','岸基抽箱翻转站')
photo('dockhero',65,222,860,374)
txt(60,603,'导向锥定位  /  托架平移 1 050 mm  /  共轴翻转 120°  /  湿叶沥水',17)
box(997,133,548,505,'#eee8db');title(1017,154,'02','GROUND DRIVE','45° 斜辊全向驱动轮')
photo('wheel',1009,216,504,329)
txt(1019,558,'九枚包胶滚子，两侧轮辐圈承受滚子反力。',17)
txt(1019,594,'销轴、轴套和止推垫圈可单独选择查看。',16,'#6e6064')
for x,w in [(35,354),(409,348),(777,368),(1165,380)]:box(x,664,w,384,'#ede6da')
for x,idx,en,zh,n,ww,hh,s1,s2 in [
 (52,'03','TOF HEAD','环形测距头','neck',316,196,'八向侧窗与上视窗分置。','车底独立布置下视测头。'),
 (428,'04','ULTRASOUND','侧向超声卡匣','sonar',310,186,'外侧压盖贴合舷侧壳面。','密封圈、锁紧件、尾线独立。'),
 (798,'05','WIRELESS POWER','感应充电组件','winding',320,195,'发射线圈背面布置磁片。','靠站名义面隙为 19.50 mm。'),
 (1185,'06','TILT DRIVE','翻转减速驱动','gearbox',335,195,'减速器输出端与托架同轴。','抱闸、端盖与接线盒分置。')]:
 title(x,683,idx,en,zh);photo(n,x,765,ww,hh);txt(x,978,s1,16);txt(x,1009,s2,16,'#6e6064')
box(35,1072,1510,1,'#c8b8a8');txt(36,1081,'水陆两栖落叶清扫机',15);txt(1345,1081,'REV L / DESIGN STUDY',14,'#77676b',2)
im.save(D/'Yexun_L_Details.jpg',quality=93,subsampling=0)
