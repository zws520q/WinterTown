"""Check the authored book without replacing SNBT, titles or icons."""
import alpha
from pack import read_json, require

ROWS = (-4.5, -1.5, 1.5, 4.5)
COLUMNS = (-8.5, -4.5, -2, 1, 8.8, 13.2)
COLLECTIONS = {"c01": 174, "c02": 223, "c03": 290, "c04": 128}


def overlay(book):
    """Keep the existing staging entry point read-only."""
    alpha.check_book(book)
    for src in alpha.BOOK.rglob("*.snbt"):
        require((book / src.relative_to(alpha.BOOK)).read_bytes() == src.read_bytes(),
                f"Staged quest drift: {src.name}")
    ch = read_json(book / "chapters/b00.snbt")
    rows = {q["id"]: q["y"] for q in ch["quests"]}
    require(len(rows) == 40 and tuple(rows.get(f"300000000000004{i}") for i in range(1, 5))
            == ROWS, "B00 stars")
    routes = {(link["x"], link["y"]): link["linked_quest"] for link in ch["quest_links"]}
    life = read_json(book / "chapters/l00.snbt")["quests"][0]["id"]
    require(len(routes) == 7 and routes.get((-11.5, 6.5)) == life, "B00 life route")
    for i, x in enumerate(COLUMNS, 1):
        target = read_json(book / f"chapters/a0{i}.snbt")["quests"][0]["id"]
        require(routes.get((x, -6.5)) == target, f"B00 column a0{i}")


def collection_entries(book, pack):
    """Derive one hidden, never revoked inventory criterion per player and item.

    The sixteen public milestones test cumulative scores. Stable task IDs persist
    across reordering. No reward items are issued by the data pack.
    """
    root = pack / "data/wintertown_adventure/advancements/collection"
    functions = root.parents[1] / "functions"
    load = (functions / "load.mcfunction").read_text("utf8").splitlines()
    for name, size in COLLECTIONS.items():
        require([line for line in load if f"wt_{name}" in line] ==
                [f"scoreboard objectives add wt_{name} dummy"], f"{name} initialization")
        action = (functions / f"collection/{name}.mcfunction").read_text("utf8")
        require(action.splitlines() == [f"scoreboard players add @s wt_{name} 1"], f"{name} counter")
        quests = read_json(book / f"chapters/{name}.snbt")["quests"]
        tasks = [t for q in quests if not q.get("optional", False)
                 for t in q["tasks"] if t["type"] == "item"]
        require(len(tasks) == len({t["item"] for t in tasks}) == size, f"{name} collection")
        for percent in (25, 50, 75, 100):
            milestone = read_json(root / f"{name}_{percent}.json")
            predicate = dict(condition="minecraft:entity_scores", entity="this",
                             scores={"wt_" + name: {"min": (size * percent + 99) // 100}})
            criterion = dict(trigger="minecraft:tick", conditions={"player": [predicate]})
            require(milestone == {"criteria": {"collected": criterion}}, f"{name} {percent}%")
        folder = root / "seen" / name
        # The two original chapters are generated at staging time only.
        if name in {"c03", "c04"} or folder.exists():
            require(set(folder.rglob("*.json")) == {folder / (t["id"].lower() + ".json") for t in tasks},
                    f"{name} tracker files")
        for task in tasks:
            criterion = dict(trigger="minecraft:inventory_changed",
                             conditions={"items": [{"items": [task["item"]]}]})
            path = folder / (task["id"].lower() + ".json")
            entry = {
                "criteria": {"found": criterion},
                "rewards": {"function": "wintertown_adventure:collection/" + name},
            }
            if path.exists():
                require(read_json(path) == entry, f"Incorrect inventory trigger: {path.name}")
            yield path, entry
