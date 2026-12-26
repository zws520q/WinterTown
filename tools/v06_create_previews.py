"""Generate annotated assembly, plan and section previews from checked Create NBT."""
import argparse
import gzip
import html
from math import cos, sin, radians
from pathlib import Path

from test_v051 import decode
from v06_create_blueprints import SRC, safe, templates
from v06_create_physics import DIR, AXIS, step
from v06_create_symbols import (BLUE, BRASS, FIRE, INK, MUTED, PALE, TEAL, VIOLET, WHITE,
                                Sheet, ellipse, shift)

# Left/right leader targets in local X,Y,Z. The equipment itself comes only from the NBT.
LABELS = {
    1: ([((3,3,2), "双大型水车", "两轮共用南北轴"), ((3,3,6), "原速输出", "从南侧接轴")],
        [((5,8,5), "四倍速输出", "顶端竖轴"), ((4,6,4), "两级增速", "大齿轮带小齿轮"),
         ((3,3,3), "十字齿轮箱", "转为竖直传动")]),
    2: ([((1,3,2), "动力冲压机", "压头朝下"), ((1,2,6), "双鼓风机", "洗涤与烟熏")],
        [((4,3,2), "动力搅拌器", "下方接工作盆"), ((7,2,2), "石磨", "顶部投料"),
         ((7,2,5), "动力锯", "锯片朝上")]),
    3: ([((3,5,3), "双钻头", "向南采石"), ((3,3,4), "石磨", "下接智能溜槽"),
         ((3,1,4), "传送带起点", "向东单件输送")],
        [((6,2,2), "洗涤风机", "向南吹过树叶"), ((8,2,5), "燧石侧收", "南侧抽屉"),
         ((10,2,4), "铁粒入桶", "仓满切断钻头")]),
    4: ([((8,7,5), "收割动臂", "绕中心轴承转动"), ((5,5,5), "动力轴承", "离合器在下方"),
         ((0,3,5), "西侧动力口", "收割与加工分轴")],
        [((11,7,5), "固定接口", "间隔一格对接"), ((13,2,5), "种子分流", "磨前、磨后各一次"),
         ((18,2,4), "营火烟熏", "先洗粉再烘焙")]),
    5: ([((10,4,7), "随臂储料桶", "树苗留在动臂"), ((7,2,7), "旋转轴承", "四个种植点"),
         ((11,2,7), "动力锯", "东臂向北扫")],
        [((14,5,7), "固定接口", "与动端间隔一格"), ((18,2,8), "木炭窑", "向北吹热风"),
         ((20,2,8), "添炭机械手", "朝西补充燃料")]),
    6: ([((1,4,4), "圆石料桶", "经石磨制砂砾"), ((5,2,2), "水洗风机", "向南吹过树叶"),
         ((7,2,5), "燧石侧收", "铁粒继续向东")],
        [((11,4,4), "动力搅拌器", "工作盆选安山合金"), ((11,3,3), "安山岩入口", "北侧漏斗供料"),
         ((12,1,4), "成品桶", "工作盆向东出料")]),
    7: ([((2,5,3), "顶部进料", "漏斗对准轮缝"), ((1,3,3), "双粉碎轮", "内缘同时向下"),
         ((2,1,3), "粉碎出料", "溜槽下接木桶")],
        [((6,3,2), "背面动力口", "齿轮驱动合成墙"), ((8,3,3), "九宫格合成", "面南，底排向中"),
         ((8,1,3), "合成出料", "中央向下入桶")]),
    8: ([((3,4,2), "黄铜搅拌", "铜锭与锌锭"), ((3,1,2), "烈焰人加热", "从北侧添燃料"),
         ((2,3,6), "金板冲压", "西端投入金锭")],
        [((13,5,6), "顶部供料桶", "每组三种零件"), ((11,3,6), "十五只机械手", "三步一组，连续五组"),
         ((20,2,6), "出料桶", "同时接收副产物")]),
    9: ([((1,5,1), "锁链传动轮", "连接上方链路"), ((1,4,2), "西端蛙港", "包裹进站解包"),
         ((2,2,3), "智能溜槽", "转送下方漏斗")],
        [((6,2,2), "东端蛙港", "打包后发出"), ((7,1,2), "仓储链接站", "贴附打包机"),
         ((6,1,3), "抽屉管理器", "连接南侧抽屉")]),
    10: ([((3,5,2), "锁链传动轮", "底部接动力"), ((3,2,4), "出货蛙港", "下接打包机"),
          ((4,1,4), "仓储链接站", "面向东侧")],
         [((9,3,7), "中央保险库", "三乘三截面，长九格"), ((8,1,3), "库存检索台", "北侧留仓储员坐垫"),
          ((10,1,2), "红色邮箱", "另接邮路")]),
}


def boiler_labels(i):
    # On a north-west view the east pump projects left, the south feed projects right.
    return ([((18,5,3), "东侧双水车", "同轴，每分钟八转"), ((13,2,6), "东泵向西", "每刻三十二毫桶"),
             ((11,3,4), "北侧引擎", "九台汇流" if i == 12 else "两台共轴输出")],
            [((10,2,9), "南泵向北", "第三路独立供水") if i == 12 else
             ((9,3,10), "南侧输出轴", "两台引擎共轴"),
             ((10,5 if i == 12 else 3,5), "金属锅炉", "三十六格储罐" if i == 12 else "十八格储罐"),
             ((7,2,6), "西泵向东", "每刻三十二毫桶")])


def points(cells, key):
    return sorted(p for p, (k, _) in cells.items() if k == key)


def palette(key):
    if key in {"mechanical_harvester", "mechanical_drill", "mechanical_crafter", "millstone",
               "mechanical_bearing", "gearbox", "linear_chassis", "depot", "basin"}:
        return "#4cafa3"
    if key in {"water", "fluid_pipe", "mechanical_pump", "encased_fan", "fluid_tank"}:
        return "#73bee9"
    if key in {"barrel", "item_vault", "stock_link", "stock_ticker", "controller",
               "chain_conveyor", "red_postbox", "brown_seat"} or key.startswith("oak_full_drawers"):
        return "#a88ac6"
    if key in {"farmland", "dirt", "oak_leaves", "stone_slab"}:
        return "#b1d08b"
    if key in {"comparator", "lever", "redstone_wire"}:
        return "#d65868"
    if key in {"clutch", "encased_chain_drive"}:
        return BRASS
    if "chute" in key or "funnel" in key or key in {"hopper", "portable_storage_interface", "belt"}:
        return "#506789"
    return "#c5d3db"


class Assembly:
    def __init__(self, sheet, cells, i):
        self.s = sheet
        self.cells = cells
        self.i = i
        # Turn the drawing for a clear view of north-mounted steam engines.
        angle = radians({1: 24, 7: 18, 8: 11, 10: 204, 11: 214, 12: 214}.get(i, 29))
        self.axes = {"x": (cos(angle), .48*sin(angle)), "y": (0, -.88),
                     "z": (-sin(angle), .48*cos(angle))}
        coords = [self.project(p) for p in cells]
        u, v = zip(*coords)
        self.scale = min(1070/(max(u)-min(u)+1.6), 820/(max(v)-min(v)+2))
        self.origin = (780-self.scale*(min(u)+max(u))/2, 724-self.scale*(min(v)+max(v))/2)

    def project(self, p):
        return tuple(sum(a*self.axes[k][j] for a, k in zip(p, "xyz")) for j in range(2))

    def xy(self, p):
        return shift(self.origin, self.project(p), self.scale)

    def vector(self, axis, r=1):
        return shift((0, 0), self.axes[axis], self.scale*r)

    def cube(self, p, color, w=.95, h=.95, edge="#698395"):
        x, y, z = p
        h2 = h/2
        top = [self.xy((x+a*w/2, y+h2, z+b*w/2)) for a, b in
               [(-1,-1), (1,-1), (1,1), (-1,1)]]
        for a, b in zip(top, top[1:]+top[:1]):
            if a[0] > b[0]:
                self.s.poly([a, b, shift(b, self.vector("y", -h)), shift(a, self.vector("y", -h))],
                            color, edge, 1)
        self.s.poly(top, color, edge, 1)
        self.s.line(top[:3], "#ffffff", 1)

    def orbit(self):
        center = points(self.cells, "mechanical_bearing")[0]
        path = ellipse(self.xy(center), self.vector("x", 4), self.vector("z", 4), n=72)
        for j in range(0, 72, 2):
            self.s.line([path[j], path[j+1]], TEAL, 3)
        self.s.arrow(path[4], path[0], TEAL, 8, WHITE)

    def draw(self):
        s, m = self.s, self.scale
        def depth(p):
            x, y, z = p
            return self.axes["x"][1]*x+self.axes["z"][1]*z+y*.55
        order = sorted(self.cells, key=depth)
        for p in order:
            if not p[1]:
                self.cube(p, "#edf2f5", 1, .18, "#cedce4")
            elif self.cells[p][0] in {"andesite_casing", "stone", "spruce_log", "glass", "farmland",
                                     "stone_slab", "dirt"}:
                key = self.cells[p][0]
                if self.i == 5 and key == "andesite_casing" and p[0] < 12:
                    self.cube(p, BRASS, .83, .72)
                elif key != "glass":
                    self.cube(p, palette(key), .96, .38 if key == "farmland" else .92)
        if self.i in (4, 5):
            self.orbit()
        for p in points(self.cells, "large_water_wheel"):
            axis = self.cells[p][1]["axis"]
            s.wheel(self.xy(p), *(self.vector(k, 2.32) for k in "xyz" if k != axis),
                    "water", self.vector(axis, .3))
            s.rod(self.xy(p), shift(self.xy(p), self.vector(axis,.57)), m*.11)
        above = {"shaft", "belt", "mechanical_saw", "crushing_wheel", "water_wheel",
                 "large_water_wheel", "cogwheel", "large_cogwheel", "deployer", "mechanical_press",
                 "mechanical_mixer", "encased_fan", "mechanical_bearing", "packager", "package_frogport",
                 "mechanical_pump", "steam_engine", "blaze_burner", "campfire", "fluid_tank"}
        for p in order:
            key, a = self.cells[p]
            if key not in above and key not in {"glass", "andesite_casing", "stone", "spruce_log",
                                                "farmland", "stone_slab", "dirt", "stone_bricks", "andesite"}:
                self.cube(p, palette(key), .98 if key == "item_vault" else .87,
                          .14 if key == "redstone_wire" else .89)
                c = self.xy(p)
                if key == "stock_ticker":
                    s.box(c, m*.92, m*.81, INK, radius=5)
                    s.box(shift(c, (0,-.04), m), m*.73, m*.53, "#a0efe3", radius=2)
                    s.line([shift(c, (-.26,-.13),m), shift(c,(.24,-.13),m)], INK, 3)
                    s.line([shift(c, (-.26,.05),m), c], INK, 3)
                if key == "mechanical_crafter":
                    d = {"left": (-1, 0), "right": (1, 0), "down": (0, 1)}[a["pointing"]]
                    s.arrow(shift(c, d, -m*.26), shift(c, d, m*.26), WHITE, m*.09, INK)
                if key == "barrel":
                    s.line([shift(c, (-.29,0), m), shift(c, (.29,0), m)], VIOLET, m*.09)
                if key == "mechanical_harvester":
                    for dx in (-.27, 0, .27):
                        s.line([shift(c, (dx,0), m), shift(c, (dx,-.27), m)], INK, 3)
                if key == "portable_storage_interface":
                    s.dot(c, m*.24, WHITE, INK)
                    s.dot(c, m*.14, INK)
        for p in order:
            key, a = self.cells[p]
            c = self.xy(p)
            if key == "shaft":
                vec = self.vector(a["axis"], .51)
                s.rod(shift(c, vec, -1), shift(c, vec), m*.14)
            elif key == "belt":
                v = self.vector(AXIS[a["facing"]])
                s.line([shift(c, v, -.51), shift(c, v, .51)], INK, m*.52)
                s.arrow(shift(c, v, -.31), shift(c, v, .31), "#ffda76", m*.11)
            elif key in {"cogwheel", "large_cogwheel", "mechanical_bearing"}:
                axis = a.get("axis", "y")
                r = .8 if key == "large_cogwheel" else .47
                s.wheel(c, *(self.vector(k, r) for k in "xyz" if k != axis), "gear")
            elif key in {"campfire", "blaze_burner"} and self.i < 11:
                s.burner(c, m)
            elif key == "encased_fan":
                s.dot(c, m*.47, BLUE, INK)
                for q in ellipse(c, (m*.34,0), (0,m*.34), n=5):
                    s.line([c, q], WHITE, m*.12)
                s.dot(c, m*.11, INK)
                s.arrow(c, self.xy(step(p, a["facing"], 1.35)), BLUE, m*.14, WHITE)
        for p in order:
            key, a = self.cells[p]
            c = self.xy(p)
            if key in {"water_wheel", "crushing_wheel"}:
                axis = a["axis"] if "axis" in a else AXIS[a["facing"]]
                r = {"water_wheel": 1.24, "crushing_wheel": .86}[key]
                v = self.vector(axis, .29 if self.axes[axis][1] > 0 else -.29)
                s.wheel(c, *(self.vector(k, r) for k in "xyz" if k != axis),
                        "crusher" if key == "crushing_wheel" else "water", v)
                s.rod(c, shift(c, v, 2), m*.11)
            elif key in {"deployer", "mechanical_press", "mechanical_mixer"}:
                v = self.project(DIR[a["facing"]]) if key == "deployer" else (0, 1)
                s.tool(c, m, v, key)
            elif key == "mechanical_saw":
                s.wheel(c, (m*.66,0), (0,m*.58), "saw")
                if a["facing"] != "up":
                    s.arrow(c, self.xy(step(p, a["facing"], 1.35)), TEAL, m*.14, WHITE)
            elif key in {"packager", "package_frogport"}:
                s.package(c, m*.92, key == "package_frogport")
                if key == "packager":
                    s.arrow(shift(c, (0,.27), m), shift(self.xy(step(p, a["facing"])), (0,.27), m),
                            VIOLET, m*.09, WHITE)
        if self.i == 7:
            s.arrow(self.xy((2,3.8,3)), self.xy((2,2.25,3)), FIRE, 10, WHITE)
        if self.i >= 11:
            self.boiler()
        self.leaders()

    def boiler(self):
        s, m = self.s, self.scale
        tanks = points(self.cells, "fluid_tank")
        height = len(tanks)//9
        for p in reversed(points(self.cells, "blaze_burner")):
            s.burner(self.xy(p), m*.85)
        for p in points(self.cells, "steam_engine"):
            if self.cells[p][1]["facing"] == "south":
                s.piston(self.xy(p), self.xy(step(p, "south", 2)), m)
        s.steam(self.xy((10, 1.5+height/2, 6)), 3.02*m, .84*height*m)
        for p in points(self.cells, "steam_engine"):
            face = self.cells[p][1]["facing"]
            if face == "north":
                s.piston(self.xy(p), self.xy(step(p, face, 2)), m)
        for p in points(self.cells, "mechanical_pump"):
            face = self.cells[p][1]["facing"]
            v = self.project(DIR[face])
            start, end = self.xy(step(p, face, -1)), self.xy(step(p, face, 1.6))
            s.line([start, end], BLUE, m*.23)
            s.arrow(self.xy(step(p, face, .35)), end, BLUE, m*.2, WHITE)
            s.pump(self.xy(p), v, m*1.22)

    def leaders(self):
        groups = boiler_labels(self.i) if self.i >= 11 else LABELS[self.i]
        if self.i == 10:
            groups = (groups[1], groups[0])
        for side, labels in enumerate(groups):
            for j, (pos, title, desc) in enumerate(labels):
                if pos not in self.cells:
                    raise ValueError(f"Missing callout C{self.i} {pos}")
                y = 365 + j*335 if len(labels) == 3 else 495+j*425
                x, sign = (1270, -1) if side else (294, 1)
                target = self.xy(pos)
                if self.cells[pos][0] == "mechanical_pump":
                    target = shift(target, (0, -.42*self.scale))
                path = [(x,y), (x+sign*32,y), target]
                self.s.line(path, WHITE, 6)
                self.s.line(path, "#39657b", 2)
                self.s.dot(target, 7, WHITE, INK, 2)
                self.s.dot(target, 3.5, "#177f90")
                self.s.box((x-sign*106,y), 215, 94, "#f3f7f9", "#cfdee6", 10)
                self.s.text((x-sign*106,y-17), title, 26, INK, "mm", True)
                self.s.text((x-sign*106,y+19), desc, 21, MUTED, "mm")

PLAN_NOTES = [
    "两轮沿南北轴排列，南侧原速输出", "锯片朝上，南侧两风机向东吹",
    "铁粒向东，燧石从南侧分流", "先分种子，再水洗和烟熏",
    "虚线为动臂轨迹，四个方点为种植位", "燧石向南分流，铁粒继续向东",
    "左侧双轮，右侧合成墙面南", "上排冶炼，下排由西向东装配",
    "蛙港朝上，打包机朝北", "保险库东西向，北侧出货与检索",
    "东西双泵对向供水，南北各两台引擎", "东西两泵向中，南泵向北，九引擎在北侧",
]
DETAILS = [
    ("水轮正视与侧视", "左为轮面，右为南北共轴的双轮侧视"),
    ("加工工位拆解", "从左至右为冲压、搅拌、锯木和石磨"),
    ("刷铁线剖面", "单件慢送，向南吹过含水树叶"),
    ("面包线剖面", "先洗面粉，再以营火热风烘焙"),
    ("东臂展开图", "向北扫过种植位，先锯树再补苗"),
    ("合金线剖面", "铁粒与安山岩各一份，工作盆朝东出料"),
    ("粉碎轮正视", "两轮中心相距两格，内侧同时向下"),
    ("精密构件装配剖面", "每组依次为小齿轮、大齿轮、铁粒"),
    ("收发站接口", "两端各有一台打包机，蛙港位于顶部"),
    ("仓储检索接口", "仓储链接站贴在打包机东侧"),
    ("锅炉与引擎拆解", "四角供热，两排输出各自同向"),
    ("锅炉与引擎拆解", "九炉供热，中排与上下两排转向相反"),
]


def plan(s, cells, i, size):
    w, _, d = size
    u = min(535/w, 322/d)
    def at(p):
        return 1848+(p[0]-(w-1)/2)*u, 439+(p[2]-(d-1)/2)*u
    for x in range(w):
        for z in range(d):
            if (x,0,z) in cells:
                s.box(at((x,0,z)), u-1, u-1, "#e8eff3")
    for p in sorted(cells, key=lambda p: p[1]):
        key, a = cells[p]
        if not p[1] or key in {"glass", "spruce_log", "stone", "andesite_casing"}:
            continue
        c = at(p)
        if key in {"water_wheel", "large_water_wheel", "crushing_wheel"}:
            axis = a["axis"] if "axis" in a else AXIS[a["facing"]]
            span = {"large_water_wheel": 4.8, "water_wheel": 2.5, "crushing_wheel": 1.74}[key]
            sx, sz = (span, .72) if axis == "z" else (.72, span)
            s.box(c, sx*u, sz*u, TEAL if key == "crushing_wheel" else BRASS, INK, 3)
            vec = (0,1) if axis == "z" else (1,0)
            s.rod(shift(c, vec, -.62*u), shift(c, vec, .62*u), u*.10)
        elif key in {"shaft", "cogwheel", "large_cogwheel", "mechanical_bearing"}:
            axis = a.get("axis", "y")
            if axis == "y":
                s.dot(c, u*.35, BRASS, INK)
            else:
                v = (1,0) if axis == "x" else (0,1)
                s.rod(shift(c,v,-u*.48), shift(c,v,u*.48), .13*u)
        elif key in {"packager", "package_frogport"}:
            s.package(c, u, key == "package_frogport")
        elif key == "mechanical_saw":
            s.wheel(c, (u*.5,0), (0,u*.5), "saw")
        elif key == "steam_engine":
            s.piston(c, at(step(p, a["facing"], 2)), u)
        else:
            s.box(c, u*.92, u*.92, palette(key), radius=2)
    if i in (4,5):
        p = points(cells, "mechanical_bearing")[0]
        c = at(p)
        ring = ellipse(c, (4*u,0), (0,4*u), n=64)
        for j in range(0, 64, 2):
            s.line(ring[j:j+2], TEAL, 2)
        s.rod(c, at(step(p, "east", 4)), .28*u)
        s.dot(c, .42*u, BRASS, INK)
        s.arrow(ring[6], ring[0], TEAL, u*.21, WHITE)
    for p, (key, a) in cells.items():
        if key in {"mechanical_pump", "encased_fan", "packager", "mechanical_crafter", "belt"}:
            face = a["facing"]
            if key == "mechanical_pump":
                dx, _, dz = DIR[face]
                s.pump(at(p), (dx,dz), 1.25*u)
                s.arrow(at(step(p, face, .5)), at(step(p, face, 1.62)), BLUE, .21*u, WHITE)
            elif key == "belt":
                s.box(at(p), u+1, .7*u, INK)
                s.arrow(at(step(p, face, -.34)), at(step(p, face, .34)), "#ffdb72", .13*u)
            else:
                s.arrow(at(step(p, face, .34)), at(step(p, face, 1.30)),
                        BLUE if key == "encased_fan" else INK, .14*u, WHITE)
    if i >= 11:
        for p in points(cells, "mechanical_pump"):
            face = cells[p][1]["facing"]
            caption = {"north": "南泵 ↑", "east": "西泵 →", "west": "← 东泵"}[face]
            x, y = at(p)
            c = (x+75,y+45) if face == "north" else (x,y+60)
            s.line([(x,y+u*.63),c], BLUE, 2)
            s.box(c, 87, 32, "#e0f3ff", BLUE, 6)
            s.text(c, caption, 19, BLUE, "mm", True)
    if i == 8:
        for x, y, z in points(cells, "deployer"):
            x0, y0 = at((x,y,z))
            s.dot((x0,y0-.26*u), .14*u, BRASS, INK, 1)
        s.burner(at(points(cells, "blaze_burner")[0]), 1.3*u)
    if i == 5:
        for p in points(cells, "dirt"):
            s.box(at(p), u*.86, u*.86, "#86bf65", "#486e3a", 3)
        p = points(cells, "mechanical_saw")[0]
        s.wheel(at(p), (.51*u,0), (0,.51*u), "saw")
    s.text((1848, 644), PLAN_NOTES[i-1], 22, MUTED, "mm")


def belt_strip(s, y, start=1592, end=2104):
    s.box(((start+end)/2, y), end-start, 34, INK, radius=16)
    for j in range(7):
        x = start+(end-start)*(j+.5)/7
        s.arrow((x-21, y), (x+21, y), "#ffdf80", 7)


def detail(s, cells, i):
    title, note = DETAILS[i-1]
    s.text((1576, 768), "03    "+title, 30, INK, bold=True)
    s.text((1848, 1183), note, 22, MUTED, "mm")
    def caption(x, y, name, color=INK):
        s.text((x,y), name, 22, color, "mm", True)
    if i == 1:
        s.wheel((1736,974), (138,0), (0,138))
        s.rod((1906,978),(2120,978),16)
        for x in (1964,2063):
            s.box((x,978), 48, 258, BRASS, INK, 8)
            for y in range(866,1102,28):
                s.line([(x-22,y),(x+22,y)], "#82511b", 4)
            s.box((x,978), 54, 38, INK)
        caption(1916,1030,"北")
        caption(2114,1030,"南")
    elif i == 2:
        for x, name, k in [(1640,"冲压","mechanical_press"),(1778,"搅拌","mechanical_mixer")]:
            s.tool((x,912), 86, (0,1), k)
            s.box((x,1055), 102, 36, "#93bdbd", INK, 6)
            caption(x,1108,name)
        s.wheel((1922,972), (66,0), (0,66), "saw")
        caption(1922,1108,"锯木")
        s.box((2053,977), 103, 103, TEAL, INK, 10)
        s.wheel((2053,932), (54,0), (0,29), "gear")
        caption(2053,1108,"石磨")
    elif i in (3,4,6):
        belt_strip(s, 1084)
        names = {3: ("石磨下料","水洗砂砾","燧石侧收","铁粒入桶"),
                 4: ("种子侧收","洗成面团","烟熏烘焙","面包入桶"),
                 6: ("磨出砂砾","水洗砂砾","燧石侧收","搅拌合金")}[i]
        for j, name in enumerate(names):
            x = 1645+135*j
            caption(x,868,name)
            if j == 1:
                s.dot((x,955), 45, BLUE, INK)
                for q in ellipse((x,955), (32,0), (0,32), n=5):
                    s.line([(x,955),q], WHITE, 10)
                s.arrow((x,1001),(x,1056), BLUE, 9)
            elif j == 2 and i == 4:
                s.burner((x,957), 89)
                s.arrow((x,1001),(x,1056), FIRE, 9)
            elif j == 3 and i == 6:
                s.tool((x,930), 76, (0,1), "mechanical_mixer")
                s.box((x,1046), 91, 28, TEAL, INK)
            else:
                s.box((x,953), 92, 80, "#b8a0ce", INK, 6)
                s.box((x,953), 92, 17, VIOLET)
                start, end = (x,1004), (x,1058)
                if j or i == 4:
                    start, end = end, start
                s.arrow(start, end, VIOLET, 9)
    elif i == 5:
        s.rod((1630,981),(2012,981),19)
        s.wheel((1630,981), (50,0), (0,37), "gear")
        s.wheel((1800,982), (74,0), (0,74), "saw")
        s.arrow((1800,909),(1800,842), TEAL, 10)
        caption(1717,850,"向北")
        s.tool((2012,904), 92, (0,1), "deployer")
        s.line([(2012,1033),(2012,1080)], TEAL, 7)
        for dx in (-16,16):
            s.dot((2012+dx,1041), 15, "#81b968", TEAL)
        s.box((2012,1084), 88, 17, "#a07448")
        for x, label in [(1630,"轴承"), (1800,"锯片"), (2012,"补苗机械手")]:
            caption(x,1123,label)
    elif i == 7:
        for x, sign in [(1718,1),(1978,-1)]:
            s.wheel((x,978), (111,0), (0,111), "crusher")
            s.arrow((x+sign*69,933),(x+sign*69,1023), WHITE, 13, INK)
        s.arrow((1848,865),(1848,1090), FIRE, 12)
        caption(1848,836,"顶部投料")
        caption(1848,1123,"轮缝下料",FIRE)
    elif i == 8:
        count = len(points(cells, "deployer"))
        for j in range(count//3):
            x = 1636+j*106
            s.box((x,931), 99, 184, PALE if j%2 == 0 else "#d8ece8", radius=7)
            caption(x,866, f"第{j+1}组")
            for k in range(3):
                u = x+31*(k-1)
                s.tool((u,958), 31, (0,1), "deployer")
                s.dot((u,912), 8+k*2, (BRASS, "#ba741d", "#8197aa")[k], INK)
        belt_strip(s, 1054)
        for x, name in [(1670,"冲压后进带"),(2012,"五轮后出料")]:
            caption(x,1114,name)
    elif i in (9,10):
        s.package((1830,899), 117, True)
        s.package((1830,1031), 117)
        s.arrow((1830,977),(1830,945), VIOLET, 6)
        if i == 9:
            s.arrow((1853,945),(1853,977), VIOLET, 6)
        s.box((2019,1031), 102, 71, "#ae94cb", INK, 10)
        s.line([(1890,1031),(1968,1031)], VIOLET, 10)
        s.box((1659,1031), 116, 92, "#d8c8e8", INK, 6)
        s.arrow((1717,1031),(1765,1031), VIOLET, 9)
        for x, title in [(1659,"背面库存"),(1830,"打包机"),(2019,"仓储链接站")]:
            caption(x,1124,title)
        caption(1998,899,"货物蛙港")
    else:
        engines = points(cells,"steam_engine")
        level = len(engines)
        n = 3 if level == 9 else 2
        s.steam((1702,915), 185, 133)
        # Show the heater footprint separately, including the otherwise hidden centre cell.
        for x in range(9,12):
            for z in range(5,8):
                q = (1702+(x-10)*46, 1071+(z-6)*43)
                if cells.get((x,1,z), ("",))[0] == "blaze_burner":
                    s.burner(q, 40)
                else:
                    s.box(q, 37, 35, PALE, "#a6bac7", 4)
        caption(1702,1152, f"{len(points(cells,'fluid_tank'))} 格罐体 · {level} 炉俯视")
        for j in range(n):
            y = 879+96*j
            s.rod((1862,y+48),(2109,y+48), 10)
            if level == 9:
                arc = ellipse((1850,y+9), (19,0), (0,19), n=24)
                if j == 1:
                    arc.reverse()
                s.line(arc[3:21], TEAL, 5)
                s.arrow(arc[17],arc[22],TEAL,7)
            for k in range(n):
                x = 1896+k*81
                s.piston((x,y),(x+13,y+48), 61)
        if level == 9:
            for j in range(3):
                s.wheel((2104,927+j*96),(20,0),(0,20),"gear")
        caption(1980, 845, f"{level} 台引擎连杆")
        if n == 2:
            caption(1980,1101,"北排与南排独立")


def render(source, out, font):
    safe(out)
    rows = templates(source)
    out.mkdir(exist_ok=True, parents=True)
    cards = []
    for i, (name, row) in enumerate(rows.items(), 1):
        obj = decode(gzip.decompress((source/name).read_bytes()))
        cells = {}
        for e in obj["blocks"]:
            state = obj["palette"][e["state"]]
            cells[tuple(e["pos"])] = state["Name"].split(":")[1], state.get("Properties", {})
        s = Sheet(font)
        title = f'C{i:02d}   {row["名称"]}'
        w,h,d = obj["size"]
        s.box((1100,75), 2200, 150, INK)
        s.box((52,75), 9, 80, "#61d7ba")
        s.text((87,75), title, 53, WHITE, bold=True)
        s.text((2140,75), f"宽 {w}   高 {h}   深 {d}      /      {len(cells)} 方块      /      {row['合法状态数']} 状态",
               30, WHITE, "rm")
        s.box((780,703), 1470, 1040, WHITE, radius=19)
        s.box((1848,432), 614, 498, WHITE, radius=19)
        s.box((1848,965), 614, 516, WHITE, radius=19)
        s.text((81,236), "01    装置结构", 31, INK, bold=True)
        s.text((1476,236), ("西北" if i >= 10 else "东南")+"视角    /    隐去玻璃与部分遮挡", 24, MUTED, "rm")
        s.text((1576,236), "02    分区俯视", 30, INK, bold=True)
        s.text((2120,236), "上北右东", 23, MUTED, "rm")
        Assembly(s,cells,i).draw()
        plan(s,cells,i,obj["size"])
        detail(s,cells,i)
        for j, (color, legend) in enumerate([(BRASS,"轮轴与传动"),(TEAL,"加工与动臂"),(BLUE,"风向与水路"),
                                             (FIRE,"加热与引擎"),(VIOLET,"仓储与物流"),(INK,"带面与料流")]):
            x = 84+j*355
            s.box((x,1294), 32, 32, color, radius=6)
            s.text((x+36,1294), legend, 27, INK, bold=True)
        s.line([(66,1350),(2135,1350)], "#bbcdd7")
        s.text((68,1401), name, 25, MUTED)
        s.text((2133,1401), "箭头表示建议运行方向或设备朝向    /    局部示意不按比例    /    启动设置见清单", 23, MUTED, "rm")
        png = Path(name).stem+".png"
        safe(out/png)
        s.save(out/png)
        steps = "".join(f"<li>{html.escape(t)}</li>" for t in row["摆放与启动"])
        cards.append(f'<article><a href="{png}"><img alt="{title}" src="{png}" width="2200" height="1460"></a>'
                     f'<details><summary>{title} · 摆放与启动</summary><ol>{steps}</ol></details></article>')
    page = """<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>冬日小镇 · 机械动力蓝图库</title>
<style>body{margin:3vw;background:#eaf0f3;color:#142f43;font:18px/1.7 system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,780px),1fr));gap:24px}
article{background:white;border-radius:16px;overflow:hidden}img{display:block;width:100%;height:auto}
details{padding:12px 22px}summary{cursor:pointer;font-weight:bold}</style>
<h1>冬日小镇　机械动力蓝图库</h1><p>点击图片放大结构、分区俯视与局部拆解。展开标题查看摆放与启动步骤。游戏打印和持续运行待实测。</p>
<main>"""+"".join(cards)+"</main></html>"
    safe(out/"index.html")
    (out/"index.html").write_text(page, "utf8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out", type=Path)
    ap.add_argument("--font", type=Path, default=Path("C:/Windows/Fonts/msyh.ttc"))
    args = ap.parse_args()
    render(SRC, args.out, args.font)
