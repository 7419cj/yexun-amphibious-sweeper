"""Typeset offline bibliographic sheets with clickable source links."""
from pathlib import Path
from html import escape
import json
import fitz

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
    return (f'<article><h2><i>{tag}</i>　{escape(name)}</h2><small>{escape(desc)}</small>'
            f'<p>{escape(p["note"])}</p><a href="{escape(url)}">{escape(url)}</a></article>')
sections = [
    ('清扫、分流与水面作业', '图 1 · 论文提供机理与对照方法，样机设计值来自项目记录。',sources['papers'][:5]),
    ('覆盖、感知与靠站', '图 2 · 公开数据集与实船对接研究用于制定叶巡自己的试验。',sources['papers'][5:]),
    ('工程标准与验证范围', '按发布机构的公开范围说明选取参考标准。逐条符合性及整机认证仍待评估。',sources['standards'])
]
book = fitz.open()
for i, (title, caption, items) in enumerate(sections, 1):
    page = book.new_page(width=595.28, height=841.89)
    header = (f'<div style="color:#9c4d29">YEXUN / RESEARCH NOTES　{i} / 3</div>'
              f'<h1>{title}</h1><p>{caption}</p>')
    page.insert_htmlbox(fitz.Rect(44, 30, 553, 136), header, css=css)
    for j, item in enumerate(items):
        top = 140 + j * 130
        page.draw_line((45, top-4), (550, top-4), color=(.78,.74,.64), width=.7)
        text = article(item).replace('<article>', '<div>').replace('</article>','</div>')
        text = text.replace('</h2><small>', '</h2><div><small>').replace('</small><p>','</small></div><p>')
        area = fitz.Rect(45, top, 550, top+119)
        space, scale = page.insert_htmlbox(area, text, css=css)
        if space < 0 or scale < .85:
            raise ValueError(f'Entry overflow: {item["id"]}')
book.subset_fonts()
book.set_metadata({'title':'叶巡｜十篇研究与五项工程标准'})
book.save(root/'研究依据.pdf', garbage=4, deflate=True)
