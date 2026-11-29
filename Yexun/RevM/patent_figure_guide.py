"""Build the illustrated patent reading guide (A4 landscape).

Requires PyMuPDF, Pillow, fontTools, and Noto Sans/Serif CJK. The first build downloads
the original published PDFs into a local cache. Example:
    python patent_figure_guide.py --cache /tmp/yx-patents
Use --sans/--serif to select installed Simplified Chinese TTF/OTF/TTC fonts on macOS.
"""
import argparse
import hashlib
import io
import re
import tempfile
from pathlib import Path
from urllib.request import urlopen

import fitz
from fontTools import subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
BASE='https://patentimages.storage.googleapis.com/'
# Source rects and masks are fractions of the original, upright PDF page. Target rectangles
# are fractions of the illustration panel. Rotation is Pillow counter-clockwise in degrees.
def detail(page,cut,layout,rotation=0,mask=None):
    return (page,cut,layout,rotation,mask)

issues=[
('刷扫与提升','追踪扭矩如何到达刷盘，再看叶片从哪里转交给输送机构。',[
 dict(no='CN108294692A',year=2018,title='一种智能家用清扫机器人',role='刷盘与滚刷轴系',
      url='76/dd/7e/fd4ac2e60a1bdf/CN108294692A.pdf',
      sha='fc1728f45a5f06990d8e84ba8f4997d43f43dcf0dfbca3591cccd63bc82a2ed9',
      figs=[detail(10,(.21,.069,.79,.451),(.018,.040,.48,.962)),
            detail(10,(.145,.463,.861,.742),(.49,.053,.983,.955))],
      caption='图 2  边刷安装　　　图 3  滚刷安装',pages='原 PDF 第 10 页',
      read='图2中六角联轴器102传扭，螺钉104固定边刷105。图3中联轴器203连接滚刷主轴206，轴承205由轴承座208支承。',
      own='六方轴驱动侧刷，中心螺钉与垫圈防脱。滚刷另设两端支承。',
      test='测湿叶负载下的扭矩、轴承温升和刷盘防松能力。'),
 dict(no='US6195836B1',year=2001,title='Mechanical surface cleaning vehicle for fine particulate removal',role='主刷到提升输送器',
      url='b4/51/e0/607497b0fe1a8e/US6195836.pdf',
      sha='63ae1aaaddc7a97ea0b12239341571e3375e4029615d888664c150d6db53dbcb',
      figs=[detail(2,(.145,.123,.875,.904),(.015,.012,.985,.988),-90)],
      caption='Fig. 1  扫刷、提升机构与料仓',pages='原 PDF 第 2 页',
      read='主刷30将地面杂物送向提升输送器38的下端，输送器上端通往料仓25。沿侧视图可看清两次交接的位置。',
      own='叶巡从刷端、承接段、挡条斜带到仓口逐段检查叶片的支承。',
      test='分别从地面和带入口放叶，记录漏接、回落和入仓。')]),
('吹吸头与检修法兰','一个剖面解释气流怎样掀叶，另一个剖面解释接口怎样松开。',[
 dict(no='US4773121A',year=1988,title='High speed pick-up head',role='贴地吹吸通道',
      url='6c/f1/94/e8650e57d91863/US4773121.pdf',
      sha='c7c55cacd311f06d7a0e61b0eb4913eac8b5134a7ced4dcfd9826909a7b197ca',
      figs=[detail(3,(.546,.150,.932,.868),(.015,.025,.371,.975)),
            detail(4,(.092,.110,.930,.430),(.386,.035,.986,.97))],
      caption='Fig. 3  吹吸底视　　　Fig. 4  工作剖面',pages='原 PDF 第 3、4 页',
      read='Fig. 3 将喷口与吸口分置两侧。Fig. 4 的箭头从右侧喷口出发，沿地面穿过罩内工作区，再进入左侧吸口。',
      own='裸土模式先建立负压，再由气刀掀叶；架高吸口配合沉砂腔。',
      test='改变土壤含水率，对照叶片捕获量、夹砂量和扬尘。'),
 dict(no='CN103861367A',year=2014,title='一种快速更换过滤器',role='摆栓与叉形耳板',
      url='92/ca/31/2d8a40d5a0f72d/CN103861367A.pdf',
      sha='141a3dcd2bc00cbf632efd15b08e0925ba8f8211c06b95cdf5d0524e780718d1',
      figs=[detail(8,(.302,.100,.701,.526),(.025,.015,.975,.985))],
      caption='图 6  活节螺栓压紧叉形盖板',pages='原 PDF 第 8 页',
      read='双支耳5承托销轴6，活节螺栓17绕销轴摆动。蝶形螺母18把叉形盖板3压住。说明书第0028段对应这组零件。',
      own='矩形吸口用两侧摆栓压紧，对接回风管另有滑套接头。',
      test='在检修支撑上验证松程、摆出空间、重复压紧后的漏风量。')]),
('回风快接的锁定与密封','把钢珠、滑套、弹簧和密封圈分开看，逐一判断各自的作用。',[
 dict(no='CN102297302A',year=2011,title='柱塞式气动快换接头',role='钢珠径向锁定',
      url='1c/c3/cb/d46599e91eafbb/CN102297302A.pdf',
      sha='d6738dea3bcc9ec09fc0f2c428cf4717114d1c2448c1b7f39e9bb3830fcf5181',
      figs=[detail(9,(.319,.073,.680,.748),(.015,.012,.983,.590),-90),
            detail(10,(.119,.100,.642,.360),(.016,.602,.496,.989)),
            detail(10,(.645,.100,.879,.316),(.499,.602,.683,.989)),
            detail(10,(.505,.366,.885,.620),(.689,.602,.986,.989))],
      caption='图 1  装配　　　图 2、3  球孔　　　图 5  滑套',pages='原 PDF 第 9、10 页',
      read='钢球5由移动滑套6约束，限位件7限定滑套行程。对照零件图可看出球孔、内肩与退让空间的相对位置。',
      own='把插头环槽、锁球和滑套放在同一剖面，分别核对锁紧与退锁位置。',
      test='在含砂污染后测解锁手力、复位可靠性及轴向拔脱载荷。'),
 dict(no='CN204127539U',year=2015,title='气动快速接头',role='锁套复位与分工密封',
      url='08/0c/8a/807a47855697bc/CN204127539U.pdf',
      sha='85133e05013c8139f8eac96cd29b698eff58cf09736bcc08f7210f02a6d282e7',
      figs=[detail(8,(.092,.454,.877,.815),(.013,.035,.987,.965))],
      caption='图 2  实施例剖面',pages='原 PDF 第 8 页，下图',
      read='插头1、钢珠3、锁套弹簧4与锁套5构成锁紧和复位机构。端面密封圈11与侧面密封圈12分别承担关气和通气时的密封。',
      own='叶巡的回风支路用于低压含尘气流，按实际插头和密封面核对接合。',
      test='测复位、漏风与拆装寿命；试验时记录密封面夹砂情况。')]),
('浮堰截留与筛后排水','从水面追踪一片叶，再追踪与它分开的那股水。',[
 dict(no='US4426286A',year=1984,title='Skimmer',role='浮堰铰点与越堰水层',
      url='61/bf/76/176169500d932b/US4426286.pdf',
      sha='a5b9771d341db96ea393bfe5fc28cf9d5ac9f82c00d25f61e6270ce55a8c5898',
      figs=[detail(3,(.339,.125,.958,.737),(.01,.022,.705,.975),mask=[(.339,.125),(.958,.125),(.958,.737),(.630,.737),(.617,.670),(.617,.510),(.575,.476),(.339,.476)]),
            detail(3,(.625,.743,.955,.930),(.717,.11,.988,.95))],
      caption='Fig. 3  工作水线　　　Fig. 5  枢轴局部',pages='原 PDF 第 3 页',
      read='漂浮物D随表层水越过浮堰F，落入多孔篮33。浮腔36提供浮力；Fig. 5 的销38和耳板39组成转动副。',
      own='叶巡的堰唇随浮子运动，仓内侧筛与底筛留叶排水。',
      test='在空仓、湿叶满仓和有浪时测吃水、入仓与回吐。'),
 dict(no='WO2018102869A1',year=2018,title='Waste collection device',role='堵塞后的通水路径',
      url='a9/d5/04/955021c15346ac/WO2018102869A1.pdf',
      sha='f7740ffe6688daad618daa4ecf8f81437cbfccce49c2bf745f61a511bd7521c2',
      figs=[detail(17,(.143,.214,.803,.867),(.015,.012,.985,.988))],
      caption='Fig. 4  浮筒剖面与旁通槽',pages='原 PDF 第 17 页',
      read='浮筒28的内壁有纵筋38，筋间形成槽39。说明书第038至043段说明滤袋堵塞时的旁通作用。图4省略了滤袋和泵。',
      own='对照叶巡的侧筛和底筛，分别核算两处被湿叶覆盖后的有效通水面积。',
      test='分级增加盖叶比例，测剩余流量、仓内积水和干舷。')])]

def options():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,default=HERE/'机构专利附图选读.pdf')
    p.add_argument('--cache',type=Path,default=Path.home()/'.cache'/'yexun-patent-guide')
    p.add_argument('--sans',type=Path)
    p.add_argument('--serif',type=Path)
    return p.parse_args()

def original(entry,cache):
    path=cache/(entry['no']+'.pdf')
    if not path.exists():
        with urlopen(BASE+entry['url'],timeout=35) as response:
            payload=response.read()
        if hashlib.sha256(payload).hexdigest()!=entry['sha']: raise ValueError(f"Changed original: {entry['no']}")
        with tempfile.NamedTemporaryFile(dir=cache,delete=False) as tmp:
            tmp.write(payload)
        Path(tmp.name).replace(path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=entry['sha']:
        raise ValueError(f'Incorrect PDF: {path}')
    return fitz.open(path)

def choose_font(override,kind):
    if override:return override
    for p in (Path('/usr/share/fonts/opentype/noto')/f'Noto{kind}CJK-Regular.ttc',
              Path('/Library/Fonts')/f'Noto{kind}CJKsc-Regular.otf',
              Path.home()/'Library/Fonts'/f'Noto{kind}CJKsc-Regular.otf'):
        if p.exists():return p
    raise ValueError(f'Install Noto {kind} CJK and pass --{kind.lower()}.')

def subset_font(path,alphabet):
    collection=path.suffix.lower() in ('.ttc','.otc')
    font=TTFont(path,fontNumber=2 if collection else 0)
    opts=subset.Options();opts.retain_gids=True
    sub=subset.Subsetter(opts);sub.populate(text=alphabet);sub.subset(font)
    stream=io.BytesIO();font.save(stream);font.close()
    return stream.getvalue()

def crop_figure(pdf,spec,contrast_gamma):
    num,norm,_,rot,outline=spec
    page=pdf[num-1];w,h=page.rect.width,page.rect.height
    clip=fitz.Rect(norm[0]*w,norm[1]*h,norm[2]*w,norm[3]*h)
    pix=page.get_pixmap(matrix=fitz.Matrix(3.3,3.3),clip=clip,colorspace=fitz.csGRAY,alpha=False)
    im=Image.frombytes('L',(pix.width,pix.height),pix.samples)
    if outline:
        mask=Image.new('L',im.size,0)
        points=[((x*w-clip.x0)*3.3,(y*h-clip.y0)*3.3) for x,y in outline]
        ImageDraw.Draw(mask).polygon(points,fill=255)
        im=Image.composite(im,Image.new('L',im.size,255),mask)
    if contrast_gamma!=1:
        # Only rescale luminance; the line positions and identifiers stay intact.
        im=im.point([round(255*(v/255)**contrast_gamma) for v in range(256)])
    if rot:im=im.rotate(rot,expand=True)
    out=io.BytesIO();im.save(out,format='PNG',optimize=True)
    return out.getvalue()

def box(r,f):
    return fitz.Rect(r.x0+r.width*f[0],r.y0+r.height*f[1],r.x0+r.width*f[2],r.y0+r.height*f[3])

def build(args):
    args.cache.mkdir(parents=True,exist_ok=True);args.output.parent.mkdir(parents=True,exist_ok=True)
    alltext=str(issues)+'点图面打开原文对应页。附图经裁切、转正，浅色线稿适度增深。叶巡机构专利附图选读结构参照本机对应待验证阅读图面可打开原始公开说明书页码从封面起算本机性能以实测为准0123456789 /·—'
    sans=subset_font(choose_font(args.sans,'Sans'),alltext);serif=subset_font(choose_font(args.serif,'Serif'),alltext)
    fonts={'F1':fitz.Font(fontbuffer=sans),'F2':fitz.Font(fontbuffer=serif),
           'hebo':fitz.Font('hebo'),'helv':fitz.Font('helv')}
    ink=(.075,.142,.144);muted=(.252,.338,.331);copper=(.568,.245,.127);rule=(.68,.713,.672);paper=(.969,.963,.931)
    doc=fitz.open()
    def lines(text,width,font,size):
        tokens=re.findall(r'[A-Za-z0-9]+(?:[./-][A-Za-z0-9]+)*\s*|.',text);acc='';out=[]
        for tok in tokens:
            if acc and fonts[font].text_length(acc+tok,fontsize=size)>width:
                out.append(acc.rstrip());acc=tok.lstrip()
            else:acc+=tok
        return out+[acc.rstrip()]
    for nr,(chapter,sub,records) in enumerate(issues,1):
        page=doc.new_page(width=842,height=595)
        page.insert_font(fontname='F1',fontbuffer=sans);page.insert_font(fontname='F2',fontbuffer=serif)
        def txt(x,y,t,size,font='F1',color=ink):
            page.insert_text((x,y),t,fontname=font,fontsize=size,color=color)
        def stroke(x,y,X,Y,color=rule,width=.52):page.draw_line((x,y),(X,Y),color=color,width=width)
        def url(rect,address):page.insert_link({'kind':fitz.LINK_URI,'from':rect,'uri':address})
        page.draw_rect(page.rect,fill=paper,color=None)
        txt(29,32,'叶巡  /  机构专利附图选读',10.0,color=muted)
        txt(29,69,chapter,26,'F2')
        txt(423,62,sub,10.7,color=muted)
        stroke(29,82,813,82,ink,.9)
        for side,record in enumerate(records):
            x=(29,430)[side];w=383
            txt(x,105,record['no'],14,'hebo',copper)
            txt(x+159,104,str(record['year']),10,'helv',muted)
            txt(x,128,record['role'],17,'F2')
            titlefont='helv' if record['title'].isascii() else 'F1'
            title_size=9.5
            for i,l in enumerate(lines(record['title'],w,titlefont,title_size)):
                txt(x,145+i*11,l,title_size,titlefont,muted)
            page_url='https://patents.google.com/patent/'+record['no']+('/zh' if record['no'].startswith('CN') else '/en')
            url(fitz.Rect(x,91,x+w,152),page_url)
            figure=fitz.Rect(x,158,x+w,392)
            page.draw_rect(figure,color=rule,fill=(1,1,1),width=.55)
            with original(record,args.cache) as pdf:
                for spec in record['figs']:
                    dest=box(figure,spec[2])
                    gamma=1.85 if record['no']=='CN102297302A' else 1.0
                    page.insert_image(dest,stream=crop_figure(pdf,spec,gamma),keep_proportion=True)
                    url(dest,BASE+record['url']+'#page='+str(spec[0]))
            txt(x,411,record['caption'],9.3,color=ink)
            txt(x,426,record['pages'],8.5,color=copper)
            url(fitz.Rect(x,414,x+w,430),BASE+record['url']+'#page='+str(record['figs'][0][0]))
            stroke(x,435,x+w,435)
            for j,(label,key) in enumerate([('读图','read'),('本机对应','own'),('待验证','test')]):
                yy=452+37*j;txt(x,yy,label,9.1,color=copper)
                wrapped=lines(record[key],w-49,'F1',9.5)
                if len(wrapped)>2:raise ValueError(f"Too much text in {record['no']}/{key}")
                for k,l in enumerate(wrapped):txt(x+49,yy+k*14,l,9.5)
        stroke(29,557,813,557,rule,.65)
        txt(29,575,'点图面打开原文对应页。附图经裁切、转正，浅色线稿适度增深。',9,color=muted)
        txt(762,576,f'{nr:02d} / 04',11,'hebo',ink)
    doc.set_metadata({'title':'叶巡｜机构专利附图选读','author':'叶巡项目组','subject':'八件公开专利的机构附图与叶巡设计对照'})
    doc.set_toc([[1,t,idx] for idx,(t,_,_) in enumerate(issues,1)])
    with tempfile.NamedTemporaryFile(dir=args.output.parent,suffix='.pdf',delete=False) as tmp:target=Path(tmp.name)
    doc.save(target,garbage=4,deflate=True);doc.close();target.replace(args.output)

if __name__=='__main__':build(options())
