"""Ten winter structures. Coordinates are local, +X east and +Z south."""
from itertools import product

from v06_arch_blueprints import Plan, S, D, P, L, B, T, O, W, F, G, H, STAIRS, SLAB, clock
from v06_create_layouts import belt, split

SNOW = "snow_block"
AM = "amethyst_block"
BRASS = "cut_copper"
CUT = "chiseled_stone_bricks"


class Town(Plan):
    def __init__(self, slug, title, style, use, mid, depth, floor=S):
        super().__init__(slug, title, style, use, (mid, 1, 0))
        self.mid = mid
        self.deck(0, 0, 2 * mid, depth, floor, D)
        self.box(mid - 1, 0, 0, mid + 1, 0, 0, S)
        self.entities = []
        self.runs = []

    def put(self, x, y, z, block, **props):
        if block and ":" in block:
            self.cells[x, y, z] = block, props
        else:
            super().put(x, y, z, block, **props)

    def bed(self, x, y, z):
        for i, part in enumerate(("foot", "head")):
            self.put(x, y, z+i, "red_bed", facing="south", part=part)

    def stair(self, x, z, height=5):
        self.runs.append((x, z, height))
        for j in range(height):
            self.box(x, j+1, z+j, x, j+4, z+j, None)
            self.box(x, 1, z+j, x, j+1, z+j, S)
            self.put(x, j+1, z+j, STAIRS, facing="south")

    def pine(self, x, z):
        self.box(x, 1, z, x, 7, z, W)
        for y, width in enumerate((2, 2, 1, 2, 1, 1, 0), 2):
            for a, b in product(range(-width, width+1), repeat=2):
                if 0 < abs(a)+abs(b) <= width+1 or not width:
                    self.put(x+a, y, z+b, "spruce_leaves")
        self.put(x, 9, z, SNOW)
        for dx, dz in ((0, 2), (0, -2), (2, 0), (-2, 0)):
            self.put(x+dx, 3, z+dz, "glowstone")

    def spire(self, x, y, z, width, trim):
        self.box(x-width, y-1, z-width, x+width, y-1, z+width, D)
        for r in range(width, 0, -1):
            for a, b in product(range(-r, r+1), repeat=2):
                if max(abs(a), abs(b)) == r:
                    self.put(x+a, y, z+b, trim if abs(a) == abs(b) else T)
                    self.put(x+a, y+1, z+b, D if abs(a) == abs(b) else T)
            y += 2
            self.box(x-r+1, y-1, z-r+1, x+r-1, y-1, z+r-1, T)
        self.put(x, y, z, trim)
        self.put(x, y+1, z, "lightning_rod")

    def porch(self, y=4):
        m = self.mid
        for x in (m-3, m+3):
            self.box(x, 1, 1, x, y, 1, L)
            self.put(x, 1, 1, CUT)
            self.put(x, 2, 0, H, hanging="true")
            self.put(x, 3, 0, W, axis="z")
        self.box(m-3, y, 0, m+3, y, 2, W, axis="x")
        self.box(m-3, y+1, 0, m+3, y+1, 2, SNOW)

    def lodge(self, wall, height, trim):
        m = self.mid
        end = max(z for x, y, z in self.cells)-2
        self.box(2, 0, 3, 2*m-2, 0, end, P)
        self.frame(2, 3, 2*m-2, end, 1, height, wall)
        for x in (2, 2*m-2):
            for z in range(5, end-1, 4):
                self.box(x, 2, z, x, 3, z+1, G)
                self.box(x, 1, z+2, x, height, z+2, W)
        for x in (m-5, m+5):
            self.box(x-1, 2, 3, x+1, 3, 3, G)
            self.box(x-1, 1, 2, x+1, 1, 2, "spruce_leaves")
        self.door(m, 3)
        self.porch()
        for x in (3, m, 2*m-3):
            self.post(x, end+1, h=2)
        # Broad stepped roof with snow bands, projecting bargeboards and skylights.
        for i in range(m):
            for x in {1+i, 2*m-1-i}:
                y = height+1+i//2
                for z in (3, end):
                    self.box(x, height+1, z, x, y, z, trim)
                self.box(x, y, 2, x, y, end+1, T)
                self.box(x, y+1, 2, x, y+1, end+1, SNOW)
                for z in (2, end+1):
                    self.put(x, y, z, W, axis="z")
                    self.put(x, y+1, z, trim if i%2 else SNOW)
                if i in (3, 4, 5):
                    self.box(x, y, 8, x, y+1, 10, G)
        for x, z in product((m-4, m+4), (6, end-3)):
            self.put(x, 5, z, W)
            self.hang(x, z, 5, 4)
        self.box(m-4, 5, 6, m+4, 5, 6, W, axis="x")
        self.box(m-4, 5, end-3, m+4, 5, end-3, W, axis="x")
        for x in (m-4, m+4):
            self.box(x, 5, 3, x, 5, end, W, axis="z")


def plaza():
    p = Town("a11_town_bell_plaza", "冬日钟楼与来客广场", "四季常青  /  铜脊钟亭",
             "中央 9 × 9 石砖广场  ·  手持纸，潜行右击钟登记来客", 12, 24)
    for x, z in product((3, 21), repeat=2):
        p.pine(x, z)
    for x in (5, 19):
        for z in (7, 17):
            p.post(x, z)
        p.box(x, 1, 10, x, 1, 14, STAIRS, facing="west" if x == 5 else "east")
        p.box(x, 1, 9, x, 1, 9, L)
        p.put(x, 1, 15, L)
    for x in (7, 17):
        p.box(x, 0, 2, x, 0, 22, "polished_andesite")
        p.box(7, 0, x, 17, 0, x, "polished_andesite")
    for x, z in product((7, 17), repeat=2):
        p.box(x, 1, z, x, 6, z, L)
        p.box(x, 1, z, x, 2, z, CUT)
        p.put(x, 5, z, BRASS)
        p.put(x, 0, z-1, "glowstone")
    p.put(12, 1, 12, "bell")
    p.deck(7, 7, 17, 17, P, W, 6)
    for x, z in ((12, 9), (9, 12), (15, 12), (12, 15)):
        p.hang(x, z, 6, 4)
    p.frame(10, 10, 14, 14, 7, 11, S)
    clock(p, 12, 9, 9)
    clock(p, 12, 9, 15)
    for x in (10, 14):
        p.box(x, 8, 12, x, 10, 12, "glowstone")
    p.spire(12, 12, 12, 4, BRASS)
    for r, y in ((5, 12), (3, 14), (2, 16)):
        for i in range(-r+1, r):
            for d in (-r, r):
                p.put(12+i, y, 12+d, SNOW)
                p.put(12+d, y, 12+i, SNOW)
    return p


def post_office():
    p = Town("a12_post_office", "红砖雪顶小镇邮局", "雪檐门廊  /  七席信柜",
             "北门取件  ·  七格居民信柜与好友邮寄柜台  ·  炉边等候区", 9, 16)
    p.lodge(B, 5, P)
    for x in range(4, 15):
        p.put(x, 1, 9, L if x%2 else P)
        p.put(x, 2, 9, SLAB)
    for x in range(6, 13):
        p.box(x, 1, 13, x, 3, 13, "bookshelf")
        p.put(x, 2, 13, "barrel", facing="north")
    p.put(5, 2, 9, H)
    p.put(13, 2, 9, H)
    p.box(4, 1, 5, 4, 1, 7, STAIRS, facing="west")
    p.hearth(14, 6, 10)
    p.box(7, 6, 2, 11, 8, 2, "white_wool")
    for x, y in ((7, 8), (8, 7), (9, 6), (10, 7), (11, 8)):
        p.put(x, y, 2, "red_wool")
    return p


def observatory():
    p = Town("a13_vivian_observatory", "薇薇安占星小塔", "紫晶星冠  /  环形观测台",
             "一层独立卧室与书房  ·  东梯上露台  ·  紫晶尖塔", 10, 20)
    p.frame(5, 5, 15, 15, 1, 5, S, D)
    p.door(10, 5)
    p.deck(2, 2, 18, 18, P, D, 5)
    p.frame(7, 7, 13, 13, 6, 12, S, D)
    p.door(10, 7, 6)
    for x in (7, 13):
        for z in (5, 15):
            p.box(x, 2, z, x, 4, z, "purple_stained_glass")
        p.box(x, 8, 9, x, 11, 11, "purple_stained_glass")
        p.box(x, 7, 9, x, 7, 11, AM)
    for z in (7, 13):
        p.box(9, 9, z, 11, 11, z, "purple_stained_glass")
        p.put(10, 10, z, "glowstone")
    for i in (2, 18):
        p.box(i, 6, 2, i, 6, 18, F)
        p.box(2, 6, i, 18, 6, i, F)
        for j in (2, 10, 18):
            for x, z in ((i, j), (j, i)):
                p.put(x, 6, z, AM)
                p.put(x, 7, z, H)
    for x, z in product((4, 16), repeat=2):
        p.box(x, 1, z, x, 4, z, D)
        p.put(x, 3, z, AM)
        p.put(x, 2, z, "glowstone")
    p.box(6, 1, 7, 6, 3, 10, "bookshelf")
    p.box(6, 1, 11, 11, 4, 11, P)
    p.box(11, 1, 12, 11, 4, 14, P)
    p.door(9, 11)
    p.box(7, 3, 11, 10, 3, 11, "purple_stained_glass")
    p.put(11, 3, 13, "glowstone")
    p.put(8, 1, 10, "lectern")
    p.bed(8, 1, 13)
    p.put(9, 1, 14, AM)
    p.put(9, 2, 14, H)
    p.hang(10, 8, 5, 3)
    p.stair(14, 7)
    p.put(10, 6, 10, "enchanting_table")
    p.box(8, 6, 12, 12, 7, 12, "bookshelf")
    p.spire(10, 13, 10, 5, AM)
    p.box(7, 12, 10, 13, 12, 10, W, axis="x")
    p.hang(10, 10, 12, 9)
    return p


def upper(p, wall):
    p.lodge(wall, 10, W)
    p.deck(2, 3, 20, 19, P, W, 5)
    for x in (5, 11, 17):
        for z in (3, 19):
            p.box(x-1, 7, z, x+1, 8, z, G)
            p.box(x-1, 6, z, x+1, 6, z, L, axis="x")
        for z in (7, 15):
            p.box(x, 10, 3, x, 10, 19, W, axis="z")
            p.hang(x, z, 10, 9)
    for x in (2, 20):
        for z in (6, 15):
            p.box(x, 7, z, x, 8, z+1, G)
        p.box(x, 5, 3, x, 5, 19, W, axis="z")
    for x in (10, 11, 12):
        p.stair(x, 5)
    for x in (9, 13):
        p.box(x, 6, 6, x, 6, 9, F)
    p.box(10, 6, 5, 12, 6, 5, F)
    p.box(3, 5, 11, 19, 5, 11, L, axis="x")
    for x in (5, 17):
        p.hang(x, 11, 5, 4)
    p.hang(11, 11, 10, 9)


def guild():
    p = Town("a14_adventurer_guild", "冒险家工会大厅", "山墙盾徽  /  双层整备厅",
             "一层附魔、锻造与议事长桌  ·  二楼战利品展龛与盔甲架", 11, 21)
    upper(p, S)
    for x in (4, 18):
        p.box(x, 1, 4, x, 9, 4, L)
        p.box(x, 1, 18, x, 9, 18, L)
        p.box(x, 1, 7, x, 2, 10, "bookshelf" if x == 4 else "barrel")
    for x, block in ((6, "enchanting_table"), (16, "smithing_table"), (17, "anvil")):
        p.put(x, 1, 9, block)
    p.box(7, 1, 14, 15, 1, 14, O)
    for x in (7, 9, 11, 13, 15):
        for z, face in ((13, "north"), (15, "south")):
            p.put(x, 1, z, STAIRS, facing=face)
    for x in (7, 15):
        p.put(x, 2, 14, H)
    p.box(4, 10, 17, 18, 10, 17, L, axis="x")
    for x in range(4, 19, 2):
        p.put(x, 6, 17, CUT)
        p.put(x, 9, 17, H, hanging="true")
        p.put(x, 10, 17, L)
        p.put(x, 7, 18, "red_wool")
        p.put(x, 8, 18, "red_wool")
    for x in (6, 16):
        p.entities.append(dict(pos=[x+.5, 6.0, 12.5], blockPos=[x, 6, 12],
                               nbt=dict(id="minecraft:armor_stand")))
    for x in range(9, 14):
        p.box(x, 7+abs(x-11), 2, x, 10, 2, "red_wool")
    p.box(11, 8, 2, 11, 10, 2, "gold_block")
    for x in (2, 20):
        p.box(x-1, 1, 1, x+1, 11, 3, D)
        p.box(x, 3, 1, x, 5, 1, "glowstone")
        p.box(x, 7, 1, x, 9, 1, "red_wool")
        p.spire(x, 12, 2, 2, BRASS)
        p.put(x, 17, 2, "gold_block")
    return p


def inn():
    p = Town("a15_hearth_inn", "暖炉双层旅馆", "四间独立客房  /  雪顶酒廊",
             "壁炉与吧台在一楼  ·  中梯上楼，两侧各两间带灯客房", 11, 21)
    upper(p, "white_terracotta")
    p.hearth(11, 18, 17)
    p.deck(3, 0, 19, 2, P, L, 5)
    p.box(3, 6, 0, 19, 6, 0, F)
    for x in (3, 6, 16, 19):
        p.box(x, 1, 0, x, 5, 0, W)
        p.put(x, 6, 0, L)
        p.put(x, 7, 0, H)
    for x in (3, 19):
        p.box(x, 6, 1, x, 6, 2, F)
    p.box(11, 6, 1, 11, 6, 2, F)
    for x in (6, 16):
        p.door(x, 3, 6)
        p.frame(x-2, 2, x+2, 7, 11, 14, P)
        p.box(x-1, 12, 2, x+1, 13, 2, G)
        p.gable(x-2, 2, x+2, 7, 15)
    for x in (5, 16):
        p.table(x, 14)
        p.table(x, 16)
    p.box(4, 1, 6, 4, 2, 10, "barrel", facing="east")
    p.box(6, 1, 6, 6, 1, 10, O)
    p.put(6, 2, 6, H)
    for x, dx, face in ((9, -1, "west"), (13, 1, "east")):
        p.box(x, 6, 4, x, 9, 18, P)
        p.box(min(x, x+dx*6), 6, 11, max(x, x+dx*6), 9, 11, P)
        for z in (7, 15):
            for j, half in enumerate(("lower", "upper")):
                p.put(x, 6+j, 10 if z == 7 else z, "spruce_door", facing=face, half=half)
            p.bed(x+dx*5, 6, z+1)
            p.put(x+dx*4, 6, z+2, "barrel", facing="up")
            p.put(x+dx*4, 7, z+2, H)
            p.put(x+dx*4, 6, z-2, "bookshelf")
    for x in (7, 15):
        p.box(x, 1, 3, x, 10, 3, W)
        p.box(x, 6, 2, x, 8, 2, "red_wool")
        p.put(x, 5, 2, H, hanging="true")
    return p


def sanctuary():
    p = Town("a16_portal_sanctuary", "跨维度传送门圣殿", "五色拱廊  /  星冠正门",
             "从西往东依次为暮色、天境、蔚蓝浩空、永恒星光、下界  ·  预留展位需自行启门", 21, 18)
    for x in range(1, 42, 8):
        for z in (7, 15):
            p.box(x, 1, z, x, 8, z, S)
            for y in (1, 6, 8):
                p.put(x, y, z, CUT)
            p.put(x, 4, z, "glowstone")
        p.box(x, 8, 7, x, 8, 15, D)
        p.post(x, 3)
        p.post(x, 17)
    for x, accent in zip(range(5, 41, 8), ("spruce_leaves", "white_wool", "cyan_wool", AM, "red_wool")):
        p.reserve[accent] = (x-3, 1, 8, x+3, 7, 14)
        for z in (7, 15):
            for dx in range(-3, 4):
                y = 10-abs(dx)//2
                p.box(x+dx, y-1, z, x+dx, y, z, S if dx else accent)
                p.put(x+dx, y+1, z, SNOW)
                if abs(dx) == 3:
                    p.put(x+dx, 7, z, "stone_brick_stairs",
                          facing="west" if dx < 0 else "east", half="top")
            p.hang(x, z, 9, 7)
        for dx in (-3, 3):
            p.box(x+dx, 0, 4, x+dx, 0, 15, D)
            p.put(x+dx, 0, 6, accent)
            p.put(x+dx, 0, 11, "glowstone")
        p.box(x-2, 0, 10, x+2, 0, 12, "polished_andesite")
    # Raised central portico stays north of all five clear bays.
    for x in (17, 25):
        p.box(x, 1, 3, x, 11, 3, D)
        p.box(x, 9, 3, x, 9, 7, D)
        for y in (1, 2, 8, 10):
            p.put(x, y, 3, CUT)
        p.put(x, 5, 3, "glowstone")
        p.box(x, 1, 2, x, 2, 2, S)
        p.put(x, 3, 2, H)
    for dx in range(-5, 6):
        x, y = 21+dx, 15-abs(dx)
        p.box(x, 10, 3, x, y, 3, S)
        p.box(x, y, 2, x, y, 7, D)
        p.box(x, y+1, 2, x, y+1, 7, SNOW)
        p.put(x, y, 2, BRASS)
    for dx, dy in ((0, 1), (0, -1), (-1, 0), (1, 0)):
        p.put(21+dx, 12+dy, 2, AM)
    p.put(21, 12, 2, "glowstone")
    p.hang(21, 3, 10, 7)
    p.box(20, 0, 1, 22, 0, 7, "polished_andesite")
    return p


def line(p, end):
    def place(x, y, z, key, **props):
        p.put(x, y, z, key if ":" in key else "create:"+key, **props)
    belt(place, 4, end, 7)
    place(4, 2, 7, "smart_chute", powered="false")
    p.put(4, 3, 7, "chest", facing="north")
    p.put(end+1, 2, 7, "barrel", facing="south")
    p.put(end+1, 1, 7, S)
    return place


def warehouse():
    p = Town("c13_smart_warehouse", "机械动力自动分类仓储站", "黄铜分拣  /  红石满载灯",
             "西端投料，向东输送  ·  四组自设过滤器  ·  南侧检修与满载指示，东端收余料", 12, 18)
    p.lodge(B, 6, BRASS)
    # Twin copper monitor roofs. Vertical glass strips run along each ridge.
    p.box(1, 7, 2, 23, 13, 17, None)
    for m in (6, 18):
        for x in range(max(1, m-6), min(23, m+6)+1):
            rise = 3-abs(m-x)//2
            y = 7+rise
            for z in (3, 16):
                p.box(x, 7, z, x, y, z, B)
            p.box(x, y, 2, x, y, 17, BRASS)
            p.box(x, y+1, 2, x, y+1, 17, G if abs(m-x)==2 else SNOW)
            if abs(m-x)<=1:
                p.box(x, y+1, 3, x, y+1, 16, G)
                p.box(x, y+2, 2, x, y+2, 17, BRASS)
    p.box(10, 6, 2, 14, 8, 2, D)
    for x in (10, 12, 14):
        p.box(x, 6, 2, x, 8, 2, BRASS)
    p.put(12, 7, 2, "gold_block")
    place = line(p, 19)
    for x in (6, 10, 14, 18):
        split(place, x, 7, "minecraft:barrel", facing="south")
        p.box(x, 1, 9, x+1, 1, 10, S)
        p.put(x, 2, 9, "comparator", facing="north")
        p.put(x+1, 2, 9, "redstone_block")
        p.put(x, 2, 10, "redstone_lamp")
        for dx in (-1, 1):
            p.box(x+dx, 1, 8, x+dx, 3, 8, "barrel", facing="south")
        p.box(x-1, 4, 8, x+1, 4, 8, L, axis="x")
        p.put(x, 3, 8, H, hanging="true")
        p.put(x, 1, 15, "barrel", facing="north")
    return p


def station():
    p = Town("c14_sky_train_station", "冬日高架蒸汽火车站", "贯通直轨  /  玻璃穹廊",
             "北梯登台  ·  西侧直轨沿南北延伸  ·  站台中段需手动绑定列车站", 10, 26)
    p.deck(1, 0, 18, 26, S, D, 5)
    for z in (1, 7, 13, 19, 25):
        for x in (2, 7, 14, 17):
            p.box(x, 1, z, x, 4, z, S)
            p.put(x, 2, z, CUT)
            p.put(x, 3, z, "glowstone")
        p.box(1, 4, z, 18, 4, z, D)
    for x in (9, 10, 11):
        p.stair(x, 2)
    p.box(4, 6, 0, 4, 6, 26, "create:track", shape="zo")
    p.box(7, 5, 0, 7, 5, 26, "polished_andesite")
    p.put(7, 6, 13, "create:track_station")
    p.box(17, 6, 1, 17, 6, 25, F)
    for z in (1, 7, 13, 19, 25):
        for x in (8, 16):
            p.box(x, 6, z, x, 11, z, L)
            p.put(x, 6, z, CUT)
            p.put(x, 10, z, BRASS)
            p.hang(x+(-1 if x == 16 else 1), z, 12, 10)
        p.box(8, 12, z, 16, 12, z, W, axis="x")
    p.box(8, 6, 13, 8, 11, 13, None)
    p.box(10, 6, 13, 10, 11, 13, L)
    p.put(10, 6, 13, CUT)
    for x in range(7, 18):
        y = 15-max(0, abs(x-12)-2)
        for z in range(27):
            rib = z%6 == 1 or z in (0, 26)
            p.put(x, y, z, BRASS if rib else G)
            if abs(x-12) >= 3:
                p.put(x, y+1, z, W if rib else G)
    for z in (10, 16, 22):
        p.box(14, 6, z-1, 14, 6, z+1, STAIRS, facing="east")
    for x in (2, 6):
        for z in (2, 10, 18, 24):
            p.put(x, 5, z, "glowstone")
    clock(p, 12, 12, 0)
    return p


def kitchen():
    p = Town("c15_starlight_kitchen", "森罗农夫自动化厨房工坊", "星光天窗  /  农夫灶台",
             "北侧传送带备料，漏斗入盆  ·  外接双路动力  ·  南侧灶台与砧板", 10, 17)
    p.lodge("white_terracotta", 6, BRASS)
    for x in range(5, 16):
        y = 7+min(x-1, 19-x)//2
        for z in range(4, 15):
            dx, dz = abs(x-10), abs(z-9)
            if dx+dz <= 5:
                p.box(x, y, z, x, y+1, z, "purple_stained_glass" if min(dx,dz)==0 else G)
    for x in range(7, 14):
        p.box(x, 5, 0, x, 5, 2, "cyan_wool" if x%2 else SNOW)
    for x in (5, 15):
        p.box(x, 4, 2, x, 6, 2, "spruce_leaves")
        p.put(x, 7, 2, SNOW)
    p.box(9, 7, 2, 11, 9, 2, G)
    for x, y in ((10, 7), (9, 8), (11, 8), (10, 9)):
        p.put(x, y, 2, AM)
    p.put(10, 8, 2, "glowstone")
    place = line(p, 12)
    p.put(13, 1, 7, "hopper", facing="east")
    place(14, 1, 7, "basin")
    place(14, 3, 7, "mechanical_mixer")
    place(15, 3, 7, "cogwheel", axis="y")
    place(15, 4, 7, "shaft", axis="y")
    p.box(15, 1, 7, 15, 2, 7, "create:andesite_casing")
    p.box(5, 1, 13, 15, 1, 13, P)
    for x in (6, 14):
        p.put(x, 1, 13, "farmersdelight:stove", lit="true")
        p.put(x, 2, 13, "farmersdelight:cooking_pot")
        p.box(x, 4, 13, x, 11, 13, B)
        p.put(x, 12, 13, "campfire")
    for x in (8, 12):
        p.put(x, 2, 13, "farmersdelight:cutting_board")
    p.put(10, 1, 13, "crafting_table")
    p.box(9, 6, 8, 11, 6, 10, "purple_stained_glass")
    p.box(10, 6, 3, 10, 6, 15, W, axis="z")
    p.hang(10, 9, 6, 4)
    return p


def pavilion():
    p = Town("c16_boss_arena_pavilion", "多人首领战前备战补给亭", "敞口木亭  /  霜雪战旗",
             "四人床位  ·  双侧补给墙、铁砧与酿造台  ·  北面开阔出口", 10, 16, P)
    for x in (2, 6, 14, 18):
        for z in (2, 14):
            p.box(x, 1, z, x, 5, z, W)
            p.put(x, 1, z, CUT)
            p.put(x, 4, z, BRASS)
            p.put(x, 3, z-1, H, hanging="true")
            p.put(x, 4, z-1, L)
        p.box(x, 5, 2, x, 5, 14, L, axis="z")
    for i in range(8):
        x, z, y = 1+i, 1+i, 6+i//2
        for a in range(x, 21-x):
            for b in range(z, 17-z):
                if a in (x, 20-x) or b in (z, 16-z):
                    p.put(a, y, b, T if i%2 == 0 else W)
                    p.put(a, y+1, b, SNOW)
    for x in (2, 18):
        p.box(x, 1, 4, x, 3, 12, L)
        p.box(x, 1, 5, x, 2, 11, "barrel", facing="east" if x == 2 else "west")
        p.put(x, 4, 8, H)
    p.box(3, 1, 14, 17, 3, 14, P)
    for x in (5, 8, 12, 15):
        p.bed(x, 1, 12)
    for x in (6, 14):
        p.put(x, 1, 6, "anvil")
        p.put(x, 1, 8, S)
        p.put(x, 2, 8, "brewing_stand")
        p.hang(x, 8, 5, 4)
        p.put(x, 1, 10, "chest")
    p.box(8, 5, 1, 12, 5, 1, "red_wool")
    p.put(10, 5, 1, "gold_block")
    p.box(10, 11, 8, 10, 15, 8, F)
    p.box(11, 13, 8, 13, 15, 8, "red_wool")
    p.put(12, 14, 8, "gold_block")
    p.put(14, 15, 8, "red_wool")
    p.put(14, 13, 8, "red_wool")
    return p


def plans():
    for factory in (plaza, post_office, observatory, guild, inn, sanctuary,
                    warehouse, station, kitchen, pavilion):
        plan = factory()
        plan.connect()
        yield plan
