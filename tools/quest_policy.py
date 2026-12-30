"""Shared PR 19 copy checks and exact manual reward grants."""
import re
import warnings
from graphlib import TopologicalSorter
from pathlib import Path

from pack import read_json, require

GRANTS = read_json(Path(__file__).with_name("reward_whitelist.json"))
LIFE = read_json(Path(__file__).parents[1] / "v051/reward_whitelist.json")
LIFE_CAPS = {
    "0201": dict(shaft=16, cogwheel=8, large_cogwheel=4),
    "0601": dict(andesite_alloy=12, vertical_gearbox=2),
    "1401": dict(fluid_pipe=16, mechanical_pump=2),
    "0701": dict(belt_connector=4, andesite_funnel=4, chute=4),
    "0801": dict(andesite_casing=8, iron_sheet=8),
    "0A01": dict(copper_casing=6, brass_casing=4),
    "1501": dict(cardboard=16, packager=2),
    "1801": dict(chain_conveyor=2, chain=16),
}


def check_life(grants):
    expected = {"202000000000" + suffix: {
        ("minecraft:" if k == "chain" else "create:") + k: n for k, n in row.items()
    } for suffix, row in LIFE_CAPS.items()}
    require(grants == {"l00": {}, "l02": expected}
            and all(type(n) is int for row in grants["l02"].values() for n in row.values()),
            "Unexpected life allowance")


TERMS = {"Shift", "II", "III", "IV", "mB", "RPM", "FE"}
CAPS = {"b00": {"numismatics:spur": 2, "minecraft:compass": 1},
        **{f"c0{n}": {"minecraft:flower_pot": 1} for n in range(1, 5)}}
FORBIDDEN = re.compile(
    r"[（(][^）)]*[A-Za-zＡ-Ｚａ-ｚ]|[（(][^）)]*[（(]|(?:[（(][^）)]*[）)]\s*){3}"
    r"|【(?:背景|提示|剧情|完成条件|奖励|效果|获取)】|(?:完成条件|效果|获取|奖励)\s*[:：]"
)


def check_grants(grants):
    bosses = [*range(2, 9), *range(10, 24), *range(32, 40), *range(48, 53)]
    valid = {"b00": {f"30000000000000{i:02X}" for i in bosses},
             **{f"c0{n}": {f"40{n}000000000F00{i}" for i in range(1, 5)} for n in range(1, 5)}}
    require(grants.keys() == valid.keys(), "Unexpected reward chapter")
    for chapter, rows in grants.items():
        require(rows.keys() == valid[chapter], "Missing or unauthorized quest ID")
        for allowed in rows.values():
            require(allowed and all(type(n) is int and 1 <= n <= CAPS[chapter].get(key, 0)
                                    for key, n in allowed.items()), "Unauthorized item or cap")


BLUEPRINT = re.compile(
    r"(?<![A-Za-z0-9_./\\-])"
    r"(?:schematics/wintertown_starter/|schematics/|\.nbt|"
    r"wt_(?:01_waterwheel_tower|02_4in1_workshop|03_cobble_iron_mill|"
    r"04_wheat_flour_bakery|05_frogport_depot|06_starter_steam_boiler)\.nbt)"
    r"(?![A-Za-z0-9_./\\-])"
)

MANAGED_FILES = {
    "l02": (
        "wt_c01_waterwheel_tower.nbt",
        "wt_c02_4in1_workshop.nbt",
        "wt_c03_cobble_iron_mill.nbt",
        "wt_c04_wheat_flour_bakery.nbt",
        "wt_c05_tree_charcoal_farm.nbt",
        "wt_c06_andesite_alloy_line.nbt",
        "wt_c07_crushing_crafter_station.nbt",
        "wt_c08_brass_blaze_foundry.nbt",
        "wt_c09_frogport_depot.nbt",
        "wt_c10_vault_stock_center.nbt",
        "wt_c11_steam_boiler_t4.nbt",
        "wt_c12_steam_powerhouse_t9.nbt",
    ),
    "l03": (
        "wt_a01_nordic_cabin.nbt",
        "wt_a02_winter_greenhouse.nbt",
        "wt_a03_tavern_kitchen.nbt",
        "wt_a04_steampunk_workshop.nbt",
        "wt_a05_clock_train_station.nbt",
        "wt_a06_tinkers_smithy.nbt",
        "wt_a07_starlight_magic_tower.nbt",
        "wt_a08_central_warehouse.nbt",
        "wt_a09_lakeside_fishing_pier.nbt",
        "wt_a10_town_plaza_fountain.nbt",
    ),
}
MANAGED = {
    chapter: re.compile(
        r"(?<![A-Za-z0-9_./\\-])(?:" + "|".join(map(re.escape, files)) + r")(?![A-Za-z0-9_./\\-])"
    )
    for chapter, files in MANAGED_FILES.items()
}

COMPASS = read_json(Path(__file__).parents[1] / "v06/compass.json")
# Explorer's Compass filters the displayed name. The registry key is provenance,
# not an alias. Require a complete, quoted search instruction in route copy.
SEARCH = re.compile(r"(?<![A-Za-z0-9_])结构指南针搜索「([^「」\r\n]*)」(?![A-Za-z0-9_./\\-])")


def copy_check(text, chapter=None):
    text = re.sub(r"/trigger wt_(?:crown|fx_toggle)(?![A-Za-z_])", "", text)
    # Test parentheses against the original copy even for approved L02 tokens.
    prose = BLUEPRINT.sub(" ", text) if chapter == "l02" else text
    if chapter in MANAGED:
        prose = MANAGED[chapter].sub(" ", prose)
    if chapter == "c03":
        prose = re.sub(r"(?<![A-Za-z])Ctrl(?:\+U|(?= 再左键))(?![A-Za-z])", " ", prose)
    if "结构指南针搜索「" in prose:
        require(chapter in {"a01", "a02", "a03", "a04", "a05", "a06", "b00"},
                "Compass search outside adventure copy")

        def search(match):
            require(match[1] in COMPASS.values(), "Unknown compass search")
            return " "
        prose = SEARCH.sub(search, prose)
        require("结构指南针搜索「" not in prose, "Malformed compass search")
    words = re.findall(r"[A-Za-zＡ-Ｚａ-ｚ]+", prose)
    require(not FORBIDDEN.search(text) and all(
        word in TERMS or re.fullmatch("[A-Z]", word) for word in words
    ), f"PR #19: {text[:55]}")


def check_quest(chapter, quest, register, *, life=False):
    key = quest["id"]
    description = "".join(quest["description"])
    for text in (quest["title"], quest["subtitle"], description,
                 *(task.get("title", "") for task in quest["tasks"])):
        copy_check(text, chapter)
    if len(quest["subtitle"]) > 36 or len(description) > 160:
        warnings.warn(f"建议拆分长文案 {key}", stacklevel=2)
    require(not {"can_repeat", "repeatable", "repeat_delay", "autoclaim_rewards",
                 "team_reward", "auto_claim", "auto", "consume_items"}.intersection(quest), f"Unsafe flags: {key}")
    if "rewards" not in quest:
        return
    if life:
        check_life(LIFE)
    allowed = (LIFE if life and chapter in LIFE else GRANTS).get(chapter, {}).get(key)
    rewards = quest["rewards"]
    require(allowed and isinstance(rewards, list) and 1 <= len(rewards) <=
            (len(allowed) if chapter == "l02" else 1), f"Not granted: {key}")
    if chapter == "l02":
        require(quest["tasks"] and all(t["type"] == "item" and t.get("consume_items") is False
                for t in quest["tasks"]), "Expected non-consuming machine tasks")
    if chapter in {"c01", "c02", "c03", "c04"}:
        percent = 25 * int(key[-1])
        tasks = quest["tasks"]
        require(re.search(rf"(?<!\d){percent}%", quest["title"]) and len(tasks) == 1
                and tasks[0]["type"] == "advancement"
                and tasks[0].get("advancement") == f"wintertown_adventure:collection/{chapter}_{percent}",
                f"Expected collection milestone: {key}")
    require(all(t["type"] != "checkmark" for t in quest["tasks"]), f"Manual proof: {key}")
    seen = set()
    for reward in rewards:
        check_reward(reward, key, allowed)
        require(reward["item"] not in seen, f"Repeated reward: {key}")
        seen.add(reward["item"])
        register(reward)


def check_reward(reward, key, allowed):
    require(set(reward) == {"id", "type", "item", "count", "team_reward", "auto"}
            and reward["type"] == "item" and isinstance(reward["item"], str)
            and reward["team_reward"] is False and reward["auto"] == "disabled"
            and type(reward["count"]) is int
            and 1 <= reward["count"] <= allowed.get(reward["item"], 0), f"Unsafe reward: {key}")


def graph_check(chapters):
    """Local prerequisite DAGs. Navigation edges are independent and may be bidirectional."""
    targets = {q["id"] for ch in chapters.values() for q in ch["quests"]}
    for name, ch in chapters.items():
        graph = {q["id"]: q.get("dependencies", []) for q in ch["quests"]}
        for key, parents in graph.items():
            require(isinstance(parents, list) and set(parents) <= graph.keys()
                    and len(parents) == len(set(parents)), f"Invalid dependencies: {key}")
        TopologicalSorter(graph).prepare()
        links = ch.get("quest_links", [])
        positions = [(n["x"], n["y"]) for n in ch["quests"] + links]
        require(len(positions) == len(set(positions)), f"Overlap: {name}")
        require(all(link["linked_quest"] in targets for link in links), f"Dangling link: {name}")
