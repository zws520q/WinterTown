"""Three projections of the decoded structures. No game assets required."""
import argparse
import gzip
from pathlib import Path

from PIL import Image, ImageDraw

import v06_arch_preview as art
from test_v051 import decode
from v075_blueprints import SOURCE, templates
from v075_layouts import plans
from v075_annotations import Panel, circuit, plan as annotate_plan, section, text


def render(source, out, reference):
    templates(source, reference=reference)
    out.mkdir(parents=True, exist_ok=True)
    board = Image.new("RGB", (3400, 1720), art.PAPER)
    ImageDraw.Draw(board).rectangle((0, 0, 3400, 150), fill=art.INK)
    text(board, 50, 73, "冬日小镇    /    新建筑与生活工坊", 62, art.PAPER, True)
    text(board, 2270, 74, "WINTERTOWN    0.7.5      ·      10 张投影蓝图", 42, art.GOLD)
    for n, p in enumerate(plans()):
        obj = decode(gzip.decompress((source/p.name).read_bytes()))
        key = p.name[3:6].upper()
        cells = {}
        for block in obj["blocks"]:
            state = obj["palette"][block["state"]]
            cells[tuple(block["pos"])] = state["Name"].split(":")[1], state.get("Properties", {})
        extra = 360 if key in ("C13", "C15") else 0
        im = Image.new("RGB", (3240, 1600+extra), art.PAPER)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, 3240, 210), fill=art.INK)
        text(im, 58, 62, "冬日小镇    /    WINTERTOWN    0.7.5       ·       "+key, 35, art.GOLD)
        text(im, 54, 145, p.title, 64, art.PAPER, True)
        dims = " × ".join(map(str, obj["size"]))
        text(im, 1800, 71, p.style, 43, art.PAPER)
        text(im, 1800, 149, f"宽 × 高 × 深     {dims} 格       /       {len(cells):,} 方块", 37, art.GOLD)
        upper = key in ("A15", "C14")
        low = 5 if upper else 0
        high = low + (3 if key in ("C13", "C15") else 2)
        plan = {k:v for k,v in cells.items() if low <= k[1] <= high and v[0] != "chain"}
        second = cells
        desc = "东南立面"
        second_angle = 1
        if key in ("A11", "A13", "A15", "C16"):
            cutoff, desc = {"A11": (5, "钟亭与来客广场"), "A13": (4, "塔底书房剖视"),
                            "A15": (4, "首层酒廊剖视"), "C16": (4, "补给区剖视")}[key]
            second = {k:v for k,v in cells.items() if k[1] <= cutoff and v[0] != "chain"}
            second_angle = -1
        if key in ("A14", "C13", "C15"):
            low_cut = 5 if key == "A14" else 0
            second = {k:v for k,v in cells.items() if low_cut <= k[1] <= low_cut+4 and
                      (k[1] == low_cut or (2 < k[0] < 2*p.mid-2 and 3 < k[2] < obj["size"][2]-3))}
            desc = "二层展厅剖视" if low_cut else "生产线剖视"
            if key != "C15":
                second_angle = -1
            for entity in obj["entities"]:
                second[tuple(entity["blockPos"])] = (entity["nbt"]["id"].split(":")[1], {})
        if second is not cells:
            # A section removes ceiling fixings. Hide the suspended luminaires too.
            second = {k:v for k,v in second.items() if v[1].get("hanging") != "true"
                      and (key != "A14" or k[2] >= 3)}
        if key == "A11":
            second = {k:v for k,v in second.items() if k[0] != 7 or k[2] != 7 or k[1] <= 2}
        elif key == "A13":
            desc = "书房与卧室剖视"
            second = {k:v for k,v in second.items() if 5 <= k[0] <= 15 and 5 <= k[2] <= 15
                      and (not k[1] or (k[0] > 5 and k[2] > 5 and k[1] <= 3))
                      and (v[0] != "bookshelf" or k[1] == 1)}
        elif key == "A15":
            second = {k:v for k,v in second.items() if 2 <= k[0] <= 20 and 3 <= k[2] <= 19
                      and (not k[1] or (k[0] > 2 and k[2] > 3))}
        elif key == "C13":
            desc = "第 1 组分拣与满载信号剖视"
            second = {k:v for k,v in second.items() if 5 <= k[0] <= 7 and 6 <= k[2] <= 11
                      and (k[0] == 6 or k[1] == 0 or k[2] == 9 or v[0] == "belt")
                      and k[1] <= 2}
        elif key == "C15":
            desc = "转运与搅拌近景"
            second = {k:v for k,v in second.items() if 11 <= k[0] <= 16 and 6 <= k[2] <= 8}
        for i, (subset, angle, label) in enumerate(((cells,-1,"西北立面"), (second,second_angle,desc),
                    (plan,0,("上层" if upper else "首层")+"平面   ·   上北下南"))):
            x = 36+i*1060
            d.rounded_rectangle((x, 250, x+1026, 1355), radius=26, fill="#e1eceb" if i!=1 else "#ede5d7")
            text(im, x+30, 307, f"0{i+1}     {label}", 36, art.TEAL, True)
            width, height = 1010, 980
            if i == 2:
                width, height = (962, 800) if key in ("A16","C13","C15") else (665, 844)
            elif i == 1 and key in ("C13", "C15"):
                width, height = 770, 710
            panel = Panel(im, x, subset, angle, width, height)
            img = art.view(subset, angle, 2*width, 2*height, floor=low).resize(
                (width, height), Image.Resampling.LANCZOS)
            im.paste(img, panel.origin, img)
            if i == 1:
                section(panel, key)
            if i == 2:
                annotate_plan(panel, key)
            panel.finish()
            if i == 0:
                bx, by = 28+n%5*672, 185+n//5*762
                thumb = img.resize((640, 620), Image.Resampling.LANCZOS)
                ImageDraw.Draw(board).rounded_rectangle((bx, by, bx+648, by+620), 20, fill="#e1eceb")
                board.paste(thumb, (bx+4, by), thumb)
                text(board, bx+4, by+661, key+"   "+p.title, 34, art.INK, True)
                text(board, bx+4, by+715, f"{dims} 格     ·     {len(cells):,} 方块", 28, art.TEAL)
        if extra:
            circuit(im, key)
        text(im, 52, 1438+extra, p.use, 44, art.INK, True)
        text(im, 54, 1528+extra, p.name+"      /      静态示意，通行与功能待实测。", 32, art.TEAL)
        im.save(out/(Path(p.name).stem+".png"))
        print(key, im.size, len(im.info["labels"]), "labels checked")
    board.save(out/"OVERVIEW_NEW10.png")
    print("overview", board.size, len(board.info["labels"]), "labels checked")


if __name__ == "__main__":
    from v075_blueprints import REF
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--reference", type=Path, default=REF)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    render(args.source, args.out, args.reference)
