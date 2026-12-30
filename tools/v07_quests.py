"""Build and verify the additive 0.7 quest overlay after Scheme A and residents."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re

import alpha
from pack import ROOT, read_json, require
import quest_layout
import quest_policy
import resident_orders as residents
import v06_loot_rewards as loot

BOOK = Path("config/ftbquests/quests")
OVERLAY = ROOT / "v07-alpha" / BOOK / "chapters"
LOCK = ROOT / "v07-alpha/quests.lock.json"
COUNTS = {"a07": 12, "l06": 12, "l02": 4, "l03": 6}
# Separate routes stay independent, including the class and search introductions.
LAYOUTS = {
    "a07": [(-7, 0), (-4.5, -2), (-2, -3.5), (0.5, -3.5), (3, -3.5),
            (-4.5, 2), (-2, 3.5), (0.5, 3.5),
            (1.5, 0), (4, -1), (4, 1.5), (6.5, 1.5)],
    "l06": [(-6, -0.5), (-3, -2.25), (-3, 1.25), (0, -0.5), (-6, -3.5),
            (0, -3.5), (3, -3.5), (-3, 3.5), (0, 3.5), (3, 3.5),
            (3, -0.5), (6, -0.5)],
}
# Attach to stock ticker, railway, kitchen, vending; landmarks and residential builds.
BRANCHES = {
    "l02": {
        "auto_sorting_depot": ("1701", 10, -1.5),
        "elevated_steam_station": ("1A01", 10, -3.5),
        "auto_kitchen_workshop": ("1001", -7.5, 5.5),
        "boss_prep_kiosk": ("0F01", 7.5, 1.5),
    },
    "l03": {
        "clocktower_plaza": ("1001", 7.5, 3.5),
        "brick_post_office": ("clocktower_plaza", 7.5, 1),
        "vivian_astro_tower": ("hearth_inn", -7.5, 1),
        "adventurers_guild": ("brick_post_office", 7.5, -1.5),
        "hearth_inn": ("0E01", -7.5, 3.5),
        "dimensional_sanctum": ("vivian_astro_tower", -7.5, -1.5),
    },
}
# Use installed art, without duplicating textures or changing the shared art pack.
ART = {"a07": "a01", "l06": "l00"}
KEYS = {" R 键": "翻滚键", " C 键": "甩钩键", " G 键": "饰品栏快捷键",
        " O 键": "技能键", " N 键": "路径点快捷键"}


def prose(text):
    for key, action in KEYS.items():
        text = text.replace(key, action)
    return (text.replace("试过翻滚键翻滚身法", "练习过翻滚")
            .replace("衔接翻滚键翻滚拉出身位", "按翻滚键拉开距离")
            .replace("按甩钩键甩钩", "按甩钩键")
            .replace("按路径点快捷键打路径点", "用快捷键标记路径点"))


def baseline():
    """Rebuild the staged book in memory. Resident files use native, non-JSON SNBT."""
    planned = loot.book_plan(alpha.BOOK, read_json(loot.DESIGN))
    files = {p.relative_to(alpha.BOOK): read_json(p) for p in alpha.BOOK.rglob("*.snbt")}
    files.update({p.relative_to(alpha.BOOK): data for p, data in planned.items()})
    chapters = {p.stem: data for p, data in files.items() if p.parent == Path("chapters")}
    require(len(chapters) == 18 and sum(len(c["quests"]) for c in chapters.values()) == 1080,
            "Unexpected pre-resident book")
    actors = residents.catalog()
    extra = {p.stem: residents.chapter(actors, p) for p in residents.CHAPTERS}
    require(len(extra) == 3 and sum(len(c["quests"]) for c in extra.values()) == 14, "Resident book")
    chapters.update(extra)
    return chapters, {p: data for p, data in files.items() if p.parent != Path("chapters")}


def identifier(key):
    return loot.stable_id("v07/" + key)


def tasks(key, spec, icon):
    # The supplied flat export has trophies but no entity or dimension entries.
    kind = spec["type"]
    if kind == "kill":
        require(icon == spec["entity"] + "_trophy", key)
        items = [icon]
    elif kind == "item" and spec["items"] != ["contact:mailbox"]:
        require(spec["consume_items"] is False, key)
        items = spec["items"]
    else:
        require(kind in {"checkmark", "dimension"} or spec["items"] == ["contact:mailbox"], key)
        title = prose(spec["task_title"])
        if kind == "dimension":
            title = "确认已" + title
        if kind == "item":
            title = "已准备任意颜色的邮箱并了解好友寄件方法"
        return [dict(id=identifier(key + "/confirm"), type="checkmark", title=title)]
    return [dict(id=identifier(key + "/" + item), type="item", item=item, consume_items=False)
            for item in items]


def generate(base, story, blueprints):
    result = {}
    sources = {c["chapter_key"]: c for c in story["chapters"]} | blueprints["additions"]
    require(sources.keys() == COUNTS.keys(), "Chapter keys")
    for name, source in sources.items():
        if name in ART:
            sample = base[ART[name]]
            chapter = dict(id=identifier(name), filename=name, group=source["group_id"],
                           title=source["title"], subtitle=[source["subtitle"]],
                           icon=source["suggested_icon"], order_index=source["suggested_order_index"],
                           tags=sample["tags"], images=[dict(sample["images"][0], y=0.0)], quests=[])
        else:
            chapter = deepcopy(base[name])
        for index, q in enumerate(source["quests"]):
            key = q["node_key"]
            if name in BRANCHES:
                prefix = name + "_bp_"
                parent, x, y = BRANCHES[name][key.removeprefix(prefix)]
                deps = [chapter["id"][:-4] + parent if len(parent) == 4 else identifier(prefix + parent)]
            else:
                x, y = LAYOUTS[name][index]
                deps = [identifier(k) for k in q["dependencies"]]
            tier = q["suggested_reward_tier"]
            require(story["reward_tiers"][tier]["title"] == q["suggested_reward_label"], key)
            icon = q["suggested_icon"]
            if icon == "contact:mailbox":
                icon = "contact:red_mailbox"
            reward = dict(id=identifier(key + "/reward"), **loot.item_reward(loot.crate_item(tier), 1))
            quest = dict(id=identifier(key), title=prose(q["title"]), subtitle=prose(q["subtitle"]),
                         description=list(map(prose, q["description"])), icon=icon,
                         x=float(x), y=float(y), shape="hexagon" if not deps else "circle",
                         size=1.35 if not deps else 1.0, tasks=tasks(key, q["suggested_task"], icon),
                         rewards=[reward])
            if deps:
                quest["dependencies"] = deps
            chapter["quests"].append(quest)
        result[name] = chapter
    return result


def check_text(name, text):
    quest_policy.copy_check(text, name)
    require(re.search(r"[\u4e00-\u9fff]", text) and not re.search("[A-Za-zＡ-Ｚａ-ｚ]", text),
            f"New Chinese copy: {text}")


def layout(chapter):
    report = quest_layout.audit(chapter)
    require(not any(report["details"].values()) and not report["long_diagonals"],
            f'{chapter["filename"]}: {report["details"]}, {report["long_diagonals"]}')
    [frame] = chapter["images"]
    require((alpha.ART / "assets" / frame["image"].replace(":", "/")).is_file(), "Missing art")
    for node in chapter["quests"] + chapter.get("quest_links", []):
        for axis, span in (("x", "width"), ("y", "height")):
            require(abs(node[axis] - frame[axis]) + node.get("size", 1) / 2 <= frame[span] / 2,
                    f'Outside frame: {node["id"]}')
    return report


def validate(base, other, overlay, registry):
    require(overlay.keys() == COUNTS.keys(), "Unexpected overlay")
    tables = {d["loot_crate"]["string_id"] for p, d in other.items() if p.parent == Path("reward_tables")}
    require(len(tables) == 4, "Reward tables")
    merged = base | overlay
    ids = [i.upper() for obj in [*merged.values(), *other.values()] for i in loot.declared_ids(obj)]
    require(len(ids) == len(set(ids)) and all(re.fullmatch("[0-7][0-9A-F]{15}", i)
                                              and int(i, 16) > 0 for i in ids), "Duplicate or invalid ID")
    quest_policy.graph_check(merged)
    refs, rewards, kinds, geometry = Counter(), Counter(), Counter(), {}
    for name, chapter in overlay.items():
        require(chapter["filename"] == name, name)
        geometry[name] = layout(chapter)
        count = COUNTS[name]
        if name in BRANCHES:
            require(dict(chapter, quests=chapter["quests"][:-count]) == base[name],
                    f"Legacy chapter drift: {name}")
        else:
            require(len(chapter["quests"]) == count and chapter["group"] == base[ART[name]]["group"]
                    and chapter["order_index"] == {"a07": 7, "l06": 9}[name], name)
            refs[chapter["icon"]] += 1
            for line in [chapter["title"], *chapter["subtitle"]]:
                check_text(name, line)
        for q in chapter["quests"][-count:]:
            refs[q["icon"]] += 1
            for text in [q["title"], q["subtitle"], *q["description"]]:
                check_text(name, text)
            require(q["tasks"] and q["description"] and not q.get("repeatable"), q["id"])
            for t in q["tasks"]:
                kinds[t["type"]] += 1
                if t["type"] == "item":
                    require(set(t) == {"id", "type", "item", "consume_items"} and t["consume_items"] is False, t)
                    refs[t["item"]] += 1
                else:
                    require(set(t) == {"id", "type", "title"} and t["type"] == "checkmark", t)
                    check_text(name, t["title"])
            [reward] = q["rewards"]
            tier = reward["item"]["tag"]["type"]
            require(tier in tables and reward == dict(id=reward["id"],
                    **loot.item_reward(loot.crate_item(tier), 1)), reward)
            rewards[tier] += 1
            refs[reward["item"]["id"]] += 1
    require(refs.keys() <= registry, f"Missing IDs: {sorted(refs.keys() - registry)}")
    return dict(chapters=len(merged), quests=sum(len(c["quests"]) for c in merged.values()),
                ids=len(ids), references=refs, rewards=rewards, tasks=kinds, geometry=geometry)


def encode(data):
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def digest(data):
    return hashlib.sha256(encode(data).encode()).hexdigest()


def load():
    lock = read_json(LOCK)
    overlay = {p.stem: read_json(p) for p in OVERLAY.glob("*.snbt")}
    base, other = baseline()
    report = validate(base, other, overlay, set(lock["items"]))
    require({k: digest(v) for k, v in overlay.items()} == lock["chapters"], "Overlay digest")
    return base, other, overlay, report


def check_stage(book, chapters, other):
    native = {p.name for p in residents.CHAPTERS}
    expected = other | {Path("chapters") / (name + ".snbt"): data for name, data in chapters.items()}
    require({p.relative_to(book) for p in book.rglob("*.snbt")} == expected.keys(), "Book inventory")
    for rel, data in expected.items():
        path = book / rel
        if rel.name in native:
            require(path.read_text("utf8") == residents.snbt(data) + "\n", str(path))
        else:
            require(read_json(path) == data, f"Staged book drift: {path}")


def install(root):
    base, other, overlay, _ = load()
    book = root / BOOK
    check_stage(book, base, other)
    for name, data in overlay.items():
        (book / "chapters" / (name + ".snbt")).write_text(encode(data), "utf8", newline="\n")
    check_stage(book, base | overlay, other)


def build(source, output=None):
    story = source / "story-quests/NEW_CHAPTERS_070.json"
    blueprints = source / "story-quests/NEW_BLUEPRINTS_QUESTS.json"
    registry = source / "blueprints/registry_v070.txt"
    items = set(registry.read_text("utf8").splitlines())
    base, other = baseline()
    overlay = generate(base, read_json(story), read_json(blueprints))
    report = validate(base, other, overlay, items)
    lock = dict(inputs={p.name: hashlib.sha256(p.read_bytes()).hexdigest()
                        for p in (story, blueprints, registry)}, registry_size=len(items),
                items=sorted(report["references"]), chapters={k: digest(v) for k, v in overlay.items()})
    if output:
        folder = output / BOOK / "chapters"
        folder.mkdir(exist_ok=True, parents=True)
        for name, chapter in overlay.items():
            (folder / (name + ".snbt")).write_text(encode(chapter), "utf8", newline="\n")
        (output / LOCK.name).write_text(encode(lock), "utf8", newline="\n")
    else:
        require(lock == read_json(LOCK) and overlay == load()[2], "Regeneration differs")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="Directory containing story-quests and blueprints")
    parser.add_argument("--write", type=Path, help="Generate into a release directory instead of comparing")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.write and not args.source:
        parser.error("--write requires --source")
    result = build(args.source, args.write) if args.source else load()[3]
    if args.report:
        args.report.write_text(encode(result), "utf8")
    print(result["chapters"], "chapters,", result["quests"], "quests,", result["ids"], "object IDs")
    print(len(result["references"]), "registered IDs,", result["tasks"], result["rewards"])
