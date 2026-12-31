"""Compile scoreboard reactions for bosses without Java shield write hooks."""
import json
from math import tau

# Path, entity type, saved field, accepted scoreboard range.
BOSSES = (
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
    fn("visit", "execute unless score @s wb_tick = #now wf_time run "+F+"watch")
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
        fn(name+"/sample", *checks,
           "execute if score @s wb_valid matches 0 run "+F+"invalidate",
           "execute if score @s wb_valid matches 1 run "+F+name+"/update")
        fn(name+"/update", edge(condition[name], name+"/react"),
           P+"operation @s wb_old = @s wb_now")

    # Empty stubs replace these functions in overlay installations of the pack.
    for name, routes in (("lich", ("sample", "update", "chip", "final", "tail")),
                         ("ignis", ("sample", "update", "chip", "down"))):
        for route in routes:
            fn(name+"/"+route, "# Shield feedback is emitted by CombatFX.")
    for path in ("ignis/chip", "ignis/full_crack", "lich/extra", "lich/final",
                 "lich/final_extra", "lich/rings", "lich/embers", *(f"lich/chip{i}" for i in range(1, 6))):
        pack.fn("draw/break/"+path, "# Shield feedback is emitted by CombatFX.")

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
