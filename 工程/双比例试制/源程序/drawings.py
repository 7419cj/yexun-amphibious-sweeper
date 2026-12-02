"""Generate A3 vector drawings, PDFs, part manifests and editable interface DXFs."""

import csv
from html import escape
import json
import math
from pathlib import Path
import subprocess
import sys

import ezdxf
import fitz

from design import DESIGNS, GITHUB, MODULES, PRIMARY

OUT = Path(sys.argv[1])
GEOMETRY = json.loads((OUT / "geometry.json").read_text())
W, H = 420, 297
INK, MUTED, GRID = "#182c38", "#526676", "#bfced3"
TEAL, PALE = "#176d63", "#e4f1ed"
BLUE, WATER = "#126d92", "#e0f0f7"
RUST, WARM = "#a05225", "#f5e7d7"
RED, ROSE = "#9b302c", "#fae9e5"
GRAY = "#e9eef0"
WHITE = "#ffffff"
FONT = "Noto Sans CJK SC"


class Sheet:
    def __init__(self, code, title, subject, description):
        self.code = code
        self.parts = ['<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
                      'width="420mm" height="297mm" viewBox="0 0 420 297">']
        self.rect(0, 0, W, H, WHITE)
        self.rect(10, 10, W - 20, H - 20, "none", GRID, .28)
        self.rect(10, 10, W - 20, 22, INK)
        self.t(17, 24, title, 7.0, WHITE, True)
        self.t(402, 23, code, 5.2, WHITE, True, "end")
        self.t(17, 40, description, 3.2, MUTED)
        self.line(10, 273, 410, 273, GRID)
        self.t(17, 282, "叶巡  /  RevM 水平换仓基线", 3.6, INK, True)
        self.t(143, 282, subject + "  ·  单位 mm  ·  按标注尺寸", 3.1, MUTED)
        self.t(402, 282, "试制评审 A0  ·  实物试验后定版", 3.1, RUST, True, "end")

    def t(self, x, y, text, size=3.4, color=INK, bold=False, anchor="start"):
        self.parts.append(f'<text x="{x:.3f}" y="{y:.3f}" font-family="{FONT}" font-size="{size}" '
                          f'fill="{color}" text-anchor="{anchor}" font-weight="{700 if bold else 400}">'
                          f'{escape(str(text))}</text>')

    def lines(self, x, y, lines, size=3.2, gap=5.4, color=MUTED):
        for i, text in enumerate(lines):
            self.t(x, y + i * gap, text, size, color)

    def rect(self, x, y, w, h, fill="none", stroke="none", width=.32, radius=0, dash=""):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
                          f'stroke-dasharray="{dash}"/>')

    def line(self, x, y, x2, y2, color=INK, width=.32, dash=""):
        self.parts.append(f'<line x1="{x:.3f}" y1="{y:.3f}" x2="{x2:.3f}" y2="{y2:.3f}" stroke="{color}" '
                          f'stroke-width="{width}" stroke-dasharray="{dash}"/>')

    def poly(self, points, fill="none", color=INK, width=.35, close=True, dash=""):
        pts = " ".join(f"{x:.4f},{y:.4f}" for x, y in points)
        element = "polygon" if close else "polyline"
        self.parts.append(f'<{element} points="{pts}" fill="{fill}" stroke="{color}" '
                          f'stroke-width="{width}" stroke-dasharray="{dash}" stroke-linejoin="round"/>')

    def ellipse(self, x, y, rx, ry, fill="none", stroke=INK, dash=""):
        self.parts.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{fill}" '
                          f'stroke="{stroke}" stroke-width=".36" stroke-dasharray="{dash}"/>')

    def arrow(self, a, b, color=INK, width=.48):
        self.line(*a, *b, color, width)
        angle = math.atan2(b[1] - a[1], b[0] - a[0])
        wings = [(b[0] - 2.0 * math.cos(angle + v), b[1] - 2.0 * math.sin(angle + v))
                 for v in (0.45, -0.45)]
        self.poly([b, *wings], color, color, .1)

    def d_h(self, a, b, y, value, witness=None):
        if witness is not None:
            for x in (a, b):
                self.line(x, y - 1.3, x, witness, MUTED, .2)
        self.arrow((b, y), (a, y), MUTED, .23)
        self.arrow((a, y), (b, y), MUTED, .23)
        self.t((a + b) / 2, y - 1.3, value, 3.1, INK, False, "middle")

    def d_v(self, x, a, b, value, witness=None):
        if witness is not None:
            for y in (a, b):
                self.line(x - 1.3, y, witness, y, MUTED, .2)
        self.arrow((x, b), (x, a), MUTED, .23)
        self.arrow((x, a), (x, b), MUTED, .23)
        self.t(x + 2, (a + b) / 2 + 1, value, 3.1)

    def box(self, x, y, w, h, heading, lines=(), color=TEAL, fill=PALE):
        self.rect(x, y, w, h, fill, color, .28, 1.3)
        self.t(x + 3.3, y + 6, heading, 3.6, color, True)
        self.lines(x + 3.3, y + 11.1, lines, 3.0, 4.6)

    def head(self, x, y, title, w=None):
        self.t(x, y, title, 4.35, TEAL, True)
        if w is not None:
            self.line(x, y + 2, x + w, y + 2, GRID, .30)

    def tag(self, x, y, text, color=TEAL):
        self.rect(x - 1.3, y - 4, 12.8, 5.5, WHITE, color, .3, 1)
        self.t(x + 5.1, y, text, 2.7, color, True, "middle")

    def write(self, directory):
        target = directory / (self.code + ".svg")
        target.write_text("\n".join(self.parts + ["</svg>"]))
        return target


def label_n(d, *ns):
    return " × ".join(f"{n:g}" for n in d.inherited(*ns))


def text_size(vs):
    return " × ".join(f"{v:g}" for v in vs)


def project(d, o, scale):
    return lambda p: (o[0] + p[0] * scale / d.scale, o[1] - p[1] * scale / d.scale)


def plotted(sheet, geom, key, view, transform, fill, color=INK, dashed=False):
    for detail in geom.get(key, []):
        xy = detail[view]
        if len(xy) > 2:
            sheet.poly([transform(p) for p in xy], fill, color, .38, dash="1.8,1.2" if dashed else "")


def box_view(sheet, lo, hi, axes, f, fill, stroke=INK, dashed=False):
    a, b = axes
    sheet.poly([f((x, y)) for x, y in ((lo[a], lo[b]), (hi[a], lo[b]), (hi[a], hi[b]), (lo[a], hi[b]))],
               fill, stroke, dash="2,1" if dashed else "")


def mirrored(lo, hi):
    return (lo[0], -hi[1], lo[2]), (hi[0], -lo[1], hi[2])


def assembly(d, code, data):
    g = data["正投影视图"]
    a = data["尺寸和逻辑"]
    p = Sheet(code + "00", "整车总装与模块索引", d.label + " 整车",
              "保留陆上硬地刷扫、裸土吹吸、水面迎叶与靠岸换仓四条任务链。")
    p.head(18, 51, "俯视布置", 190)
    t = project(d, (109, 113), .044)
    plotted(p, g, "M01 外壳", "top", t, GRAY, MUTED)
    for name, fill, color in (("M02 独立浮舱", PALE, TEAL), ("M02 车架", WHITE, INK),
                              ("M03 四轮驱动", GRAY, INK), ("M04 清扫与输送", WARM, RUST),
                              ("M05 吹吸头", WATER, BLUE), ("M06 浮堰与推进", WATER, BLUE)):
        plotted(p, g, name, "top", t, fill, color)
    box_view(p, *d.battery, (0, 1), t, ROSE, RED)
    box_view(p, *d.air_box, (0, 1), t, WARM, RUST)
    box_view(p, *mirrored(*d.air_box), (0, 1), t, WARM, RUST)
    plotted(p, g, "M08 电控", "top", t, PALE, TEAL)
    p.line(*t((-1300 * d.scale, 0)), *t((1150 * d.scale, 0)), MUTED, .28, "2,1")
    for x, y, code_tag in [(-830, 685, "M06"), (-500, 750, "M02"), (630, 620, "M03"), (-490, 72, "M04"),
                            (-250, -92, "M07"), (390, 30, "M06"), (7, 460, "M08"), (193, 1240, "M09")]:
        p.tag(*t((x * d.scale, y * d.scale)), code_tag)
    p.arrow((52, 176), (36, 176), TEAL)
    p.t(56, 177, "车头 −X / 陆地前进", 3.1, TEAL)
    p.arrow((185, 176), (200, 176), BLUE)
    p.t(182, 177, "尾堰 +X / 水面迎叶", 3.1, BLUE, False, "end")
    p.head(18, 190, "侧视布置", 190)
    e = project(d, (110, 254), .037)
    for name, fill, color in (("M01 外壳", GRAY, MUTED), ("M03 四轮驱动", GRAY, INK),
                              ("M04 清扫与输送", WARM, RUST), ("M06 浮堰与推进", WATER, BLUE),
                              ("M12 感知", PALE, TEAL)):
        plotted(p, g, name, "side", e, fill, color)
    box_view(p, *d.battery, (0, 2), e, ROSE, RED)
    box_view(p, *d.air_box, (0, 2), e, "none", RUST)
    y = e((0, d.waterline))[1]
    p.line(30, y, 194, y, BLUE, .35, "3,1")
    p.t(149, y - 1.5, f"名义水线 Z{d.waterline:g}", 2.9, BLUE)
    p.line(30, 254, 196, 254, INK, .4)
    p.t(178, 259, "Z0 路面", 2.9, MUTED)
    p.d_h(e((-282 * d.scale, 0))[0], e((664 * d.scale, 0))[0], 265, label_n(d, 946), 254)
    p.head(223, 51, "模块索引", 175)
    for i, (tag, name, _, removal) in enumerate(MODULES):
        y = 62 + i * 10.6
        p.rect(223, y - 5.6, 175, 8.7, PALE if i % 2 == 0 else GRAY)
        p.t(226, y, tag, 3.23, TEAL, True)
        p.t(245, y, name, 3.4, INK, True)
        p.t(306, y, removal, 2.85, MUTED)
    p.head(223, 193, "正视基准与外廓", 175)
    f = project(d, (257, 253), .024)
    plotted(p, g, "M01 外壳", "front", f, GRAY, MUTED)
    plotted(p, g, "M03 四轮驱动", "front", f, INK, INK)
    plotted(p, g, "M12 感知", "front", f, PALE, TEAL)
    p.line(225, 253, 291, 253, INK)
    p.d_h(f((-545 * d.scale, 0))[0], f((545 * d.scale, 0))[0], 262, label_n(d, 1090), 253)
    p.lines(300, 208, [
        "原车长 × 宽 × 高 " + text_size(d.nominal),
        f"加装气囊盒后收拢宽 {a['气囊盒收拢宽_mm']:g}",
        f"气囊展开静态宽 {a['气囊展开静态最大宽_mm']:g}",
        "X 向车尾，Y 向左舷，Z 向上。",
        "正投影为分组包络，实际曲面见装配文件。",
    ], 3.1, 7)
    return p


def skin(d, code, data):
    rows = data["打印件"]
    full = d.scale == 1
    p = Sheet(code + "01", "M01 外罩打印分块与可拆接缝", d.label + " 外罩",
              "外罩覆盖并排水，独立浮舱和电气盒提供各自密封边界。")
    p.head(18, 52, "面板编号与装配基准", 193)
    if full:
        xx = (-1215, -711, -249, 206, 670, 970)
        yy = (-1130, -567, 0, 567, 1130)
    else:
        xx = (-121.5, -43, 67, 97)
        yy = (-113, 0, 113)
    factor = .073 / d.scale
    f = lambda x, y: (19 + (x - xx[0]) * factor, 62 + (yy[-1] - y) * factor * .62)
    for i in range(len(xx) - 1):
        for j in range(len(yy) - 1):
            x, y = f(xx[i], yy[j + 1])
            x2, y2 = f(xx[i + 1], yy[j])
            p.rect(x, y, x2 - x, y2 - y, PALE if (i + j) % 2 == 0 else GRAY, GRID)
            label = f"F01-{i + 1}{j + 1}#" if full else f"M01-{i + 1}{'L' if j else 'R'}"
            p.t((x + x2) / 2, (y + y2) / 2 + 1, label, 3.0, TEAL, True, "middle")
    for x in xx:
        ox, oy = f(x, yy[0])
        p.t(ox, oy + 5.3, f"{x:g}", 2.8, MUTED, False, "middle")
    p.lines(18, 177 if full else 177,
            ["X / Y 原点见总装，格线为分块索引。", "整机版末位 1 对应下层，2 对应上层。" if full else "模型版每段左右各一片，中央留装配缝。",
             "STL 各件以自身最小坐标为原点；装配还原见部件表。"], 3.15, 5.4)
    p.head(18, 201, "接缝剖面 B—B  /  按标注", 193)
    p.rect(20, 220, 57, 5, PALE, TEAL)
    p.rect(82, 220, 57, 5, PALE, TEAL)
    p.rect(51, 226, 58, 4.5, WARM, RUST)
    for x in (62, 99):
        p.rect(x - 1.2, 215, 2.4, 18, GRAY, INK)
        p.rect(x - 3.5, 214, 7, 2.3, GRAY, INK)
        p.rect(x - 2.9, 229, 5.8, 2.8, GRAY, INK)
    p.d_h(77, 82, 211, f"{d.shell_gap:g}", 220)
    p.d_h(62, 77, 239, f"≥{d.seam_margin:g}", 230)
    p.lines(143, 222, (["M4 防松螺接 / Ø4.5 配作", "可拆背衬条 48 × 4", "靠模试装后配钻"] if full else
                        ["M2 防松螺接 / Ø2.2 配作", "可拆背衬条 8.4 × 1.5", "选择性缩孔后配钻"]), 3.05, 5.2)
    p.lines(18, 254, ["外罩的湿夹层向下排水。避让排水孔、探头窗口和原检修盖。",
                       "先做带螺孔、接缝和热循环的试片，再决定打印工艺和加固。"], 3.1, 5.4)
    p.head(223, 52, "打印件包络与装配表", 175)
    if full:
        p.lines(223, 63, [
            f"{len(rows)} 件，由现有三段闭合外罩切分。独立连通块另编号。",
            f"保护性原形参考厚度 2.2。紧固孔、局部筋与拼接适配件在试片后配作。",
            f"上机包络限 {text_size(d.print_box)}；按机台平台边界另留余量。",
            "整机打印用耐候工艺试片。接缝在固定框座上找正，外罩件不受牵引载荷。",
        ], 3.0, 5.4)
        p.t(223, 93, "零件 / 轴向外接边长", 3.25, TEAL, True)
        for i, row in enumerate(rows):
            col, rr = divmod(i, 20)
            x, y = 223 + col * 88, 101 + 7.2 * rr
            p.t(x, y, row["part"], 3.04, TEAL, True)
            p.t(x + 25, y, text_size([round(v, 1) for v in row["size_mm"]]), 2.78)
    else:
        p.lines(223, 64, [
            "六块轻壁上罩为单独建模，保留主外形与基本检修分区。",
            "名义壁厚 1.2，弧面采用连续厚壁。留导线窗和散热口位置。",
            "建议选择轻量化外罩，浸水侧独立浮舱另做漏水试验。",
        ], 3.13, 6.1)
        for i, row in enumerate(rows):
            y = 101 + 12.3 * i
            p.rect(223, y - 6.1, 174, 9.5, PALE if i % 2 == 0 else GRAY)
            p.t(226, y, row["part"], 3.3, TEAL, True)
            p.t(253, y, text_size([round(v, 2) for v in row["size_mm"]]), 3.0)
    p.lines(223, 258, ["STL 导入切片软件时选择 mm；原大段拼缝沿用 1.6。" if full else "STL 导入切片软件时选择 mm。",
                        "尺寸表同时列出拼装偏移，SVG 可单独编辑。"], 3.1, 5.3)
    return p


def frame(d, code, data):
    g = data["正投影视图"]
    p = Sheet(code + "02", "M02 车架和六格独立浮舱", d.label + " 结构",
              "轮端、气囊和电池的力通过支座传入车架。可拆外罩覆盖各维修区。")
    p.head(18, 53, "车架俯视  /  浮舱布置", 186)
    f = project(d, (111, 125), .056)
    for n, fill, c in (("M02 独立浮舱", PALE, TEAL), ("M02 车架", GRAY, INK), ("M03 四轮驱动", GRAY, INK)):
        plotted(p, g, n, "top", f, fill, c)
    scale = d.scale
    for sign in (-1, 1):
        for x in (-390, 310):
            a, b = f((x * scale, sign * 768 * scale)), f((x * scale, sign * 1100 * scale))
            p.line(*a, *b, BLUE, .55, "2,1")
        for i, x in enumerate((-690, -40, 610), 1):
            a, b = f((x * scale, sign * 930 * scale))
            p.t(a, b + 1, f"{'L' if sign > 0 else 'R'}{i}", 3.2, TEAL, True, "middle")
    p.line(33, 125, 186, 125, MUTED, .3, "3,1")
    p.t(32, 122, "Y0", 3.1, MUTED)
    p.d_h(f((-870 * scale, 0))[0], f((234 * scale, 0))[0], 199, label_n(d, 1104))
    p.d_v(191, f((0, 332 * scale))[1], f((0, -332 * scale))[1], label_n(d, 664))
    p.lines(18, 218, [
        f"轮心 X = {label_n(d, -282, 664)}，Z = {label_n(d, 155)}。",
        f"左右浮舱名义范围 |Y| {label_n(d, 768, 1100)}；隔板 X = {label_n(d, -390, 310)}。",
        "Z0 为车轮与地面接触基准。三维包络以 RevM 坐标导出。",
    ], 3.3, 6)
    p.head(220, 53, "横向承载路径与独立密封", 179)
    for y in (76, 112):
        p.rect(227, y, 163, 9, GRAY, INK)
    for x in (247, 349):
        p.rect(x, 70, 21, 59, WARM, RUST)
        p.rect(x - 4, 86, 29, 15, PALE, TEAL)
    p.arrow((300, 75), (300, 111), RUST)
    p.arrow((238, 121), (264, 121), TEAL)
    p.arrow((377, 121), (352, 121), TEAL)
    p.t(308, 96, "载荷转入主架", 3.0, RUST)
    p.lines(229, 141, [
        "全尺寸候选 6082-T6 主架、5083-H111 浮舱。",
        "横臂 80 × 48 × 5、净跨 322，沿用全尺寸候选。" if scale == 1 else
        "模型主梁可用轻质型材或碳管＋端座；随轮端采购实配。",
        "吊点、车架横臂和气囊支座需分别复核载荷。",
        "一舷三格，各格单独检漏，探水头从高位检修。",
    ], 3.1, 6.1)
    p.box(223, 174, 174, 46, "试制边界", [
        "气囊盒用跨肩支座接既有车架横臂，不穿浮舱壁。",
        "1:1 起吊、坡道和偏载沿用实称和载荷试验要求。" if scale == 1 else
        "1:10 薄壁浮舱与整车称重，按实际水线调整重心和装载。",
        "轮端止口和舱体定位面可分别拆换；紧固以定版件为准。",
    ], RUST, WARM)
    p.lines(223, 237, [
        f"名义水线 Z = {d.waterline:g}。记录空载、湿载和偏载水线。",
        "六格浮舱配合质量矩及单格故障试验共同判定。",
    ], 3.2, 6.5)
    return p


def mechanics(d, code, data):
    p = Sheet(code + "03", "M03–M06 轮端、刷吸与水面收集", d.label + " 机械",
              "三种清扫模式沿用各自入叶路径。维护时按模块隔离并更换易损件。")
    p.head(18, 52, "硬地  /  侧刷 → 主刷 → 低筋斜带 → 集叶仓", 186)
    p.rect(26, 130, 163, 5, GRAY, MUTED)
    p.ellipse(51, 113, 13, 13, WARM, RUST)
    p.ellipse(142, 75, 6, 6, WARM, RUST)
    p.poly([(54, 119), (145, 80), (140, 70), (55, 105)], NONE, RUST, .65)
    p.arrow((67, 102), (131, 76), RUST)
    p.poly([(144, 80), (184, 80), (181, 124), (151, 124)], WATER, BLUE)
    p.t(27, 150, "主刷基准 Ø" + label_n(d, 190, 730), 3.15)
    p.t(27, 157, f"中心 X {label_n(d, -700)} / Z {label_n(d, 138)}", 3.0, MUTED)
    p.t(27, 164, "侧刷快换，保留滚刷与输送同步校核。", 3.0, MUTED)
    p.t(27, 171, "原低筋 6.5，缩尺试验可换 1–2 mm 柔性凸条。" if d.scale < 1 else
        "浅筋 6.5。对刷体压入量、带跑偏和剥料口逐段检查。", 3.0, MUTED)
    p.head(223, 52, "裸土  /  罩内吹松与负压回收", 173)
    p.rect(230, 131, 158, 4, WARM, RUST)
    p.poly([(242, 113), (250, 91), (294, 83), (303, 67), (330, 67), (325, 88),
            (297, 108), (265, 116)], WATER, BLUE)
    p.arrow((250, 108), (269, 116), RUST)
    p.arrow((270, 120), (313, 81), BLUE)
    p.rect(279, 110, 39, 7, WARM, RUST)
    p.t(323, 116, "沉砂盒", 3.0, RUST)
    p.lines(230, 150, [
        "先建负压，再开罩内气刀。吸头快拆前托住并泄压。",
        "沉砂盒与滤筛各自抽出，用相同投叶量比较纯吸与吹吸。",
        "模型可选共用小风机加分流阀，气刀与吸口独立可换。" if d.scale < 1 else
        "主吸路、气刀支路与湿舱各自独立，记录压差和阀位。",
    ], 3.0, 6.2)
    p.head(18, 188, "水面  /  双推进、浮堰、脱水仓", 186)
    p.line(24, 211, 194, 211, BLUE, .4, "3,1")
    p.poly([(38, 211), (57, 223), (70, 215), (76, 231), (131, 231), (141, 203)], "none", BLUE, .7, False)
    p.arrow((24, 206), (52, 210), TEAL)
    p.arrow((87, 228), (87, 242), BLUE)
    p.arrow((112, 228), (112, 242), BLUE)
    p.t(25, 202, "尾向迎叶", 3.1, TEAL)
    p.lines(22, 251, [f"仓口名义宽 {label_n(d, 792)}。底筛与侧筛可拆换。",
                        "双推进分别拆检。实测护网流量、收叶率和堵后恢复。"], 3.05, 6.2)
    p.head(223, 188, "四轮  /  轮径、位置及可换盒", 173)
    p.ellipse(243, 220, 13.5, 13.5, GRAY, INK)
    p.ellipse(243, 220, 6, 6, WHITE, INK)
    p.rect(256.5, 216.5, 29, 7, GRAY, INK)
    p.rect(285.5, 210, 16, 20, WARM, RUST)
    p.arrow((265, 234), (241, 234), TEAL)
    p.lines(309, 207, [
        "麦轮 Ø" + label_n(d, 310),
        "轴距 " + label_n(d, 946),
        "轮距 " + label_n(d, 1090),
        "止口＋单独电插头",
    ], 3.0, 6)
    p.lines(229, 251, ["模型可用微型齿轮电机，验旋向和横移。", "1:1 另测湿坡驻车、轴端密封与滚子积沙。"], 3.05, 6.2)
    return p


NONE = "none"


def electrical(d, code, data):
    p = Sheet(code + "04", "M08 / M12 供配电、信号与走线", d.label + " 电气",
              "线束按电源、信号、气管分开。端口编号在两种比例上保持一致。")
    full = d.scale == 1
    p.head(18, 51, "电气单线图  /  连接定义按本表", 381)
    nodes = [
        (19, 51, "电池 A01", ("48.1 V / 60 Ah" if full else "受保护 2S 候选", "电池管理＋检修断开")),
        (79, 57, "总保护与开断", ("熔断、预充、K1" if full else "熔断、断开开关", "端口电压和回读")),
        (145, 57, "PDU / 母线", ("牵引、清扫、推进", "逐支路保护")),
        (211, 57, "逻辑供电", ("隔离 DC/DC＋主机" if full else "低压 DC/DC＋MCU", "安全控制器单独供电")),
        (277, 58, "安全输入", ("急停 / 进水 / 盖锁", "看门狗 / 驱动使能")),
        (345, 53, "充电回路", ("隔离发射 → 接收", "独立熔断入电池")),
    ]
    for i, (x, w, name, note) in enumerate(nodes):
        p.box(x, 60, w, 23, name, note)
        if i < 4:
            p.arrow((x + w, 71.5), (nodes[i + 1][0] - 1, 71.5), RED if i < 3 else BLUE)
    p.poly([(371.5, 83), (371.5, 91), (44.5, 91), (44.5, 83)], "none", BLUE, .5, False)
    p.lines(19, 101, [
        "牵引、刷/带/风机、双推进和气泵分别支路熔断。功率线与信号线交叉处采用正交布置。",
        "独立安全回路直接撤销危险动作，软件仅发许可请求。电气针脚、熔断、线径与端接按实购件复核。",
    ], 3.15, 5.4)
    p.head(18, 122, "俯视线槽与穿舱端口", 184)
    f = project(d, (110, 190), .049)
    g = data["正投影视图"]
    for n, fill, c in (("M01 外壳", GRAY, MUTED), ("M02 独立浮舱", PALE, TEAL),
                       ("M02 车架", WHITE, INK), ("M08 电控", WARM, RUST)):
        plotted(p, g, n, "top", f, fill, c)
    box_view(p, *d.battery, (0, 1), f, ROSE, RED)
    for key, path in PRIMARY["electrical"].items():
        if key == "power_shell":
            continue
        color = RED if key == "battery_loom" or key == "power_trunk" else BLUE
        xy = [f(tuple(n * d.scale for n in v[:2])) for v in path]
        p.poly(xy, "none", color, .74, False)
        for x, y in (xy[0], xy[-1]):
            p.ellipse(x, y, .9, .9, WHITE, color)
    p.tag(*f((-160 * d.scale, 300 * d.scale)), "J01", RED)
    p.tag(*f((350 * d.scale, 500 * d.scale)), "J02", RED)
    p.tag(*f((540 * d.scale, -530 * d.scale)), "J03", BLUE)
    p.tag(*f((865 * d.scale, -660 * d.scale)), "J06", BLUE)
    p.t(20, 251, "红 = 电源干线。蓝 = 控制及充电信号。走线详细高程见 CSV。", 2.9, MUTED)
    p.t(20, 258, "湿舱穿线以密封板和滴水弯终止。就近夹持，拆模块前拔除插头。", 2.9, MUTED)
    p.head(218, 122, "连接编号与拆换边界", 181)
    entries = [
        ("J01", "电池 ↔ PDU", "独立功率与 BMS，防误插并可断开"),
        ("J02", "PDU ↔ 各负载", "四轮、两推进、清扫各有编号与回读"),
        ("J03", "控制/安全", "急停独立回路，CAN／信号分槽" if full else "急停独立回路，小型有锁信号插头"),
        ("J04", "气囊盒 L / R", "泵阀电源、压力与收拢状态"),
        ("J05", "水密穿舱", "湿端防渗，干端可检修与锚固"),
        ("J06", "充电接收 / BMS", "接收盒线束独立，留服务弯"),
        ("J07", "岸站夹持与移台", "限位、抱爪、车锁、维护盖"),
    ]
    for i, (ident, name, content) in enumerate(entries):
        y = 134 + 14 * i
        p.rect(218, y - 6.0, 181, 10.6, PALE if i % 2 == 0 else GRAY)
        p.t(221, y, ident, 3.35, TEAL, True)
        p.t(239, y, name, 3.25, INK, True)
        p.t(286, y, content, 3.0, MUTED)
    p.lines(218, 248, [
        "全尺寸按供应商给出的线径、热等级与弯曲半径复核。" if full else
        "模型板可集成多路小驱动，但保留硬件停机和分段插接。",
        "图示走线用于布置。振动、最小弯曲半径与湿区绝缘待实装。",
    ], 3.05, 5.4)
    return p


def battery(d, code, data):
    lo, hi = d.battery
    full = d.scale == 1
    p = Sheet(code + "05", "M07 电池存放、密封托盘与拆换", d.label + " 电池",
              "电池在车内低位独立存放。下方服务托盘承托后，整盒与车架分离。")
    p.head(18, 52, "俯视定位  /  A01 托盘总成", 183)
    a = project(d, (135, 117), .19)
    box_view(p, lo, hi, (0, 1), a, GRAY, INK)
    low, high = ((-421, -198, 138), (51, 198, 250)) if full else ((-40.5, -17, 13.5), (3.5, 17, 25.5))
    box_view(p, low, high, (0, 1), a, WARM, RUST)
    p.t(96, 117, "电池包 / 软垫限位", 3.4, RUST, True)
    p.d_h(a(lo[:2])[0], a(hi[:2])[0], 66, f"{hi[0] - lo[0]:g}", a((0, hi[1]))[1])
    p.d_v(176, a((0, hi[1]))[1], a((0, lo[1]))[1], f"{hi[1] - lo[1]:g}", a(hi[:2])[0])
    hxy = a((0, hi[1]))
    for v in (-146, -114):
        x, y = a((v * d.scale, hi[1]))
        p.ellipse(x, y, 1.5, 1.5, WHITE, BLUE)
        p.arrow((x, y - 2), (x, y - 8), BLUE)
    p.t(126, hxy[1] - 3, "J01 / BMS", 2.8, BLUE)
    p.lines(18, 177, [
        f"安装外包络 X {lo[0]:g} 至 {hi[0]:g} / Y {lo[1]:g} 至 {hi[1]:g}。",
        f"Z {lo[2]:g} 至 {hi[2]:g}。电池本体候选空间 {text_size([hi - lo for hi, lo in zip(high, low)])}。",
        "设软垫与绝缘履带式压条位置，实配防移位、端子护罩和提取空间。",
    ], 3.2, 6.2)
    p.head(18, 209, "换电顺序", 183)
    p.lines(18, 220, [
        "01 断开充电与电池服务开关，核实残压，释放带键插头。",
        "02 车架用检修举升支座固定，托盘承托电池盒。",
        "03 先卸两侧托脚，再垂直降下并抽出维修车。" if full else
        "03 卸托盘固定件后向下取盒。模型维修用桌面支架。",
        "04 装回进行锁止、密封、电气与 BMS 回读。",
    ], 3.2, 6.2)
    p.head(219, 52, "横剖与取出路径", 180)
    p.rect(232, 79, 26, 21, GRAY, INK)
    p.rect(364, 79, 26, 21, GRAY, INK)
    p.rect(249, 98, 21, 8, WARM, RUST)
    p.rect(352, 98, 21, 8, WARM, RUST)
    p.rect(266, 88, 90, 39, PALE, TEAL)
    p.rect(271, 97, 80, 24, WARM, RUST)
    p.line(267, 92, 355, 92, RED, .6)
    p.rect(260, 129, 103, 7, GRAY, INK)
    p.arrow((311, 139), (311, 177), TEAL, .7)
    p.rect(267, 177, 89, 32, "none", TEAL, .38, 0, "2,1")
    p.t(288, 158, "−Z 拆出", 3.3, TEAL, True, "middle")
    p.t(316, 143, f"设计扫掠 {260 if full else 26:g}", 3.2, MUTED)
    p.t(222, 119, "可拆托脚", 3.05, RUST)
    p.arrow((241, 117), (254, 104), RUST)
    issues = data.get("RevM 电池外包络下移的相交零件与下移区间_mm", {})
    p.box(222, 219, 177, 37, "装配几何核对", [
        f"按 2 mm 步长核对原装下移。发现 {len(issues)} 个托脚占据路径。" if full else
        "微型托盘按 50 × 45 × 16 布置，实际电芯尺寸和托脚需试配。",
        "必须先拆左右托脚；断开电源线并固定线尾。" if full else
        "接地时无足够下移空间，起吊前使轮驱和充电均失能。",
        "承载、锁紧和密封要求留给带重载样件实测。",
    ], RUST, WARM)
    return p


def pneumatics(d, code, data):
    a = data["尺寸和逻辑"]
    p = Sheet(code + "06", "M09 双舷可换气囊和充放气", d.label + " 气动",
              "气囊是辅助浮力模块。两侧气路互不连通，维持独立浮舱和原进水报警。")
    p.head(18, 53, "左舷横剖  /  右舷镜像", 189)
    p.rect(22, 78, 34, 104, GRAY, INK)
    p.rect(27, 92, 25, 83, PALE, TEAL)
    p.t(24, 187, "独立浮舱", 3.2, TEAL)
    p.poly([(43, 79), (43, 68), (109, 68), (109, 87)], "none", INK, 2.0, False)
    p.rect(93, 86, 48, 21, WARM, RUST)
    p.t(96, 97, "可换折叠盒", 3.3, RUST, True)
    p.d_h(93, 141, 78, label_n(d, 120), 86)
    p.ellipse(144, 153, 32, 39, WARM, RUST, "2,1")
    p.line(23, 148, 193, 148, BLUE, .43, "3,1")
    p.t(168, 144, "名义水线", 3.15, BLUE)
    p.arrow((128, 107), (141, 122), RUST)
    p.t(98, 200, "展开包络", 3.1, RUST)
    p.d_h(112, 176, 211, label_n(d, 240), 192)
    p.lines(18, 229, [
        f"支座 X = {label_n(d, -390, 550)}。落脚在已知承载结构上。",
        "泵、阀和囊体从外侧成盒拆换；服务孔与浮舱隔开。",
        f"展开长 × 宽 × 高 {label_n(d, 780, 240, 240)}。允许岸站动作前须回读已收拢。",
        f"展开至原车宽名义单边余量 {a['展开时气囊至原车身名义边界_mm']:g}，动态扫掠待试。",
    ], 3.1, 6.2)
    p.head(221, 53, "单舷气路  /  L、R 各一套", 179)
    boxes = [(224, 38, "高位滤口"), (270, 37, "限压泵"), (315, 37, "止回阀"), (360, 39, "气囊体")]
    for i, (x, w, word) in enumerate(boxes):
        p.box(x, 69, w, 13, word, (), BLUE, WATER)
        if i < len(boxes) - 1:
            p.arrow((x + w, 76), (boxes[i + 1][0] - 1, 76), BLUE)
    p.poly([(379, 82), (379, 99), (324, 99), (324, 110)], "none", BLUE, .5, False)
    p.poly([(379, 99), (385, 99), (385, 110)], "none", BLUE, .5, False)
    p.box(283, 110, 75, 25, "压力检测与机械限压", ("压力传感器、独立泄压", "充气阈值按囊体试件定"), BLUE, WATER)
    p.box(362, 110, 37, 25, "泄气阀", ("常闭，手动", "释放备用"), BLUE, WATER)
    p.lines(224, 148, [
        "浮态、低速和双侧状态可信后才给充气请求。",
        "两舷压力异常、超时或信号丢失时停泵，并撤销相关动作许可。",
        "放气由受控泄气回路执行；失电保留囊内压力，人工按救援流程处置。",
        "气管沿上缘固定，装不易误插的快接件。收拢机械锁具独立回读。",
    ], 3.05, 6.3)
    p.box(223, 191, 176, 54, "几何排水估算  /  淡水、固定名义水线", [
        f"完整椭球每舷约 {a['气囊每舷椭球总容积估计_L']:g} L，两舷浸没部分合计约 {a['基准水线下两舷固定姿态等效排水估计_L']:g} L。",
        "浸没估算仅用于对比概念。囊体外形、两舷压力差和变姿态待水试。",
        "记录逐舷泄漏、失电、缠叶及折叠循环。按实测确认有效浮力。",
    ], RUST, WARM)
    return p


def charge(d, code, data):
    a = data["尺寸和逻辑"]
    x, y, z = d.charge_face
    dx, dy, dz, tilt = d.charge_travel
    lo, hi = a["充电窗口轴向止挡距_不计偏角_mm"]
    p = Sheet(code + "07", "M10 防水感应充电与站端浮动座", d.label + " 充电",
              "车端接收盒固定，站端发射盒浮动补偿。车辆驻停于岸站干区后才申请送电。")
    p.head(18, 52, "耦合横剖 C—C  /  车尾 +X 为耦合轴", 190)
    p.rect(26, 77, 49, 87, GRAY, INK)
    p.rect(74, 91, 34, 61, PALE, TEAL)
    p.rect(101, 95, 7, 53, WATER, BLUE)
    p.rect(124, 95, 7, 53, WATER, BLUE)
    p.rect(131, 91, 42, 61, PALE, TEAL)
    p.rect(186, 77, 16, 87, GRAY, INK)
    p.poly([(174, 105), (176, 101), (179, 111), (183, 101), (186, 105)], "none", BLUE, .7, False)
    p.poly([(174, 136), (176, 132), (179, 142), (183, 132), (186, 136)], "none", BLUE, .7, False)
    p.line(59, 122, 202, 122, MUTED, .25, "3,1")
    p.arrow((159, 168), (137, 168), BLUE)
    p.arrow((137, 168), (159, 168), BLUE)
    p.d_h(108, 124, 83, f"{d.charge_gap:g}", 95)
    p.t(23, 174, "车架定位面", 3.15)
    p.t(70, 159, "接收盒", 3.1, BLUE)
    p.t(135, 159, "发射盒", 3.1, BLUE)
    p.t(153, 177, "浮动座和止挡", 3.05, TEAL)
    p.lines(18, 200, [
        f"接收外端面 X{x:g}；中心 Y{y:g} / Z{z:g}。",
        f"轴向 ±{dx:g}、横向 ±{dy:g}、竖向 ±{dz:g}、角度 ±{tilt:g}°，均为机械候选止边。",
        f"零偏角轴向距离 {lo:g}–{hi:g}。实购线圈允许间距、偏置及温升必须试验。",
        "非金属窗压密封；永久封装腔与外部排水槽分离。",
        "外侧弹性支座、俘获止挡及线束服务弯独立可换。",
    ], 3.13, 6.3)
    p.head(223, 52, "送电请求及失效返回", 176)
    flow = [
        ("01", "岸站到位", "驻车、推进停、车体固定、气囊收拢"),
        ("02", "换仓确认", "仓已到位锁住、抱爪释放、换仓轴静止"),
        ("03", "耦合许可", "窗面干燥、位姿有效、异物与温度通过"),
        ("04", "隔离送电", "BMS 握手与充电保护通过后送电"),
        ("05", "断能离站", "许可撤销时停充，确认断能再解锁"),
    ]
    for i, (n, title, desc) in enumerate(flow):
        yy = 63 + 21 * i
        p.box(224, yy, 174, 16, f"{n}  {title}", (desc,), TEAL, PALE)
        if i < len(flow) - 1:
            p.arrow((306, yy + 16), (306, yy + 20.3), BLUE, .35)
    p.box(224, 178, 174, 52, "验证顺序", [
        "先试安装止挡、盖窗与线缆格兰，再试干态功率和错位保护。",
        "喷淋后检查渗漏与绝缘，确认干燥后再上电。",
        "试逐一撤销窗面干燥、BMS、急停、异物、温度和驻车反馈。",
        "每次确认实际断能和人工恢复条件，然后记录误停或温升。",
    ], RUST, WARM)
    p.lines(224, 245, ["1:1 岸端柜沿用隔离供电与独立保护。" if d.scale == 1 else
                       "1:10 选有外置低压电源的小尺寸感应模组和匹配充电板。",
                      "充电盒包络与窗口为结构布置，线圈与电池组合须供应件实配。"], 3.1, 6.2)
    return p


def station(d, code, data):
    p = Sheet(code + "08", "M11 双工位水平换仓与岸站接口", d.label + " 岸站",
              "仓体全程同高。沿车辆 +X 抽仓，横移完成工位互换后再送回空仓。")
    p.head(18, 53, "双工位俯视  /  端位基准", 189)
    f = project(d, (57, 134), .058)
    for low, high, color, fill in [
        ((-500, -1143, 0), (970, 1143, 0), MUTED, GRAY),
        ((258, -396, 0), (918, 396, 0), TEAL, PALE),
        ((1308, -396, 0), (1968, 396, 0), TEAL, PALE),
        ((1308, 654, 0), (1968, 1446, 0), RUST, WARM),
    ]:
        lo, hi = [tuple(n * d.scale for n in q) for q in (low, high)]
        box_view(p, lo, hi, (0, 1), f, fill, color)
    p.arrow(f((935*d.scale, 0)), f((1290*d.scale, 0)), TEAL)
    p.arrow(f((1638*d.scale, 610*d.scale)), f((1638*d.scale, 430*d.scale)), RUST)
    p.t(*f((-340*d.scale, 0)), "车辆", 3.2, MUTED)
    p.t(*f((1328*d.scale, -180*d.scale)), "满仓 A", 3.25, TEAL, True)
    p.t(*f((1328*d.scale, 840*d.scale)), "空仓 B", 3.25, RUST, True)
    p.d_h(f((258*d.scale, 0))[0], f((1308*d.scale, 0))[0], 216, label_n(d, 1050), 158)
    p.d_v(180, f((0, 1050*d.scale))[1], f((0, 0))[1], label_n(d, 1050))
    p.lines(18, 231, [
        f"托辊工作面 Z{label_n(d, 304)}，仓口名义宽 {label_n(d, 792)}。",
        f"站口名义最窄宽 {label_n(d, 3060)}。气囊收拢后对称单边余量 {data['尺寸和逻辑']['收拢时对站口最窄对称名义单边余量_mm']:g}。",
        "导向条、托辊、驱动和抱爪采用分体支撑，以便独立调整和更换。",
    ], 3.15, 6.4)
    p.head(221, 53, "作业顺序与反馈", 177)
    items = [
        "定位标签和机械导向完成对位。驻车、挡护与占区有效。",
        "抱爪扣牵引销，确认支承与夹持，车锁方可退出。",
        "满仓水平抽出，确认长轴端位，两仓才可横移一个工位。",
        "横移端位确认后送回空仓，锁车仓后站端抱爪释放。",
        "双轴停止。若需充电，由充电页许可流程接管。",
    ]
    for i, line in enumerate(items, 1):
        y = 67 + 13 * (i - 1)
        p.t(223, y, f"{i:02}", 3.5, TEAL, True)
        p.t(236, y, line, 3.15)
    p.box(223, 137, 175, 46, "原工程复核  /  水平换仓", [
        "复跑最新 1:1 原动画 270 帧，仓口同高、姿态保持水平。",
        f"仓口矩形名义最小余量 {label_n(d, 258)}；" +
        ("抱爪轴线最大名义偏差 0.004。" if d.scale == 1 else "由原矩形比例推得。"),
        "磨损、偏载、失电保持、视线、真实限位与人员防护待试验。",
    ], BLUE, WATER)
    p.box(223, 194, 175, 56, "两种比例的采购区别", [
        "全尺寸沿用两轴方案，分别测抽仓力、横移力与驻车保持。" if d.scale == 1 else
        "模型可用两个小型丝杠/同步带模块，保留双端限位。",
        "抱爪和导向块独立拆修；光幕与维护门联锁独立于导航。",
        "限位与反馈失效时阻断危险动作，保留机械端锁和手动复位。",
        "整站断能后，由后侧服务口提供满仓交接和空仓补充。",
    ], RUST, WARM)
    return p



def interfaces(d, code, data):
    p = Sheet(code + "09", "模块定位、紧固与更换接口", d.label + " 机械接口",
              "模块以实装基准和插头编号定位。沿使用方向拆卸，按相同基准装回。")
    full = d.scale == 1
    p.head(18, 54, "A / 外罩背衬条试片", 182)
    width, length, inset, pitch, bore = (48, 140, 15, 44, 4.5) if full else (8.4, 23, 2.25, 7, 2.2)
    fractions = (120 / length, 40 / width)
    xx, yy = 33, 87
    p.rect(xx, yy, 120, 40, PALE, TEAL)
    p.line(xx, yy + 20, xx + 120, yy + 20, MUTED, .26, "2,1")
    for x in ((length / 2 - pitch), length / 2, (length / 2 + pitch)):
        for y in (width / 2 - inset, width / 2 + inset):
            p.ellipse(xx + x * fractions[0], yy + y * fractions[1], 1.6, 1.6, WHITE, INK)
    p.d_h(xx, xx + 120, 76, f"{length:g}", yy)
    p.d_v(xx + 127, yy, yy + 40, f"{width:g}", xx + 120)
    p.d_h(xx + (length / 2 - pitch) * fractions[0], xx + length / 2 * fractions[0],
          139, f"{pitch:g}", yy + 40)
    p.lines(18, 157, [
        f"6 × Ø{bore:g}；横向孔列相对条中心 ±{inset:g}。DXF 为毫米单位试片。",
        "背衬随曲面分段，装配靠模找正，钝化孔边并防松。",
        "螺钉头与接触垫之间隔离异种金属。固定框座承载。",
    ], 3.14, 6.3)
    p.head(18, 192, "B / 车架与气囊模块的安装关系", 182)
    f = project(d, (80, 236), .083)
    for x in (-390, 550):
        xx, _ = f((x * d.scale, 0))
        p.rect(xx - 5, 209, 10, 20, GRAY, INK)
        p.line(xx, 227, xx, 242, MUTED, .22)
    p.rect(40, 218, 99, 8, WARM, RUST)
    p.d_h(f((-390 * d.scale, 0))[0], f((550 * d.scale, 0))[0], 242, label_n(d, 940))
    p.lines(18, 255, [
        f"两处横臂 X = {label_n(d, -390, 550)}；壳体开口及托脚按夹具实配。",
        "支座间隔与定位销确认后再配钻；不穿独立浮舱。",
    ], 3.15, 5.5)
    p.head(218, 54, "定位与可换件验收", 178)
    descriptions = [
        ("M02 / M03", "框架 → 轮端", "主架安装面、止口、轮轴与编码器同轴。",
         "轮端复装后记录侧摆、滚辊游隙和极性。"),
        ("M04 / M05", "架体 → 清扫/吸头", "机械定位、动力/测速或风口分离。",
         "先支承模块，再断能、松锁与检查进入导轨。"),
        ("M06 / M11", "集叶仓 ↔ 岸站", "双牵引销对称，确认抱爪和空满仓到位。",
         f"仓口宽 {label_n(d, 792)}，拆换时正常锁销先回退。"),
        ("M07 / M08", "托盘 → 电池/电控", "电池隔离、喇叭型导向与端子防误插。",
         "工具空间按实购物料和服务插头试装。"),
        ("M09 / M10", "气囊/充电盒 → 支座", "机械定位独立，线束和软管单独断开。",
         "供方接口、密封压紧和止挡应可单独复验。"),
    ]
    for i, (tag, title, line1, line2) in enumerate(descriptions):
        y = 63 + i * 34
        p.box(219, y, 177, 27, f"{tag}  {title}", (line1, line2))
    p.lines(219, 243, [
        "装配接口给出名义基准。公差、支座孔型和材料随试配定版。",
        "同一编号表示相同功能，不同尺寸规格须分别备件。",
    ], 3.1, 6.3)
    return p

def verification():
    p = Sheet("V01", "双比例核对与试制验收", "两种比例共用",
              "数字校核以已交付几何、图纸坐标和顺序逻辑为依据，功能性能由台架和样机记录确认。")
    f = GEOMETRY["F_1to1"]
    m = GEOMETRY["M_1to10"]
    x, w = 18, 379
    headers = ("核对项目", "1:1 整机", "1:10 模型机", "证据范围")
    columns = (21, 97, 183, 270)
    p.rect(x, 50, w, 10, INK)
    for xpos, text in zip(columns, headers):
        p.t(xpos, 57, text, 3.4, WHITE, True)
    max_edge = lambda data: [round(max(r['size_mm'][i] for r in data["打印件"]), 1) for i in range(3)]
    table = [
        ("独立外罩 STL", f"{len(f['打印件'])} 件 / {text_size(max_edge(f))}",
         f"{len(m['打印件'])} 件 / {text_size(max_edge(m))}", "最大三轴包络；见部件表和网格核对"),
        ("气囊收拢进站", "单边名义 263", "单边名义 26.3", "站口矩形包络与两舷对称假设"),
        ("充电轴向间隙", "16.5–22.5", "2.2–3.8", "机械止挡、零偏角；可耦合范围待测"),
        ("水平换仓", "270 帧 / 仓口平面 258", "仓口平面 25.8", "整机复跑原几何；模型机名义尺寸链"),
        ("电池向下退出", "原两侧托脚会占路径", "托盘 50 × 45 × 16", "全尺寸先拆托脚；整机需真实举升试装"),
        ("充电和气囊许可", "送电撤销 18 项 / 充气故障 5 项", "共用规则", "Python 许可真值回放，不带硬件 I/O"),
    ]
    for row_index, row in enumerate(table):
        y = 60 + row_index * 12
        p.rect(x, y, w, 12, PALE if row_index % 2 == 0 else GRAY)
        for col, (xpos, value) in enumerate(zip(columns, row)):
            p.t(xpos, y + 7.8, value, 3.25 if col == 0 else 3.1, INK, col == 0)
    p.head(18, 146, "并行实物验证", 379)
    items = [
        ("外壳与车架", "打印试片、螺接、热循环、两侧托脚可拆性。1:1 检查车架应变、舱体水密和湿坡制动。"),
        ("重量与功能", "两种比例均做空载、湿载、偏载称重和系留水测。比较硬地拾取、吹吸和浮堰收叶。"),
        ("气囊与岸站", "逐舷测气密、展开、压力差、收拢开关及失电；装满湿叶后做连续换仓和限位失效试验。"),
        ("防水充电", "喷淋后检漏和测绝缘；用实际线圈扫掠距离、偏心、温升与异物，逐项核实保护撤销。"),
    ]
    for i, (title, paragraph) in enumerate(items):
        y = 157 + 12 * i
        p.t(19, y, title, 3.3, TEAL, True)
        p.t(58, y, paragraph, 3.2, INK)
    p.head(18, 211, "1:10 成本和质量控制", 379)
    p.lines(18, 223, [
        "模型优先用小型麦轮、微型减速电机、轻壁浮舱、低压驱动板、小风机和低功率耦合模块。整机组件的功能和接口编号保留。",
        "暂以名义 520 g 浮态总质量作预算起点。外罩约 94 g（1.20 g/cm³），其余至少预留给车架、浮舱、驱动、电池、软管与样料。",
        "用小比例替代叶片先测试功能链，再用真实叶片在 1:1 上标定。吸力、浮稳、排水、轮滑移和线圈输出须按比例各自实测。",
        "模型采购、湿叶载量、实际水线及量产成本未定。可换模块随实际器件更新安装板与线束端口。",
    ], 3.1, 7.0)
    return p


def research():
    p = Sheet("V02", "GitHub 技术筛选与接入位置", "两种比例共用",
              "从外部仓库提取可复用的算法、接口或验证方式，接入叶巡的既有清扫与换仓结构。")
    p.head(18, 53, "候选与当前基线的连接点", 379)
    for i, (priority, project_name, use, url) in enumerate(GITHUB):
        y = 59 + 25.7 * i
        p.rect(18, y, 379, 23, PALE if i % 2 == 0 else GRAY)
        p.t(22, y + 6, priority, 3.2, RUST, True)
        p.t(45, y + 6, project_name, 3.7, INK, True)
        p.t(45, y + 12.5, use, 3.3)
        p.parts.append(f'<a xlink:href="{escape(url)}">')
        p.t(45, y + 18.5, url, 2.8, BLUE)
        p.parts.append("</a>")
    p.lines(18, 247, [
        "接入顺序先做岸站标签闭环和四轮速度接口，再以同一测试任务比较覆盖、水面和失效行为。",
        "本次交付为选型调研及工程图纸。软件源代码仍来自叶巡，未引入第三方仓库代码。",
    ], 3.15, 6.2)
    return p


def interface_dxf(d, folder):
    doc = ezdxf.new("R2013")
    doc.units = ezdxf.units.MM
    for name, color in (("CONTOUR", 7), ("DRILL_AFTER_FIT", 1), ("REFERENCE", 4)):
        doc.layers.new(name, dxfattribs={"color": color})
    space = doc.modelspace()
    if d.scale == 1:
        strip, length, radius, inset, pitch = 48, 140, 2.25, 15, 44
    else:
        strip, length, radius, inset, pitch = 8.4, 23, 1.1, 2.25, 7
    space.add_lwpolyline([(-strip / 2, 0), (strip / 2, 0), (strip / 2, length), (-strip / 2, length)],
                        close=True, dxfattribs={"layer": "CONTOUR"})
    for x in (-inset, inset):
        for y in (length / 2 - pitch, length / 2, length / 2 + pitch):
            space.add_circle((x, y), radius, dxfattribs={"layer": "DRILL_AFTER_FIT"})
    space.add_line((0, 0), (0, length), dxfattribs={"layer": "REFERENCE"})
    doc.saveas(folder / "M01_接缝背衬条试片_mm.dxf")


def manifests(d, folder, data):
    with (folder / "M01_打印件坐标与包络_mm.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["零件", "装配原点 X", "装配原点 Y", "装配原点 Z",
                         "包络 X", "包络 Y", "包络 Z", "体积 mm³", "三角面数"])
        for row in data["打印件"]:
            writer.writerow([row["part"], *row["origin_mm"], *row["size_mm"], row["volume_mm3"], row["triangles"]])
    with (folder / "M12_线束坐标_mm.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["线段", "点序", "X", "Y", "Z", "用途"])
        names = {"battery_loom": "电池 A01 → PDU", "power_trunk": "PDU → 负载分配",
                 "control_trunk": "独立控制／安全", "charge_rx": "车端接收器"}
        for key, name in names.items():
            for i, corner in enumerate(PRIMARY["electrical"][key], 1):
                writer.writerow([key, i, *d.inherited(*corner), name + " / 布置假设"])
    with (folder / "接口与更换顺序.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["编号", "模块", "界面说明", "拆出方式"])
        writer.writerows(MODULES)


def compile_pdf(sheets, folder, output_name):
    svg = folder / "SVG"
    temporary = folder / "_pages"
    svg.mkdir(exist_ok=True)
    temporary.mkdir(exist_ok=True)
    book = fitz.open()
    for sheet in sheets:
        source = sheet.write(svg)
        one_page = temporary / (source.stem + ".pdf")
        subprocess.run(["inkscape", str(source), f"--export-filename={one_page}"], check=True)
        with fitz.open(one_page) as page:
            book.insert_pdf(page)
    book.set_metadata({"title": output_name, "author": "叶巡工程", "subject": "模块化试制工程图"})
    book.set_toc([[1, s.code, i] for i, s in enumerate(sheets, 1)])
    book.save(folder / output_name, garbage=4, deflate=True)
    for p in temporary.iterdir():
        p.unlink()
    temporary.rmdir()


if __name__ == "__main__":
    for design, path, code in zip(DESIGNS, ("F_1to1", "M_1to10"), ("F", "M")):
        folder = OUT / path
        geometry = GEOMETRY[path]
        manifests(design, folder, geometry)
        interface_dxf(design, folder)
        builders = [assembly, skin, frame, mechanics, electrical, battery, pneumatics, charge, station, interfaces]
        compile_pdf([f(design, code, geometry) for f in builders], folder,
                    f"叶巡_{path}_模块试制图纸.pdf")
    compile_pdf([verification(), research()], OUT, "叶巡_双比例核对与GitHub调研.pdf")
