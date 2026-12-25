"""Apply the adventure layout to the staged copy, preserving legacy quest/task IDs."""
import json
from pathlib import Path

import alpha
from pack import read_json, require

ROOT = Path(__file__).resolve().parents[1]
ROWS = (-4.5, -1.5, 1.5, 4.5)
COLUMNS = (-8.5, -4.5, -2, 1, 8.8, 13.2)
OLD = [
    (-11.5, -6.5), (-8.5, -4.5), (-8.5, -1.5), (-8.5, 1.5), (-7, -1.5),
    (-4.5, -4.5), (-4.5, -1.5), (-4.5, 1.5), (-2, -4.5), (-2, -1.5),
    (2.8, -5.0), (2.8, -3.8), (1, -2.1), (1, -0.9), (2.8, -2.1),
    (2.8, -0.9), (4.6, -1.5), (4.6, 1.5)
]


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", "utf8")


def overlay(book):
    chapters = book / "chapters"
    path = chapters / "b00.snbt"
    ch = read_json(path)
    existing = {q["id"]: q for q in ch["quests"]}
    overview = existing["3000000000000001"]
    ch["title"] = "首领讨伐总览"
    ch["subtitle"] = ["横排看难度，竖列看路线。"]
    overview.update(subtitle="横排看星级，竖列看冒险路线", description=[
        "从左到右是星光、天境、深暗、暮色、末地、灾变和诡厄。末地单独标记，其他六列各走各的。",
        "原有首领按持有物品判定。新增讨伐按进度记录，不消耗物品。"])
    for i, (x, y) in enumerate(OLD, 1):
        existing[f"30000000000000{i:02X}"].update(x=x, y=y)
    for spec in read_json(ROOT / "v05/slots.json"):
        key = spec["id"]
        if key in existing:
            continue
        task = {"id": key[:12] + "01" + key[-2:], "type": "checkmark", "title": spec["title"]}
        if "advancement" in spec:
            task.update(type="advancement", advancement=spec["advancement"])
        ch["quests"].append(dict(id=key, title=spec["title"], subtitle=spec["subtitle"],
                                 x=spec["x"], y=spec["y"], icon=spec["icon"],
                                 description=[spec["description"]], tasks=[task]))
    links = ch.setdefault("quest_links", [])
    for i, x in enumerate(COLUMNS, 1):
        guide = chapters / f"a0{i}.snbt"
        if not guide.exists():
            continue
        data = read_json(guide)
        target = data["quests"][0]["id"]
        if not any(link["linked_quest"] == target for link in links):
            links.append(dict(id=f"300000000000020{i}", linked_quest=target, x=x, y=-6.5))
        back = data.setdefault("quest_links", [])
        for j, q in enumerate(("3000000000000001", "6000000000000001")):
            if not any(link["linked_quest"] == q for link in back):
                back.append(dict(id=f"10{i}000000000F10{j}", linked_quest=q, x=6.5, y=-3.5+j*1.5))
        write(guide, data)
    write(path, ch)
    require(alpha.check_book(book, adventure=True) >= 452, "Missing adventure slots")
