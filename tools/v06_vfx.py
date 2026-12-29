"""Compile the 1.20.1 WinterTown overlay. Pass a scratch data directory to preview."""
import argparse
import json
from math import cos, sin, sqrt, tau
from pathlib import Path

from v06_shield import OBJECTIVES as SHIELD_OBJECTIVES, compile_break, reserve_hud

DATA = Path(__file__).resolve().parents[1] / "v05/wintertown_adventure/data"
NS = "wintertown_fx"
# Primary, highlight, accent particle, entrance voice
PALETTE = {
    "grove": ("35e4a6", "ffd357", "glow", "chime"),
    "grotto": ("20cacc", "027363", "soul_fire_flame", "horn"),
    "halo": ("ffca5b", "fff9df", "end_rod", "chime"),
    "cinder": ("ff4e19", "ffbc43", "flame", "horn"),
    "orbit": ("a474ff", "ffe085", "reverse_portal", "hex"),
    "tide": ("286ddd", "66ffea", "glow", "horn"),
    "sand": ("da8540", "ffdc90", "wax_off", "horn"),
    "frost": ("6bb9ff", "d8fcff", "snowflake", "chime"),
    "hex": ("ab46fe", "ff365e", "witch", "hex"),
}
GATES = {
    "grove": ("twilightforest:twilight_forest", "暮色森林", "萤火引路，林海听星", "spore_blossom_air"),
    "grotto": ("undergarden:undergarden", "深暗之园", "沉入地心的潮声", "reverse_portal"),
    "halo": ("aether:the_aether", "天境", "云海之上，金羽初开", "wax_off"),
    "cinder": ("minecraft:the_nether", "下界", "余烬点燃赤色长夜", "lava"),
    "orbit": ("minecraft:the_end", "末地", "群星在虚空尽头回旋", "portal"),
}
BOSSES = {
    "twilightforest": {
        "naga": ("grove", "庭院之牙 · 娜迦"), "lich": ("orbit", "暮光巫妖"),
        "minoshroom": ("grove", "迷宫之角 · 米诺菇"), "hydra": ("cinder", "沼泽焚风 · 九头蛇"),
        "knight_phantom": ("orbit", "幽冢 · 幻影骑士"), "ur_ghast": ("cinder", "高塔之泪 · 暮初恶魂"),
        "alpha_yeti": ("frost", "风雪咆哮 · 雪怪首领"), "snow_queen": ("frost", "极光之冠 · 冰雪女王"),
    },
    "undergarden": {"forgotten_guardian": ("grotto", "遗忆守卫 · 忘却之门")},
    "aether": {"slider": ("halo", "青铜之心 · 滑行魔石"), "valkyrie_queen": ("halo", "白银之翼 · 武神女王"),
               "sun_spirit": ("halo", "黄金之座 · 烈阳巨灵")},
    "cataclysm": {
        "ignis": ("cinder", "熔炉之主 · 焰魔"), "netherite_monstrosity": ("cinder", "下界合金巨兽"),
        "ender_guardian": ("orbit", "虚空壁垒 · 末影守卫"), "ancient_remnant": ("sand", "沙海王陵 · 远古遗魂"),
        "the_leviathan": ("tide", "深海之噬 · 利维坦"), "maledictus": ("frost", "寒狱 · 诅咒之王"),
        "scylla": ("tide", "怒涛 · 斯库拉"), "the_harbinger": ("sand", "荒土重炮 · 先驱者"),
    },
    "goety": {
        "apostle": ("hex", "血月 · 使徒"), "vizier": ("hex", "灾厄宰相 · 维齐尔"),
        "ender_keeper": ("hex", "末影守望者"), "minister": ("hex", "黑弥撒 · 灾厄教父"),
        "hostile_redstone_monstrosity": ("hex", "咒核 · 红石巨兽"),
    },
    "minecraft": {"wither_skeleton": ("grove", "暮色王冠 · 暮色残响")},
}
AETHER = "#wintertown_fx:aether_bosses"
TRACK = "#wintertown_fx:tracked_bosses"
CROWN = "minecraft:wither_skeleton,tag=wt_echo"
BUDGET = 104
VIS = "@a[distance=..48,tag=!wt_quiet]"
AUDIO = "@a[distance=..48,tag=!wt_mute]"
P = "scoreboard players "
F = "function wintertown_fx:"


def rgb(s):
    return " ".join(f"{c/255:.3f}" for c in bytes.fromhex(s))


def ring(style, radius, phase, n=24, height=.32):
    """Phase is in radians. Use height harmonics so floor cues survive shallow angles."""
    for i in range(n):
        a = tau*i/n + phase
        r, y = radius, height
        if style == "grove":
            r *= 1 if i % 2 else .81
            y += .28*(1+sin(2*a+phase)) + .34*(i % 2)
        elif style == "grotto":
            y += .14*sin(3*a-phase)
        elif style == "halo":
            y += .47*abs(cos(a))**3
        elif style == "cinder":
            y += (.18, .74, .34)[i % 3]
        elif style == "orbit":
            y += .85 + .78*cos(a+phase)*(-1)**i
        elif style == "tide":
            y += .52*(1+sin(3*a-phase))
        elif style == "sand":
            r *= 1 - .15*(i % 4)
        elif style == "frost":
            r *= .72 if i % 4 else 1.12
            y += .62 if i % 4 == 0 else .12
        elif style == "hex":
            r *= .83+.22*cos(6*a-6*phase)
            y += .25*(1+sin(4*a))
        yield (r*cos(a), y, r*sin(a))


def entry(style, k):
    t = k/10
    if style == "halo":
        for side in (-1, 1):
            for i in range(8):
                u = i/7
                # Sweep two open wings away from the camera, keeping the roots apart.
                yield (side*(1.35+.65*t+u*(1.7+1.15*t)),
                       .92+.45*t+2.65*u**2.8, -.18+1.36*t-2.65*u**3)
    elif style == "orbit":
        for band in (-1, 1):
            for i in range(8):
                angle = tau*i/8+band*.227*k
                radius = 3.28+band*.81+.14*sin(t*tau)
                yield polar(radius, angle, 1.25+band*.64*cos(angle))
    elif style == "grove":
        for j in (-1, 1):
            for i in range(8):
                a = tau*i/8 + j*t*3.9
                r = 1.75+j*.37+.43*sin(t*3)
                yield (r*cos(a), 1.1+j*.54+.28*sin(2*a)+t, r*sin(a))
    else:
        r = .65+2.9*t if style == "grotto" else 1.9+.75*sin(9*t)
        yield from ring(style, r, 3*t, 16, .25+t*.6)
        if style == "grotto":
            for j in range(4):
                a = 12*t+j*.58
                yield (.74*cos(a), 3*t+.21*j, .74*sin(a))


def polar(r, angle, y):
    return r*cos(angle), y, r*sin(angle)


def relative(point):
    return " ".join(f"~{v:.3f}" for v in point)


def sigil(frame, twist, tips):
    # Sample the straight edges from each point to the two adjacent valleys.
    radius = 1.6+.7*frame
    for j in range(tips):
        angle = twist+j*tau/tips
        x, _, z = polar(radius, angle, .19)
        for side in (-1, 1):
            vx, _, vz = polar(.49*radius, angle+side*tau/(2*tips), .19)
            for k in range(12//tips):
                t = (k+(side > 0))/(12//tips)
                yield x+(vx-x)*t, .19, z+(vz-z)*t


def helix(frame, twist):
    # Each new slice continues the previous one. The two strands stay antipodal.
    for arm in (0, 1):
        for i in range(4):
            t = (frame*4+i)/11
            yield polar(.81, twist+tau*(1.27*t+arm/2), .43+5.8*t)


def orbit(frame, twist):
    for side, count in ((1, 3), (-1, 2)):
        for j in range(count):
            angle = twist + side*(.58+(frame*count+j)*2.08/(3*count-1))
            yield polar(2.06+side*.26, angle, 1.12+side*.52+.24*cos(angle))


def fronts(frame, twist):
    for band in (0, 1):
        for j in range(24):
            angle = tau*(j+band*.5)/24 + twist+.12*frame
            yield polar((3.6+2.4*frame)*(1-.25*band), angle, .25+.5*band)


def fracture(twist):
    for j in range(6):
        a = twist+tau*(j+.5)/6
        for i in range(6):
            r = (.38+.63*i)*(1 if j % 3 else .73)
            yield polar(r, a+(.08 if i == 2 else 0), 1.65-.33*r*sin(a))


def sphere():
    for i in range(56):
        h = (2*i+1)/56-1
        yield polar(4.75*sqrt(1-h*h), i*tau*.381966, 5+4.75*h)


def dust(style, pts, size=1.12, reverse=None):
    a, b = map(rgb, PALETTE[style][:2])
    for i, (x, y, z) in enumerate(pts):
        highlight = i % 3 == 0 if reverse is None else reverse
        start, end = (b, a) if highlight else (a, b)
        yield (f"particle minecraft:dust_color_transition {start} {size:.2f} {end} "
               f"~{x:.3f} ~{y:.3f} ~{z:.3f} 0 0 0 0 1 normal @s[tag=!wt_quiet]")


def spark(kind, count, at="~ ~1 ~", spread="0.2 0.35 0.2", speed=.03):
    return f"particle minecraft:{kind} {at} {spread} {speed} {count} normal @s[tag=!wt_quiet]"


def gate_particles(style, i, accent, extra):
    pts = list(entry(style, i))
    if style in ("halo", "orbit"):
        # Dust has no alpha argument in 1.20.1. Reduce coverage at the inner edge.
        for j, point in enumerate(pts):
            size = .68+.39*(j % 8)/7 if style == "halo" else (.73 if j < 8 else .98)
            highlight = j % 8 in (3, 6) if style == "halo" else j < 8
            yield from dust(style, [point], size, highlight)
        for particle, j in ((accent, 6), (extra, 14)):
            yield spark(particle, 1, relative(pts[j]), "0 0 0", .005)
    else:
        yield from dust(style, pts)
        yield spark(accent, 2, relative(pts[-1]))
        yield spark(extra, 2, f"~ ~{.2+i*.29:.2f} ~", ".32 .21 .32")


def sound(name, pitch=1, local=False, volume=.72):
    target = "@s[tag=!wt_mute]" if local else AUDIO
    return f"playsound wintertown:fx.{name} master {target} ~ ~ ~ {volume} {pitch} 0.42"


def title(main, sub, color, local=False):
    target = "@s[tag=!wt_quiet]" if local else VIS
    data = {"text": main, "color": "#"+color}
    if main in ("\ue001", "\ue003"):
        data["font"] = "wintertown:fx"
    return [reserve_hud(target, 34), f"title {target} times 2 24 6",
            f"title {target} subtitle " + json.dumps({"text": sub, "color": "#"+color}),
            f"title {target} title " + json.dumps(data)]


class Pack:
    def __init__(self):
        self.files = {}

    def fn(self, path, *lines):
        self.files[f"functions/{path}.mcfunction"] = "\n".join(lines)+"\n"

    def obj(self, path, value):
        self.files[path+".json"] = json.dumps(value, indent=2)+"\n"

    def frame(self, path, lines):
        # Reserve a full frame per viewer before sending any of its points.
        cost = sum(int(line.split()[-3]) for line in lines)
        self.fn("draw/"+path, P+f"remove @s wf_budget {cost}", *lines)
        return (f"execute as @a[distance=..48,tag=!wt_quiet,scores={{wf_budget={cost}..}}] "
                f"run {F}draw/{path}")

    def gate(self, style, idx):
        dim, name, poetry, extra = GATES[style]
        color, _, accent, _ = PALETTE[style]
        base = "gate/"+style
        self.obj("advancements/"+base, {
            "criteria": {"enter": {"trigger": "minecraft:changed_dimension", "conditions": {"to": dim}}},
            "rewards": {"function": NS+":"+base+"/start"}})
        self.fn(base+"/start", f"advancement revoke @s only wintertown_fx:{base}",
                P+f"set @s wf_dim {idx}", P+"set @s wf_entry 0")
        # Only evaluate the dimension check for players who entered this dimension.
        lines = [f"execute unless dimension {dim} run {P}set @s wf_dim 0",
                 f"execute if score @s wf_dim matches {idx} run {F}{base}/step"]
        self.fn(base+"/check", *lines)
        self.fn(base+"/step",
                f"execute if score @s wf_entry matches 0 run {sound(style, local=True)}",
                f"execute if score @s wf_entry matches 0..40 unless entity @s[tag=wt_quiet] run {F}{base}/animate",
                f"execute if score @s wf_entry matches 41 if score #beat wf_time matches 0 run "
                + spark(accent, 1, "~ ~1.4 ~", "1.7 0.65 1.7", .005),
                f"execute if score @s wf_entry matches ..40 run {P}add @s wf_entry 1")
        lines = []
        for i in range(11):
            key = f"{base}/f{i}"
            lines.append(f"execute if score @s wf_entry matches {4*i} run {F}{key}")
            self.fn(key, *(title(name, poetry, color, True) if i == 1 else []),
                    *gate_particles(style, i, accent, extra))
        self.fn(base+"/animate", *lines)

    def style(self, s, idx):
        color, _, accent, voice = PALETTE[s]
        pitch = round(.82+.04*idx, 2)
        start = [P+"set @s wf_intro 0", sound(voice, pitch)]
        for ns, members in BOSSES.items():
            for mob, (style, name) in members.items():
                if style == s:
                    start.extend(f"execute if entity @s[type={ns}:{mob}] run {line}"
                                 for line in title(" ", name, color))
        if s == "halo":
            other = "".join(f",type=!aether:{mob}" for mob in BOSSES["aether"])
            start.extend(f"execute if entity @s[tag=wf_live{other}] run {line}"
                         for line in title(" ", "云穹守护者", color))
        self.fn(s+"/wake", *start)
        live, intros = [], []
        tips = 4 if s in ("halo", "orbit", "sand") else 6
        twist = .085*(idx-5)
        for i in range(3):
            lines = [next(dust(s, [pt], size, j >= 3))
                     for j, (pt, size) in enumerate(zip(orbit(i, twist), (.85, 1.15, 1.5, .9, 1.42)))]
            live.append(f"execute if score #beat wf_time matches 0 if score #arc wf_time matches {i} run "
                        + self.frame(f"{s}/orbit{i}", lines))
            lines = [*dust(s, sigil(i, twist, tips), .98),
                     *(spark(accent, 1, relative(p), "0 0 0", .005) for p in helix(i, twist))]
            intros.append(f"execute if score @s wf_intro matches {4*i} run "
                          + self.frame(f"{s}/intro{i}", lines))
            wave = list(fronts(i, twist))
            lines = [*dust(s, wave[:24], 1.42, False), *dust(s, wave[24:], .92, True)]
            if i == 0:
                lines += [spark("flash", 1), spark("sonic_boom", 1), spark(accent, 4)]
            live.append(f"execute if score @s wf_wave matches {2*i} run "
                        + self.frame(f"{s}/wave{i}", lines))
        # On first contact with a wounded boss, reserve the warning before the intro.
        self.fn(s+"/live", *live, *intros,
                "execute if score @s wf_intro matches 11 run "+sound("veil", pitch, volume=.29))
        self.fn(s+"/phase", *title("\ue001", "领域震荡", color), sound("surge", pitch))
        shards = list(fracture(twist))
        cracks = [next(dust(s, [pt], 1.56-.18*(j % 6), j % 6 in (1, 4)))
                  for j, pt in enumerate(shards)]
        cracks.extend(spark("electric_spark" if j % 2 else "crit", 1, relative(p), ".06 .06 .06")
                      for j, p in enumerate(shards[4::6]))
        self.fn(s+"/hit", sound("fracture", pitch), self.frame(s+"/hit", cracks))
        ending = []
        for age, lines in (
            (0, list(dust(s, ring(s, 2.4, 0)))),
            (4, list(dust(s, ring(s, .85, .43)))),
            (8, [*dust(s, sphere(), 1.54), spark(accent, 6, "~ ~5 ~", "1.3 1.3 1.3")]),
            (16, [*(spark("end_rod", 1, f"~ ~{.75*i} ~", ".04 .05 .04") for i in range(1, 17)),
                  spark("falling_spore_blossom", 12, "~ ~8 ~", "1.45 .22 1.45", .005),
                  *dust(s, ((0, .5*i, 0) for i in range(25)), 1.4)])):
            ending.append(f"execute if score @s wf_age matches {age} run "
                          + self.frame(f"{s}/end{age}", lines))
        self.fn(s+"/end", *ending,
                "execute if score @s wf_age matches 8 run "+sound("surge", 1.22, volume=.44),
                *("execute if score @s wf_age matches 16 run "+line
                  for line in [*title("\ue003", "星火长明", color), sound("zenith", pitch)]))

    def route(self, event):
        return [f"execute if score @s wf_style matches {idx} run {F}{s}/{event}"
                for idx, s in enumerate(PALETTE, 1)]

    def roster(self):
        # Hand-maintained extension point. Regeneration must not drop addon entries.
        tag = "tags/entity_types/aether_bosses.json"
        self.files[tag] = (DATA / NS / tag).read_text("utf8")
        tracked = [AETHER]
        init = [P+"add #next wf_id 1", P+"operation @s wf_id = #next wf_id"]
        for ns, members in BOSSES.items():
            if ns == "aether":
                members = {"sky": ("halo", "")}
            for mob, (style, _) in members.items():
                entity = AETHER if ns == "aether" else ns+":"+mob
                if ns not in ("aether", "minecraft"):
                    tracked.append(entity)
                criterion = {"type": entity}
                if ns == "minecraft":
                    criterion["nbt"] = '{Tags:["wt_echo"]}'
                code = len(init)
                head = f"execute if entity @s[type={entity}] run "
                init.extend([head+P+f"set @s wf_kind {code}",
                             head+P+f"set @s wf_style {list(PALETTE).index(style)+1}"])
                key = "slay/"+mob
                self.obj("advancements/"+key, {
                    "criteria": {"kill": {"trigger": "minecraft:player_killed_entity",
                                          "conditions": {"entity": criterion}}},
                    "rewards": {"function": NS+":"+key}})
                self.fn(key, "advancement revoke @s only wintertown_fx:"+key,
                        P+"set #found wf_id 0",
                        "execute at @s unless dimension eternal_starlight:starlight "
                        f"as @e[type=marker,tag=wf_pin,scores={{wf_kind={code}}},distance=..96,sort=nearest] "
                        "at @s run "+F+"candidate",
                        *(["function wintertown_adventure:fx/announce"]
                          if mob not in ("naga", "ignis", "apostle", "wither_skeleton") else []))
        self.obj("tags/entity_types/tracked_bosses", {"values": tracked})
        self.fn("identify", *init)

    def anchors(self):
        # One owner per pin even in a knight swarm. No passengers or edits to mob NBT.
        self.fn("follow",
                P+"operation #id wf_id = @s wf_id", P+"operation #kind wf_kind = @s wf_kind",
                P+"operation #style wf_style = @s wf_style", P+"set #bound wf_id 0",
                "execute as @e[type=marker,tag=wf_pin,distance=..96] if score @s wf_id = #id wf_id "
                "run "+F+"move",
                "execute if score #bound wf_id matches 0 summon minecraft:marker run "+F+"pin")
        self.fn("pin", "tag @s add wf_pin", P+"operation @s wf_id = #id wf_id",
                P+"operation @s wf_kind = #kind wf_kind", P+"operation @s wf_style = #style wf_style",
                P+"operation @s wf_stamp = #now wf_time")
        self.fn("move", "tp @s ~ ~ ~", P+"set #bound wf_id 1", P+"operation @s wf_stamp = #now wf_time")
        self.fn("candidate", P+"operation #id wf_id = @s wf_id", P+"set #alive wf_id 0",
                *(f"execute as @e[type={kind},distance=..96] if score @s wf_id = #id wf_id "
                  "run "+P+"set #alive wf_id 1" for kind in (TRACK, CROWN)),
                P+"operation @s wf_age = #now wf_time", P+"operation @s wf_age -= @s wf_stamp",
                "execute if score #found wf_id matches 0 if score #alive wf_id matches 0 "
                "if score @s wf_age matches 0..1 run "+F+"finish")
        self.fn("finish", P+"set #found wf_id 1", "tag @s remove wf_pin", "tag @s add wf_burst",
                P+"operation @s wf_stamp = #now wf_time", P+"set @s wf_age 0", F+"end")
        self.fn("end", *self.route("end"))
        self.fn("age", P+"operation @s wf_age = #now wf_time", P+"operation @s wf_age -= @s wf_stamp",
                "execute if score @s wf_age matches 1..16 if entity "+AUDIO+" run "+F+"end",
                "execute unless score @s wf_age matches 0..15 run kill @s")
        self.fn("cleanup",
                "execute as @e[type=marker,tag=wf_pin] unless score @s wf_stamp = #now wf_time run kill @s",
                "execute as @e[type=marker,tag=wf_burst] at @s run "+F+"age")

    def combat(self):
        # Forked execute selectors can resolve before any branch has updated wf_seen.
        self.fn("visit", "execute unless score @s wf_seen = #now wf_time run "+F+"watch")
        self.fn("watch",
                "execute unless score @s wf_seen = #last wf_time run "+P+"reset @s wf_prev",
                P+"operation @s wf_seen = #now wf_time",
                "execute unless score @s wf_id matches 1.. run "+F+"identify",
                F+"follow",
                "execute unless entity @s[tag=wf_live] if entity @a[tag=!wt_mute,distance=..36] run "+F+"wake",
                "execute if entity @s[tag=wf_live] run "+F+"combat")
        self.fn("wake", "tag @s add wf_live", *self.route("wake"), F+"sample")
        self.fn("combat",
                "execute unless score @s wf_intro matches 0 if score #beat wf_time matches 0 run "+F+"sample",
                "execute unless score @s wf_intro matches 0 if score #beat wf_time matches 3 run "+F+"sample",
                *self.route("live"),
                "execute if score @s wf_intro matches ..11 run "+P+"add @s wf_intro 1",
                "execute if score @s wf_wave matches ..4 run "+P+"add @s wf_wave 1",
                "execute if score @s wf_cd matches 1.. run "+P+"remove @s wf_cd 1",
                "execute if score @s wf_queue matches 1 if score @s wf_wave matches 5 run "+F+"phase")
        # Compare cross-products, never a floored percentage. Attribute get includes modifiers.
        self.fn("sample",
                "execute store result score @s wf_hp run data get entity @s Health 1000",
                "execute store result score @s wf_max run attribute @s minecraft:generic.max_health get 1000",
                "execute if score @s wf_max matches 1..21474836 run "+F+"thresholds")
        self.fn("thresholds",
                P+"operation #hp wf_math = @s wf_hp", P+"operation #hp wf_math *= #100 wf_math",
                P+"operation #line wf_math = @s wf_max", P+"operation #line wf_math *= #66 wf_math",
                "execute unless entity @s[tag=wf_66] if score #hp wf_math <= #line wf_math run "+F+"high",
                P+"operation #line wf_math = @s wf_max", P+"operation #line wf_math *= #33 wf_math",
                "execute unless entity @s[tag=wf_33] if score #hp wf_math <= #line wf_math run "+F+"low",
                P+"operation #line wf_math = @s wf_max", P+"operation #line wf_math *= #8 wf_math",
                P+"operation #loss wf_math = @s wf_prev", P+"operation #loss wf_math -= @s wf_hp",
                P+"operation #loss wf_math *= #100 wf_math",
                "execute if score @s wf_prev matches 1..21474836 unless score @s wf_cd matches 1.. "
                "if score #loss wf_math >= #line wf_math unless score @s wb_hit = #now wf_time run "+F+"hit",
                P+"operation @s wf_prev = @s wf_hp")
        self.fn("high", "tag @s add wf_66", F+"phase")
        self.fn("low", "tag @s add wf_33", P+"set @s wf_queue 1",
                "execute unless score @s wf_wave matches 0..4 run "+F+"phase")
        self.fn("phase", P+"set @s wf_queue 0", P+"set @s wf_wave 0", *self.route("phase"))
        self.fn("hit", P+"set @s wf_cd 9", *self.route("hit"))

    def compile(self):
        self.roster()
        self.anchors()
        self.combat()
        compile_break(self, dust, spark, polar, relative)
        for idx, s in enumerate(PALETTE, 1):
            self.style(s, idx)
        for idx, s in enumerate(GATES, 1):
            self.gate(s, idx)
        objectives = ("time dim entry budget seen style kind intro wave queue cd hp max prev "
                      "math id stamp age").split()
        self.fn("load", *(f"scoreboard objectives add wf_{k} dummy" for k in objectives),
                *(f"scoreboard objectives add wb_{k} dummy" for k in SHIELD_OBJECTIVES),
                P+"reset * wb_tick", P+"reset * wb_hit", P+"reset * wb_notice",
                *(P+f"set #{k} wf_math {k}" for k in (8, 33, 66, 100)))
        self.fn("tick",
                P+"operation #last wf_time = #now wf_time",
                "execute store result score #now wf_time run time query gametime",
                P+"add #beat wf_time 1",
                "execute if score #beat wf_time matches 6.. run "+P+"set #beat wf_time 0",
                "execute if score #beat wf_time matches 0 run "+P+"add #arc wf_time 1",
                "execute if score #arc wf_time matches 3.. run "+P+"set #arc wf_time 0",
                P+f"set @a[tag=!wt_quiet] wf_budget {BUDGET}",
                P+"add @a wb_hud 0", P+"remove @a[scores={wb_hud=1..}] wb_hud 1",
                "execute as @a[tag=!wt_mute,gamemode=!spectator] at @s "
                "unless dimension eternal_starlight:starlight "
                "as @e[type=#wintertown_fx:shield_bosses,distance=..48] at @s run "+F+"break/visit",
                *(f"execute as @a[scores={{wf_dim={i}}}] at @s run {F}gate/{s}/check"
                  for i, s in enumerate(GATES, 1)),
                *("execute as @a[tag=!wt_mute,gamemode=!spectator] at @s unless dimension eternal_starlight:starlight "
                  f"as @e[type={kind},distance=..48] at @s run "+F+"visit" for kind in (TRACK, CROWN)),
                F+"cleanup", F+"break/hud")
        return self.files


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("data", type=Path)
    dest = parser.parse_args().data / NS
    for name, body in Pack().compile().items():
        target = dest / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf8", newline="\n")
