"""Generate WH: NPCs profiles and opt-in placement functions for a WinterTown world."""
import argparse
import json
from pathlib import Path
import struct
import uuid

import v06_templates
import resident_orders as orders

ROOT = Path(__file__).resolve().parents[1]
ROSTER = orders.ROSTER
ROLES = ("innkeeper", "stationmaster", "smith")
FLOOR = dict(zip(ROLES, ("oak_planks", "polished_andesite", "cobblestone")))
NAMESPACE = "wintertown_residents"


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf8")


def transform(origin, rotation, x, y, z):
    """Clockwise about template (0,0,0), matching /place template without mirrors."""
    for _ in range(rotation // 90):
        x, z = -z, x
    a, b, c = origin
    return a + x, b + y, c + z


def minutes(text):
    hour, minute = map(int, text.split(":"))
    if not (0 <= hour < 24 and 0 <= minute < 60):
        raise ValueError(text)
    return hour * 60 + minute


def letter_graph(role, actor):
    """One WH graph per story. Each reader's flags choose the next scene and the signed pages."""
    letter = actor["letter"]
    cover = {"pages": [letter["cover"]], "choices": []}
    nodes = {"cover": cover}

    def flag(n, value=True, *, first=False):
        key = "first" if first else "read"
        return {"type": "flag", "flag": f"wt_{role}_{key}_{n}", "value": value}

    def choice(text, target, conditions=(), actions=()):
        return {"text": text, "next": target, "conditions": list(conditions), "actions": list(actions)}

    back = choice("再看看信封。", "cover")
    scenes = letter["scenes"]
    for n, scene in enumerate(scenes, 1):
        required = [flag(n, False)]
        if n > 1:
            required.append(flag(n - 1))
            score = {"type": "reputation", "faction": orders.faction(role)}
            limit = scene["points"]
            cover["choices"].append(choice(f"好感到 {limit} 点后，继续读《{scene['title']}》。", "tips",
                                           [*required, dict(score, max=limit - 1)]))
            required.append(dict(score, min=limit))
        answers = []
        for i, option in enumerate(scene["choices"]):
            reply = f"reply_{n}_{i}"
            actions = [dict(flag(n, i == 0, first=True), type="set_flag"), dict(flag(n), type="set_flag")]
            answers.append(choice(option["ask"], reply, [flag(n, False)], actions))
            if n == len(scenes):
                nodes[reply] = {"pages": [option["reply"]], "choices": [choice("您也给我写了信？", "signed")]}
                cover["choices"].append(choice("再听听那一天的结局。", reply, [flag(n), flag(n, i == 0, first=True)]))
            else:
                nodes[reply] = {"pages": [option["reply"]], "choices": [back]}
        for i, line in enumerate(scene["lines"]):
            target = f"scene_{n}_{i}"
            conditions = required if n == 1 else [*required, flag(n - 1, i == 0, first=True)]
            cover["choices"].append(choice(f"{n} · {scene['title']}", target, conditions))
            nodes[target] = {"pages": [line], "choices": answers}
    cover["choices"].append(choice("您喜欢什么礼物？", "tips"))
    cover["choices"].append(choice("聊聊在镇上的生活。", "", actions=[
        {"type": "goto_dialogue", "dialogue": f"wt_life_{role}"}]))
    nodes["tips"] = {"pages": ["紫水晶碎片、丁香，还有……曲奇。最后那样，请替我保密。\n"
                              "主手拿礼物，潜行右键我。每天每人一件。做个人日常也能增进好感。"], "choices": [back]}
    nodes["signed"] = {"pages": ["您的那一封，我亲手写好了。\n"
                                "结束交谈后，主手空着，潜行右键我。每人能领一本。"], "choices": []}
    return {"format": 2, "id": f"wt_{role}_letter", "start": "cover", "nodes": nodes}


def dialogue(role, actor):
    """WH selects the first matching entry. Never infer payment from conversation."""
    graphs, entries = {}, []
    met = f"wt_met_{role}"
    helped = "wt_snow_" + actor["contribution"]
    event = {"type": "var_compare", "scope": "world", "name": "wt_snow_train",
             "cmp": "eq", "value": "departed"}

    def flag(name):
        return {"type": "flag", "flag": name, "value": True}

    def branch(key, *conditions):
        name = f"wt_{role}_{key}"
        entries.append({"dialogue": name, "conditions": list(conditions)})
        node = {"pages": [actor[key]], "choices": []}
        nodes = {"hello": node, "daily": {"pages": [orders.daily_page(role)], "choices": []}}
        graphs[name] = {"format": 2, "id": name, "start": "hello", "nodes": nodes}
        # Every entry points to the same slip, including the returning-player
        # branches in an existing save. Only actually reading it unlocks mail.
        actions = [{"type": "set_flag", "flag": met, "value": True}]
        if role == "stationmaster":
            actions.append({"type": "set_flag", "flag": "wt_snow_note", "value": True})
        actions.append({"type": "goto_dialogue", "dialogue": orders.order_dialogue(role)})
        node["choices"].append({"text": actor["answer"] if key == "greeting" else "再给我看看委托单。",
                                "next": "", "actions": actions})
        # A personal errand must never visit the WH node used by the team objective.
        node["choices"].append({"text": "今天有什么我能帮忙的？（个人日常）", "next": "daily",
                                "actions": [{"type": "set_flag", "flag": met, "value": True}]})
        if role not in orders.PLACES:
            # Reuse the resident's life dialogue, including edits made in 0.3 worlds.
            topic, target = ("我还想聊点别的。", f"wt_life_{role}")
            if "letter" in actor:
                topic, target = ("伞柄里那封信呢？（个人故事）", f"wt_{role}_letter")
            node["choices"].append({"text": topic, "next": "", "actions": [
                {"type": "goto_dialogue", "dialogue": target}]})
            # WH checks this speaker's reputation, even after teammates finish the chapter.
            friend = actor["friend"]
            node["choices"].append({"text": friend["ask"], "next": "friend", "actions": [],
                                    "conditions": [{"type": "reputation", "faction": orders.faction(role),
                                                    "min": orders.friend_points(actor["order"])}]})
            nodes["friend"] = {"pages": [friend["line"]], "choices": []}

    branch("thanks", event, flag(helped))
    branch("departed", event)
    branch("helped", flag(helped))
    branch("return", flag(met))
    branch("greeting")
    graphs[orders.order_dialogue(role)] = orders.slip(role, actor)
    if "letter" in actor:
        story = letter_graph(role, actor)
        graphs[story["id"]] = story
    return entries, graphs


def order_profile(role, actor):
    entries, graphs = dialogue(role, actor)
    return {"format": 2, "name": actor["name"], "title": actor["title"],
            "faction": orders.faction(role), "show_title": True, "name_display": "always",
            "combat_preset": "passive", "attackable": False, "move_speed": 0.25,
            "entry_points": entries}, graphs


def build(role, actor, origin, rotation):
    profile, graphs = order_profile(role, actor)
    identity = uuid.uuid5(uuid.NAMESPACE_URL, "https://github.com/zws520q/WinterTown/residents/" + role)
    points = []
    for when, name, *coords in actor["route"]:
        x, y, z = transform(origin, rotation, *coords)
        if max(abs(x), abs(z)) > 29999983 or not -63 <= y <= 318:
            raise ValueError(f"{role}: outside the overworld")
        points.append({"name": name, "time": minutes(when), "x": x, "y": y, "z": z,
                       "pose": "", "radius": 1, "dim": "minecraft:overworld",
                       "no_path": "wait", "no_path_sec": 30})
    profile.update(id=str(identity), schedule_enabled=True, schedule_global=False,
                   schedule_walk=24, schedule=points)
    return profile, graphs


def placement(role, actor, origin, rotation, profile):
    """No tick handler, chunk tickets or changes to structures. Retry only after failed summons."""
    points = profile["schedule"]
    point = points[0]
    x, y, z = point["x"], point["y"], point["z"]
    tag = f"wt_resident_{role}"
    pid = ",".join(map(str, struct.unpack(">iiii", uuid.UUID(profile["id"]).bytes)))
    yaw = (90, 90, -90)[ROLES.index(role)] + rotation
    name = json.dumps({"text": actor["name"]}, ensure_ascii=False, separators=(",", ":"))
    item, dye = actor["hand"], int(actor["apron"], 16)
    data = (f'{{ProfileId:[I;{pid}],Tags:["{tag}"],CustomName:\'{name}\','
            f'PersistenceRequired:1b,Invulnerable:1b,Rotation:[{yaw}f,0f],'
            f'OriginPos:[I;{x},{y},{z}],OriginYaw:{yaw}f,OriginDim:"minecraft:overworld",'
            f'PlaceX:{x + .5}d,PlaceY:{y}d,PlaceZ:{z + .5}d,PlaceYaw:{yaw}f,PlaceDim:"minecraft:overworld",'
            f'HandItems:[{{id:"minecraft:{item}",Count:1b}},{{}}],HandDropChances:[0f,0f],'
            'ArmorItems:[{},{},{id:"minecraft:leather_chestplate",Count:1b,'
            f'tag:{{display:{{color:{dye}}}}}}},{{}}],ArmorDropChances:[0f,0f,0f,0f]}}')
    marker = f"{NAMESPACE}:placed"
    check = [f"execute in minecraft:overworld unless data storage {marker} {{{role}:1b}}",
             f"unless entity @e[type=wh_npcs:companion,tag={tag},limit=1]"]
    *coords, block = actor["landmark"]
    pos = " ".join(map(str, transform(origin, rotation, *coords)))
    check.append(f"if loaded {pos} if block {pos} minecraft:{block}")
    for pt in points:
        a, b, c = pt["x"], pt["y"], pt["z"]
        check.extend([f"if loaded {a} {b} {c}", f"if block {a} {b-1} {c} minecraft:{FLOOR[role]}",
                      f"if block {a} {b} {c} minecraft:air", f"if block {a} {b+1} {c} minecraft:air"])
    check.append(f"store success storage {marker} {role} byte 1 run summon wh_npcs:companion "
                 f"{x + .5} {y} {z + .5} {data}")
    return " ".join(check)


def order_hooks(functions):
    """Called by the operator or a trusted order system after it records the delivery."""
    folder = functions / "orders"
    folder.mkdir()
    for event, contributions in {"bread": ("meals",), "soup": ("soup",), "lamps": ("lamps",)}.items():
        commands = [f"execute if entity @s[type=minecraft:player] run whc flags set @s wt_snow_{part}"
                    for part in contributions]
        (folder / (event + ".mcfunction")).write_text("\n".join(commands) + "\n", encoding="utf8")
    (folder / "depart.mcfunction").write_text(
        "whc var world set wt_snow_train departed\n", encoding="utf8")


def generate(out, origins, rotations, *, templates=False, factions=None):
    actors = orders.founders()
    existing = json.loads(factions.read_text(encoding="utf8")) if factions is not None else []
    if not isinstance(existing, list) or any(not isinstance(f, dict) or "id" not in f for f in existing):
        raise ValueError("Expected the existing world's WH faction list")
    merged = orders.factions(actors, existing)
    blueprints = v06_templates.files() if templates else {}
    jobs, positions = [], set()
    for role, origin, angle in zip(ROLES, origins, rotations, strict=True):
        if angle not in (0, 90, 180, 270):
            raise ValueError("Use 0, 90, 180 or 270 degrees")
        actor = actors[role]
        profile, graphs = build(role, actor, origin, angle)
        for point in profile["schedule"]:
            here = (point["x"], point["y"], point["z"])
            if here in positions:
                raise ValueError(f"Overlapping waypoints: {here}")
            positions.add(here)
        jobs.append((profile, graphs, placement(role, actor, origin, angle, profile)))
    out.mkdir(parents=True, exist_ok=False)
    write_json(out / "wh_npcs/factions.json", merged)
    pack = out / "datapacks" / NAMESPACE
    write_json(pack / "pack.mcmeta", {"pack": {"pack_format": 15, "description": "WinterTown · 三位居民"}})
    functions = pack / "data" / NAMESPACE / "functions"
    functions.mkdir(parents=True)
    if templates:
        structures = functions.parent / "structures"
        structures.mkdir()
        for role, actor in actors.items():
            (structures / (role + ".nbt")).write_bytes(blueprints[actor["building"] + ".nbt"])
    for profile, graphs, _ in jobs:
        write_json(out / "wh_npcs/profiles" / (profile["id"] + ".json"), profile)
        for name, graph in graphs.items():
            write_json(out / "wh_npcs/dialogues" / (name + ".json"), graph)
    lines = []
    for role, (profile, _, cmd) in zip(ROLES, jobs, strict=True):
        lines.append(cmd)
        hint = {"text": profile["title"] + "尚未到岗。请靠近建筑，核对投影原点、朝向和三个站位。", "color": "yellow"}
        lines.append(f"execute unless data storage {NAMESPACE}:placed {{{role}:1b}} run tellraw @s "
                     + json.dumps(hint, ensure_ascii=False))
    (functions / "place.mcfunction").write_text("\n".join(lines) + "\n", encoding="utf8")
    order_hooks(functions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New directory for the world overlay")
    parser.add_argument("--factions", type=Path, help="Read and preserve an existing wh_npcs/factions.json")
    for role in ROLES:
        parser.add_argument("--" + role, type=int, nargs=3, required=True, metavar=("X", "Y", "Z"))
    parser.add_argument("--rotation", type=int, nargs=3, default=(0, 0, 0), metavar=("A03", "A05", "A06"))
    parser.add_argument("--templates", action="store_true",
                        help="Also expose the three existing 0.6.0 blueprints to /place template")
    args = parser.parse_args()
    origins = [getattr(args, r) for r in ROLES]
    try:
        generate(args.out, origins, args.rotation, templates=args.templates, factions=args.factions)
    except FileExistsError:
        parser.error("Choose a new output folder. Existing worlds will not be overwritten.")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    if args.templates:
        turns = {0: "none", 90: "clockwise_90", 180: "180", 270: "counterclockwise_90"}
        print("Optional test builds. These commands overwrite blocks. Use empty sites in a disposable world.")
        for role, (x, y, z), angle in zip(ROLES, origins, args.rotation):
            print(f"/place template {NAMESPACE}:{role} {x} {y} {z} {turns[angle]}")
    print("3 residents, 9 stops. Copy the new files into a stopped test world, then run /function "
          + NAMESPACE + ":place near the completed buildings.")


if __name__ == "__main__":
    main()
