"""Validate or stage a local WinterTown alpha. No redistribution or downloads."""
import argparse
import re
import shutil
from quest_policy import GRANTS as BASE_GRANTS, LIFE, check_grants, check_life, check_quest, graph_check, copy_check
from pathlib import Path

from pack import DATA, LANG, ROOT, SHARED_CONFIGS, read_json, require, validate_lock
from prepare import PROPERTIES, verify

ALPHA = ROOT / "alpha"
BOOK = ALPHA / "config/ftbquests/quests"
ART = ROOT / "client/resourcepacks/WinterTown-Quests-Art"
DIMENSIONS = {
    "a01": "eternal_starlight:starlight", "a02": "aether:the_aether",
    "a03": "undergarden:undergarden", "a04": "twilightforest:twilight_forest",
}
CHAPTERS = {*DIMENSIONS, "a05", "a06", "g00", "b00", "c01", "c02", "c03", "c04",
            "l00", "l01", "l02", "l03", "l04", "l05"}
GRANTS = BASE_GRANTS | LIFE
ADDONS = {"ftb-library-forge-2001.2.9.jar", "ftb-teams-forge-2001.3.2.jar",
          "ftb-quests-forge-2001.4.18.jar", "EternalStarlight-0.9.2.jar"}


# The three single-criterion player_killed_entity advancements in the pinned
# add-ons are shared by the adventure chapter and the boss matrix.
AETHER_KILLS = {
    "ancient_aether:laboratory_dungeon": {"1020000000000012", "3000000000000015"},
    "deep_aether:brass_dungeon": {"1020000000000014", "3000000000000016"},
    "lost_aether_content:platinum_dungeon": {"1020000000000016", "3000000000000017"},
}


def check_book(book=BOOK, *, adventure=False):
    """Keep a JSON-compatible SNBT subset so CI can check the graph without a game."""
    data = read_json(book / "data.snbt")
    from v051_book import history
    check_grants(BASE_GRANTS)
    check_life(LIFE)
    require(data["version"] == 13 and data["default_consume_items"] is False
            and data["default_autoclaim_rewards"] == "disabled"
            and data["default_reward_team"] is False, "Unsafe defaults")
    ids = set()

    def register(obj):
        code = obj["id"]
        require(re.fullmatch("[0-7][0-9A-F]{15}", code) and int(code, 16) > 1
                and code not in ids, f"Invalid or duplicate ID: {code}")
        ids.add(code)
        return code

    groups = read_json(book / "chapter_groups.snbt")["chapter_groups"]
    require(len(groups) == 3, "Expected three custom groups")
    exploration, life_group, collection = map(register, groups)
    group_for = {"a": exploration, "b": exploration, "l": life_group, "c": collection, "g": ""}
    files = sorted((book / "chapters").glob("*.snbt"))
    names = {p.stem for p in files}
    require(names == CHAPTERS, "Unexpected chapter files")
    history(book)
    granted = set()
    chapters = {}
    entries, links = set(), []
    count = 0
    for path in files:
        ch = read_json(path)
        register(ch)
        name = path.stem
        chapters[name] = ch
        copy_check(ch["title"], name)
        for line in ch.get("subtitle", []):
            copy_check(line, name)
        require(ch["filename"] == name, f"Filename drift: {name}")
        require(ch["group"] == group_for[name[0]], name)
        images = ch.get("images", [])
        if name == "c03":
            signs = "wintertown:textures/quests/c03_signposts.png"
            require(len(images) == 2 and images[1]["image"] == signs
                    and (ART / "assets" / signs.replace(":", "/")).is_file(), "Missing C03 signposts")
            images = images[:1]
        require(len(images) == 1, f"Expected one background: {name}")
        image = images[0]["image"]
        require(re.fullmatch(rf"wintertown:textures/quests/bg/bg_{name}_[a-z0-9_]+\.png", image)
                and (ART / "assets" / image.replace(":", "/")).is_file(),
                f"Invalid background: {image}")
        positions = set()
        if name == "g00":
            for link in ch["quest_links"]:
                register(link)
                links.append(link["linked_quest"])
                xy = link["x"], link["y"]
                require(xy not in positions, "Overlapping links")
                positions.add(xy)
        else:
            entries.add(ch["quests"][0]["id"])
            for link in ch.get("quest_links", []):
                register(link)
        for q in ch["quests"]:
            key = register(q)
            count += 1
            xy = q["x"], q["y"]
            require(xy not in positions and q["tasks"] and q["description"]
                    and re.search("[\u4e00-\u9fff]", q["title"]), f"Invalid quest: {key}")
            positions.add(xy)
            if "rewards" in q:
                granted.add((name, key))
            check_quest(name, q, register, life=True)
            for task in q["tasks"]:
                register(task)
                kind = task["type"]
                require(task.get("consume_items", False) is False, f"Consumes items: {key}")
                if kind == "advancement":
                    if key in AETHER_KILLS.get(task[kind], ()):
                        continue
                    ns, _, path_id = task[kind].partition(":")
                    require(ns == "wintertown_adventure" and re.fullmatch("[a-z0-9_/]+", path_id)
                            and not path_id.startswith("/") and
                            (ROOT / f"v05/{ns}/data/{ns}/advancements/{path_id}.json").is_file(),
                            f"Missing advancement: {key}")
                    continue
                require(kind in {"item", "dimension", "checkmark"}, key)
                if kind == "dimension":
                    require(name in DIMENSIONS and task[kind] == DIMENSIONS[name], key)
                if kind == "item":
                    require(task["consume_items"] is False and task["item"] != "minecraft:boat"
                            and re.fullmatch(r"[a-z0-9_]+:[a-z0-9_]+", task["item"]), key)
    graph_check(chapters)
    require(len(links) == len(entries) and set(links) == entries, "Broken G00 navigation")
    routes = [l["linked_quest"] for l in chapters["b00"]["quest_links"]]
    expected = {chapters[f"a0{i}"]["quests"][0]["id"] for i in range(1, 7)}
    approved = {(c, q) for c in GRANTS for q in GRANTS[c]}
    rewards = sum(len(q.get("rewards", [])) for ch in chapters.values() for q in ch["quests"])
    require(len(approved) == 58 and rewards == 68, "Expected 58 nodes and 68 manual rewards")
    hub = chapters["l00"]
    require(hub["id"] == "2000000000000000" and hub["order_index"] == 0, "L00 identity")
    expected.add(hub["quests"][0]["id"])
    targets = {chapters[k]["quests"][0]["id"]
               for k in ("g00", "b00", "l01", "l02", "l03", "l04", "l05", "c03", "c04")}
    require(len(hub["quest_links"]) == 9 and
            targets == {link["linked_quest"] for link in hub["quest_links"]}, "L00 routes")
    require(count == 1080 and len(ids) == 2329, "Unexpected quest or ID count")
    require(len(routes) == len(expected) and set(routes) == expected, "Broken B00 navigation")
    require(granted == approved, "Missing approved manual rewards")
    return count


def inventory(side):
    base = read_json(ROOT / "versions.lock.json")
    validate_lock(base)
    extra = read_json(ALPHA / "versions.lock.json")
    require(extra["dependencies"] == base["dependencies"], "Incompatible base")
    require({m["filename"] for m in extra["mods"]} == ADDONS, "Unexpected alpha mod set")
    rows = {Path(m["path"]).name: (m["hashes"]["sha512"], m["fileSize"])
            for m in base["mods"] if side in m["sides"]}
    for m in extra["mods"]:
        name = m["filename"]
        require(re.fullmatch(r"[A-Za-z0-9_.+-]+\.jar", name) and name not in rows
                and m["sides"] == ["client", "server"] and m["fileSize"] > 0
                and re.fullmatch("[a-f0-9]{128}", m["sha512"]), f"Invalid extra: {name}")
        rows[name] = (m["sha512"], m["fileSize"])
    require(len(rows) == {"client": 56, "server": 53}[side], "Review mod count")
    return rows


def verify_mods(side, folder):
    rows = inventory(side)
    found = {p.name for p in folder.iterdir() if p.suffix.lower() == ".jar"}
    require(found == rows.keys(), f"Unexpected or missing JARs: {sorted(found ^ rows.keys())}")
    for name, (sha, size) in rows.items():
        verify(folder / name, "sha512", sha, size)


def stage(side, mods, dest):
    """Build a fresh private game directory from previously acquired files."""
    check_book()
    require(not dest.exists(), f"Use a new directory: {dest}")
    verify_mods(side, mods)
    dest.mkdir(parents=True)
    (dest / "mods").mkdir()
    for name in inventory(side):
        shutil.copyfile(mods / name, dest / "mods" / name)
    verify_mods(side, dest / "mods")
    configs = list(SHARED_CONFIGS)
    if side == "server":
        configs.append("config/readyplayerfun-common.toml")
    for rel in configs:
        (dest / rel).parent.mkdir(exist_ok=True)
        shutil.copyfile(ROOT / "server" / rel, dest / rel)
    shutil.copytree(BOOK, dest / "config/ftbquests/quests")
    if side == "client":
        shutil.copytree(LANG, dest / "resourcepacks" / LANG.name)
        shutil.copyfile(ALPHA / "options.txt", dest / "options.txt")
    else:
        properties = PROPERTIES.replace("level-name=WinterTest", "level-name=WinterTownTrial")
        properties = properties.replace("server-port=25585", "server-port=25673")
        with (dest / "server.properties").open("x", encoding="ascii") as out:
            out.write(properties + "level-seed=20261224\n")
        shutil.copytree(DATA, dest / "WinterTownTrial/datapacks/wintertown")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=["client", "server"])
    parser.add_argument("mods", type=Path, help="Local directory with the exact JARs for this side")
    parser.add_argument("--stage", type=Path, help="New private directory, without Java or Forge")
    args = parser.parse_args()
    if args.stage:
        stage(args.side, args.mods, args.stage)
    else:
        verify_mods(args.side, args.mods)
    print(f"Verified {len(inventory(args.side))} {args.side} mods and {check_book()} source quests")
