"""Render verified NBT as two isometric views and a column map (Pillow)."""
import argparse
import gzip
import html
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageColor

from test_v051 import decode
from v06_create_blueprints import SRC, safe, templates

COLORS = [
    ("基础与支架", "#b3c2ca", ""),
    ("动力与传动", "#dda242", "shaft cogwheel large_cogwheel gearbox clutch water_wheel large_water_wheel encased_chain_drive"),
    ("生产设备", "#29988e", "mechanical_press mechanical_drill mechanical_saw mechanical_mixer mechanical_harvester millstone mechanical_crafter crushing_wheel deployer mechanical_bearing basin depot"),
    ("输送与分流", "#455472", "belt chute smart_chute brass_funnel brass_belt_funnel hopper portable_storage_interface"),
    ("水路与风机", "#4499d9", "water mechanical_pump fluid_pipe fluid_tank encased_fan"),
    ("热源与引擎", "#e85d36", "blaze_burner steam_engine campfire"),
    ("仓储与物流", "#966eb6", "barrel stock_link stock_ticker package_frogport red_postbox packager item_vault chain_conveyor controller oak_full_drawers_1 oak_full_drawers_2 brown_seat"),
    ("田地与树叶", "#81a64e", "farmland dirt oak_leaves stone_slab"),
    ("红石控制", "#c23151", "redstone_wire comparator lever"),
]
CATEGORY = {key: i for i, (_, _, words) in enumerate(COLORS) for key in words.split()}
INK = "#162f3b"


def tint(color, amount):
    return tuple(min(255, int(channel*amount)) for channel in ImageColor.getrgb(color))


def isometric(draw, cells, box, reverse=False):
    x0, y0, width, height = box
    direction = -1 if reverse else 1
    coords = [(direction*x, y, direction*z, value) for (x, y, z), value in cells.items()]
    u = [x-z for x, y, z, _ in coords]
    v = [(x+z)*.5-y for x, y, z, _ in coords]
    span = (max(u)-min(u)+2, max(v)-min(v)+2)
    scale = min(width/span[0], height/span[1])
    ox = x0+(width-scale*span[0])/2+(1-min(u))*scale
    oy = y0+(height-scale*span[1])/2+(.5-min(v))*scale
    for x, y, z, value in sorted(coords, key=lambda p: sum(p[:3])):
        color = COLORS[value][1]
        a, b = ox+(x-z)*scale, oy+((x+z)*.5-y)*scale
        def face(points, light):
            draw.polygon([(a+dx*scale, b+dy*scale) for dx, dy in points],
                         fill=tint(color, light), outline=tint(color, .59))
        face([(-1, 0), (0, .5), (0, 1.5), (-1, 1)], .86)
        face([(0, .5), (1, 0), (1, 1), (0, 1.5)], .71)
        face([(0, -.5), (1, 0), (0, .5), (-1, 0)], 1.09)


def render(source, out, font):
    safe(out)
    rows = templates(source)
    out.mkdir(exist_ok=True, parents=True)
    cards = []
    for i, (name, row) in enumerate(rows.items(), 1):
        obj = decode(gzip.decompress((source/name).read_bytes()))
        w, h, d = obj["size"]
        cells = {tuple(e["pos"]): CATEGORY.get(obj["palette"][e["state"]]["Name"].split(":")[1], 0)
                 for e in obj["blocks"]}
        im = Image.new("RGB", (1800, 1120), "#eff3f4")
        draw = ImageDraw.Draw(im)
        def label(x, y, text, size=25, fill=INK):
            draw.text((x, y), text, font=ImageFont.truetype(str(font), size), fill=fill)
        title = f'C{i:02d}   {row["名称"]}'
        label(45, 20, title, 49)
        label(1100, 36, f'宽 {w}   高 {h}   深 {d}      /      {len(cells)} 方块      /      {row["合法状态数"]} 状态', 28)
        for bounds in ((36, 110, 1150, 920), (1172, 110, 1764, 508), (1172, 526, 1764, 920)):
            draw.rounded_rectangle(bounds, 18, fill="#ffffff")
        label(64, 135, "东南视角    /    向右为东，向左为南")
        label(1198, 132, "西北视角")
        label(1198, 546, "俯视    /    上北右东，显示顶层")
        isometric(draw, cells, (72, 195, 1040, 675))
        isometric(draw, cells, (1195, 182, 540, 300), True)
        s = min(530/w, 290/d)
        for (x, y, z), value in sorted(cells.items(), key=lambda t: t[0][1]):
            a, b = 1468+(x-w/2)*s, 748+(z-d/2)*s
            draw.rectangle([a, b, a+s-1, b+s-1], fill=COLORS[value][1], outline="white")
        for n, (category, color, _) in enumerate(COLORS):
            x = 52+(n%5)*340
            y = 954+(n//5)*52
            draw.rounded_rectangle([x, y, x+31, y+31], 5, fill=color)
            label(x+46, y-3, category, 25)
        label(50, 1062, name+"      /      方块分类示意，具体朝向与启动条件见蓝图和清单", 23, "#526977")
        png = Path(name).stem+".png"
        im.save(out/png)
        steps = "".join(f"<li>{html.escape(t)}</li>" for t in row["摆放与启动"])
        cards.append(f'<article><a href="{png}"><img alt="{title}" src="{png}"></a>'
                     f'<details><summary>{title} · 摆放与启动</summary><ol>{steps}</ol></details></article>')
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>冬日小镇 · 机械动力蓝图库</title>
<style>body{margin:4vw;background:#f6f8fa;color:#162f3b;font:18px/1.7 system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,580px),1fr));gap:24px}
article{background:white;border:1px solid #dfe6eb;border-radius:16px;overflow:hidden}
img{width:100%}details{padding:12px 22px}summary{cursor:pointer;font-weight:bold}</style>
<h1>冬日小镇　机械动力蓝图库</h1><p>点击放大三视图，展开下方步骤。静态校验通过，游戏打印和持续运行待实测。</p>
<main>"""+"".join(cards)+"</main></html>"
    (out/"index.html").write_text(page, "utf8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"))
    args = ap.parse_args()
    render(SRC, args.out, args.font)
