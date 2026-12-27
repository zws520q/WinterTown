"""Keep the WH dialogue, order task, recipient and player credit on the same IDs."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import order_bridge as bridge
from pack import ROOT, read_json
import resident_orders as orders
import resident_world as world


class Orders(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.actors = orders.catalog()
        self.origins = [(-32, 220, 64), (0, 220, 64), (32, 220, 64)]

    def test_additive_chapter(self):
        chapters = [orders.chapter(self.actors, path) for path in orders.CHAPTERS]
        source = ROOT / "alpha/config/ftbquests/quests"
        previous = (source / "chapters/l05.snbt").read_text("utf8")
        ids = []
        for i, chapter in enumerate(chapters):
            path = orders.CHAPTERS[i]
            self.assertFalse((ROOT / "alpha" / path).exists())
            self.assertEqual(chapter["filename"], path.stem)
            self.assertIn(chapter["group"], previous)
            self.assertEqual(chapter["order_index"], 6 + i)
            self.assertEqual(len(chapter["quests"]), 2 if path == orders.LETTER else 6)
            ids.append(chapter["id"])
            for quest in chapter["quests"]:
                self.assertNotIn("rewards", quest)  # a team reward would credit non-senders
                task, = quest["tasks"]
                ids.extend((quest["id"], task["id"]))
        self.assertEqual(len(ids), 31)
        self.assertEqual(len(set(ids)), 31)
        for file in source.rglob("*.snbt"):
            self.assertTrue(set(ids).isdisjoint(re.findall("[0-9A-F]{16}", file.read_text("utf8"))), file)

    def test_wh_gates_and_items(self):
        quests = [q for path in orders.CHAPTERS for q in orders.chapter(self.actors, path)["quests"]]
        self.assertEqual({a["name"]: (a["order"]["item"], a["order"]["count"]) for a in self.actors.values()},
                         {"陆准": ("minecraft:bread", 8), "温禾": ("farmersdelight:pumpkin_soup", 4),
                          "石砚": ("minecraft:iron_ingot", 6), "许棠": ("minecraft:lantern", 8),
                          "顾衡": ("create:belt_connector", 6), "苏穗": ("farmersdelight:mixed_salad", 6),
                          "薇薇安": ("minecraft:glow_ink_sac", 5)})
        book = bridge.order_book()
        for i, role in enumerate([*orders.PLACES, "xu_tang", "gu_heng", "su_sui", "vivian"]):
            actor = self.actors[role]
            meet, deliver = quests[2 * i:2 * i + 2]
            self.assertEqual([meet["id"], meet["tasks"][0]["id"], deliver["id"], deliver["tasks"][0]["id"]],
                             [f"6F06010000000{i+1}0{n}" for n in range(1, 5)])
            self.assertNotIn("dependencies", meet)
            self.assertEqual(deliver["dependencies"], [meet["id"]])
            talk, = meet["tasks"]
            task, = deliver["tasks"]
            self.assertEqual(talk["type"], "wh_npcs:dialogue")
            self.assertEqual(talk["npc"], actor["name"])
            self.assertTrue(talk["count_visited"])
            _, graphs = world.dialogue(role, actor)
            slip = graphs[talk["dialogue"]]
            self.assertEqual(talk["node"], slip["start"])
            self.assertIn(orders.goods(actor), slip["nodes"][talk["node"]]["pages"][0])
            self.assertEqual(task["type"], "contactquests:parcel_task")
            self.assertEqual(task["TargetAddressee"], talk["npc"])
            self.assertEqual(task["item"], actor["order"]["item"])
            self.assertEqual(task["count"], actor["order"]["count"])
            self.assertIn(f'0x{task["id"]}L, new Entry("{actor["name"]}", "{task["item"]}", '
                          f'{task["count"]}, "wt_{role}", "wt_snow_{actor["contribution"]}")', book)
        self.assertEqual(book.count("new Entry("), 7)

    def test_post_office_cannot_depend_on_itself(self):
        gate, = [line for line in bridge.order_book().splitlines() if "INITIAL_TASKS" in line]
        self.assertEqual(re.findall("[A-F0-9]{16}", gate),
                         ["6F06010000000104", "6F06010000000204", "6F06010000000304"])
        self.assertEqual(orders.chapter(self.actors), orders.chapter(orders.founders()))
        extra = orders.chapter(self.actors, orders.NEIGHBORS)
        for role, quest in zip(("xu_tang", "gu_heng", "su_sui"), extra["quests"][::2], strict=True):
            actor = self.actors[role]
            self.assertIn(actor["story"], quest["title"])
            self.assertIn(orders.INVITATIONS[actor["gate"]], quest["description"])
            self.assertIn(extra["title"], orders.slip(role, actor)["nodes"]["note"]["pages"][0])

    def test_immediate_mail_and_returns(self):
        orders.write(self.root)
        recipients = read_json(self.root / orders.RECIPIENTS)
        self.assertEqual(set(recipients), {"陆准", "温禾", "石砚", "许棠", "顾衡", "苏穗", "薇薇安"})
        for recipient in recipients.values():
            self.assertEqual(recipient["deliveryTime"], 0)
            rule, = recipient["errorSolve"]
            self.assertEqual(rule["returnType"], "NOW")
            self.assertTrue(rule["message"][0]["text"])
        for path in orders.CHAPTERS:
            snbt = (self.root / path).read_text("utf8")
            self.assertEqual(snbt.count("contactquests:parcel_task"), 1 if path == orders.LETTER else 3)
            self.assertEqual(snbt.count("wh_npcs:dialogue"), 1 if path == orders.LETTER else 3)
            self.assertEqual(snbt, orders.files()[path])
        with self.assertRaises(FileExistsError):
            orders.write(self.root)

    def test_merge_existing_factions_and_reject_conflicts(self):
        original = [{"id": "other", "name": "其他", "tiers": [], "color": "#124456"}]
        path = self.root / "existing.json"
        path.write_text(json.dumps(original), encoding="utf8")
        dest = self.root / "world"
        world.generate(dest, self.origins, (0, 0, 0), factions=path)
        rows = read_json(dest / "wh_npcs/factions.json")
        self.assertEqual(rows[0], original[0])
        self.assertEqual(len(rows), 4)
        self.assertEqual(orders.factions(orders.founders(), rows), rows)
        self.assertEqual(read_json(path), original)
        profiles = [read_json(path) for path in (dest / "wh_npcs/profiles").glob("*.json")]
        for profile in profiles:
            fact, = [f for f in rows if f["id"] == profile["faction"]]
            self.assertEqual(fact["name"], profile["name"])
            threshold = {"陆准": 4, "温禾": 2, "石砚": 3}[profile["name"]]
            self.assertEqual([t.get("min") for t in fact["tiers"]], [None, 0, 1, threshold])
            self.assertEqual(fact["tiers"][1]["name"], "初识")
        for bad in ({}, [{"id": "wt_smith", "name": "重名"}], rows + rows):
            path.write_text(json.dumps(bad), encoding="utf8")
            with self.assertRaises(ValueError):
                world.generate(self.root / "bad", self.origins, (0, 0, 0), factions=path)
            self.assertFalse((self.root / "bad").exists())

    def test_reject_collisions_and_invalid_quantities(self):
        for value in ("name", "base", "count", "item"):
            actors = orders.catalog()
            if value == "name":
                actors["smith"]["name"] = actors["stationmaster"]["name"]
            else:
                actors["smith"]["order"][value] = {"base": actors["stationmaster"]["order"]["base"],
                                                   "count": 0, "item": "bad item"}[value]
            with self.subTest(field=value):
                with self.assertRaises(ValueError):
                    orders.validate(actors)

    def test_bridge_pins_and_localization(self):
        resources = bridge.BRIDGE / "resources"
        info = tomllib.loads((resources / "META-INF/mods.toml").read_text("utf8"))
        mod, = info["mods"]
        self.assertIn(mod["version"], bridge.JAR)
        deps = {d["modId"]: d["versionRange"] for d in info["dependencies"][mod["modId"]]}
        self.assertEqual(deps["contactquests"], "[2.4.0-1.20.1]")
        self.assertEqual(deps["wh_npcs"], "[1.0.3]")
        self.assertEqual(deps["contact"], "[1.2.3]")
        for locale in ("zh_cn", "en_us"):
            lang = read_json(resources / f"assets/wintertown_orders/lang/{locale}.json")
            self.assertEqual(lang["wintertown_orders.affinity"].count("%s"), 3)
            self.assertEqual(lang["wintertown_orders.daily.complete"].count("%s"), 5)
            for action in ("done", "open", "visit"):
                self.assertEqual(lang["wintertown_orders.daily." + action].count("%s"), 4)
            self.assertTrue(all(value.strip() for value in lang.values()))
            keys = {k: re.findall(r"%(?:[0-9]+\$)?s", v) for k, v in lang.items()}
            if locale == "zh_cn":
                chinese = keys
            else:
                self.assertEqual(keys, chinese)
        with self.assertRaises(ValueError):
            bridge.build(self.root, [], self.root / bridge.JAR)
        self.assertFalse((self.root / bridge.JAR).exists())

    def test_private_catalog_separate_from_team(self):
        book = bridge.order_book()
        used = {a["order"]["item"] for a in self.actors.values()}
        main = orders.files()
        for role, actor in self.actors.items():
            self.assertIn(orders.daily_page(role), book)
            self.assertIn(orders.daily_address(actor), book)
            for body in main.values():
                self.assertNotIn(orders.daily_address(actor), body)
                self.assertNotIn(orders.daily_page(role), body)
            goods = actor["daily"]["items"]
            self.assertEqual(len(goods), 6)
            for good in goods:
                self.assertIn(f'new Good("{good["item"]}"', book)
                self.assertNotIn(good["item"], used)
                self.assertIn(good["count"], (2, 3))
                self.assertTrue(good["line"].strip())
                used.add(good["item"])
        self.assertEqual(len(used), 49)

    def test_invalid_dailies(self):
        for key, value in [("item", "minecraft:bread"), ("item", "bad"), ("line", ""),
                           ("count", 0), ("count", True), ("count", 65)]:
            actors = orders.catalog()
            actors["smith"]["daily"]["items"][0][key] = value
            with self.subTest(field=key):
                with self.assertRaises(ValueError):
                    orders.validate(actors)

    def test_deny_cross_chapter_collisions_and_unreachable_orders(self):
        extra = read_json(orders.SPECIAL)
        for key in ("item", "base"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                rows = orders.catalog()
                rows["su_sui"]["order"][key] = rows["smith"]["order"][key]
                orders.validate(rows)
        for bad in ("fang_li", "smith"):
            def altered(path):
                if path == orders.SPECIAL:
                    return {**extra, bad: extra["xu_tang"]}
                return read_json(path)
            with patch.object(orders, "read_json", side_effect=altered), self.assertRaises(ValueError):
                orders.catalog()

    @unittest.skipUnless(shutil.which("javac") and shutil.which("java"), "JDK 17 required")
    def test_daily_roll_and_progress(self):
        src = bridge.BRIDGE / "src/town/winter/orders/DailyRoll.java"
        test = bridge.BRIDGE / "test/DailyRollTest.java"
        subprocess.run(["javac", "--release", "17", "-proc:none", "-encoding", "UTF-8",
                        "-d", str(self.root), str(src), str(test)], check=True)
        subprocess.run(["java", "-cp", str(self.root), "town.winter.orders.DailyRollTest"], check=True)


if __name__ == "__main__":
    unittest.main()
