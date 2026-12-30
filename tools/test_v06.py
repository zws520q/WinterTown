"""Portable release and copy contracts. No network, server or local lab required."""
import unittest
import io
import json
import zipfile
from pathlib import Path
import shutil
import tempfile

import alpha
import pack
import v06_templates as blueprints
import v051_schematics as starter
import quest_policy as policy
import v06
import v06_loot_rewards as loot_rewards
import v06_boss as boss
import v051
from pack import read_json


class SchemeARewards(unittest.TestCase):
    def test_book_preserves_every_non_reward_field(self):
        design = read_json(loot_rewards.DESIGN)
        plan = loot_rewards.book_plan(alpha.BOOK, design)
        changed = set()
        counts = {}
        coin_units = {"numismatics:" + name: value for value, name in loot_rewards.COINS.items()}
        copper = 0
        quests = 0
        chapters = sorted((alpha.BOOK / "chapters").glob("*.snbt"))
        for path in chapters:
            before = read_json(path)
            after = plan.get(path, read_json(path))
            for old, new in zip(before["quests"], after["quests"], strict=True):
                old_rewards = old.pop("rewards", [])
                new_rewards = new.pop("rewards", [])
                quests += 1
                if old_rewards != new_rewards:
                    changed.add(old["id"])
                    [crate] = [r["item"] for r in new_rewards if isinstance(r["item"], dict)]
                    self.assertEqual(crate["id"], "ftbquests:lootcrate")
                    box = crate["tag"]["type"]
                    counts[box] = counts.get(box, 0) + 1
                copper += sum(coin_units.get(r["item"], 0) * r["count"] for r in new_rewards
                              if isinstance(r["item"], str))
            self.assertEqual(before, after, path.name)
        self.assertEqual((len(chapters), quests, len(changed), copper), (18, 1080, 57, 2312))
        self.assertEqual(counts, {"wt_daily_v1": 5, "wt_expedition_v1": 13,
                                  "wt_curio_v1": 5, "wt_boss_v2": 34})
        self.assertLessEqual(design["bosses"].keys(), changed)
        for name, row in design["boxes"].items():
            table = plan[alpha.BOOK / "reward_tables" / (name + ".snbt")]
            self.assertRegex(table["title"], r"^[\u4e00-\u9fff]+$")
            self.assertEqual(table["loot_crate"]["item_name"], table["title"])
            self.assertEqual(table["empty_weight"], 0)
            self.assertEqual([(r["item"], r["count"], r["weight"]) for r in table["rewards"]],
                             list(map(tuple, row["entries"])))

    def test_added_pool_keeps_authored_content_and_rejects_duplicate(self):
        table = {"type": "minecraft:chest", "random_sequence": "minecraft:chests/test",
                 "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": "minecraft:paper"}]}]}
        original = json.loads(json.dumps(table))
        target = "wintertown_adventure:accessory/low"
        result = loot_rewards.append_pool(table, target, 0.24)
        self.assertEqual(result["pools"][:-1], original["pools"])
        self.assertEqual(result["random_sequence"], original["random_sequence"])
        self.assertEqual(result["pools"][-1]["conditions"],
                         [{"condition": "minecraft:random_chance", "chance": 0.24}])
        self.assertEqual(result["pools"][-1]["entries"], [{"type": "minecraft:loot_table", "name": target}])
        with self.assertRaises(ValueError):
            loot_rewards.append_pool(result, target, 0.24)


class ClientStructures(unittest.TestCase):
    def test_compass_names_match_quest_search_terms(self):
        chapter = read_json(pack.ROOT / "alpha/config/ftbquests/quests/chapters/l04.snbt")
        quest = next(quest for quest in chapter["quests"] if quest["id"] == "2040000000000401")
        for mod, name, alias in (("naturescompass", "自然指南针", "自然罗盘"),
                                 ("explorerscompass", "结构指南针", "结构罗盘")):
            translations = read_json(pack.LANG / "assets" / mod / "lang/zh_cn.json")
            label = translations[f"item.{mod}.{mod}"]
            for term in (name, alias):
                self.assertIn(term, label)
                self.assertTrue(any(f"「{term}」" in line for line in quest["description"]))

    def test_archive_and_staging(self):
        sources = list(blueprints.ROOT.glob("wintertown_create/*.nbt"))
        sources += list(blueprints.ROOT.glob("wintertown_arch/*.nbt"))
        sources += list(blueprints.ROOT.glob("*.nbt"))
        expected = {p.name: p.read_bytes() for p in sources}
        self.assertEqual(len({name.casefold() for name in expected}), 32)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            starter.stage(root)
            blueprints.stage(root)
            blueprints.stage(root)
            self.assertEqual(len(list((root / starter.REL).glob("*.nbt"))), 6)
            self.assertEqual({p.name: p.read_bytes() for p in (root / "schematics").glob("*.nbt")}, expected)
            archive = pack.build(read_json(pack.ROOT / "versions.lock.json"), "0.6.0-test", root)
            with zipfile.ZipFile(archive) as z:
                entries = [p for p in z.namelist() if p.casefold().endswith(".nbt")]
                self.assertCountEqual(entries, ["overrides/schematics/" + name for name in expected])
                for name, data in expected.items():
                    self.assertEqual(z.read("overrides/schematics/" + name), data)

    def test_cross_library_collisions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            for library in ("wintertown_create", "wintertown_arch"):
                shutil.copytree(blueprints.ROOT / library, root / library)
            arch = root / "wintertown_arch"
            manifest = read_json(arch / "manifest.json")
            old = next(iter(manifest))
            duplicate = next((root / "wintertown_create").glob("*.nbt")).name.upper().replace(".NBT", ".nbt")
            (arch / old).rename(arch / duplicate)
            manifest[duplicate] = manifest.pop(old)
            (arch / "manifest.json").write_text(json.dumps(manifest), "utf8")
            with self.assertRaisesRegex(ValueError, "Duplicate blueprint"):
                blueprints.stage(root / "dest", root)
            self.assertFalse((root / "dest").exists())

    def test_player_files(self):
        last = list(blueprints.files())[-1]
        for name in (last, last.upper()):
            with tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp).resolve()
                folder = root / "schematics"
                folder.mkdir()
                (folder / "mine.nbt").write_bytes(b"keep")
                (folder / name).write_bytes(b"custom")
                with self.assertRaisesRegex(ValueError, "collision"):
                    blueprints.stage(root)
                self.assertEqual({p.name: p.read_bytes() for p in folder.iterdir()},
                                 {"mine.nbt": b"keep", name: b"custom"})


class TrackOne(unittest.TestCase):
    def test_workbench(self):
        cases = {
            "table_dark_oak": (["SSS", "F F"], ["SSS", "   ", "F F"],
                               {"S": "dark_oak_slab", "F": "dark_oak_fence"}),
            "tea_banner": (["WWW", "WWW", "S  "], ["WW ", "WW ", "WWS"],
                           {"W": "red_wool", "S": "stick"}),
        }
        expected = {}
        jar = io.BytesIO()
        with zipfile.ZipFile(jar, "w") as archive:
            for name, (old, new, materials) in cases.items():
                key = {k: {"item": "minecraft:" + v} for k, v in materials.items()}
                data = dict(type="minecraft:crafting_shaped", pattern=old, key=key,
                            result={"item": "kaleidoscope_cookery:" + name})
                path = "data/kaleidoscope_cookery/recipes/" + name + ".json"
                archive.writestr(path, json.dumps(data))
                expected[path] = dict(data, pattern=new)
        self.assertEqual(dict(v06.crafting_overrides(jar)), expected)

    def test_delta(self):
        for side, total in (("client", 119), ("server", 110)):
            rows = v06.inventory(side)
            removed = set(v06.v051.inventory(side)) - rows.keys()
            expected_removed = {"Loot Beams Refork-forge-1.20.1-3.4.7.jar"} if side == "client" else set()
            self.assertEqual(removed, expected_removed)
            self.assertEqual(len(rows), total)
            self.assertTrue({name: row for name, row in v051.inventory(side).items()
                             if name not in expected_removed}.items() <= rows.items())
            for m in read_json(v06.LOCK)["mods"]:
                self.assertEqual(m["filename"] in rows, side == "client" or m["id"] in v06.SHARED)
                self.assertRegex(m["sha512"], r"^[a-f0-9]{128}$")
        self.assertEqual(v06.CLIENT_ONLY, {"forgematica", "mafglib"})
        self.assertEqual(v06.SHARED, {"ancient_aether", "aether_redux", "deep_aether",
            "lost_aether_content", "aeroblender", "terrablender", "structure_gel", "geckolib",
            "kaleidoscope_cookery"})

    def test_mutations(self):
        for changes in (dict(sides=["client"]), dict(sha512=""), dict(loaders=["fabric"]),
                        dict(loader="fabric"), dict(filename="../mod.jar"), dict(download="file:/x")):
            data = read_json(v06.LOCK)
            next(m for m in data["mods"] if m["id"] == "deep_aether").update(changes)
            with self.assertRaises(ValueError):
                v06.inventory("server", data)
        for key in v06.CLIENT_ONLY:
            data = read_json(v06.LOCK)
            next(m for m in data["mods"] if m["id"] == key)["sides"].append("server")
            with self.assertRaises(ValueError):
                v06.inventory("server", data)

    def test_yung_sites(self):
        rows = [line.split() for line in boss.ROUTES.strip().splitlines()]
        boss.check_sites(row[3] for row in rows)
        routes = {row[1]: row[3] for row in rows if row[0] == "MC"}
        boss.check_sites(policy.COMPASS)
        book = read_json(alpha.BOOK / "chapters/b00.snbt")["quests"]
        for title, site, word in (("下界要塞", "betterfortresses:fortress", "Fortress"),
                                  ("要塞", "betterstrongholds:stronghold", "Stronghold")):
            self.assertEqual(routes[title], site)
            self.assertEqual(policy.COMPASS[site], word)
            [description] = [line for q in book for line in q["description"]
                             if word in policy.SEARCH.findall(line)]
            if word == "Stronghold":
                self.assertIn("末影之眼", description)
        for name in ("fortress", "stronghold", "desert_pyramid", "jungle_pyramid",
                     "mineshaft", "mineshaft_mesa", "monument", "swamp_hut"):
            with self.subTest(site=name), self.assertRaisesRegex(ValueError, "Disabled YUNG"):
                boss.check_sites([*policy.COMPASS, "minecraft:" + name])
        self.assertEqual(policy.COMPASS["minecraft:bastion_remnant"], "堡垒遗迹")
        self.assertEqual(policy.COMPASS["minecraft:mansion"], "林地府邸")

    def test_compass(self):
        self.assertEqual(len(policy.COMPASS), 38)
        for key, keyword in policy.COMPASS.items():
            self.assertRegex(key, r"^[a-z0-9_]+:[a-z0-9_/]+$")
            policy.copy_check(f"在结构指南针搜索「{keyword}」。", "a02")
            with self.assertRaises(ValueError):
                policy.copy_check(f"结构指南针搜索「{key}」", "a02")
        for name in ("Brass Dungeon", "Platinum Dungeon", "Ancient Dungeon", "Catacombs",
                     "Fortress", "Stronghold"):
            self.assertIn(name, policy.COMPASS.values())
            for text in (name, "结构指南针「"+name+"」", "结构指南针搜索「"+name+"s」",
                         "结构指南针搜索「"+name+"」.x", "结构指南针搜索「"+name.lower()+"」",
                         "（结构指南针搜索「"+name+"」）", "结构指南针搜索「"+name+"」(Boss)"):
                with self.assertRaises(ValueError, msg=text):
                    policy.copy_check(text, "a02")
            with self.assertRaises(ValueError):
                policy.copy_check("结构指南针搜索「"+name+"」", "l02")

    def test_managed_filenames(self):
        for chapter, folder in (("l02", "wintertown_create"), ("l03", "wintertown_arch")):
            names = read_json(blueprints.ROOT / folder / "manifest.json")
            self.assertCountEqual(policy.MANAGED_FILES[chapter], names)
            for name in names:
                policy.copy_check("预置 " + name + "。", chapter)
                for other in ("a02", "g00", "l03" if chapter == "l02" else "l02"):
                    with self.assertRaises(ValueError):
                        policy.copy_check(name, other)
                for bad in ("wt_c99_bad.nbt", "wt_a99_bad.nbt", name.upper(), name + ".exe",
                            "x" + name, "../" + name, "（" + name + "）", name + " English"):
                    with self.assertRaises(ValueError, msg=bad):
                        policy.copy_check(bad, chapter)

    def test_shipped_routes(self):
        chapters = {p.stem: read_json(p)["quests"] for p in (alpha.BOOK / "chapters").glob("*.snbt")}
        old = read_json(Path(__file__).with_name("v052_quest_ids.json"))
        new = {n: [q for q in rows if q["id"] not in old] for n, rows in chapters.items()}
        self.assertEqual({n: len(q) for n, q in new.items() if q},
                         dict(a02=11, b00=3, c03=6, l01=6, l02=7, l03=5))
        for n, names in policy.MANAGED_FILES.items():
            text = "".join(line for q in new[n] for line in q["description"])
            self.assertCountEqual(policy.MANAGED[n].findall(text), names)
        for q in new["l01"]:
            [task] = [task for task in q["tasks"] if not task.get("optional_task", False)]
            self.assertEqual(task["type"], "item")
            self.assertTrue(task["item"].startswith("kaleidoscope_cookery:"))
        for n in ("a02", "b00"):
            self.assertEqual({q["tasks"][0].get("advancement") for q in new[n]
                              if q["tasks"][0]["type"] == "advancement"}, set(alpha.AETHER_KILLS))
        for q in new["b00"]:
            [reward] = q["rewards"]
            self.assertEqual((reward["item"], reward["count"]), ("numismatics:spur", 1))
        for q in chapters["b00"]:
            if "rewards" in q:
                text = "".join(q["description"])
                if q["id"][-2:] in {"14", "30", "32", "33"}:
                    self.assertIn("无需结构指南针", text)
                else:
                    self.assertRegex(text, policy.SEARCH)
        terms = {term for rows in chapters.values() for q in rows
                 for term in policy.SEARCH.findall("".join(q["description"]))}
        self.assertEqual(terms, set(policy.COMPASS.values()))

    def test_existing_copy(self):
        for text in ("(Boss)", "Iron Ingot", "wt_01_bad.nbt", "结构指南针搜索「Iron Ingot」",
                     "结构指南针搜索「aether:bronze_dungeon_fake」", "结构指南针搜索「假地牢」"):
            for chapter in ("a01", "l02", None):
                with self.assertRaises(ValueError):
                    policy.copy_check(text, chapter)
        policy.copy_check("使用 wt_01_waterwheel_tower.nbt。", "l02")

    def test_evidence(self):
        data = read_json(v06.LOCK.with_name("registry.json"))
        self.assertEqual(data["compass"], policy.COMPASS)
        self.assertEqual(data["server"], {k:v[0] for k,v in v06.inventory("server").items()})
        self.assertEqual(set(data["dungeons"]), {"deep_aether:brass_dungeon",
                         "ancient_aether:ancient_dungeon", "lost_aether_content:platinum_dungeon"})
        self.assertTrue(set(data["dungeons"]) <= policy.COMPASS.keys())
        self.assertEqual(len(data["food"]), 105)
        self.assertEqual(set(data["probe_sha512"]), {"registry.tsv", "world.tsv", "runtime-advancements.txt"})
        self.assertTrue(all(isinstance(n, int) and n >= 0 for n in data["food"].values()))
        for digest in data["probe_sha512"].values():
            self.assertRegex(digest, r"^[a-f0-9]{128}$")


if __name__ == "__main__":
    unittest.main()
