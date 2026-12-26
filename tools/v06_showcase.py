"""Render the shipped particle coordinates as an offline contact sheet and sound library."""
import argparse
import base64
import math
import random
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
COLUMNS = ("入维或登场", "觉醒", "领域", "转阶段", "重创", "讨伐")
WIDTH = 1680
ROW = 220


def read_points(key):
    # Fixed dust positions are exact. Scatter is illustrated with a repeatable seed.
    rng = random.Random(key)
    for line in (ROOT/(key+".mcfunction")).read_text("utf8").splitlines():
        if not line.startswith("particle "):
            continue
        kind, *args = line.split()[1:]
        if kind.endswith(":dust_color_transition"):
            color = tuple(round(255*float(x)) for x in args[:3])
            args = args[7:]
        else:
            color = (239, 248, 255)
        xyz = [float(x[1:] or 0) for x in args[:3]]
        for _ in range(int(args[7])):
            yield (*[rng.gauss(p, float(d)) for p, d in zip(xyz, args[3:6])], color)


def groups(s):
    root = f"draw/{s}/"
    first = [f"gate/{s}/f{k}" for k in range(11)] if s in GATES else [root+"intro2"]
    return [first, *[[root+phase+str(i) for i in range(3)] for phase in ("intro", "orbit", "wave")],
            [root+"hit"], [root+"end"+str(i) for i in (0, 4, 8, 16)]]


def sheet(top):
    canvas = Image.new("RGB", (WIDTH, ROW*len(SCENES)+198), "#081320")
    ink = ImageDraw.Draw(canvas)
    light = Image.new("RGB", canvas.size)
    stars = ImageDraw.Draw(light)
    font = "C:/Windows/Fonts/msyh.ttc"
    bold = "C:/Windows/Fonts/msyhbd.ttc"

    def label(x, y, text, size, color, strong=False):
        ink.text((x, y), text, font=ImageFont.truetype(bold if strong else font, size), fill=color)

    label(42, 24, "冬镇    /    星门与首领", 38, "#f1f6f9", True)
    label(43, 85, "WINTERTOWN     ·     VISUAL EFFECTS     /     0.6", 16, "#89aaa9")
    label(1440, 40, "俯视投影" if top else "轴测投影", 24, "#c5e7ef")
    for j, title in enumerate(COLUMNS):
        label(325+227*j, 132, f"0{j+1}    {title}", 18, "#b6c9da", True)
    for i, (style, (name, detail)) in enumerate(SCENES.items()):
        y = 183+i*ROW
        a, b = ["#"+c for c in PALETTE[style][:2]]
        ink.line((42, y, WIDTH-42, y), fill="#25374b", width=1)
        label(43, y+32, name, 26, "#e7eef2", True)
        label(44, y+83, detail, 17, a)
        label(44, y+125, "入维帧叠加" if style in GATES else "首领登场阵", 15, "#92a6bd")
        for k, color in enumerate((a, b)):
            x = 45+k*105
            ink.ellipse((x, y+169, x+12, y+181), fill=color)
            label(x+19, y+165, color.upper(), 13, "#9bafbe")
        for j, frames in enumerate(groups(style)):
            xc, yc = 396+227*j, y+112
            scale = (26, 25, 35, 18, 45, 26)[j]
            for r in (36, 71, 98):
                h = r if top else .46*r
                ink.ellipse((xc-r, yc-h, xc+r, yc+h), outline="#192e42")
            for index, key in enumerate(frames):
                for x, height, z, color in read_points(key):
                    u = xc + scale*x
                    v = yc + scale*(z if top else .46*z-.83*(height-(1.6 if j == 5 else 1)))
                    if abs(v-yc)>101 or abs(u-xc)>107:
                        continue
                    value = .42+.58*(index+1)/len(frames)
                    color = tuple(int(c*value) for c in color)
                    r = 2 if j != 0 else 1.65
                    stars.ellipse((u-r, v-r, u+r, v+r), fill=color)
    glow = ImageChops.add(light.filter(ImageFilter.GaussianBlur(4)),
                          light.filter(ImageFilter.GaussianBlur(9)), scale=.55)
    return ImageChops.add(canvas, ImageChops.add(light, glow))


def render(out):
    out.mkdir(parents=True, exist_ok=True)
    for mode in ("oblique", "top"):
        sheet(mode=="top").save(out/f"{mode}.png")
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
input:focus-visible+label{outline:2px solid white}img{width:100%;display:none;min-width:980px}
#o:checked~section .o,#t:checked~section .t{display:block}section{overflow:auto}
p{max-width:87ch;color:#a8bfce}article{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:18px}
div{padding:16px;border:1px solid #293e54;border-radius:12px}audio{display:block;margin-top:10px;width:100%}
</style><input type=radio name=view id=o checked><label for=o>轴测</label>
<input type=radio name=view id=t><label for=t>俯视</label>
<section><img class=o src="oblique.png" alt="九色粒子轨迹轴测图"><img class=t src="top.png" alt="九色粒子轨迹俯视图"></section>
<p>前五行首列叠加 0 至 40 刻入维帧。后四行仅展示派系登场阵。各格独立缩放，亮点为较晚帧，白色散点模拟随机偏移。此图取自函数坐标，未模拟游戏光影、遮挡、寿命及速度。</p>
<p>觉醒在 0、4、8 刻扩张，领域每 6 刻一采样。血量降到 66% 和 33% 时外推冲击波。重创按 3 刻净损失判断。讨伐从第 0 刻向内收束，第 8 刻展开球壳，第 16 刻升起光柱。</p>
<h2>空间音效试听</h2><p>原速单声道。游戏内按派系变调并随距离衰减。</p><article>"""
    (out/"vfx-showcase.html").write_text(page+"".join(tracks)+"</article></html>", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    render(parser.parse_args().out)
