"""One source for WH slips, FTB chapters, CQ mail and personal orders."""
import json
from pathlib import Path
import re

from pack import ROOT, read_json, require

ROSTER = ROOT / "residents/roster.json"
VISITORS = ROOT / "residents/visitors.json"
SPECIAL = ROOT / "residents/special_orders.json"
VIVIAN = ROOT / "residents/vivian.json"
CHAPTER = Path("config/ftbquests/quests/chapters/wintertown_orders.snbt")
NEIGHBORS = CHAPTER.with_name("wintertown_neighbors.snbt")
LETTER = CHAPTER.with_name("wintertown_tomorrow.snbt")
CHAPTERS = (CHAPTER, NEIGHBORS, LETTER)
RECIPIENTS = Path("config/contactquests/npc_config.json")
CHAPTER_ID = "6F06010000000000"
NEIGHBORS_ID = "6F06020000000000"
LETTER_ID = "6F06030000000000"
LETTER_TITLE = "小镇来信 · 明天的邮戳"
NEIGHBORS_TITLE = "小镇来信 · 新邻居"
LIFE_GROUP = "7000000000000002"
PLACES = {"stationmaster": "车站", "innkeeper": "酒馆", "smith": "铁匠铺"}
INVITATIONS = {
    "orders": "同一支队伍交齐面包、南瓜汤和铁锭。",
    "power": "拿纸潜行右键运转中的机械动力设备。",
    "harvest": "在玻璃顶下收获一茬成熟作物，比如小麦。",
    "amethyst": "拿紫水晶碎片潜行右键接待钟，碎片保留。",
}


def founders():
    actors = read_json(ROSTER)
    require(set(actors) == PLACES.keys(), "Expected three residents")
    return validate(actors)


def catalog(guests=None):
    """Join special orders to the guestbook without giving travelers an address."""
    guests = read_json(VISITORS) if guests is None else guests
    extra = read_json(SPECIAL)
    actors = founders()
    require(set(extra) == set(guests["specials"]) - PLACES.keys(), "Check special order owners")
    for role, detail in extra.items():
        person = guests["cast"][role]
        require(person["gate"] in INVITATIONS, f"Missing invitation for {role}")
        require(all(detail["friend"][k].strip() for k in ("ask", "line")), f"Missing friend scene for {role}")
        actors[role] = dict(detail, name=person["name"], title=person["title"],
                            story=person["story"], gate=person["gate"])
    letter = read_json(VIVIAN)
    require("vivian" in actors and letter["cover"].strip()
            and [s["points"] for s in letter["scenes"]] == [0, friend_points(actors["vivian"]["order"]), 8],
            "Check the three letter chapters")
    for i, scene in enumerate(letter["scenes"]):
        require(scene["title"].strip() and len(scene["lines"]) == (1 if i == 0 else 2)
                and all(line.strip() for line in scene["lines"]) and len(scene["choices"]) == 2
                and all(choice[k].strip() for choice in scene["choices"] for k in ("ask", "reply", "page")),
                f"Incomplete letter scene {i + 1}")
    actors["vivian"]["letter"] = letter
    return validate(actors)


def validate(actors):
    seen = {CHAPTER_ID, NEIGHBORS_ID, LETTER_ID}
    used_items = {a["order"]["item"] for a in actors.values()}
    require(len(used_items) == len(actors), "Duplicate main order item")
    for role, actor in actors.items():
        row = actor["order"]
        require(re.fullmatch(r"6F060100[0-9A-F]{6}00", row["base"])
                and row["base"] not in seen, "Order ID collision")
        seen.add(row["base"])
        require(all(re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", row[k]) for k in ("item", "icon"))
                and type(row["count"]) is int and 1 <= row["count"] <= 64
                and actor["name"].strip() and actor["name"].strip() == actor["name"]
                and re.fullmatch("[a-z_]+", actor["contribution"]), f"Invalid order for {role}")
        daily = actor["daily"]
        require(daily["thanks"].strip() and len(daily["items"]) >= 2,
                f"Missing daily options for {role}")
        for good in daily["items"]:
            require(re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", good["item"])
                    and good["item"] not in used_items and good["goods"].strip() and good["unit"].strip()
                    and good["line"].strip() and type(good["count"]) is int and 1 <= good["count"] <= 64,
                    f"Invalid or duplicate daily item for {role}")
            used_items.add(good["item"])
    require(len({a["name"] for a in actors.values()}) == len(actors), "Duplicate addressee")
    require(len({a["contribution"] for a in actors.values()}) == len(actors), "Duplicate personal flag")
    return actors


def key(actor, n):
    return f'{int(actor["order"]["base"], 16) + n:016X}'


def faction(role):
    return "wt_" + role


def daily_address(actor):
    return actor["name"] + "·日常"


def daily_page(role):
    return "{wintertown_daily:" + role + "}"


def order_dialogue(role):
    return "wt_" + role + "_order"


def goods(actor):
    row = actor["order"]
    return f'{row["goods"]} {row["count"]} {row["unit"]}'


def friend_points(row):
    # Two players splitting a single order evenly can both reach this tier.
    return max(2, (row["count"] + 1) // 2)


def chapter_for(role):
    if role == "vivian":
        return LETTER
    return CHAPTER if role in PLACES else NEIGHBORS


def slip(role, actor):
    row = actor["order"]
    title = {CHAPTER: "小镇来信", NEIGHBORS: NEIGHBORS_TITLE, LETTER: LETTER_TITLE}[chapter_for(role)]
    text = (f'{row["title"]} · {goods(actor)}\n{row["intro"]}\n'
            f'请用往来的邮筒寄给「{actor["name"]}」。队友可分批寄，进度见任务书「{title}」。')
    return {"format": 2, "id": order_dialogue(role), "start": "note",
            "nodes": {"note": {"pages": [text], "choices": []}}}


def factions(actors, existing=()):
    result = list(existing)
    for role, actor in actors.items():
        row = actor["order"]
        color = row["color"]
        # WH treats the first tier as hostile. Reserve it for negative scores.
        entry = {"id": faction(role), "name": actor["name"], "color": color, "kill_penalty": 0,
                 "tiers": [{"name": "疏远", "color": "#946B68"},
                           {"name": "初识", "min": 0, "color": "#AAAAAA"},
                           {"name": "熟人", "min": 1, "color": color},
                           {"name": "朋友", "min": friend_points(row), "color": "#F3CF77"}]}
        prior = [f for f in result if f["id"] == entry["id"]]
        if prior:
            require(len(prior) == 1 and prior[0]["name"] == entry["name"],
                    f"Conflicting WH faction {entry['id']}")
        else:
            result.append(entry)
    return result


def recipients(actors):
    # Immediate delivery returns the actual increment to the bridge. Delayed
    # submissions only report an offer and can finish while the sender is offline.
    return {a["name"]: {"deliveryTime": 0, "errorSolve": [{
        "count": 1, "returnType": "NOW", "styleType": "RANDOM", "style": "default",
        "isAllEnder": False, "message": [{"text": a["order"]["return"], "style": "default",
                                         "isEnder": False, "weight": 1}]}]} for a in actors.values()}


def chapter(actors, path=CHAPTER):
    # Preserve completion and the exact positions of both previously shipped chapters.
    require(path in CHAPTERS, f"Unknown chapter {path}")
    roles = [r for r in actors if chapter_for(r) == path] if path != CHAPTER else PLACES
    quests = []
    for index, role in enumerate(roles):
        actor = actors[role]
        row, name = actor["order"], actor["name"]
        y = 2.5 * (index - (len(roles) - 1) / 2)
        if path == LETTER:
            title = f"{name} · {actor['story']}"
            intro = [INVITATIONS[actor["gate"]], f"换纸再敲钟，选「{name}」约访。",
                     "拿纸潜行右键空床，再点她确认入住。", "",
                     f"找她选「{actor['answer'].rstrip('。')}」。", "一人接单，全队都能寄件。", "",
                     "想读个人故事，选「伞柄里那封信呢？」",
                     "好感到 3 点和 8 点可继续读。", "主手拿紫水晶碎片、丁香或曲奇，",
                     "潜行右键她，每人每天能送一件。", "只做日常或送礼也能读完，结尾有回信。"]
        elif path == NEIGHBORS:
            title = f"{name} · {actor['story']}"
            intro = [INVITATIONS[actor["gate"]], "在接待钟约访，选床后当面确认入住。",
                     f"找{name}，选「{actor['answer'].rstrip('。')}」。",
                     "再见面时选「再给我看看委托单」。", "一人接单，全队都能寄件。", "",
                     f"好感满{friend_points(row)}点，多一个朋友话题。", "只做个人日常也能解锁。"]
        else:
            title = f"去{PLACES[role]}找{name}"
            intro = [f"{title}，初次见面时选择「{actor['answer'].rstrip('。')}」。",
                     "已经见过面就选「再给我看看委托单」。一个人接单，全队都可以寄件。"]
        quests.append({
            "id": key(actor, 1), "title": title, "icon": row["icon"],
            "subtitle": "和居民交谈，查看委托单",
            "description": intro,
            "tasks": [{"id": key(actor, 2), "type": "wh_npcs:dialogue", "dialogue": order_dialogue(role),
                       "npc": name, "node": "note", "count_visited": True}],
            "x": -2.0, "y": y})
        quests.append({
            "id": key(actor, 3), "title": row["title"], "icon": row["item"],
            "subtitle": f"寄给{name} · {goods(actor)}", "dependencies": [key(actor, 1)],
            "description": [row["intro"], "",
                            f"用包装纸打包{row['goods']}，在邮筒里选「{name}」。",
                            "全队可分批寄。每收下一份，寄件人好感+1。",
                            f"你和{name}的好感达到{friend_points(row)}点，关系就升到「朋友」。",
                            "", "错寄和多寄的物品会退到队伍邮箱。",
                            "在「邮件记录」领绑定卡，手持卡片潜行右键点击邮箱即可绑定。"],
            "tasks": [{"id": key(actor, 4), "type": "contactquests:parcel_task",
                       "TargetAddressee": name, "item": row["item"], "count": row["count"]}],
            "x": 2.0, "y": y})
    if path == LETTER:
        return {"filename": LETTER.stem, "group": LIFE_GROUP, "id": LETTER_ID,
                "title": LETTER_TITLE, "icon": "minecraft:amethyst_shard", "order_index": 8,
                "subtitle": ["用紫水晶碎片轻敲接待钟。点左侧看约访和送礼，右侧看团队委托。"],
                "quests": quests}
    if path == NEIGHBORS:
        return {"filename": NEIGHBORS.stem, "group": LIFE_GROUP, "id": NEIGHBORS_ID,
                "title": NEIGHBORS_TITLE, "icon": "minecraft:lantern", "order_index": 7,
                "subtitle": ["点左边的图标查看约访条件。入住后可一起接单，用 /wtorders 看个人日常和好感。"],
                "quests": quests}
    return {"filename": CHAPTER.stem, "group": LIFE_GROUP, "id": CHAPTER_ID,
            "title": "小镇来信", "icon": "contact:envelope", "order_index": 6,
            "subtitle": ["左边找居民接单，右边寄包裹。全队共享订单，居民会记住每位寄件人。"], "quests": quests}


def snbt(value, level=0):
    """Render the small FTB subset used here with plain keys and double coordinates."""
    if isinstance(value, (dict, list)):
        pad = "\t" * level
        inside = pad + "\t"
        if isinstance(value, dict):
            lines = [f"{inside}{k}: " + snbt(v, level + 1) for k, v in value.items()]
            return "{\n" + "\n".join(lines) + "\n" + pad + "}"
        lines = [inside + snbt(v, level + 1) for v in value]
        return "[\n" + "\n".join(lines) + "\n" + pad + "]"
    if type(value) is float:
        return f"{value}d"
    return json.dumps(value, ensure_ascii=False)


def files():
    actors = catalog()
    result = {path: snbt(chapter(actors, path)) + "\n" for path in CHAPTERS}
    result[RECIPIENTS] = json.dumps(recipients(actors), ensure_ascii=False, indent=2) + "\n"
    return result


def write(out):
    for relative, text in files().items():
        target = out / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(text)
