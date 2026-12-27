"""Compile the guestbook and the existing WH stories into a relocatable server resource."""
import json
import re

from pack import read_json, require
import resident_orders as orders
import resident_world as world

ROSTER = orders.VISITORS
PATH = "town/winter/orders/visitors.json"
SKINS = {"alessia", "ennie", "noor", "sunny", "ari", "zuri", "makena", "kai", "efe"}
VIVIAN_SKIN = "wt_vivian_0e44c02b_slim.png"


def catalog():
    data = read_json(ROSTER)
    cast, specials, trains = data["cast"], data["specials"], data["trains"]
    ids = [uid for train in trains for uid in train["visitors"]] + specials
    require(trains and len(specials) <= 7 and all(
        t["name"].strip() and 1 <= len(t["visitors"]) <= 4 for t in trains), "Check train capacity")
    require(len(ids) == len(set(ids)) and set(ids) == cast.keys() and len(ids) <= 45,
            "Guest must have exactly one seat or letter")
    require(len({v["name"] for v in cast.values()}) == len(ids), "Duplicate name")
    founders = orders.founders()
    require(founders.keys() <= set(specials), "Missing founders")
    for uid, row in cast.items():
        require(re.fullmatch("[a-z][a-z_]{0,29}", uid)
                and (row.get("skin") == VIVIAN_SKIN if uid == "vivian" else row.get("skin") in SKINS)
                and all(row[field].strip() for field in ("name", "title", "place", "favorite", "quote",
                                                          "encounter", "settled"))
                and re.fullmatch("[0-9A-F]{6}", row["color"]) and type(row["hat"]) is bool
                and re.fullmatch(r"[a-z0-9_]+:[a-z0-9_/]+", row["hand"]), f"Invalid visitor {uid}")
        if uid in specials:
            require(row["story"].strip() and row["gate"] in ("initial", *orders.INVITATIONS)
                    and (row["gate"] == "amethyst") == (uid == "vivian")
                    and bool(row["requirement"].strip()) == (uid not in founders)
                    and (row["gate"] == "initial") == (uid in founders), f"Invalid letter {uid}")
        else:
            require("gate" not in row, "Scheduled passengers must not need a letter")
        if uid in founders:
            require(row["name"] == founders[uid]["name"], "Resident changed identity")
    return data


def resource():
    data = catalog()
    actors = orders.catalog(data)
    # The player's house supplies the route. Only the original three have blueprints.
    for role, actor in actors.items():
        profile, graphs = world.order_profile(role, actor)
        row = data["cast"][role]
        row.update(profile=profile, dialogues=graphs,
                   faction=orders.factions({role: actor})[0], color=actor.get("apron", row["color"]))
        if "letter" in actor:
            row["pages"] = [[o["page"] for o in scene["choices"]] for scene in actor["letter"]["scenes"]]
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf8")
