"""Build annotated plates from the immutable M.2 plates with embedded Cycles renders."""
from pathlib import Path
import tempfile
import subprocess
from urllib.parse import quote
from lxml import etree as ET
import fitz

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '展板'
SVG = '{http://www.w3.org/2000/svg}'
LINK = 'https://github.com/7419cj/yexun-amphibious-sweeper/blob/rev-m2-research/' + quote('工程/RevM/外观展板迭代/论文校订/README.md')
PAGES = [
    ('01_岸水与形态', {
        '水陆清扫系统  /  外观设计': '图 1  /  水陆作业与设计参数',
        '导流板调隙，缓解湿叶团堵刷。': '【选型】进料喉口调隙范围。',
        '侧底筛缝排水，整叶留在箱内。': '【选型】筛缝净宽；留叶率待测。',
        '湿叶箱由岸站翻转倾卸。': '【选型】岸站抽箱后翻转。',
        '整叶由滚刷提升，碎叶由侧吸补拾。': '滚刷集叶，侧吸口补拾碎叶。',
        '尾部进料，浮堰随水面起伏。': '尾堰进料，侧底筛缝排水。',
        '外罩线稿来自总装轮廓与表面法线。展板数字沿用项目设计基线。': '机构尺寸取自叶巡总装。P01–P10 为论文，S01–S05 为标准。点此查看来源与试验方法。',
        '18—42':'18–42',
        }, [(47,1007,'湿叶分组试验 [P01–02]'),(441,1007,'鳃耙分流原理 [P03–04]'),(817,1007,'门锁联锁参照 [S05]'),
              (48,1623,'淡水静力【计算】  整机 520 kg，低侧舱顶干舷 188.4 mm；完整舱、零纵倾，参照 [S01]。')]),
    ('02_装配与岸站', {
        '装配 · 感知 · 卸料': '图 2  /  装配、感知与卸料',
        '浸没麦轮': '麦克纳姆轮组',
        'Ø310 mm 包胶滚子独立驱动。': '【选型】轮外径 310 mm，四轮独驱。',
        '48 V 级母线保护分支供电。': '【选型】48 V 级母线，分支保护。',
        '强弱电分槽，功率级贴冷板。': '功率级贴冷板；外壳防护待测 [S02]。',
        '急停与进水信号可撤销驱动许可。': '急停撤销驱动许可，硬线待测 [S03–04]。',
        '光学下缘有遮挡，反光水面需降级。': '反光水面可丢失视差 [P07–08]。',
        '可排水外罩与密封浮舱分层布置。': '外罩排水与浮舱密封采用独立边界。',
        '靠镜侧围护在动作视图中隐去。': '联锁设计 [S05] · 靠镜侧围护在图中隐去。',
        '面隙 19.50 mm':'【计算】线圈面隙 19.50 mm',
        '行程 1 050 mm':'【选型】抽箱行程 1 050 mm',
        '转角 120°':'【选型】翻转角 120°',
        '设计评审用图。浮稳、吊装、水密、湿坡制动与满载卸料的使用边界见工程记录。':'对位与锁紧参照 [P09–10]。面隙取自端位装配；无线充电功率、满箱倾卸与制动均待试验。'
        }, [(675,1190,'【计算】44 条角点射线中，4 条击中车体。'),
             (47,1629,'覆盖规划参照 [P05–06]。本机航迹仅作运动学回放；风流扰动、漏扫面积和近障停车距离待测。')])
]

def add_line(root, x, y, caption):
    label = ET.SubElement(root, SVG + 'text', x=str(x), y=str(y), fill='#355452')
    label.set('font-family', 'Noto Sans CJK SC')
    label.set('font-size', '16')
    label.text = caption

def build():
    book = fitz.open()
    with tempfile.TemporaryDirectory() as tmp:
        for i, (name, edits, annotations) in enumerate(PAGES, 1):
            tree = ET.parse(BASE / (name + '.svg'))
            root = tree.getroot()
            for old, new in edits.items():
                items = [t for t in root.iter(SVG + 'text') if t.text == old]
                if len(items) != 1:
                    raise ValueError(f'{name} / {old}: {len(items)} matches')
                items[0].text = new
            for item in annotations:
                add_line(root, *item)
            svg = HERE / (name + '.svg')
            tree.write(svg, encoding='utf-8', xml_declaration=True)
            out = Path(tmp) / f'{i}.pdf'
            subprocess.run(['inkscape', str(svg), '--export-filename=' + str(out)], check=True)
            with fitz.open(out) as src:
                book.insert_pdf(src)
            page = book[-1]
            page.insert_link({'kind': fitz.LINK_URI, 'from':fitz.Rect(30, page.rect.height-38, page.rect.width-38, page.rect.height-10), 'uri':LINK})
            page.get_pixmap(matrix=fitz.Matrix(1.65,1.65)).save(HERE / f'A3_{i}.jpg', jpg_quality=90)
    book.set_metadata({'title':'叶巡｜研究校订版 · 水陆作业与机电系统'})
    book.save(HERE / 'Yexun_A3_Research.pdf', garbage=4, deflate=True)
    book.close()

if __name__ == '__main__':
    build()
