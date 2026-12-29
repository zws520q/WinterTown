"""Pillow preview cards from validated Java structures, without game assets."""

import html
import json
from pathlib import Path

import v06_arch_blueprints as bp
from PIL import Image, ImageDraw, ImageFilter, ImageFont

COLORS = {
    "e1eff6": "snow_block",
    "655b55": "andesite_casing track_station",
    "343845": "belt hopper basin cooking_pot",
    "c98946": "brass_belt_funnel cogwheel cutting_board",
    "89949c": "shaft smart_chute mechanical_mixer stove track",
    "731e21": "redstone_block",
    "b16626": "redstone_lamp brewing_stand",
    "ede1dc": "comparator",
    "725039": "spruce_planks spruce_stairs spruce_slab spruce_trapdoor",
    "4e342b": "spruce_log spruce_fence dark_oak_planks",
    "94623d": "stripped_spruce_log spruce_door barrel",
    "c99457": "oak_planks oak_trapdoor composter lectern cartography_table",
    "925637": "crafting_table smithing_table",
    "cbb69c": "white_terracotta",
    "a24939": "bricks",
    "b55b35": "cut_copper cut_copper_stairs lightning_rod",
    "888e93": "stone_bricks stone_brick_stairs stone_brick_slab chiseled_stone_bricks",
    "b1b7b9": "polished_andesite smooth_stone grindstone",
    "656878": "cobblestone furnace blast_furnace smoker",
    "344255": "deepslate_bricks anvil",
    "293046": "deepslate_tiles deepslate_tile_stairs deepslate_tile_slab",
    "d7c498": "smooth_sandstone smooth_sandstone_slab",
    "f7efcf": "oxeye_daisy",
    "282332": "black_wool coal_block chain iron_bars",
    "b8e7ee": "glass glass_pane",
    "d186ef": "purple_stained_glass amethyst_block",
    "e3443c": "poppy red_wool red_bed",
    "f6ebd1": "white_wool",
    "248999": "cyan_wool",
    "e8b449": "gold_block bell chest",
    "ffce68": "lantern glowstone campfire",
    "54e5ee": "soul_lantern",
    "4299be": "water water_cauldron",
    "ba4935": "enchanting_table",
    "9b6130": "bookshelf",
    "385b47": "spruce_leaves",
    "729755": "grass_block",
    "b5bc4b": "wheat",
    "63452f": "farmland",
    "577fec": "cornflower",
}
RGB = {b: bytes.fromhex(k) for k, v in COLORS.items() for b in v.split()}
INK = "#192d3e"
TEAL = "#09665f"
PAPER = "#fcf8ed"
GOLD = "#ecb25d"
FONT = Path("C:/Windows/Fonts/msyh.ttc")


def tint(color, m=1):
    return tuple(max(0, min(255, round(v * m))) for v in color)


def shape(block, p):
    # Pieces are local bounds (x,y,z, X,Y,Z) and material.
    def bar(x0, y0, z0, x1, y1, z1, b=block):
        return (x0, y0, z0, x1, y1, z1, b)

    def part(face, lo, hi, base, top, b=block):
        if face in ("north", "west"):
            lo, hi = 1 - hi, 1 - lo
        if face in ("north", "south"):
            return bar(0, base, lo, 1, top, hi, b)
        return bar(lo, base, 0, hi, top, 1, b)

    if block == "armor_stand":
        yield bar(0.1, 0, 0.1, 0.9, 0.08, 0.9, "stone_bricks")
        for x in (0.28, 0.62):
            yield bar(x, 0.08, 0.43, x+0.10, 1.45, 0.57, "oak_planks")
        yield bar(0.05, 1.40, 0.42, 0.95, 1.54, 0.58, "oak_planks")
        yield bar(0.44, 1.54, 0.44, 0.56, 1.92, 0.56, "oak_planks")
    elif block == "track":
        for offset in (0.12, 0.68):
            yield bar(-0.65, 0, offset, 1.65, 0.13, offset+0.18, "spruce_planks")
        for offset in (-0.5, 1.38):
            yield bar(offset, 0.13, 0, offset+0.12, 0.28, 1)
    elif block == "belt":
        yield bar(0, 0.18, 0.06, 1, 0.82, 0.94)
        yield bar(0.4, 0.82, 0.06, 0.48, 0.85, 0.94, "shaft")
    elif block == "brass_belt_funnel":
        yield part(p["facing"], 0, 0.58, 0, 0.9)
        yield part(p["facing"], 0.58, 0.62, 0.05, 0.52, "belt")
    elif block in ("cutting_board", "comparator"):
        yield bar(0.04, 0, 0.04, 0.96, 0.15, 0.96)
    elif block in ("brewing_stand", "mechanical_mixer", "cooking_pot", "basin"):
        yield bar(0.08, 0, 0.08, 0.92, 0.2 if block=="brewing_stand" else 0.72, 0.92)
        yield bar(0.4, 0, 0.4, 0.6, 0.99, 0.6, "shaft")
    elif block.endswith("_stairs"):
        top = p["half"] == "top"
        yield bar(0, 0.5 if top else 0, 0, 1, 1 if top else 0.5, 1)
        yield part(p["facing"], 0.5, 1, 0 if top else 0.5, 0.5 if top else 1)
    elif block.endswith("_slab"):
        y = 0.5 if p["type"] == "top" else 0
        yield bar(0, y, 0, 1, y + 0.5, 1)
    elif block.endswith("trapdoor") or block.endswith("_door"):
        if block.endswith("trapdoor") and p["open"] == "false":
            yield bar(0, 0, 0, 1, 0.2, 1)
        else:
            yield part(p["facing"], 0, 0.16, 0, 1)
    elif block in ("spruce_fence", "iron_bars", "glass_pane"):
        yield bar(0.39, 0, 0.39, 0.61, 1, 0.61)
        for f, (x, z) in bp.DIR.items():
            if p.get(f) == "true":
                for y, h in [(0.34, 0.15), (0.76, 0.15)] if block == bp.F else [(0, 1)]:
                    yield bar(
                        0.45 + min(0, x * 0.45),
                        y,
                        0.45 + min(0, z * 0.45),
                        0.55 + max(0, x * 0.45),
                        y + h,
                        0.55 + max(0, z * 0.45),
                    )
    elif block in ("lantern", "soul_lantern"):
        y = 0.21 if p["hanging"] == "true" else 0
        yield bar(0.25, y, 0.25, 0.75, y + 0.62, 0.75)
        yield bar(0.33, y + 0.62, 0.33, 0.67, y + 0.79, 0.67, "chain")
    elif block in ("chain", "lightning_rod"):
        yield bar(0.44, 0, 0.44, 0.56, 1, 0.56)
    elif block == "oxeye_daisy":
        yield bar(0.45, 0, 0.45, 0.55, 0.54, 0.55, "spruce_leaves")
        yield bar(0.29, 0.52, 0.29, 0.71, 0.74, 0.71)
    elif block == "wheat":
        yield bar(0.1, 0, 0.1, 0.9, 0.6, 0.9)
    elif block == "red_bed":
        yield bar(0, 0, 0, 1, 0.52, 1, "white_wool" if p["part"] == "head" else block)
    elif block in ("chest", "anvil", "lectern", "enchanting_table", "bell", "campfire"):
        yield bar(0.08, 0, 0.08, 0.92, 0.78, 0.92)
    else:
        yield bar(0, 0, 0, 1, 1, 1)


def projection(c, angle, w, h):
    # Orthographic camera at opposite corners; south (+Z) points down on the plan.
    top = angle == 0

    def project(x, y, z):
        if top:
            return x, z
        return (x - z) * 0.866 * angle, (x + z) * 0.5 * angle - y

    corners = [
        project(x + dx, y + dy, z + dz)
        for x, y, z in c
        for dx, dy, dz in ((0, 0, 0), (1, 1, 1), (1, 0, 0), (0, 0, 1), (1, 0, 1), (0, 1, 0))
    ]
    xx, yy = zip(*corners)
    scale = min((w - 36) / (max(xx) - min(xx)), (h - 36) / (max(yy) - min(yy)))
    ox = w / 2 - (max(xx) + min(xx)) * scale / 2
    oy = h / 2 - (max(yy) + min(yy)) * scale / 2

    def xy(x, y, z):
        a, b = project(x, y, z)
        return round(ox + a * scale), round(oy + b * scale)

    return xy, scale


def view(c, angle, w, h, *, floor=None):
    top = angle == 0
    xy, scale = projection(c, angle, w, h)
    canvas = Image.new("RGBA", (w, h))
    draw = ImageDraw.Draw(canvas)

    def face(points, m, b, side):
        color = tint(rgb, m)
        stroke = tint(rgb, m * 0.72)
        draw.polygon(points, fill=color, outline=stroke, width=max(1, int(scale / 32)))
        a, q, r, s = points

        def at(u, v):
            return tuple(round(i + (j - i) * u + (k - i) * v) for i, j, k in zip(a, q, s))

        def line(u, v, i, j, shade=0.77, weight=1):
            draw.line([at(u, v), at(i, j)], fill=tint(rgb, m * shade), width=weight)

        if b in (bp.G, "glass_pane", "purple_stained_glass"):
            line(0.05, 0.08, 0.94, 0.08, 1.22, 2)
            line(0.15, 0.5, 0.5, 0.15, 1.3, 2)
            line(0.34, 0.56, 0.56, 0.34, 1.3)
        elif b == "water" and props.get("level") in ("1", "8"):
            if side:
                line(0.2, 0, 0.2, 1, 1.38, 3)
                line(0.64, 0.12, 0.64, 0.82, 1.22, 2)
                line(0.85, 0.36, 0.85, 0.94, 0.85, 2)
            else:
                line(0.15, 0.25, 0.75, 0.25, 1.32, 2)
        elif b in (bp.S, bp.B, bp.D, bp.T):
            line(0, 0.5, 1, 0.5)
            line(0.25, 0, 0.25, 0.5)
            line(0.75, 0.5, 0.75, 1)
        elif b in (bp.P, bp.O, bp.SLAB, bp.STAIRS):
            for v in (0.25, 0.5, 0.75):
                line(0, v, 1, v, 0.84)
        elif b in (bp.W, bp.L, "spruce_door", "barrel", "spruce_trapdoor"):
            for u in (0.2, 0.4, 0.6, 0.8):
                line(u, 0, u, 1, 0.8)
            if b in ("barrel", "spruce_trapdoor", "spruce_door"):
                for v in (0.15, 0.85):
                    line(0, v, 1, v, 0.54, max(1, int(scale / 12)))
        elif b == "cut_copper":
            line(0, 0.5, 1, 0.5)
            line(0.5, 0, 0.5, 1)
        elif b == "bookshelf":
            for j in (0, 0.5):
                for k, col in enumerate(("#922e2c", "#d99540", "#4f7861", "#b14830", "#466586")):
                    draw.line(
                        [at(0.13 + k * 0.18, j + 0.08), at(0.13 + k * 0.18, j + 0.42)],
                        fill=col,
                        width=max(2, int(scale * 0.14)),
                    )
        elif b in ("lantern", "soul_lantern"):
            line(0.5, 0.16, 0.5, 0.84, 1.48, max(2, int(scale * 0.16)))
        elif side and b in ("furnace", "smoker", "blast_furnace"):
            draw.polygon([at(0.15, 0.4), at(0.85, 0.4), at(0.85, 0.8), at(0.15, 0.8)], fill=INK)

    def order(pos):
        x, y, z = pos
        return y + angle * (x + z), y, x

    for x, y, z in sorted(c, key=order):
        block, props = c[x, y, z]
        if top and (x, y + 1, z) in c and c[x, y + 1, z][0] in (bp.P, bp.S, bp.L, bp.D, bp.W, bp.G):
            continue
        for i, j, k, u, v, l, b in sorted(
            shape(block, props), key=lambda q: q[1] + q[4] + angle * (q[0] + q[2] + q[3] + q[5])
        ):
            rgb = tint(RGB[b], 1 + (((x * 67 + y * 43 + z * 17) % 11) - 5) * 0.009)
            if top and y == floor:
                rgb = tuple(round(0.54*v + 0.46*242) for v in rgb)
            a, d, g = x + i, y + j, z + k
            e, f, r = x + u, y + v, z + l
            if not top:
                X = e if angle == 1 else a
                Z = r if angle == 1 else g
                face([xy(X, f, g), xy(X, f, r), xy(X, d, r), xy(X, d, g)], 0.79, b, True)
                face([xy(a, f, Z), xy(e, f, Z), xy(e, d, Z), xy(a, d, Z)], 0.98, b, True)
            face([xy(a, f, g), xy(e, f, g), xy(e, f, r), xy(a, f, r)], 1.16, b, False)
        if top and block.endswith("_stairs"):
            dx, dz = bp.DIR[props["facing"]]
            center = xy(x + 0.5, y, z + 0.5)
            end = xy(x + 0.5 + 0.31 * dx, y, z + 0.5 + 0.31 * dz)
            draw.line((center, end), fill=INK, width=4)
            points = [
                xy(x + 0.5 + 0.12 * dx + s * 0.18 * dz, y, z + 0.5 + 0.12 * dz + s * 0.18 * dx)
                for s in (-1, 1)
            ]
            draw.polygon([end, *points], fill=INK)
    return canvas


def card(p, obj, n, path):
    w, h = 3000, 1440
    im = Image.new("RGB", (w, h), PAPER)
    d = ImageDraw.Draw(im)

    def label(x, y, t, s=32, col=INK, bold=False):
        f = ImageFont.truetype(str(FONT.with_name("msyhbd.ttc") if bold else FONT), s)
        d.text((x, y), t, font=f, fill=col, anchor="lm")

    d.rectangle((0, 0, w, 180), fill=INK)
    label(56, 54, f"冬日小镇    /    建筑图集      A{n:02}     ·     1.20.1", 30, GOLD)
    label(52, 122, p.title, 60, PAPER, True)
    label(1520, 66, p.style, 39, PAPER)
    dims = " × ".join(map(str, obj["size"]))
    label(1520, 127, f"宽 × 高 × 深     {dims} 格        /        {len(obj['blocks']):,} 方块", 33, GOLD)
    c = {}
    for block in obj["blocks"]:
        item = obj["palette"][block["state"]]
        c[tuple(block["pos"])] = (item["Name"].split(":")[1], item.get("Properties", {}))
    section = "观星露台  ·  上北下南" if n == 7 else "首层剖视  ·  上北下南"
    for idx, (angle, title) in enumerate(((-1, "西北  ·  正面"), (1, "东南  ·  背面"), (0, section))):
        x = 38 + idx * 986
        d.rounded_rectangle((x, 216, x + 950, 1246), radius=22, fill="#e5eeeb" if idx != 1 else "#eee7da")
        label(x + 28, 266, f"0{idx + 1}     {title}", 33, TEAL, True)
        subset = (
            c
            if angle
            else {pos: v for pos, v in c.items() if pos[1] <= p.entry[1] + 1 and v[0] != "chain"}
        )
        if not angle and n == 7:
            subset = {pos: v for pos, v in c.items() if 17 <= pos[1] <= 22}
        img = view(subset, angle, 1860, 1820).resize((930, 910), Image.Resampling.LANCZOS)
        shadow = img.getchannel("A").filter(ImageFilter.GaussianBlur(13)).point(lambda k: k // 5)
        im.paste(INK, (x + 14, 327, x + 944, 1237), shadow)
        im.paste(img, (x + 10, 310), img)
    label(52, 1312, p.use, 42, INK, True)
    label(54, 1390, p.name + "       /       方块示意图，实际材质与光影以游戏为准。", 30, TEAL)
    im.save(path)


def render(folder, out):
    out.mkdir(parents=True, exist_ok=True)
    states = bp.expand(json.loads(bp.REF.read_bytes()))
    manifest = json.loads((folder / "manifest.json").read_bytes())
    sections = []
    for n, p in enumerate(bp.plans(), 1):
        raw, obj = bp.structure(p, states)
        data = (folder / p.name).read_bytes()
        row = bp.catalog(p, obj, data)
        bp.require(bp.gzip.decompress(data) == raw and manifest[p.name] == row, p.name)
        file = p.name.replace(".nbt", ".png")
        card(p, obj, n, out / file)
        dims = " × ".join(map(str, obj["size"]))
        rows = "".join(
            f"<tr><td>{html.escape(k)}</td><td>{v}</td></tr>"
            for k, v in list(row["生存材料"].items())[:8]
        )
        sections.append(f"""<article id="a{n}"><a href="{file}"><img src="{file}"
          alt="{p.title}的正面、背面与{'观星露台俯视图' if n == 7 else '首层剖视图'}" width="3000" height="1440"></a>
          <section><div><h2>{n:02}　{p.title}</h2><code>{p.name}</code>
          <p>{dims} 格（宽 × 高 × 深） · {len(obj["blocks"])} 方块</p>
          <p>{p.style}</p><p>{p.use}</p><a href="#top">返回目录 ↑</a></div>
          <table><caption>用量最高的八种材料</caption>{rows}</table></section></article>""")
        print(file, flush=True)
    nav = "".join(f'<a href="#a{i}">{i:02} {p.title}</a>' for i, p in enumerate(bp.plans(), 1))
    (out / "index.html").write_text(
        """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
      <meta name="viewport" content="width=device-width, initial-scale=1">
      <title>冬日小镇 · 建筑图集</title><style>
      body{margin:4vw auto;background:#e4ece9;color:#192d3e;font:18px/1.65 "Microsoft YaHei",sans-serif;width:min(94%,1600px)}
      article{margin:2em 0;background:#fcf8ed;border-radius:14px;overflow:hidden}
      section,nav{display:flex;justify-content:space-between;gap:1em;flex-wrap:wrap}
      section{padding:2% 4%}nav a{flex:1 1 260px}a{color:#09665f}
      table{border-collapse:collapse;min-width:320px;width:38%}caption{text-align:left;font-weight:bold}
      td{border-bottom:1px solid #ddd}td+td{text-align:right}img{width:100%;height:auto}
      </style><body id="top"><h1>冬日小镇　/　建筑图集</h1>
      <p>点击图片查看原图。北侧为入口，尺寸含挑檐。门和床按件计，水源可重复取水，农作物按种子计。
      仅作结构示意，空地须先清理，液体和作物建议最后手动补放。</p><nav>"""
        + nav
        + "</nav>"
        + "".join(sections)
        + "</body></html>",
        encoding="utf8",
    )
