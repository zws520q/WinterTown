"""Compile the six server-observed shield and guard transitions."""
import json
from math import tau

# Path, entity type, saved field, accepted scoreboard range.
BOSSES = (
    ("lich", "twilightforest:lich", "ShieldStrength", "0..6"),
    ("ignis", "cataclysm:ignis", "Shield_Durability", "0..3"),
    ("whale", "lost_aether_content:aerwhale_king", "StunTime", "0.."),
    ("staff", "goety:minister", "HasStaff", "0..1"),
    ("helmet", "cataclysm:ender_guardian", "is_Helmetless", "0..1"),
    ("hydra", "twilightforest:hydra", "NumHeads", "0..7"),
)
OBJECTIVES = "tick hp now old ok aux prev_aux valid tail hit notice hud".split()
ROOT = "wintertown_fx:break/"
P = "scoreboard players "
F = "function " + ROOT
VIEW = "@a[distance=..32,tag=!wt_quiet]"


def read(field, value):
    return (P+"set @s wb_ok 0",
            f"execute store success score @s wb_ok store result score @s wb_{value} "
            f"run data get entity @s {field} 1")


def reserve_hud(target, duration):
    return P + f"set {target} wb_hud {duration}"


def cue(name, pitch=1, volume=.82):
    return (f"playsound wintertown:fx.{name} master @a[distance=..24,tag=!wt_mute] "
            f"~ ~ ~ {volume} {pitch} .14")


def compile_break(pack, dust, spark, polar, relative):
    def fn(path, *lines):
        pack.fn("break/" + path, *lines)

    def frame(path, lines):
        return pack.frame("break/" + path, list(lines))

    def pulse(style, radius, height, count, reverse=False, size=.85):
        return list(dust(style, (polar(radius, tau*i/count, height) for i in range(count)),
                         size, reverse))

    def event(name, *lines):
        fn(name, P+"operation @s wb_hit = #now wf_time", *lines)

    def edge(condition, event_name):
        return f"execute {condition} run {F}{event_name}"

    pack.obj("tags/entity_types/shield_bosses", {"values": [kind for _, kind, _, _ in BOSSES]})
    fn("visit", "execute unless entity @s[type=twilightforest:lich,nbt=!{ShadowClone:0b}] "
       "unless score @s wb_tick = #now wf_time run "+F+"watch")
    fn("watch",
       "execute unless score @s wb_tick = #last wf_time run "+F+"invalidate",
       P+"operation @s wb_tick = #now wf_time",
       P+"set @s wb_hp 0",
       "execute store result score @s wb_hp run data get entity @s Health 1000",
       "execute unless score @s wb_hp matches 1.. run "+F+"invalidate",
       *(f"execute if score @s wb_hp matches 1.. if entity @s[type={kind}] run {F}{name}/sample"
         for name, kind, _, _ in BOSSES))
    fn("invalidate", P+"reset @s wb_old", P+"reset @s wb_prev_aux", P+"set @s wb_tail 0")

    for name, _, field, span in BOSSES:
        condition = {
            "whale": "if score @s wb_old matches 0 if score @s wb_now matches 1..",
            "staff": "if score @s wb_old matches 1 if score @s wb_now matches 0",
            "helmet": "if score @s wb_old matches 0 if score @s wb_now matches 1",
            "hydra": "if score @s wb_old > @s wb_now",
        }
        checks = [*read(field, "now"), P+"set @s wb_valid 0",
                  f"execute if score @s wb_ok matches 1 if score @s wb_now matches {span} "
                  f"run {P}set @s wb_valid 1"]
        if name == "ignis":
            checks.extend([*read("Is_Shield_Break", "aux"),
                           f"execute unless score @s wb_ok matches 1 run {P}set @s wb_valid 0",
                           f"execute unless score @s wb_aux matches 0..1 run {P}set @s wb_valid 0"])
        fn(name+"/sample", *checks,
           "execute if score @s wb_valid matches 0 run "+F+"invalidate",
           "execute if score @s wb_valid matches 1 run "+F+name+"/update")
        transitions = []
        if name == "lich":
            drop = "if score @s wb_old > @s wb_now "
            transitions.extend([
                f"execute if score @s wb_now > @s wb_old run {P}set @s wb_tail 0",
                edge(drop+"if score @s wb_now matches 1..5", "lich/chip"),
                edge(drop+"if score @s wb_now matches 0", "lich/final"),
            ])
        elif name == "ignis":
            transitions.extend([
                edge("if score @s wb_prev_aux matches 0 if score @s wb_aux matches 1", "ignis/down"),
                edge("if score @s wb_prev_aux matches 0 if score @s wb_aux matches 0 "
                     "if score @s wb_old < @s wb_now", "ignis/chip"),
                P+"operation @s wb_prev_aux = @s wb_aux",
            ])
        else:
            transitions.append(edge(condition[name], name+"/react"))
        fn(name+"/update", *transitions, P+"operation @s wb_old = @s wb_now",
           *([edge("if score @s wb_tail matches 1..", "lich/tail")] if name == "lich" else []))

    chips = []
    for remaining in range(1, 6):
        vertices = [polar(1.55, tau*i/6, 1.35) for i in range(6)]
        gap = remaining
        intact = []
        for side, start in enumerate(vertices):
            if side != gap:
                end = vertices[(side+1) % 6]
                intact.extend(tuple(a+(b-a)*step for a, b in zip(start, end))
                              for step in (0, .33, .67))
        angle = tau*(gap+.5)/6
        tip = polar(1.62, angle, 1.34)
        shards = [polar(r, angle+delta, y) for r, delta, y in
                  ((1.90, -.18, 1.5), (2.0, .15, 1.20), (2.22, .04, 1.66))]
        draw = frame(f"lich/chip{remaining}", [
            *dust("orbit", intact, .76 if remaining > 1 else 1.04, remaining == 1),
            *dust("orbit", shards, .83, True),
            spark("end_rod", 2, relative(tip), ".13 .13 .13", .045),
        ])
        chips.append(f"execute if score @s wb_now matches {remaining} run "+draw)

    event("lich/chip", *chips,
          P+"operation #delta wb_now = @s wb_old",
          P+"operation #delta wb_now -= @s wb_now",
          "execute if score #delta wb_now matches 2.. run " + frame("lich/extra", [
              spark("electric_spark", 4, "~ ~1.35 ~", ".55 .19 .55", .09)]),
          "execute if score @s wb_now matches 2.. run "+cue("shield_glass"),
          "execute if score @s wb_now matches 1 run "+cue("shield_glass", 1.45, .92))

    arcs = [polar(1.2+.12*i, tau*i/6 + (.1 if i % 2 else -.1), 1.06+.12*i)
            for i in range(6)]
    event("lich/final", P+"set @s wb_tail 1", cue("shield_collapse", volume=1),
          frame("lich/final", [
              *pulse("orbit", 1.60, 1.35, 16, True, 1.1),
              *pulse("orbit", .92, 1.18, 12, False),
              *dust("orbit", arcs, .84, True),
              *(spark("electric_spark", 1, relative(p), "0 0 0", .06) for p in arcs),
          ]),
          "execute if score @s wb_old matches 2.. run " + frame("lich/final_extra", [
              spark("end_rod", 8, "~ ~1.25 ~", ".60 .2 .60", .07)]))
    fn("lich/tail",
       P+"add @s wb_tail 1",
       "execute if score @s wb_tail matches 4 run " + frame("lich/rings", [
           *pulse("orbit", 2.25, .85, 16, True), *pulse("orbit", 2.88, .36, 16)]),
       f"execute if score @s wb_tail matches 5 run {P}set {VIEW} wb_notice 1",
       "execute if score @s wb_tail matches 7 run " + frame("lich/embers", [
           spark("end_rod", 8, "~ ~1.08 ~", ".65 .3 .65", .022),
           spark("reverse_portal", 8, "~ ~.55 ~", ".75 .23 .75", .022)]),
       f"execute if score @s wb_tail matches 7.. run {P}set @s wb_tail 0")

    event("ignis/chip",
          "execute if score @s wb_now matches 1..2 run "+cue("shield_slag"),
          "execute if score @s wb_now matches 3 run "+cue("shield_slag", .74, .96),
          "execute if score @s wb_now matches 1..2 run "+frame("ignis/chip", [
              *pulse("cinder", 1.7, 1.85, 12), spark("lava", 6, "~ ~1.85 ~", ".55 .25 .55")]),
          "execute if score @s wb_now matches 3 run "+frame("ignis/full_crack", [
              *pulse("cinder", 2.05, 1.8, 16, True), spark("electric_spark", 8, "~ ~1.8 ~")]))
    event("ignis/down", cue("shield_slag_end"))
    event("whale/react", cue("guard_gust"), frame("whale", [
        *pulse("halo", 3, .6, 16, True), spark("cloud", 8, "~ ~.5 ~", "1 .15 1", .13)]))
    event("staff/react", cue("guard_staff"), frame("staff", [
        *pulse("hex", 1.55, 1.0, 12), spark("ash", 8, "~ ~1.55 ~")]))
    event("helmet/react", cue("guard_helmet"), frame("helmet", [
        *pulse("hex", 1.40, 2.85, 16, True), spark("electric_spark", 8, "~ ~2.85 ~")]))
    # The command can orient a fan along the hydra's body, never identify an individual head.
    event("hydra/react", cue("guard_hydra"), "execute rotated ~ 0 run "+frame("hydra", [
        *(spark("poof", 2, f"^{x} ^2.65 ^{z}", ".15 .22 .18", .08)
          for x, z in ((-.9, 2.4), (-.45, 2.9), (0, 3.4), (.45, 2.9), (.9, 2.4))),
        *(spark("smoke", 2, f"^{x} ^2.35 ^{z}", ".2 .17 .2", .06)
          for x, z in ((-1.1, 2.8), (-.55, 3.5), (0, 3.9), (.55, 3.5), (1.1, 2.8))),
    ]))
    notice = "@a[tag=!wt_quiet,scores={wb_notice=1,wb_hud=0}]"
    fn("hud", f"title {notice} actionbar "+json.dumps({"text": "护盾破碎", "color": "gold"}),
       reserve_hud(notice, 60), P+"set @a[scores={wb_notice=1}] wb_notice 0")
