"""Shared PR 19 copy checks and exact manual reward grants."""
import re
import warnings
from graphlib import TopologicalSorter
from pathlib import Path

from pack import read_json, require

GRANTS = read_json(Path(__file__).with_name("reward_whitelist.json"))
TERMS = {"Shift", "II", "III", "IV", "mB", "RPM", "FE"}
CAPS = {"b00": {"numismatics:spur": 2, "minecraft:compass": 1},
        "c01": {"minecraft:flower_pot": 1}, "c02": {"minecraft:flower_pot": 1}}
FORBIDDEN = re.compile(
    r"[（(][^）)]*[A-Za-zＡ-Ｚａ-ｚ]|[（(][^）)]*[（(]|(?:[（(][^）)]*[）)]\s*){3}"
    r"|【(?:背景|提示|剧情|完成条件|奖励|效果|获取)】|(?:完成条件|效果|获取|奖励)\s*[:：]"
)


def check_grants(grants):
    bosses = [*range(2, 9), *range(10, 21), *range(32, 40), *range(48, 53)]
    valid = {"b00": {f"30000000000000{i:02X}" for i in bosses},
             **{f"c0{n}": {f"40{n}000000000F00{i}" for i in range(1, 5)} for n in (1, 2)}}
    require(grants.keys() == valid.keys(), "Unexpected reward chapter")
    for chapter, rows in grants.items():
        require(rows.keys() <= valid[chapter], "Unauthorized quest ID")
        for allowed in rows.values():
            require(allowed and all(type(n) is int and 1 <= n <= CAPS[chapter].get(key, 0)
                                    for key, n in allowed.items()), "Unauthorized item or cap")


def copy_check(text):
    text = re.sub(r"/trigger wt_(?:crown|fx_toggle)(?![A-Za-z_])", "", text)
    words = re.findall(r"[A-Za-zＡ-Ｚａ-ｚ]+", text)
    require(not FORBIDDEN.search(text) and all(
        word in TERMS or re.fullmatch("[A-Z]", word) for word in words
    ), f"PR #19: {text[:55]}")


def check_quest(chapter, quest, register):
    key = quest["id"]
    description = "".join(quest["description"])
    for text in (quest["title"], quest["subtitle"], description,
                 *(task.get("title", "") for task in quest["tasks"])):
        copy_check(text)
    if len(quest["subtitle"]) > 36 or len(description) > 160:
        warnings.warn(f"建议拆分长文案 {key}", stacklevel=2)
    require(not {"can_repeat", "repeatable", "repeat_delay", "autoclaim_rewards",
                 "team_reward", "auto_claim", "auto", "consume_items"}.intersection(quest), f"Unsafe flags: {key}")
    if "rewards" not in quest:
        return
    allowed = GRANTS.get(chapter, {}).get(key)
    rewards = quest["rewards"]
    require(allowed and isinstance(rewards, list) and len(rewards) == 1, f"Not granted: {key}")
    if chapter in {"c01", "c02"}:
        percent = 25 * int(key[-1])
        tasks = quest["tasks"]
        require(re.search(rf"(?<!\d){percent}%", quest["title"]) and len(tasks) == 1
                and tasks[0]["type"] == "advancement"
                and tasks[0].get("advancement") == f"wintertown_adventure:collection/{chapter}_{percent}",
                f"Expected collection milestone: {key}")
    require(all(t["type"] != "checkmark" for t in quest["tasks"]), f"Manual proof: {key}")
    reward = rewards[0]
    require(set(reward) == {"id", "type", "item", "count", "team_reward", "auto"}
            and reward["type"] == "item" and isinstance(reward["item"], str)
            and reward["team_reward"] is False and reward["auto"] == "disabled"
            and type(reward["count"]) is int
            and 1 <= reward["count"] <= allowed.get(reward["item"], 0), f"Unsafe reward: {key}")
    register(reward)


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
