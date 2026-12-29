"""Generate Scheme A rewards and private loot overrides for a staged 0.6.0 pack."""
from collections import Counter
from hashlib import blake2b
import json
import re
import zipfile

import alpha
import v05
from pack import ROOT, read_json, require

DESIGN = ROOT / "v06/loot_rewards.json"
BOSS_BOX = "wt_boss_v2"
COINS = {8: "bevel", 16: "sprocket", 64: "cog"}
POOL = "wintertown_accessory_v1"


def stable_id(key):
    # Reserve the 6 prefix, so the result is always a positive signed Java long.
    return "6" + blake2b(key.encode("ascii"), digest_size=8).hexdigest()[1:].upper()


def coins(value):
    result = []
    for unit, name in reversed(COINS.items()):
        count, value = divmod(value, unit)
        if count:
            result.append(("numismatics:" + name, count))
    require(value == 0, "Unrepresentable coin amount")
    return result


def item_reward(item, count):
    return dict(type="item", item=item, count=count, team_reward=False, auto="disabled")


def crate_item(box):
    return {"id": "ftbquests:lootcrate", "Count": 1, "tag": {"type": box}}


def declared_ids(node):
    if isinstance(node, dict):
        if isinstance(node.get("id"), str) and ":" not in node["id"]:
            yield node["id"]
        for value in node.values():
            yield from declared_ids(value)
    elif isinstance(node, list):
        for value in node:
            yield from declared_ids(value)


def book_plan(book, design):
    """Compute only the authored reward changes before writing to the staged book."""
    files = {p: read_json(p) for p in sorted(book.rglob("*.snbt"))}
    boxes = design["boxes"]
    bosses = design["bosses"]
    assignments = {qid: box for box, row in boxes.items() for qid in row.get("quests", [])}
    require(len(assignments) == 23 and len(bosses) == 34 and not assignments.keys() & bosses.keys(),
            "Reward whitelist overlap or count")
    assignments.update(dict.fromkeys(bosses, BOSS_BOX))
    require(Counter(assignments.values()) == dict(zip(boxes, (5, 13, 5, 34))),
            "Reward box allocation")
    require(len({row[0] for row in bosses.values()}) == 34, "Duplicate boss equipment")
    targets = set()
    changed = {}
    boss_types = Counter()
    copper = Counter()
    for path, chapter in files.items():
        for quest in chapter.get("quests", []):
            qid = quest["id"]
            if qid not in assignments:
                continue
            require(qid not in targets, qid)
            targets.add(qid)
            box = assignments[qid]
            retained = quest.get("rewards", [])
            old_coin = []
            if qid in bosses:
                item, stars, *extra = bosses[qid]
                [task] = quest["tasks"]
                task_type = task["type"]
                boss_types[task_type, stars] += 1
                values = {"item": (8, 16, 24), "advancement": (None, 32, 64, 128)}
                value = values[task_type][stars - 1]
                fixed = coins(value) + [(item, 1)]
                if stars == 4:
                    fixed += [("minecraft:disc_fragment_5", 1)] + [(resource, 1) for resource in extra]
                require(len(retained) == 1 and
                        retained[0]["item"] in {"minecraft:compass", "numismatics:spur"}, qid)
                if retained[0]["item"] == "numismatics:spur":
                    old_coin, retained = retained, []
                copper[task_type] += value
            else:
                fixed = coins(boxes[box]["coins"])
            content = fixed + [(crate_item(box), 1)]
            rewards = []
            for index, (item, count) in enumerate(content):
                key = box if isinstance(item, dict) else item
                rid = old_coin[0]["id"] if index == 0 and old_coin else stable_id(qid + "/" + key)
                rewards.append(dict(id=rid, **item_reward(item, count)))
            quest["rewards"] = retained + rewards
            changed[path] = chapter
    require(targets == assignments.keys(), "Missing reward quests: " + str(assignments.keys() - targets))
    require(boss_types == {("item", 1): 3, ("item", 2): 8, ("item", 3): 6,
                           ("advancement", 2): 3, ("advancement", 3): 6, ("advancement", 4): 8},
            "Boss proof distribution")
    require(copper == {"item": 296, "advancement": 1504}, "Scheme A boss currency")
    for box, row in boxes.items():
        require(sum(weight for _, _, weight in row["entries"]) == 100, box)
        path = book / "reward_tables" / (box + ".snbt")
        require(path not in files, "Existing reward table: " + box)
        table = dict(id=stable_id(box), title=row["title"], loot_size=row["rolls"], empty_weight=0,
                     loot_crate=dict(string_id=box, item_name=row["title"],
                                     drops=dict(passive=0, monster=0, boss=0)),
                     rewards=[dict(**item_reward(item, count), weight=weight)
                              for item, count, weight in row["entries"]])
        changed[path] = files[path] = table
    ids = [identifier for obj in files.values() for identifier in declared_ids(obj)]
    require(len({key.upper() for key in ids}) == len(ids) and
            all(re.fullmatch(r"[0-7][0-9A-Fa-f]{15}", key) for key in ids),
            "Duplicate or invalid quest object ID")
    return changed


def loot_path(key):
    namespace, path = key.split(":")
    return f"data/{namespace}/loot_tables/{path}.json"


def accessory_table(entries):
    require(sum(weight for _, weight in entries) == 100, "Accessory pool weight")
    return dict(type="minecraft:chest", pools=[
        dict(rolls=1, entries=[dict(type="minecraft:item", name=item, weight=weight)
                              for item, weight in entries])])


def append_pool(table, child, chance):
    require(table["type"] == "minecraft:chest" and
            all(pool.get("name") != POOL for pool in table["pools"]), child)
    table["pools"].append(dict(name=POOL, rolls=1,
                               conditions=[dict(condition="minecraft:random_chance", chance=chance)],
                               entries=[dict(type="minecraft:loot_table", name=child)]))
    return table


def loot_plan(mods, pack, design):
    """Use the existing private override where present, otherwise a unique installed JAR."""
    levels = design["exploration"]
    targets = {loot_path(key): tier for tier, row in levels.items() for key in row["targets"]}
    require(len(targets) == 14, "Exploration table whitelist")
    baseline = read_json(v05.BASE / "tables.json")
    overrides = {loot_path(key) for key in baseline}
    originals = {}
    for jar in sorted(mods.glob("*.jar")):
        with zipfile.ZipFile(jar) as archive:
            for path in targets.keys() & archive.NameToInfo.keys():
                require(path not in originals, "Duplicate JAR loot table: " + path)
                originals[path] = json.loads(archive.read(path))
    require(originals.keys() == targets.keys(), "Missing loot tables: " + str(targets.keys() - originals))
    result = {}
    for path, tier in targets.items():
        target = pack / path
        require(target.is_file() == (path in overrides), "Unexpected private override: " + path)
        original = originals[path]
        if target.is_file():
            staged = read_json(target)
            require(staged["pools"][:-1] == original["pools"] and
                    staged["pools"][-1].get("name") == "wintertown_adventure", path)
            original = staged
        result[target] = append_pool(original, "wintertown_adventure:accessory/" + tier,
                                     levels[tier]["chance"])
    for tier, row in levels.items():
        path = pack / loot_path("wintertown_adventure:accessory/" + tier)
        require(not path.exists(), "Existing accessory child: " + str(path))
        result[path] = accessory_table(row["entries"])
    return result


def stage(dest):
    """Write the generated files only inside the caller's isolated 0.6.0 stage."""
    design = read_json(DESIGN)
    book = dest / "config/ftbquests/quests"
    pack = dest / "config/paxi/datapacks/wintertown_adventure"
    alpha.check_book(book)
    rewards = book_plan(book, design)
    loot = loot_plan(dest / "mods", pack, design)
    for path, data in (rewards | loot).items():
        v05.dump(path, data)
    return {"reward_tables": 4, "upgraded_quests": 57, "exploration_tables": 14,
            "accessory_tables": 3}
