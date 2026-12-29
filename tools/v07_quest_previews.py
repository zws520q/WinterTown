"""Draw review maps from the exact FTB chapter geometry, including navigation links."""
import argparse
from functools import lru_cache
import math
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont

import alpha
import quest_layout
import v07_quests as book

INK = "#102235"
WHITE = "#edf7ff"
GOLD = "#ffd183"
MINT = "#72e6ce"
ICE = "#a9c8e9"
LINE = "#c4dff6"
WIDTH, TOP, MARGIN = 3840, 244, 128
MAP = WIDTH - 2 * MARGIN
HEIGHT = MAP * 9 // 16


def render(chapter, labels, font_path, out):
    name = chapter["filename"]
    stats = book.layout(chapter)
    points, edges, scale = quest_layout.geometry(chapter)
    [frame] = chapter["images"]
    quests = chapter["quests"]
    nodes = quests + chapter.get("quest_links", [])
    first = len(quests) - book.COUNTS[name]
    rows = math.ceil(len(nodes) / 4)
    canvas = Image.new("RGB", (WIDTH, TOP + HEIGHT + 185 + rows * 62), "#091625")
    art = alpha.ART / "assets" / frame["image"].replace(":", "/")
    with Image.open(art) as background:
        layer = background.convert("RGBA").resize((MAP, HEIGHT), Image.Resampling.LANCZOS)
    canvas.paste(layer, (MARGIN, TOP), layer.getchannel("A").point(lambda a: a * frame["alpha"] / 255))
    draw = ImageDraw.Draw(canvas, "RGBA")

    @lru_cache(None)
    def font(size):
        return ImageFont.truetype(str(font_path), size)

    def text(x, y, label, size, color=WHITE, anchor="lm"):
        draw.text((x, y), label, font=font(size), fill=color, anchor=anchor)

    text(MARGIN, 66, f"冬日小镇    /    任务书布局审阅    /    {name.upper()}", 32, MINT)
    text(MARGIN, 155, chapter["title"], 66)
    text(WIDTH - MARGIN, 72, f"{len(quests)} 题     ·     新增 {book.COUNTS[name]} 题     ·     "
         f"{stats['edges']} 条依赖", 38, anchor="rm")
    for i, (color, label) in enumerate([(MINT, "新增任务"), (ICE, "原有任务"), (GOLD, "章节传送")]):
        x = WIDTH - MARGIN - (3 - i) * 245 + 46
        draw.ellipse((x-12, 159-12, x+12, 159+12), fill=color)
        text(x+30, 158, label, 32, color)

    def position(x, y):
        return (MARGIN + MAP * (.5 + (x - frame["x"]) / frame["width"]),
                TOP + HEIGHT * (.5 + (y - frame["y"]) / frame["height"]))

    for axis, span in (("x", "width"), ("y", "height")):
        for step in range(math.ceil(frame[axis] - frame[span]/2), math.ceil(frame[axis] + frame[span]/2)):
            x, y = position(step, step)
            line = (x, TOP, x, TOP + HEIGHT) if axis == "x" else (MARGIN, y, WIDTH - MARGIN, y)
            draw.line(line, (170, 211, 254, 55 if step == 0 else 16), width=2)
    draw.rectangle((MARGIN, TOP, WIDTH - MARGIN, TOP + HEIGHT), outline="#35516b", width=3)
    coords = {key: position(x / scale, y / scale) for key, (x, y) in points.items()}
    radii = {n["id"]: MAP / frame["width"] * n.get("size", 1) * .5 for n in nodes}
    for source, target in edges:
        a, b = coords[source], coords[target]
        dx, dy = (b[0]-a[0])/math.dist(a, b), (b[1]-a[1])/math.dist(a, b)
        x, y = b[0]-dx*(radii[target]+7), b[1]-dy*(radii[target]+7)
        draw.line([a, (x-6*dx, y-6*dy)], fill=LINE, width=7)
        draw.polygon([(x, y), (x-26*dx+13*dy, y-26*dy-13*dx),
                      (x-26*dx-13*dy, y-26*dy+13*dx)], fill=LINE)

    bottom = TOP + HEIGHT
    text(MARGIN, bottom + 68, "节点索引", 38)
    text(WIDTH - MARGIN, bottom + 68, "箭头指向后续任务    ·    每格为一个坐标单位    ·    编号仅供审图",
         30, ICE, "rm")
    for index, node in enumerate(nodes):
        key = node["id"]
        x, y = coords[key]
        r = radii[key]
        link = "linked_quest" in node
        color = GOLD if link else ICE if index < first else MINT
        number = f"{index+1:02}"
        if link or node.get("shape") in {"hexagon", "diamond", "square"}:
            sides = 4 if link or node["shape"] != "hexagon" else 6
            polygon = [(x+r*math.sin(i*math.tau/sides), y+r*math.cos(i*math.tau/sides))
                       for i in range(sides)]
            draw.polygon(polygon, fill=INK, outline=color, width=7)
        else:
            draw.ellipse((x-r, y-r, x+r, y+r), fill=INK, outline=color, width=7)
        text(x, y-3, number, int(r*.74), color, "mm")
        col, row = divmod(index, rows)
        left = MARGIN + col * MAP / 4
        y = bottom + 148 + row * 62
        title = labels[node["linked_quest"]] if link else node["title"]
        title = re.sub(r"^\d+\s*·\s*", "", title)
        text(left, y, number, 32, color)
        size = 34
        while font(size).getlength(title) > MAP/4 - 118:
            size -= 1
        text(left+76, y, title, size, WHITE if color == ICE else color)
    path = out / f"{name.upper()}.png"
    canvas.save(path)
    print(path.name, canvas.size)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyhbd.ttc"))
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    base, _, overlay, _ = book.load()
    labels = {q["id"]: ch["title"] for ch in (base | overlay).values() for q in ch["quests"]}
    for chapter in overlay.values():
        render(chapter, labels, args.font, args.out)
