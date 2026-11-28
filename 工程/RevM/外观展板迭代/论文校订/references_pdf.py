"""Typeset offline bibliographic sheets with clickable source links."""
from pathlib import Path
from html import escape
import json
import subprocess
import tempfile
import shutil

root = Path(__file__).resolve().parent
sources = json.loads((root / '来源.json').read_text())
css = """
@page {size:A4; margin:16mm 18mm}
* {box-sizing:border-box}
body {margin:0;color:#192c2b;font:10.2pt/1.42 'Noto Sans CJK SC',sans-serif}
section {break-after:page} section:last-child {break-after:auto}
h1 {font-size:22pt;margin:3mm 0 0}
.sub {color:#556967;margin:2mm 0 6mm}
header {font:bold 9pt monospace;letter-spacing:1.5px;color:#97532f}
article {border-top:.35mm solid #cabdab;padding:2.8mm 0 2mm;break-inside:avoid}
h2 {font-size:11.3pt;margin:0}
i {font-style:normal;color:#9c4d29;padding-right:2mm}
p {margin:1mm 0} small,a {font-size:8.6pt;color:#415654} a {word-break:break-all}
"""
def article(p):
    tag = escape(p['id'])
    if 'doi' in p:
        name = p['title']
        desc = f"{p['authors']} · {p['journal']} · {p['year']}, {p['volume']}, {p['pages']}"
        url = 'https://doi.org/' + p['doi']
    else:
        name, desc, url = p['code'], p['title'], p['url']
    return (f'<article><h2><i>{tag}</i>{escape(name)}</h2><small>{escape(desc)}</small>'
            f'<p>{escape(p["note"])}</p><a href="{escape(url)}">{escape(url)}</a></article>')
sections = [
    ('清扫、分流与水面作业', '图 1 · 论文提供机理与对照方法，样机设计值来自项目记录。',sources['papers'][:5]),
    ('覆盖、感知与靠站', '图 2 · 公开数据集与实船对接研究用于制定叶巡自己的试验。',sources['papers'][5:]),
    ('工程标准与验证范围', '按发布机构的公开范围说明选取参考标准。逐条符合性及整机认证仍待评估。',sources['standards'])
]
html = '<meta charset="utf-8"><style>'+css+'</style>'
for i,(title,caption,items) in enumerate(sections,1):
    html += (f'<section><header>YEXUN　／　RESEARCH NOTES　　{i} / 3</header><h1>{title}</h1>'
             f'<p class="sub">{caption}</p>'+''.join(map(article,items))+'</section>')
with tempfile.TemporaryDirectory() as tmp:
    src = Path(tmp)/'sources.html'
    src.write_text(html)
    subprocess.run([shutil.which('chromium') or 'google-chrome','--headless','--no-sandbox',
                    '--disable-dev-shm-usage','--disable-gpu','--no-pdf-header-footer',
                    '--user-data-dir='+str(Path(tmp)/'profile'),
                    '--print-to-pdf='+str(root/'研究依据.pdf'),src.as_uri()],check=True)
