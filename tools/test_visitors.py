"""Offline checks for the shared WH guestbook and its game-day passenger lists."""
from copy import deepcopy
import hashlib
import itertools
import json
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import order_bridge
import resident_orders as orders
import resident_world as world
import visitor_catalog as guests


class Guestbook(unittest.TestCase):
    def setUp(self):
        self.data = guests.catalog()

    def reject(self, update, message):
        copy = deepcopy(self.data)
        update(copy)
        with patch.object(guests, "read_json", return_value=copy), self.assertRaisesRegex(ValueError, message):
            guests.catalog()

    def test_ordinary_seats_and_letters(self):
        cast = self.data["cast"]
        groups = self.data["trains"]
        self.assertEqual([len(t["visitors"]) for t in groups], [4] * 9)
        self.assertEqual(len(cast), 43)
        self.assertEqual(len({(v["skin"], v["hand"], v["color"]) for v in cast.values()}), 43)
        for train in groups:
            self.assertEqual(len({cast[k]["skin"] for k in train["visitors"]}), 4)
        self.assertEqual({k: cast[k]["gate"] for k in self.data["specials"]}, {
            "innkeeper": "initial", "stationmaster": "initial", "smith": "initial",
            "xu_tang": "orders", "gu_heng": "power", "su_sui": "harvest", "vivian": "amethyst",
        })

    def test_no_duplicate_or_unreachable_person(self):
        self.reject(lambda d: d["trains"][0]["visitors"].append("extra"), "train capacity")
        self.reject(lambda d: d["trains"][0]["visitors"].__setitem__(0, "smith"), "one seat")
        self.reject(lambda d: d["cast"]["zhou_yuan"].update(name="方梨"), "Duplicate name")
        self.reject(lambda d: d["cast"]["smith"].update(name="客人"), "changed identity")
        self.reject(lambda d: d["cast"]["su_sui"].update(gate="initial"), "Invalid letter")
        self.reject(lambda d: d["cast"]["fang_li"].update(gate="orders"), "Scheduled passengers")
        self.reject(lambda d: d["cast"]["fang_li"].update(skin="network.png"), "Invalid visitor")
        self.reject(lambda d: d["cast"]["fang_li"].update(hand="not an item"), "Invalid visitor")
        self.reject(lambda d: d["cast"]["vivian"].update(skin="default:steve"), "Invalid visitor")
        self.reject(lambda d: d["cast"]["vivian"].update(gate="orders"), "Invalid letter")
        self.reject(lambda d: d["cast"]["gu_heng"].update(gate="amethyst"), "Invalid letter")

    def test_same_dialogue_and_faction_without_fixed_house(self):
        payload = guests.resource()
        self.assertEqual(payload, guests.resource())
        data = json.loads(payload)["cast"]
        ids = set()
        for role, actor in orders.founders().items():
            original, dialogs = world.build(role, actor, (19, 42, -11), 0)
            row = data[role]
            self.assertNotIn("schedule", row["profile"])
            self.assertEqual(row["profile"]["entry_points"], original["entry_points"])
            self.assertEqual(row["dialogues"], dialogs)
            self.assertEqual(row["faction"], orders.factions({role: actor})[0])
            self.assertEqual(row["faction"]["id"], row["profile"]["faction"])
            self.assertIn(f"wt_{role}_order", dialogs)
            self.assertFalse(ids.intersection(dialogs))
            ids.update(dialogs)
        self.assertEqual({k for k, v in data.items() if "profile" in v}, set(orders.catalog()))

    def test_new_neighbors_keep_story_and_have_personal_orders(self):
        data = json.loads(guests.resource())["cast"]
        for role, limit in (("xu_tang", 4), ("gu_heng", 3), ("su_sui", 3)):
            person, actor = data[role], orders.catalog()[role]
            self.assertEqual(person["color"], self.data["cast"][role]["color"])
            profile = person["profile"]
            self.assertNotIn("schedule", profile)
            self.assertEqual(person["name"], profile["name"])
            self.assertEqual(profile["faction"], "wt_" + role)
            self.assertEqual(person["faction"]["id"], profile["faction"])
            self.assertEqual([t.get("min") for t in person["faction"]["tiers"]], [None, 0, 1, limit])
            self.assertEqual([e["dialogue"] for e in profile["entry_points"]],
                             [f"wt_{role}_{k}" for k in ("thanks", "departed", "helped", "return", "greeting")])
            for entry in profile["entry_points"]:
                nodes = person["dialogues"][entry["dialogue"]]["nodes"]
                team, daily, story, friend = nodes["hello"]["choices"]
                self.assertEqual(team["actions"][-1]["dialogue"], orders.order_dialogue(role))
                self.assertEqual(daily["next"], "daily")
                self.assertEqual(daily["actions"], [{"type": "set_flag", "flag": "wt_met_" + role, "value": True}])
                self.assertEqual(nodes["daily"]["pages"], [orders.daily_page(role)])
                self.assertEqual(story["actions"], [{"type": "goto_dialogue", "dialogue": "wt_life_" + role}])
                self.assertEqual(friend["conditions"], [{"type": "reputation", "faction": profile["faction"],
                                                         "min": limit}])
                self.assertFalse(friend["actions"])
                self.assertEqual(nodes[friend["next"]]["pages"], [actor["friend"]["line"]])
            self.assertEqual(person["dialogues"][orders.order_dialogue(role)], orders.slip(role, actor))
        for name in (v for k, v in data.items() if k not in self.data["specials"]):
            self.assertTrue({"profile", "faction", "dialogues"}.isdisjoint(name))

    def test_vivian_local_skin_and_separate_story(self):
        cast = json.loads(guests.resource())["cast"]
        v = cast["vivian"]
        self.assertFalse(v["hat"])
        self.assertEqual([k for k, p in cast.items() if p["skin"].endswith(".png")], ["vivian"])
        self.assertTrue(v["skin"].endswith("_slim.png"))
        png = (order_bridge.BRIDGE / "resources/town/winter/orders" / v["skin"]).read_bytes()
        self.assertEqual(hashlib.sha256(png).hexdigest(),
                         "0e44c02b90462fce3c3bfd72933910d91b2c87ec508069385fec46ebf1529d2b")
        self.assertEqual([t.get("min") for t in v["faction"]["tiers"]], [None, 0, 1, 3])
        self.assertEqual(v["profile"]["faction"], "wt_vivian")
        for branch in v["profile"]["entry_points"]:
            node = v["dialogues"][branch["dialogue"]]["nodes"]["hello"]
            main, daily, story, friend = node["choices"]
            self.assertEqual(main["actions"][-1]["dialogue"], "wt_vivian_order")
            self.assertEqual(daily["next"], "daily")
            self.assertEqual(story["actions"], [{"type": "goto_dialogue", "dialogue": "wt_vivian_letter"}])
            self.assertEqual(friend["conditions"], [{"type": "reputation", "faction": "wt_vivian", "min": 3}])
        self.assertEqual(len(v["pages"]), 3)
        self.assertTrue(all(len(set(p)) == 2 for p in v["pages"]))
        # 114 pixels at 9 pixels per CJK glyph. Reserve space for the addressee on page one.
        for page, variants in enumerate(v["pages"]):
            for text in variants:
                lines = text.split("\n")
                self.assertLessEqual(len(lines), 11 if page == 0 else 14)
                for line in lines:
                    self.assertLessEqual(len(line), 12, line)

    def test_all_eight_private_letters_and_locked_choices(self):
        v = json.loads(guests.resource())["cast"]["vivian"]
        graph = v["dialogues"]["wt_vivian_letter"]
        nodes = graph["nodes"]
        cover = nodes[graph["start"]]
        for node in nodes.values():
            for c in node["choices"]:
                if c["next"]:
                    self.assertIn(c["next"], nodes)
                for action in c["actions"]:
                    if action["type"] == "goto_dialogue":
                        self.assertEqual(action["dialogue"], "wt_life_vivian")
                    else:
                        self.assertEqual(action["type"], "set_flag")
                        self.assertRegex(action["flag"], "^wt_vivian_(first|read)_[123]$")

        def available(flagset, score):
            def ok(cond):
                if cond["type"] == "flag":
                    return (cond["flag"] in flagset) == cond["value"]
                self.assertEqual(cond["type"], "reputation")
                self.assertEqual(cond["faction"], "wt_vivian")
                return cond.get("min", 0) <= score <= cond.get("max", 100000)
            return [c["next"] for c in cover["choices"] if c["conditions"] and all(ok(x) for x in c["conditions"])]

        letters = set()
        for answers in itertools.product([0, 1], repeat=3):
            flags = set()
            for i, score in enumerate([0, 3, 8]):
                scene = f"scene_{i+1}_{answers[i-1] if i else 0}"
                if i:
                    self.assertEqual(available(flags, score - 1), ["tips"])
                self.assertEqual(available(flags, score), [scene])
                self.assertEqual(available(flags, 100), [scene])
                action = nodes[scene]["choices"][answers[i]]
                for change in action["actions"]:
                    (flags.add if change["value"] else flags.discard)(change["flag"])
                self.assertIn(f"wt_vivian_read_{i+1}", flags)
                self.assertEqual(f"wt_vivian_first_{i+1}" in flags, answers[i] == 0)
            self.assertEqual(available(flags, 8), [f"reply_3_{answers[2]}"])
            letters.add(tuple(p[b] for p, b in zip(v["pages"], answers, strict=True)))
        self.assertEqual(len(letters), 8)

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "JDK 17 required")
    def test_daily_gift_boundary(self):
        base = order_bridge.BRIDGE
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["javac", "-encoding", "UTF-8", "-proc:none", "--release", "17", "-d", folder,
                            str(base / "src/town/winter/orders/GiftRules.java"),
                            str(base / "test/GiftRulesTest.java")], check=True)
            subprocess.run(["java", "-ea", "-cp", folder, "town.winter.orders.GiftRulesTest"], check=True)

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "JDK 17 required")
    def test_game_day_schedule(self):
        base = order_bridge.BRIDGE
        with tempfile.TemporaryDirectory() as folder:
            subprocess.run(["javac", "-encoding", "UTF-8", "-proc:none", "--release", "17", "-d", folder,
                            str(base / "src/town/winter/orders/VisitorSchedule.java"),
                            str(base / "test/VisitorScheduleTest.java")], check=True)
            result = subprocess.run(["java", "-ea", "-cp", folder, "town.winter.orders.VisitorScheduleTest"],
                                    check=True, capture_output=True, text=True)
            self.assertIn("OK: 9 test groups passed", result.stdout)


if __name__ == "__main__":
    unittest.main()
