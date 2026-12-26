"""WinterTown Java 1.20.1 structures. X east, Z south, entries face north.

py -3 tools/v06_arch_blueprints.py generate [--output DIR]
py -3 tools/v06_arch_blueprints.py preview [--output DIR] [--preview DIR]
Use --registry PATH on generate to refresh the offline Forge state reference.
"""

import argparse
import gzip
import hashlib
import itertools
import json
from collections import Counter
from pathlib import Path

from v051_schematics import GATE, ROOT, require, state, structure

SRC = ROOT / "client/schematics/wintertown_arch"
REF = Path(__file__).with_name("v06_arch_states.json")
PREVIEW = GATE.parent / "v06-blueprints/arch-previews"
DIR = dict(north=(0, -1), east=(1, 0), south=(0, 1), west=(-1, 0))
S, D, P, L = "stone_bricks", "deepslate_bricks", "spruce_planks", "stripped_spruce_log"
B, T, O, W = "bricks", "deepslate_tiles", "oak_planks", "spruce_log"
F, G, H = "spruce_fence", "glass", "lantern"
STAIRS = "spruce_stairs"
SLAB = "spruce_slab"
ROOF = "deepslate_tile_stairs"
NAMES = dict(
    zip(
        (S, D, P, L, B, T, O, W, F, G, H, STAIRS, SLAB, ROOF),
        "石砖 深板岩砖 云杉木板 去皮云杉原木 红砖块 深板岩瓦 橡木木板 云杉原木 云杉木栅栏 玻璃 灯笼 云杉木楼梯 云杉木台阶 深板岩瓦楼梯".split(),
        strict=True,
    )
)
NAMES.update(
    dict(
        spruce_door="云杉木门",
        spruce_trapdoor="云杉木活板门",
        red_bed="红色床",
        furnace="熔炉",
        crafting_table="工作台",
        chest="箱子",
        barrel="木桶",
        campfire="营火",
        chain="锁链",
        water="水源",
        farmland="泥土（锄成耕地）",
        wheat="小麦种子",
        composter="堆肥桶",
        grindstone="砂轮",
        smoker="烟熏炉",
        bookshelf="书架",
        cut_copper="切制铜块",
        iron_bars="铁栏杆",
        cut_copper_stairs="切制铜楼梯",
        white_terracotta="白色陶瓦",
        bell="钟",
        black_wool="黑色羊毛",
        gold_block="金块",
        anvil="铁砧",
        smithing_table="锻造台",
        coal_block="煤炭块",
        water_cauldron="炼药锅（装满水）",
        amethyst_block="紫水晶块",
        purple_stained_glass="紫色染色玻璃",
        enchanting_table="附魔台",
        soul_lantern="灵魂灯",
        stone_brick_stairs="石砖楼梯",
        spruce_leaves="云杉树叶",
        glowstone="荧石",
        cyan_wool="青色羊毛",
        red_wool="红色羊毛",
        white_wool="白色羊毛",
        polished_andesite="磨制安山岩",
        grass_block="草方块",
        poppy="虞美人",
        cornflower="矢车菊",
        lectern="讲台",
        cartography_table="制图台",
        stone_brick_slab="石砖台阶",
        cobblestone="圆石",
        blast_furnace="高炉",
        oak_trapdoor="橡木活板门",
        chiseled_stone_bricks="錾制石砖",
        smooth_stone="平滑石头",
        glass_pane="玻璃板",
        lightning_rod="避雷针",
    )
)


class Plan:
    def __init__(self, slug, title, style, use, entry, cut=4):
        self.name = f"wt_{slug}.nbt"
        self.title, self.style, self.use = title, style, use
        self.entry, self.cut = entry, cut
        self.cells, self.reserve = {}, {}

    def put(self, x, y, z, block, **props):
        if block is None:
            self.cells.pop((x, y, z), None)
        else:
            if block == "spruce_leaves":
                props["persistent"] = "true"
            self.cells[x, y, z] = ("minecraft:" + block, props)

    def box(self, x, y, z, u, v, w, block, **props):
        require(x <= u and y <= v and z <= w, self.name)
        for i, j, k in itertools.product(range(x, u + 1), range(y, v + 1), range(z, w + 1)):
            self.put(i, j, k, block, **props)

    def deck(self, x, z, u, w, floor=P, rim=S, y=0):
        self.box(x, y, z, u, y, w, rim)
        self.box(x + 1, y, z + 1, u - 1, y, w - 1, floor)

    def frame(self, x, z, u, w, base, top, wall, post=L, beam=W):
        for i in (x, u):
            self.box(i, base, z, i, top, w, wall)
            self.box(i, top, z, i, top, w, beam, **(dict(axis="z") if beam == W else {}))
        for k in (z, w):
            self.box(x, base, k, u, top, k, wall)
            self.box(x, top, k, u, top, k, beam, **(dict(axis="x") if beam == W else {}))
            for i in (x, u):
                self.box(i, base, k, i, top, k, post)

    def gable(self, x, z, u, w, y, tile=ROOF, fill=P, along=False):
        # One-block overhang on all four edges. Ridge is solid, eaves have fascia.
        if along:
            x, z, u, w = z, x, w, u
        for i in range(x - 1, u + 2):
            rise = min(i - x + 1, u + 1 - i)
            mid = 2 * i == x + u
            face = ("south" if along else "east") if 2 * i < x + u else ("north" if along else "west")
            for k in range(z - 1, w + 2):
                a, b = (k, i) if along else (i, k)
                edge = k in (z - 1, w + 1)
                if rise and k in (z, w):
                    self.box(a, y, b, a, y + rise - 1, b, L if mid else fill)
                    if rise >= 3 and abs(2 * i - x - u) == 2:
                        self.box(a, y, b, a, y + 1, b, G)
                if mid:
                    self.put(a, y + rise, b, W, axis="x" if along else "z")
                else:
                    self.put(a, y + rise, b, STAIRS if edge and tile == ROOF else tile, facing=face)
                if edge and rise:
                    self.put(a, y + rise - 1, b, W, axis="x" if along else "z")

    def door(self, x, z, y=1):
        for j, half in enumerate(("lower", "upper")):
            self.put(x, y + j, z, "spruce_door", half=half, facing="south")

    def shutter(self, x, y, z, face):
        self.put(x, y, z, "spruce_trapdoor", facing=face, open="true")

    def side_windows(self, x, u, centers, y=2):
        for a, d, face in ((x, -1, "west"), (u, 1, "east")):
            for k in centers:
                self.box(a, y, k - 1, a, y + 1, k + 1, G)
                self.box(a + d, y - 1, k - 1, a + d, y - 1, k + 1, SLAB, type="top")
                for b in (k - 2, k + 2):
                    for j in (y, y + 1):
                        self.shutter(a + d, j, b, face)

    def hang(self, x, z, start, stop, light=H):
        if start > stop + 1:
            self.box(x, stop + 1, z, x, start - 1, z, "chain")
        self.put(x, stop, z, light, hanging="true")

    def post(self, x, z, y=0, h=3):
        self.put(x, y + 1, z, S)
        self.box(x, y + 2, z, x, y + h, z, F)
        self.put(x, y + h + 1, z, H)

    def table(self, x, z, y=1):
        self.put(x, y, z, F)
        self.put(x, y + 1, z, SLAB)
        for d, f in ((-1, "west"), (1, "east")):
            self.put(x + d, y, z, STAIRS, facing=f)

    def hearth(self, x, z, top):
        self.box(x - 1, 1, z, x + 1, 3, z, B)
        self.box(x, 4, z, x, top, z, B)
        self.put(x, 1, z, "campfire")
        self.put(x, 2, z, None)
        self.put(x, top + 1, z, "campfire")
        for d in (-1, 1):
            self.put(x + d, 4, z, "stone_brick_stairs", facing="east" if d < 0 else "west")

    def connect(self):
        for (x, y, z), (key, props) in self.cells.items():
            if key.split(":")[1] in (F, "iron_bars", "glass_pane"):
                for side, (a, b) in DIR.items():
                    other = self.cells.get((x + a, y, z + b), ("",))[0].split(":")[-1]
                    if other in (
                        key.split(":")[1],
                        S,
                        D,
                        L,
                        W,
                        B,
                        T,
                        O,
                        P,
                        G,
                        "cut_copper",
                        "white_terracotta",
                    ):
                        props[side] = "true"


def cabin():
    p = Plan(
        "a01_nordic_cabin",
        "北欧原木暖冬木屋",
        "石基、去皮云杉与深板岩陡顶",
        "双人开局。将门前石阶接入村道，壁炉前留空。",
        (5, 1, 2),
    )
    p.deck(1, 1, 11, 11)
    p.frame(2, 3, 10, 11, 1, 5, P)
    p.gable(2, 3, 10, 11, 5)
    p.side_windows(2, 10, [6])
    p.door(5, 3)
    p.box(7, 1, 2, 9, 1, 2, L, axis="x")
    for x in (3, 9):
        p.box(x, 0, 12, x + 1, 0, 12, S)
        p.box(x, 1, 12, x + 1, 1, 12, "spruce_leaves")
    p.box(7, 2, 2, 9, 3, 2, G)
    p.box(7, 1, 3, 9, 3, 3, None)
    p.box(7, 4, 2, 9, 4, 2, STAIRS, facing="south")
    for x in (6, 10):
        for y in (2, 3):
            p.shutter(x, y, 2, "north")
    p.box(3, 4, 1, 6, 4, 2, SLAB, type="top")
    for x in (3, 6):
        p.box(x, 1, 1, x, 3, 1, F)
    p.put(4, 4, 2, W, axis="z")
    p.hang(4, 2, 4, 3)
    p.box(4, 2, 11, 6, 3, 11, G)
    for x in (3, 4):
        for z, part in ((9, "foot"), (10, "head")):
            p.put(x, 1, z, "red_bed", part=part, facing="south")
    p.hearth(8, 10, 10)
    for z, b in enumerate(("crafting_table", "furnace", "chest"), 5):
        p.put(3, 1, z, b, **({} if z == 5 else dict(facing="east")))
    p.table(7, 6)
    p.box(2, 5, 8, 10, 5, 8, W, axis="x")
    p.hang(6, 8, 5, 4)
    p.post(11, 10)
    return p


def greenhouse():
    p = Plan(
        "a02_winter_greenhouse",
        "拱顶冬日玻璃暖房",
        "云杉拱肋、通透玻璃与双排农床",
        "四季农事。先铺田埂再注水播种，冬季按季节模组规则保温。",
        (7, 1, 1),
    )
    p.deck(1, 1, 13, 17, O)
    p.frame(2, 2, 12, 16, 1, 4, G)
    p.door(7, 2)
    for x in (6, 8):
        p.box(x, 1, 2, x, 4, 2, L)
    for z in range(1, 18):
        rib = z in (2, 6, 10, 14, 16)
        for x in range(1, 14):
            h = 8 - (0, 0, 0, 1, 2, 3, 4)[abs(7 - x)]
            p.put(x, h, z, W if rib else G, **(dict(axis="x") if rib else {}))
            if z in (2, 16) and h > 5:
                p.box(x, 5, z, x, h - 1, z, G)
        if rib:
            for x in (2, 12):
                p.box(x, 1, z, x, 4, z, L)
            p.hang(7, z, 8, 4 if z not in (2, 16) else 6)
    for x in (4, 10):
        for z in (6, 12):
            p.box(x - 1, 0, z - 2, x + 1, 0, z + 2, "farmland", moisture="7")
            p.box(x - 1, 1, z - 2, x + 1, 1, z + 2, "wheat", age="5")
            p.put(x, 0, z, "water")
            p.put(x, 1, z, None)
            p.hang(x, z, 7, 3)
        p.put(x, 1, 15, "composter")
        p.put(x, 1, 3, "barrel")
    for z in (1, 17):
        for x in (3, 11):
            p.put(x, 1, z, H)
    p.box(6, 1, 15, 8, 1, 15, P)
    for x, b in enumerate(("grindstone", "oak_trapdoor", "barrel"), 6):
        p.put(x, 2, 15, b)
    return p


def tavern():
    p = Plan(
        "a03_tavern_kitchen",
        "小镇暖冬酒馆与厨房",
        "半木白墙、双层挑廊与红砖烟囱",
        "联机聚餐。东侧直梯通二层包厢与临街阳台。",
        (8, 1, 3),
        5,
    )
    p.deck(1, 1, 15, 15, O)
    p.frame(2, 4, 14, 15, 1, 5, S)
    p.deck(2, 2, 14, 15, P, W, 5)
    p.frame(2, 4, 14, 15, 6, 10, "white_terracotta")
    p.gable(2, 4, 14, 15, 10, fill="white_terracotta")
    for y in (1, 6):
        p.door(8, 4, y)
        p.side_windows(2, 14, [7, 12], y + 1)
        for z in (4, 15):
            for x in (6, 10):
                p.box(x, y, z, x, y + 3, z, L)
            for x in (3, 11):
                p.box(x, y + 1, z, x + 2, y + 2, z, "glass_pane")
        p.box(2, y, 9, 2, y + 3, 9, W)
        p.box(14, y, 9, 14, y + 3, 9, W)
    for x in (3, 6, 10, 13):
        p.box(x, 1, 2, x, 4, 2, L)
        p.put(x, 6, 2, W)
        p.put(x, 7, 2, H)
    p.box(2, 6, 2, 14, 6, 2, F)
    for x in (2, 14):
        p.put(x, 6, 3, F)
    p.box(12, 5, 0, 12, 5, 2, W, axis="z")
    p.put(12, 4, 0, "barrel", facing="north")
    p.hang(12, 0, 4, 3)
    for i in range(5):
        p.box(12, i + 1, 9 + i, 13, i + 1, 9 + i, STAIRS, facing="south")
        if i >= 1 and i < 4:
            p.box(12, 5, 9 + i, 13, 5, 9 + i, None)
    p.box(11, 6, 11, 11, 6, 13, F)
    p.box(5, 1, 9, 5, 1, 13, W, axis="z")
    p.box(5, 2, 9, 5, 2, 13, SLAB)
    for z, b in enumerate(("barrel", "smoker", "furnace", "crafting_table", "barrel"), 9):
        p.put(3, 1, z, b, **({} if z == 12 else dict(facing="east")))
    p.hearth(8, 14, 18)
    for y in (1, 6):
        for z in (6, 10):
            p.table(9, z, y)
    for z in (7, 12):
        p.table(4, z, 6)
        p.box(2, 10, z, 14, 10, z, W, axis="x")
        for x in (6, 10):
            p.hang(x, z, 10, 9)
            p.hang(x, z, 5, 4)
    # Paired cross-gabled dormers on both pitches.
    for x, step in ((2, 1), (14, -1)):
        for z in (7, 12):
            inner = x + 3 * step
            p.gable(min(x, inner), z - 1, max(x, inner), z + 1, 13, along=True)
            for k in (-1, 0, 1):
                for n in range(3):
                    a = x + n * step
                    p.box(a, 11 + n, z + k, a, 13, z + k, L if k else None)
            p.box(x, 11, z, x, 13, z, G)
            p.put(x - step, 10, z, SLAB, type="top")
    p.box(3, 6, 9, 6, 7, 9, "bookshelf")
    p.hang(8, 3, 5, 4)
    return p


def workshop():
    p = Plan(
        "a04_steampunk_workshop",
        "红砖蒸汽机械工坊",
        "双跨锯齿铜顶、深板岩勒脚与铁窗",
        "中间九格宽厂线，顶端留轴。铜可逐段铺设，按需涂蜡。",
        (9, 1, 1),
        6,
    )
    p.deck(1, 1, 17, 21, "polished_andesite", D)
    p.frame(2, 2, 16, 20, 1, 8, B, D, D)
    for x in (2, 16):
        p.box(x, 1, 2, x, 2, 20, D)
        for z in (2, 8, 14, 20):
            p.box(x, 1, z, x, 8, z, D)
            p.box(x + (1 if x == 16 else -1), 1, z, x + (1 if x == 16 else -1), 3, z, S)
        for z in (5, 11, 17):
            p.box(x, 3, z - 2, x, 6, z + 2, G)
            p.box(x, 3, z, x, 6, z, "iron_bars")
    for z in (2, 20):
        for x in (4, 12):
            p.box(x, 2, z, x + 2, 6, z, G)
            p.box(x + 1, 2, z, x + 1, 6, z, "iron_bars")
        p.box(7, 1, z, 11, 5, z, None)
        p.box(6, 6, z, 12, 6, z, D)
        p.box(7, 7, z, 11, 7, z, "cut_copper")
    for x in range(1, 18):
        d = (x - 1) % 8
        h = 9 + d // 2
        for z in range(1, 22):
            p.put(
                x,
                h,
                z,
                "cut_copper_stairs" if d % 2 else "cut_copper",
                **(dict(facing="east") if d % 2 else {}),
            )
            if z in (2, 20) and h > 9:
                p.box(x, 9, z, x, h - 1, z, B)
            if d == 7:
                p.box(x, 9, z, x, 11, z, D if z % 6 == 2 or z in (1, 21) else G)
    for z in (5, 11, 17):
        p.box(2, 8, z, 16, 8, z, D)
        for x in (4, 14):
            p.hang(x, z, 8, 5)
    for x in (4, 14):
        for z in (1, 21):
            p.post(x, z)
    for z, h in ((16, 15), (19, 17)):
        p.box(3, 1, z, 4, h, z + 1, B)
        for y in (7, h - 2, h):
            p.box(3, y, z, 4, y, z + 1, D)
        p.put(3, h + 1, z, "campfire")
    for i, b in enumerate(("crafting_table", "blast_furnace", "barrel")):
        p.put(15, 1, 6 + i, b)
    p.reserve["产线与传动轴"] = [5, 1, 3, 13, 7, 19]
    return p


def clock(p, x, y, z):
    for a in range(-2, 3):
        for b in range(-2, 3):
            p.put(x + a, y + b, z, D if a * a + b * b >= 5 else "white_wool")
    for a, b in ((0, 1), (1, 0)):
        p.put(x + a, y + b, z, "black_wool")
    p.put(x, y, z, "gold_block")


def station():
    p = Plan(
        "a05_clock_train_station",
        "冬日时钟列车站台",
        "暖铜时标、长跨雨棚与木石站房",
        "站房在西侧。沿南北向铺轨，轨面与两边月台高度按列车调整。",
        (4, 1, 2),
        5,
    )
    p.deck(0, 0, 24, 16, "polished_andesite", S)
    p.box(10, 0, 0, 14, 0, 16, "cobblestone")
    for x in (9, 15):
        p.box(x, 0, 0, x, 0, 16, "smooth_stone")
    p.frame(1, 3, 7, 10, 1, 5, B)
    p.frame(1, 3, 7, 10, 6, 12, "white_terracotta", W)
    p.deck(1, 3, 7, 10, y=5)
    p.door(4, 3)
    p.box(7, 2, 5, 7, 3, 8, G)
    p.box(1, 2, 5, 1, 3, 8, G)
    p.box(3, 2, 10, 5, 3, 10, G)
    for x in (1, 7):
        p.box(x, 7, 5, x, 10, 8, "glass_pane")
    for z in (3, 10):
        clock(p, 4, 9, z)
    p.gable(1, 3, 7, 10, 12)
    p.put(4, 17, 6, "lightning_rod", facing="up")
    p.box(2, 1, 8, 6, 1, 8, "barrel", facing="north")
    p.put(2, 1, 6, "cartography_table")
    p.hang(4, 6, 5, 4)
    p.box(2, 12, 6, 6, 12, 6, W, axis="x")
    p.hang(4, 6, 12, 10)
    for x in (8, 17, 23):
        for z in (1, 6, 11, 15):
            p.box(x, 1, z, x, 2, z, D)
            p.box(x, 3, z, x, 7, z, W)
            for dx in (-1, 1):
                p.put(x + dx, 7, z, W, axis="x")
            p.hang(x + 1, z, 7, 5)
    for x in range(8, 25):
        h = 8 + max(0, 4 - abs(13 - x) // 2)
        p.box(x, h, 0, x, h, 16, "cut_copper" if x in (8, 13, 18, 24) else T)
        for z in (1, 6, 11, 15):
            p.box(x, 8, z, x, h, z, W, axis="x")
    for x, f in ((8, "west"), (17, "east")):
        for z in (2, 7, 12):
            p.box(x, 1, z, x, 1, z + 2, STAIRS, facing=f)
    for x in (2, 6):
        p.post(x, 1)
    p.post(2, 14)
    p.reserve["南北向五格轨道"] = [10, 1, 0, 14, 7, 16]
    return p


def smithy():
    p = Plan(
        "a06_tinkers_smithy",
        "匠魂红砖铁匠锻造铺",
        "敞口木棚、砖烟道与石砌工具房",
        "西侧五格方台供冶炼炉，先留检修通道，东侧水槽淬火。",
        (7, 1, 1),
        5,
    )
    p.deck(1, 1, 14, 15, "cobblestone", D)
    p.frame(2, 10, 13, 15, 1, 5, S, B)
    p.gable(2, 10, 13, 15, 5, along=True, fill=B)
    p.door(8, 10)
    for x in (4, 10):
        p.box(x, 2, 10, x + 1, 3, 10, G)
        p.box(x, 2, 15, x + 1, 3, 15, G)
    for x in (2, 13):
        for z in (2, 8):
            p.box(x, 1, z, x, 2, z, B)
            p.box(x, 3, z, x, 6, z, W)
            p.hang(x, z + 1, 6, 4)
        p.box(x, 6, 2, x, 6, 10, W, axis="z")
    for z in range(1, 10):
        h = 6 + (z - 1) // 3
        p.box(1, h, z, 14, h, z, T)
        if z in (1, 4, 7):
            p.box(1, h, z, 14, h, z, ROOF, facing="south")
        if z in (2, 5, 8):
            p.box(2, 6, z, 13, h, z, L, axis="x")
            p.hang(9, z, 6, 4)
    p.box(4, 0, 3, 8, 0, 7, S)
    p.reserve["冶炼炉"] = [4, 1, 3, 8, 5, 7]
    for z, b in enumerate(
        ("anvil", "smithing_table", "water_cauldron", "water_cauldron", "grindstone"), 3
    ):
        p.put(11, 1, z, b, **(dict(level="3") if b == "water_cauldron" else {}))
    p.box(3, 1, 12, 5, 1, 14, W, axis="z")
    p.box(4, 2, 12, 4, 2, 14, W, axis="z")
    p.box(10, 1, 13, 12, 2, 14, "coal_block")
    p.hearth(6, 9, 10)
    p.box(2, 5, 13, 13, 5, 13, W, axis="x")
    p.hang(8, 13, 5, 4)
    return p


def tower():
    p = Plan(
        "a07_starlight_magic_tower",
        "星穹尖顶魔法塔",
        "八角石塔、紫晶尖顶与青焰观星台",
        "沿西侧内墙旋梯登顶，外圈无顶观星，中央附魔。",
        (9, 1, 2),
        5,
    )

    # Chamfered rings. A wider deck at level ten leaves a clear sky at the rim.
    def inside(a, b, r):
        return max(abs(a), abs(b)) <= r and abs(a) + abs(b) <= r + r // 2

    for x in range(19):
        for z in range(19):
            a, b = x - 9, z - 9
            for y, r in ((0, 7), (5, 6), (10, 9)):
                if inside(a, b, r):
                    edge = not inside(a, b, r - 1)
                    p.put(x, y, z, D if edge else (S if y == 0 else P))
                    if edge and y == 10:
                        p.put(x, 11, z, "amethyst_block" if (x + z) % 4 == 0 else D)
            if inside(a, b, 6) and not inside(a, b, 5):
                for y in range(1, 10):
                    window = (a == 0 or b == 0 or abs(a) == abs(b)) and y % 5 in (2, 3, 4)
                    p.put(x, y, z, "purple_stained_glass" if window else D if y in (1, 5, 9) else S)
            for y, r in enumerate((6, 5, 5, 4, 4, 3, 3, 2, 2, 1, 1, 0), 15):
                if inside(a, b, r) and (not r or not inside(a, b, r - 1)):
                    p.put(x, y, z, "amethyst_block" if y in (16, 21, 26) else T)
                    if r and y % 2:
                        p.put(x, y + 1, z, T)
    p.door(9, 3)
    for x, z in ((2, 9), (16, 9), (6, 2), (12, 2), (9, 16)):
        p.post(x, z)
    for x, z in ((5, 6), (5, 12), (13, 6), (13, 12), (6, 5), (12, 5), (6, 13), (12, 13)):
        p.box(x, 11, z, x, 15, z, D)
        p.put(x, 14, z, "amethyst_block")
    for x, z in ((2, 6), (2, 12), (16, 6), (16, 12), (6, 2), (12, 2), (6, 16), (12, 16)):
        p.put(x, 11, z, S)
        p.put(x, 12, z, "soul_lantern")
    # Four runs around a central shaft with full, level turning landings.
    for x, z, y, n, f in (
        (6, 8, 1, 3, "south"),
        (7, 11, 4, 2, "east"),
        (10, 11, 6, 2, "east"),
        (12, 10, 8, 3, "north"),
    ):
        dx, dz = DIR[f]
        for i in range(n):
            a, b, j = x + dx * i, z + dz * i, y + i
            p.box(a, j, b, a, j + 3, b, None)
            p.box(a, 1 if j <= 5 else 6, b, a, j, b, S)
            p.put(a, j, b, "stone_brick_stairs", facing=f)
    for x, y, z in ((6, 3, 11), (12, 7, 11)):
        p.box(x, 1 if y == 3 else 6, z, x, y, z, S)
        p.box(x, y + 1, z, x, y + 3, z, None)
    for y in (1, 6):
        p.box(8, y, 14, 10, y + 1, 14, "bookshelf")
        p.put(9, y, 8, "lectern")
        for x in (7, 11):
            p.hang(x, 7, y + 4, y + 3)
    for x, z in ((4, 9), (14, 9), (9, 4), (9, 14)):
        p.put(x, 15, z, D)
        p.hang(x, z, 15, 13, "soul_lantern")
    p.put(9, 11, 9, "enchanting_table")
    p.box(3, 15, 9, 15, 15, 9, D)
    p.hang(9, 9, 15, 14)
    p.put(9, 27, 9, "lightning_rod", facing="up")
    return p


def warehouse():
    p = Plan(
        "a08_central_warehouse",
        "城镇中央大仓与交易大厅",
        "对称木石山墙、三色摊篷与通高货廊",
        "西侧沿纵深安装九格长保险库，东侧分类售货，中庭通车。",
        (10, 1, 1),
        6,
    )
    p.deck(1, 1, 19, 21, O, S)
    p.frame(2, 2, 18, 20, 1, 8, P)
    p.gable(2, 2, 18, 20, 8, fill="white_terracotta")
    for x in (2, 18):
        for z in (2, 8, 14, 20):
            p.box(x, 1, z, x, 8, z, W)
            p.box(x - 1, 1, z, x + 1, 2, z, S)
        for z in (4, 10, 16):
            p.box(x, 4, z, x, 6, z + 2, "glass_pane")
    for z in (2, 20):
        for x in (5, 13):
            p.box(x, 3, z, x + 2, 6, z, G)
        p.box(8, 1, z, 12, 5, z, None)
        for x in (7, 13):
            p.box(x, 1, z, x, 7, z, L)
        p.box(7, 6, z, 13, 6, z, W, axis="x")
        p.put(10, 7, z, "gold_block")
        for x in (6, 14):
            p.post(x, 1 if z == 2 else 21)
    for z in (4, 10, 16):
        p.box(2, 8, z, 18, 8, z, W, axis="x")
        for x in (6, 10, 14):
            p.hang(x, z, 8, 6)
    for z, c in zip((4, 10, 16), ("cyan_wool", "red_wool", "cyan_wool")):
        p.box(16, 1, z, 17, 3, z + 2, "barrel", facing="west")
        p.box(13, 1, z, 13, 1, z + 2, P)
        for i in range(3):
            p.box(13, 4, z + i, 16, 4, z + i, c if i % 2 == 0 else "white_wool")
        for k in (z, z + 2):
            p.box(13, 2, k, 13, 3, k, F)
        p.put(13, 2, z + 1, H)
    for z in (4, 10, 16):
        for x in (5, 14):
            for k in range(2):
                y = 8 + min(x + k - 1, 19 - x - k)
                p.box(x + k, y, z, x + k, y, z + 2, G)
    for z in (3, 8, 14, 19):
        for x in range(1, 20):
            y = 8 + min(x - 1, 19 - x)
            p.put(x, y + 1, z, L, axis="x")
            p.put(x, y, z, W, axis="x")
    for z in (1, 21):
        p.box(7, 8, z, 13, 8, z, W, axis="x")
        for x in (8, 12):
            p.box(x, 9, z, x, 12, z, L)
        p.box(9, 10, z, 11, 12, z, G)
        p.box(10, 9, z, 10, 14, z, W)
        p.box(8, 11, z, 12, 11, z, L, axis="x")
    p.box(4, 0, 6, 6, 0, 14, "smooth_stone")
    p.reserve["物品保险库"] = [4, 1, 6, 6, 3, 14]
    p.reserve["中央货运通道"] = [8, 1, 2, 12, 5, 20]
    for z in (4, 16):
        p.box(4, 1, z, 6, 2, z, "barrel", facing="south" if z == 4 else "north")
    return p


def pier():
    p = Plan(
        "a09_lakeside_fishing_pier",
        "湖畔高脚钓鱼小屋与栈桥",
        "高脚木桩、侧向山墙与茶歇露台",
        "北接岸，桩底对齐湖床，水面建议在第二层。南端留出抛竿水域。",
        (7, 4, 3),
        7,
    )
    p.deck(1, 3, 14, 14, P, W, 3)
    p.box(6, 3, 0, 8, 3, 3, O)
    p.box(6, 3, 14, 8, 3, 24, O)
    p.deck(3, 22, 11, 26, O, W, 3)
    for x, z in itertools.chain(
        itertools.product((1, 6, 10, 14), (3, 9, 14)),
        itertools.product((6, 8), (0, 18)),
        itertools.product((3, 11), (22, 26)),
    ):
        p.box(x, 0, z, x, 3, z, W)
    p.frame(2, 5, 10, 12, 4, 8, O)
    p.gable(2, 5, 10, 12, 8, along=True)
    p.door(7, 5, 4)
    p.box(4, 5, 5, 5, 6, 5, G)
    p.box(4, 5, 12, 8, 6, 12, G)
    p.side_windows(2, 10, [8], 5)
    p.box(3, 4, 10, 5, 4, 11, "barrel", facing="up")
    p.put(3, 4, 6, "crafting_table")
    p.put(3, 4, 7, "smoker", facing="east")
    p.box(6, 8, 5, 6, 8, 12, W, axis="z")
    p.hang(6, 8, 8, 7)
    p.table(12, 11, 4)
    for z in (3, 14):
        for x in (1, 14):
            p.post(x, z, 3)
    for x in (6, 8):
        p.post(x, 18, 3)
    for x in (3, 11):
        p.post(x, 22, 3)
    p.box(4, 4, 24, 4, 4, 25, "barrel", facing="up")
    p.box(14, 4, 4, 14, 4, 13, F)
    for x in (2, 9):
        p.box(x, 4, 14, x + 4 if x == 9 else 5, 4, 14, F)
    return p


def plaza():
    p = Plan(
        "a10_town_plaza_fountain",
        "冬日小镇中心广场与钟楼喷泉",
        "十字石道、四角园圃与铜顶报时亭",
        "四向集会。中心石台可换传送石碑，南侧钟亭设公告讲台。",
        (12, 1, 0),
        5,
    )
    p.deck(0, 0, 24, 24, "grass_block", S)
    for x in range(25):
        for z in range(25):
            a, b = abs(x - 12), abs(z - 12)
            if min(a, b) <= 3 or a + b <= 10:
                p.put(
                    x,
                    0,
                    z,
                    D
                    if min(a, b) == 3 or a + b == 10
                    else "polished_andesite"
                    if (x + z) % 2
                    else "smooth_stone",
                )
            if max(a, b) <= 4 and a + b <= 6:
                edge = max(a, b) == 4 or a + b == 6
                p.put(x, 0, z, S)
                p.put(x, 1, z, "chiseled_stone_bricks" if edge else "water")
    p.box(11, 1, 11, 13, 2, 13, S)
    for x, z in ((11, 11), (11, 13), (13, 11), (13, 13)):
        p.put(x, 3, z, H)
    p.box(12, 3, 12, 12, 5, 12, "chiseled_stone_bricks")
    p.put(12, 5, 12, "glowstone")
    p.put(12, 6, 12, "water")
    for x, z in itertools.product((4, 20), repeat=2):
        p.deck(x - 2, z - 2, x + 2, z + 2, "grass_block", S, 1)
        for i, k in itertools.product((-1, 0, 1), repeat=2):
            p.put(x + i, 2, z + k, "poppy" if (i + k) % 2 else "cornflower")
        p.post(x, z, 1, 4)
        for dx, dz in DIR.values():
            p.put(x + 2 * dx, 2, z + 2 * dz, "spruce_leaves")
            p.put(x + dx, 5, z + dz, W, axis="x" if dx else "z")
            p.hang(x + dx, z + dz, 5, 4)
    for x in (2, 22):
        for z in (8, 16):
            p.post(x, z)
    for x in (8, 16):
        p.box(x, 5, 19, x, 5, 23, W, axis="z")
        for z in (19, 23):
            p.box(x, 1, z, x, 5, z, L)
            p.hang(x, z - 1, 5, 4)
            p.put(x, 5, z - 1, W)
    p.gable(8, 19, 16, 23, 5, "cut_copper_stairs", P)
    for z in (18, 24):
        clock(p, 12, 7, z)
        p.box(10, 10, z, 14, 10, z, W, axis="x")
        for x in (10, 14):
            p.box(x, 1, z, x, 4, z, S)
    for x in (10, 14):
        p.put(x, 1, 21, "lectern")
        p.box(x, 1, 22, x, 2, 22, "bookshelf")
    p.put(12, 1, 22, "bell")
    p.box(8, 5, 21, 16, 5, 21, W, axis="x")
    p.hang(12, 21, 5, 4)
    return p


def plans():
    for build in (cabin, greenhouse, tavern, workshop, station, smithy, tower, warehouse, pier, plaza):
        p = build()
        p.connect()
        yield p


def extract(registry):
    # Store domains only after proving their Cartesian product equals the live enumeration.
    keys = {key for p in plans() for key, _ in p.cells.values()}
    raw = registry.read_bytes()
    result = {}
    for line in raw.decode().splitlines():
        kind, key, *fields = line.split("\t")
        if kind != "block" or key not in keys:
            continue
        _, default, values = fields
        rows = [state(key, v) for v in values[1:-1].split(", ")]
        initial = state(key, default)
        domains = {k: sorted({r[k] for r in rows}) for k in initial}
        require(all(r.keys() == initial.keys() for r in rows), key)
        require(
            {tuple(r[k] for k in domains) for r in rows} == set(itertools.product(*domains.values()))
            and initial in rows,
            key,
        )
        result[key] = dict(default=initial, domains=domains)
    require(result.keys() == keys, str(keys - result.keys()))
    return dict(
        source="Minecraft 1.20.1 / Forge 47.4.32 / LifeProbe v052-gate/s6",
        registry_sha512=hashlib.sha512(raw).hexdigest(),
        blocks=result,
    )


def expand(ref):
    for block in ref["blocks"].values():
        fields = block["domains"]
        block["states"] = [dict(zip(fields, row)) for row in itertools.product(*fields.values())]
    return ref["blocks"]


def catalog(p, obj, data):
    materials = Counter()
    for key, props in p.cells.values():
        if props.get("half") != "upper" and props.get("part") != "head":
            materials[NAMES[key.split(":")[1]]] += 1
    return {
        "名称": p.title,
        "尺寸（宽高深）": obj["size"],
        "方块总数": len(obj["blocks"]),
        "材质风格": p.style,
        "推荐场景": p.use,
        "北侧入口脚位": list(p.entry),
        "预留区域（起止坐标均含）": p.reserve,
        "生存材料": dict(materials.most_common()),
        "文件校验值（SHA256）": hashlib.sha256(data).hexdigest(),
    }


def encoded(p, states):
    raw, obj = structure(p, states)
    # Normalize OS byte across Python/zlib implementations.
    data = bytearray(gzip.compress(raw, compresslevel=9, mtime=0))
    data[9] = 255
    return bytes(data), obj


def save(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf8", newline="\n")


def generate(folder, registry=None):
    ref = extract(registry) if registry else json.loads(REF.read_bytes())
    if registry:
        save(REF, ref)
    states = expand(ref)
    manifest = {}
    folder.mkdir(parents=True, exist_ok=True)
    for p in plans():
        data, obj = encoded(p, states)
        manifest[p.name] = catalog(p, obj, data)
        (folder / p.name).write_bytes(data)
        print(p.name, obj["size"], len(obj["blocks"]))
    save(folder / "manifest.json", manifest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("generate", "preview"))
    parser.add_argument("--output", type=Path, default=SRC)
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--preview", type=Path, default=PREVIEW)
    args = parser.parse_args()
    if args.action == "generate":
        generate(args.output, args.registry)
    else:
        from v06_arch_preview import render

        render(args.output, args.preview)
