"""Coordinate-anchored annotations for the WinterTown review sheets."""
from functools import lru_cache
from math import hypot

from PIL import ImageDraw, ImageFont

import v06_arch_preview as art

INK, TEAL = art.INK, art.TEAL
POWER, SIGNAL, VIOLET = "#2553a2", "#ae3428", "#704583"
WHITE = "#ffffff"


@lru_cache(None)
def font(size, bold):
    path = art.FONT.with_name("msyhbd.ttc") if bold else art.FONT
    return ImageFont.truetype(str(path), size)


@lru_cache(None)
def glyph(char, bold):
    face = font(40, bold)
    return bytes(face.getmask(char)) != bytes(face.getmask("\u0378"))


def text(im, x, y, title, size, color, bold=False, *, badge=None):
    """Raster font coverage, bounds and collision checks run on every sheet."""
    face = font(size, bold)
    anchor = "mm" if badge else "lm"
    draw = ImageDraw.Draw(im)
    a, b, c, d = draw.textbbox((x, y), title, font=face, anchor=anchor)
    if badge:
        pad = 5 if title.isdigit() else 10
        a, b, c, d = a-pad, min(b-6, y-size//2-8), c+pad, max(d+6, y+size//2+8)
    if not (0 <= a < c < im.width and 0 <= b < d < im.height):
        raise ValueError(f"Text clipped: {title} {a,b,c,d}")
    labels = im.info.setdefault("labels", [])
    for x0, y0, x1, y1, other in labels:
        if a < x1+2 and c > x0-2 and b < y1+2 and d > y0-2:
            raise ValueError(f"Label collision: {title} / {other}")
    labels.append((a, b, c, d, title))
    for char in set(title):
        if not char.isspace() and (char == "\ufffd" or not glyph(char, bold)):
            raise ValueError(f"Missing glyph: {char} in {title}")
    if badge:
        draw.rounded_rectangle((a, b, c, d), radius=10, fill=badge)
    draw.text((x,y), title, font=face, fill=color, anchor=anchor)


def link(draw, start, end, color, arrow=False):
    x, y = end
    dx, dy = x-start[0], y-start[1]
    length = hypot(dx, dy)
    ux, uy = dx/length, dy/length
    for w, col in ((10, WHITE), (5, color)):
        draw.line((start,end), fill=col, width=w)
        if arrow:
            tip = [(x, y)] + [(x-ux*(14+w)+s*uy*(6+w/2), y-uy*(14+w)-s*ux*(6+w/2))
                             for s in (-1,1)]
            draw.polygon(tip, fill=col)
        else:
            draw.ellipse((x-w,y-w,x+w,y+w),fill=col)


class Panel:
    """Local frame, with block coordinates projected by the renderer itself."""
    def __init__(self, im, left, cells, angle, width, height):
        self.im, self.left = im, left
        self.draw = ImageDraw.Draw(im)
        self.xy, _ = art.projection(cells, angle, 2*width, 2*height)
        self.origin = left+513-width//2, 850-height//2
        self.tags = []

    def point(self, x, z, y=0):
        a, b = self.xy(x+.5, y, z+.5)
        return self.origin[0]+round(a/2), self.origin[1]+round(b/2)

    def label(self, title, x, y, target=None, color=INK, size=29):
        center = self.left+x, 360+y
        if target:
            link(self.draw, center, self.point(*target), color)
        self.tags.append((center, title, size, color))

    def route(self, start, end, color):
        link(self.draw, self.point(*start), self.point(*end), color, True)

    def pin(self, title, pos, color, size=25):
        self.tags.append((self.point(*pos), title, size, color))

    def finish(self):
        for (x, y), title, size, color in self.tags:
            text(self.im, x, y, title, size, WHITE, True, badge=color)


def section(p, key):
    if key == "A11":
        p.label("登记钟", 790, 285, (12,12,1.7), TEAL)
    elif key == "A13":
        p.label("卧室门", 830, 255, (9,10.56,2.3), VIOLET)
        p.label("书架", 875, 730, (6,9,1.85), TEAL)
    elif key == "A14":
        p.label("红背板 · 石质展台", 320, 85, (12,17,7.9), SIGNAL)
        p.label("盔甲架", 865, 830, (6,12,7.2), TEAL)
        p.label("八处展位留空，战利品自行陈列", 510, 925, color=INK)
    elif key == "A15":
        p.label("吧台", 885, 735, (6,8,1.95), TEAL)
        p.label("壁炉", 360, 110, (11,18,1.5), SIGNAL)
    elif key == "C13":
        p.label("黄铜漏斗", 138, 495, (6,7,2.65), TEAL)
        p.label("比较器", 870, 560, (5.85,9.12,2.14), SIGNAL)
        p.label("满载灯", 840, 135, (6,10,2.65), SIGNAL)
        p.label("储物桶", 458, 803, (6,8,2.8))
        p.label("红石块", 177, 126, (7,9,2.9), SIGNAL)
        p.label("F 为过滤口，B 为对应储物桶", 513, 925, color=TEAL)
    elif key == "C15":
        p.label("搅拌器", 810, 205, (14,7.35,3.6), POWER)
        p.label("漏斗", 250, 735, (13,7.45,1.5), TEAL)
        p.label("搅拌盆", 805, 810, (14,7.42,1.45))
        p.label("竖轴", 595, 86, (15,7,4.6), POWER)
        p.label("齿轮", 899, 419, (15,7.42,3.5), POWER)


def plan(p, key):
    tag = p.label
    if key == "A11":
        tag("登记钟", 102, 465, (12,12), TEAL)
        tag("手持纸，潜行右击中心的钟", 513, 909, color=TEAL)
        tag("长椅", 923, 535, (19,13))
    elif key == "A12":
        tag("北门", 513, 87, (9,3))
        p.pin("门", (9,3), INK)
        tag("等候椅", 90, 390, (4,6))
        tag("炉边等候区", 927, 383, (14,6), SIGNAL, 28)
        tag("邮寄柜台", 90, 537, (6,9), TEAL)
        for n in range(7):
            p.pin(str(n+1), (6+n,13), VIOLET, 23)
        tag("七格信柜", 928, 704, (12.35,13), VIOLET)
    elif key == "A13":
        tag("书房", 88, 384, (6,8), TEAL)
        tag("讲台", 88, 480, (8,10), TEAL)
        tag("独立卧室", 88, 665, (8,13), VIOLET)
        tag("床", 88, 805, (8,14), VIOLET)
        tag("卧室门", 932, 555, (9,11), VIOLET)
        tag("露台梯", 932, 395, (14,8))
    elif key == "A14":
        tag("楼梯", 513, 81, (11,5))
        tag("附魔台", 89, 395, (6,9), VIOLET)
        tag("锻造台", 930, 363, (16,9), TEAL)
        tag("铁砧", 930, 480, (17,9))
        tag("议事长桌", 89, 665, (8,14))
    elif key == "A15":
        for i, (x,z) in enumerate(((9,10),(13,10),(9,15),(13,15)),1):
            tag(f"{i:02} 房门", 90 if x==9 else 935, 477 if z==10 else 675, (x,z), TEAL)
        tag("中梯上楼", 513, 88, (11,7))
    elif key == "A16":
        for i, (name,col) in enumerate(zip(("暮色","天境","蔚蓝浩空","永恒星光","下界"),
                                          (TEAL,INK,POWER,VIOLET,SIGNAL))):
            x, _ = p.point(5+8*i,11)
            tag(f"0{i+1} {name}", x-p.left, 145, (5+8*i,9), col, 25)
            tag("预留", x-p.left, 795, (5+8*i,13), col, 27)
        tag("五处均需自行组框、启用", 513, 903)
    elif key == "C14":
        tag("北延", 99, 99, (4,1))
        tag("南延", 99, 885, (4,25))
        p.route((4,6),(4,0), TEAL)
        p.route((4,20),(4,26), TEAL)
        tag("登台入口", 927, 142, (10,2), POWER)
        p.route((10,2.45),(10,6.75),POWER)
        tag("列车站", 97, 468, (7,13), SIGNAL)
        tag("候车长椅", 927, 600, (14,16))
        tag("手动绑定列车站   X 7   Y 6   Z 13", 514, 954, color=SIGNAL)
    elif key == "C16":
        tag("北出口", 513, 88, (10,2), TEAL)
        p.route((10,5),(10,0), TEAL)
        for x,l,w in ((6,88,2),(14,938,18)):
            tag("铁砧", l, 360, (x,6))
            tag("酿造台", l, 498, (x,8), VIOLET)
            tag("补给墙", l, 628, (w,11), TEAL)
        tag("四人床位", 513, 892, (12,13))
    elif key == "C13":
        tag("输入箱", 99, 84, (4,7), TEAL)
        tag("北接带轴", 295, 84, (4,5), POWER)
        p.route((4,4.7),(4,6.4), POWER)
        tag("余料桶", 917, 84, (20,7), TEAL)
        for x in (4,8,12,16):
            p.route((x+.3,6.6),(x+1.55,6.6),TEAL)
        for i,x in enumerate((6,10,14,18),1):
            p.pin("F"+str(i), (x,7), TEAL, 21)
            p.pin("B"+str(i), (x,8.25), INK, 21)
            p.route((x,9.1),(x,10.2), SIGNAL)
            px,_ = p.point(x,10)
            tag(f"灯 {i}",px-p.left,895,(x,10.5),SIGNAL)
    elif key == "C15":
        tag("输入箱", 95, 56, (4,7), TEAL)
        tag("动力 A", 271, 56, (4,5), POWER)
        tag("转运桶", 493, 56, (13,7), TEAL)
        tag("动力 B", 820, 56, (15,7), POWER)
        p.route((4,4.6),(4,6.65),POWER)
        p.route((4.4,7),(12.65,7),TEAL)
        p.route((14.95,7),(14.05,7),POWER)
        tag("漏斗", 408, 500, (13,7.3), TEAL)
        tag("盆", 795, 509, (14,7.25), TEAL)
        for x,name,col in ((6,"灶台",SIGNAL),(8,"砧板",INK),(10,"工作台",TEAL),
                           (12,"砧板",INK),(14,"灶台",SIGNAL)):
            tag(name, 513+(x-10)*88,925,(x,13),col)


def circuit(im, key):
    """Read left to right. Groups are logical connections, not block distances."""
    if key == "C13":
        lines = [
            (TEAL, "物料向东", ["输入箱", "智能溜槽", "传送带", "F1–F4 黄铜过滤漏斗", "B1–B4 对应储物桶"],
             "先逐组设过滤条件，未匹配物料直达东端余料桶。"),
            (POWER, "外接动力", ["北侧接入", "带轴 (4, 1, 6)", "起始轮 (4, 1, 7)", "向东带面"],
             "平面编号按西向东排列，每组 F 与 B 同号。"),
            (SIGNAL, "满载信号", ["B1–B4 储物桶", "比较器", "同号红石灯"],
             "比较器侧接红石块，以满强度作参照。灯效待实测。"),
        ]
    else:
        lines = [
            (TEAL, "物料向东", ["箱与智能溜槽", "传送带", "转运桶", "下层漏斗向东", "搅拌盆"],
             "漏斗在转运桶正下方，南侧灶台与砧板独立操作。"),
            (POWER, "动力 A", ["北侧接入", "带轴 (4, 1, 6)", "起始轮 (4, 1, 7)", "向东带面"],
             "接入后先确认输送方向，再试投单份材料。"),
            (POWER, "动力 B", ["上方接入", "竖轴 (15, 4, 7)", "齿轮 (15, 3, 7)", "搅拌器 (14, 3, 7)"],
             "搅拌器下留一格行程，盆位在 (14, 1, 7)。"),
        ]
    draw = ImageDraw.Draw(im)
    draw.rounded_rectangle((36,1376,3182,1718), 22, fill="#e5edee")
    for i, (color,title,stages,note) in enumerate(lines):
        y = 1438+i*107
        text(im, 76, y, title, 37, color, True)
        step = 1760/(len(stages)-1)
        centers = [round(478+step*j) for j in range(len(stages))]
        for a,b in zip(centers,centers[1:]):
            link(draw, (a+170,y), (b-170,y), color, True)
        for x, label in zip(centers,stages):
            draw.rounded_rectangle((x-164,y-36,x+164,y+36), 12, fill=color)
            text(im,x,y,label,31,WHITE,True,badge=color)
        text(im,2450,y,note,28,INK)
