"""Offline regressions. No Java, installation files, or old worlds required."""
import json
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path
from unittest.mock import patch

import alpha
import quest_policy as policy
import v05
import v05_book
from pack import read_json


class Adventure(unittest.TestCase):
    def test_sides(self):
        self.assertEqual(len(v05.inventory("client")), 103)
        self.assertEqual(len(v05.inventory("server")), 95)

    def test_reject_server_visual_and_missing_dependency(self):
        for i, field, value in [(7, "sides", v05.SIDES), (0, "required", ["unknown"])]:
            lock = read_json(v05.LOCK)
            lock["mods"][i][field] = value
            with patch.object(v05, "read_json", lambda p: lock if p == v05.LOCK else read_json(p)):
                with self.assertRaises(ValueError):
                    v05.inventory("server")

    def test_isolation(self):
        for path in (v05.GATE, v05.ROOT, v05.GATE / ".." / "escape"):
            with self.assertRaises(ValueError):
                v05.isolated(path)

    def test_copy(self):
        policy.copy_check("按 G 装入头部槽位，按住 Shift 查看详情。")
        for text in ("烈焰魔（Ignis）", "烈焰魔 (Ignis)", "首领（甲（乙））", "【背景】出发",
                     "讨伐 Ignis", "奖励：无", "甲（乙）（丙）（丁）", "使徒（Ａ）"):
            with self.assertRaises(ValueError, msg=text):
                policy.copy_check(text)

    def test_book(self):
        with tempfile.TemporaryDirectory() as tmp:
            book = Path(tmp) / "book"
            shutil.copytree(alpha.BOOK, book)
            v05_book.overlay(book)
            ch = read_json(book / "chapters/b00.snbt")
            self.assertEqual(len(ch["quests"]), 37)
            self.assertEqual(len(ch["quest_links"]), 7)
            hub = read_json(book / "chapters/l00.snbt")
            self.assertEqual(len(hub["quest_links"]), 9)
            self.assertEqual([link["linked_quest"] for link in ch["quest_links"]
                              if (link["x"], link["y"]) == (-11.5, 6.5)], [hub["quests"][0]["id"]])
            self.assertEqual(len(v05_book.COLUMNS), 6)
            self.assertEqual((book / "chapters/b00.snbt").read_bytes(),
                             (alpha.BOOK / "chapters/b00.snbt").read_bytes())
            stars = {q["id"]: q["y"] for q in ch["quests"]}
            self.assertEqual([stars[f"300000000000004{i}"] for i in range(1, 5)], list(v05_book.ROWS))
            self.assertEqual(len({q["id"] for q in ch["quests"]} & policy.GRANTS["b00"].keys()), 31)

    def test_graph(self):
        chapters = {"a": {"quests": [{"id": "1", "x": 0, "y": 0},
                                      {"id": "2", "x": 1, "y": 0, "dependencies": ["1"]}]}}
        policy.graph_check(chapters)
        for deps in (["2"], ["3"]):
            chapters["a"]["quests"][0]["dependencies"] = deps
            with self.assertRaises(ValueError):
                policy.graph_check(chapters)

    def test_reward(self):
        reward = dict(id="7000000000000100", type="item", item="numismatics:spur",
                      count=2, team_reward=False, auto="disabled")
        q = dict(id="300000000000000B", title="娜迦", subtitle="带好盾牌",
                 description=["举盾格挡。"], tasks=[dict(type="item")], rewards=[reward])
        policy.check_quest("b00", q, lambda r: None)
        for bad in ({"item": "cataclysm:infernal_forge"}, {"count": 3}, {"count": True},
                    {"type": "command"}, {"nbt": "{}"}, {"auto": "enabled"}, {"team_reward": True}):
            with self.assertRaises(ValueError):
                policy.check_quest("b00", dict(q, rewards=[reward | bad]), id)
        for chapter in ("g00", "a01", "l01", "c02"):
            with self.assertRaises(ValueError):
                policy.check_quest(chapter, q, id)
        for change in ({"rewards": [reward, reward]}, {"can_repeat": True}, {"auto": "enabled"},
                       {"consume_items": True}, {"team_reward": True}, {"id": "3000000000000001"}):
            with self.assertRaises(ValueError):
                policy.check_quest("b00", q | change, id)

    def test_policy_file_cannot_authorize_equipment(self):
        for bad in ({"cataclysm:infernal_forge": 1}, {"numismatics:spur": 3}):
            with self.assertRaises(ValueError):
                policy.check_grants(policy.GRANTS | {"b00": {"300000000000000B": bad}})

    def test_milestones(self):
        for chapter in ("c01", "c02", "c03", "c04"):
            for key in policy.GRANTS[chapter]:
                q = dict(id=key, title=f"收藏达到{25*int(key[-1])}%", subtitle="领取纪念品",
                         description=["记录收藏进度。"], tasks=[dict(
                             type="advancement",
                             advancement=f"wintertown_adventure:collection/{chapter}_{25*int(key[-1])}")],
                         rewards=[dict(id="7000000000000100", type="item", item="minecraft:flower_pot",
                                       count=1, team_reward=False, auto="disabled")])
                policy.check_quest(chapter, q, id)
                with self.assertRaises(ValueError):
                    policy.check_quest(chapter, q | {"tasks": [dict(type="item")]}, id)

                q["tasks"][0]["advancement"] = "wintertown_adventure:collection/wrong"
                with self.assertRaises(ValueError):
                    policy.check_quest(chapter, q, id)

    def test_unique_inventory_and_thresholds(self):
        generated = dict(v05_book.collection_entries(alpha.BOOK, v05.PACK))
        root = v05.PACK / "data/wintertown_adventure"
        self.assertEqual(len(generated), 815)
        for name, limits in (("c01", [44, 87, 131, 174]), ("c02", [56, 112, 168, 223]),
                             ("c03", [73, 145, 218, 290]), ("c04", [32, 64, 96, 128])):
            items = set()
            for path, data in generated.items():
                if path.parent.name == name:
                    if name in {"c03", "c04"}:
                        self.assertEqual(read_json(path), data)
                    trigger = data["criteria"]["found"]
                    self.assertEqual(trigger["trigger"], "minecraft:inventory_changed")
                    items.add(trigger["conditions"]["items"][0]["items"][0])
                    self.assertEqual(data["rewards"]["function"], "wintertown_adventure:collection/" + name)
            self.assertEqual(len(items), limits[-1])
            self.assertEqual((root / f"functions/collection/{name}.mcfunction").read_text().strip(),
                             f"scoreboard players add @s wt_{name} 1")
            for n, minimum in enumerate(limits, 1):
                path = root / f"advancements/collection/{name}_{25*n}.json"
                pred = read_json(path)["criteria"]["collected"]["conditions"]["player"][0]
                self.assertEqual(pred["scores"], {"wt_" + name: {"min": minimum}})

    def test_fx_contract(self):
        folder = v05.PACK / "data/wintertown_adventure/functions"
        code = "\n".join(p.read_text("utf8") for p in folder.rglob("*.mcfunction"))
        self.assertNotIn("@e", (folder / "tick.mcfunction").read_text("utf8"))
        for i in range(1, 5):
            self.assertIn(json.dumps(chr(0xe000 + i)), code)
        self.assertIn('"wintertown:fx"', code)
        for sound in ("warn", "guard_break", "boss_slain", "player_death", "chest_gather"):
            self.assertIn("playsound wintertown:fx." + sound, code)
        for line in code.splitlines():
            if "particle " in line:
                self.assertIn("normal @a[distance=..48,tag=!wt_quiet]", line)
        self.assertEqual(sum(p.read_text().count("particle ") for p in
                             (folder / "fx/naga").glob("gather_*.mcfunction")), 80)

    def test_guardrails(self):
        base = v05.BASE / "config/goety"
        spells = (base / "goety-spells.toml").read_text("utf8")
        self.assertEqual(spells.count("Griefing = false"), 6)
        self.assertNotIn("Griefing = true", spells)
        self.assertIn("illagerAssault = false", (base / "goety-mobs.toml").read_text("utf8"))
        limits = tomllib.loads(spells)["Servant Limits"]
        self.assertEqual(limits["monstrosityPlayerLimit"], 1)
        self.assertLessEqual(max(limits.values()), 8)

    def test_launcher_rejects_bom_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "options.txt"
            source = (alpha.ALPHA / path.name).read_bytes()
            for content in (b"\xef\xbb\xbf" + source, source.rstrip() + b"\nresourcePacks:[]\n"):
                path.write_bytes(content)
                with self.assertRaises(ValueError):
                    v05.verify_client(path.parent, read_json(v05.LOCK))

    def test_resources(self):
        v05.check()


if __name__ == "__main__":
    unittest.main()
