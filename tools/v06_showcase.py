"""Render the shipped particle coordinates as an offline contact sheet and sound library."""
import argparse
import base64
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from v06_vfx import DATA, NS, GATES, PALETTE
from v06_sound import ASSETS, CUES

ROOT = DATA / NS / "functions"
SCENES = {
    "grove": ("暮色森林", "翡翠萤火 · 反旋双环"),
    "grotto": ("深暗之园", "幽青孢云 · 脉冲螺旋"),
    "halo": ("天境", "圣金云穹 · 展翼双弧"),
    "cinder": ("下界 / 灾变", "焰魔 · 熔岩锯齿"),
    "orbit": ("末地 / 灾变", "末影守卫 · 紫金星轨"),
    "tide": ("灾变", "利维坦 · 三重潮峰"),
    "sand": ("灾变", "远古遗魂 · 沙棱"),
    "frost": ("暮色 / 灾变", "诅咒之王 · 冰晶"),
    "hex": ("诡厄巫法", "使徒 · 紫红六瓣符阵"),
}
COLUMNS = (
    ("入维 / 法阵", "11 帧 / 单帧", 6, 1.25),
    ("觉醒", "星阵 R 3  ·  双螺旋", 4, 2.50),
    ("领域", "反旋弧带 R 2.32", 3, 1.12),
    ("转阶段", "双波前 R 6.3 / 8.4", 9, .5),
    ("重创", "六向星裂 R 3.53", 4, 1.65),
    ("讨伐", "球壳 R 4.75  ·  高 12", 6, 5.75),
)
COL, ROW, LEFT, HEAD = 316, 322, 368, 264
WIDTH = LEFT+COL*len(COLUMNS)+28


def read_points(key):
    # Fixed dust positions are exact. Scatter is illustrated with a repeatable seed.
    rng = random.Random(key)
    for line in (ROOT/(key+".mcfunction")).read_text("utf8").splitlines():
        if not line.startswith("particle "):
            continue
        kind, *args = line.split()[1:]
        if kind.endswith(":dust_color_transition"):
            color = tuple(round(255*float(x)) for x in args[:3])
            size = float(args[3])
            args = args[7:]
        else:
            color, size = (211, 232, 249), .88
        xyz = [float(x[1:] or 0) for x in args[:3]]
        for _ in range(int(args[7])):
            yield (*[rng.gauss(p, float(d)) for p, d in zip(xyz, args[3:6])], color, size)


def groups(s):
    root = f"draw/{s}/"
    first = [f"gate/{s}/f{k}" for k in range(11)] if s in GATES else [root+"intro2"]
    return [first, *[[root+phase+str(i) for i in range(3)] for phase in ("intro", "orbit", "wave")],
            [root+"hit"], [root+"end"+str(i) for i in (0, 4, 8, 16)]]


@lru_cache(maxsize=24)
def face(size, strong):
    return ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc" if strong else "C:/Windows/Fonts/msyh.ttc", size)


def weight(key, index, total, top):
    # Temporal weighting is confined to the diagram, not a shader or in-game alpha.
    if total == 1:
        return 1.
    if key.endswith(("end0", "end4")):
        return .33
    if key.endswith("end16"):
        return .46 if top else .93
    if key.endswith("end8"):
        return 1.
    if "/wave" in key:
        return (.29, .5, 1.)[index]
    if "/intro" in key:
        return (.27, .46, 1.)[index]
    if key.startswith("gate/"):
        return .24+.66*(index+1)/total
    return .44+.53*(index+1)/total


def sheet(top):
    canvas = Image.new("RGB", (WIDTH, ROW*len(SCENES)+HEAD+24), "#081320")
    ink = ImageDraw.Draw(canvas)
    light = Image.new("RGB", canvas.size)
    stars = ImageDraw.Draw(light)

    def label(x, y, text, size, color, strong=False, anchor="lt"):
        ink.text((x, y), text, font=face(size, strong), fill=color, anchor=anchor)

    label(44, 35, "冬镇    /    星门与首领", 48, "#f1f6f9", True)
    label(46, 110, "WINTERTOWN     ·     VISUAL EFFECTS     /     0.6", 20, "#89aaa9")
    label(740, 51, "横轴 X  /  格      ·      圆环半径为横轴刻度的绝对值      ·      各列独立缩放", 25, "#b6c9da")
    label(WIDTH-48, 47, "俯视投影" if top else "轴测投影", 32, "#97e5d1", True, "rt")
    label(45, 188, "主题与配色", 28, "#b6c9da", True)
    for j, (title, detail, _, _) in enumerate(COLUMNS):
        x = LEFT+COL*(j+.5)
        label(x, 168, f"0{j+1}    {title}", 28, "#ecf4fa", True, "mt")
        label(x, 214, detail, 22, "#9cb7cd", anchor="mt")
    for i, (style, (name, detail)) in enumerate(SCENES.items()):
        y = HEAD+i*ROW
        a, b = ["#"+c for c in PALETTE[style][:2]]
        ink.line((42, y, WIDTH-42, y), fill="#25374b", width=1)
        label(43, y+38, name, 36, "#e7eef2", True)
        label(44, y+103, detail, 26, "#e0ebf7")
        label(44, y+153, "入维帧叠加" if style in GATES else "首领登场阵", 22, "#92a6bd")
        for k, color in enumerate((a, b)):
            cy = y+208+k*43
            ink.rounded_rectangle((45, cy, 91, cy+23), 5, fill=color)
            label(108, cy, color.upper(), 26, "#d7e4f3", True)
        for j, frames in enumerate(groups(style)):
            xc, yc = LEFT+COL*(j+.5), y+136
            _, _, limit, focus = COLUMNS[j]
            scale = 124/limit
            step = 2 if limit == 4 else limit//3
            # Use the equator for the sphere's ruler, leaving the tick labels unobstructed.
            reference = 5 if j == 5 else 0
            plane = yc if top else yc+.866*(focus-reference)*scale
            for level in range(step, limit+1, step):
                r = level*scale
                h = r if top else .5*r
                ink.ellipse((xc-r, plane-h, xc+r, plane+h), outline="#21394c")
            axis = y+272
            ink.line((xc-124, axis, xc+124, axis), fill="#466177")
            for k in range(-limit, limit+1, step):
                x = xc+k*scale
                ink.line((x, axis-4, x, axis+4), fill="#a2c0ca", width=2)
                label(x, axis+10, str(k), 20, "#a8bfd1", anchor="mt")
            ink.line((xc-5, plane, xc+5, plane), fill="#627994")
            ink.line((xc, plane-5, xc, plane+5), fill="#627994")
            for index, key in enumerate(frames):
                value = weight(key, index, len(frames), top)
                for x, height, z, color, size in read_points(key):
                    if j == 0 and style not in GATES and height > .3:
                        continue  # Isolate the floor sigil for factions without a gate.
                    u = xc + scale*x
                    v = yc + scale*(z if top else .5*z-.866*(height-focus))
                    if abs(v-yc)>133 or abs(u-xc)>150:
                        raise ValueError((key, x, height, z))
                    intensity = .91 if "/intro" in key and height > .3 and not top else value
                    color = tuple(int(c*intensity) for c in color)
                    r = (2.2 if j == 0 and style in GATES else 3.1)*size
                    stars.ellipse((u-r, v-r, u+r, v+r), fill=color)
    glow = ImageChops.add(light.filter(ImageFilter.GaussianBlur(4)),
                          light.filter(ImageFilter.GaussianBlur(10)), scale=.72)
    return ImageChops.screen(canvas, ImageChops.screen(light, glow))


def render(out):
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("oblique", "top"):
        image = sheet(mode=="top")
        image.save(out/f"{mode}.png")
        image.thumbnail((1800, 2600), Image.Resampling.LANCZOS)
        image.save(out/("top-check.png" if mode=="top" else "check.png"))
    tracks = []
    names = ("萤火拨弦", "深谷回响", "云顶圣钟", "余烬", "虚空星轨", "登场 · 号角", "登场 · 鸣钟",
             "登场 · 咒音", "领域初现", "血线震荡", "破防", "讨伐")
    for name, label in zip(CUES, names, strict=True):
        audio = base64.b64encode((ASSETS/f"sounds/fx/{name}.ogg").read_bytes()).decode()
        tracks.append(f'<div>{label}<audio controls preload="none" src="data:audio/ogg;base64,{audio}"></audio></div>')
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>冬镇 · 星门与首领</title><style>
body{margin:3vw auto;width:94%;max-width:1680px;background:#081320;color:#d8e8ef;font:16px/1.8 "Microsoft Yahei",sans-serif}
label{padding:9px 20px;border:1px solid #365169;cursor:pointer;border-radius:24px}
input:checked+label{background:#97e5d1;color:#112435}input{position:absolute;opacity:0}
input:focus-visible+label{outline:2px solid white}img{width:100%;display:none;min-width:1450px}
#o:checked~section .o,#t:checked~section .t{display:block}section{overflow:auto}
p{max-width:87ch;color:#a8bfce}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}
div{padding:16px;border:1px solid #293e54;border-radius:12px}audio{display:block;margin-top:10px;width:100%}
</style><input type=radio name=view id=o checked><label for=o>轴测</label>
<input type=radio name=view id=t><label for=t>俯视</label>
<section><img class=o src="oblique.png" alt="九色粒子轨迹轴测图"><img class=t src="top.png" alt="九色粒子轨迹俯视图"></section>
<p>前五行首列叠加 0 至 40 刻入维帧，后四行首列单独展示觉醒末帧的地面星阵。横轴以方块为单位，同心圆对应正半轴刻度。讨伐列以球心高度 5 格为基准，其他列以地面为基准。浅色点表示辅助粒子，亮度按时间和阶段加权。图中坐标来自数据包，未模拟游戏光影、遮挡、寿命及速度。</p>
<p>觉醒在 0、4、8 刻扩张，领域每 6 刻一采样。血量降到 66% 和 33% 时外推冲击波。重创按 3 刻净损失判断。讨伐从第 0 刻向内收束，第 8 刻展开球壳，第 16 刻升起光柱。</p>
<h2>空间音效试听</h2><p>原速单声道。游戏内按派系变调并随距离衰减。</p><article>"""
    (out/"vfx-showcase.html").write_text(page+"".join(tracks)+"</article></html>", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    render(parser.parse_args().out)
