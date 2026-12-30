"""Regression tests for common collaboration mistakes. No network or game required."""
import json
import tempfile
import tomllib
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import alpha
import pack


class PackTests(unittest.TestCase):
    def setUp(self):
        self.lock = pack.read_json(pack.ROOT / "versions.lock.json")

    def test_reject_duplicate_mod(self):
        self.lock["mods"].append(self.lock["mods"][0])
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            pack.validate_lock(self.lock)

    def test_reject_missing_dependency(self):
        self.lock["mods"][0]["required"].append("missing")
        with self.assertRaisesRegex(ValueError, "needs"):
            pack.validate_lock(self.lock)

    def test_reject_path_escape_and_unknown_host(self):
        row = self.lock["mods"][0]
        row["downloads"] = ["https://example.com/test.jar"]
        with self.assertRaisesRegex(ValueError, "Unexpected download"):
            pack.validate_lock(self.lock)
        row["path"] = "mods/../test.jar"
        with self.assertRaisesRegex(ValueError, "test.jar"):
            pack.validate_lock(self.lock)

    def test_reject_duplicate_json_key(self):
        with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
            pack.unique_object([("title", "A"), ("title", "B")])

    def test_reject_progression_cycle(self):
        read = pack.read_json

        def cycle(path):
            value = read(path)
            if path.name == "kitchen.json":
                value["parent"] = "wintertown:kitchen"
            return value

        with patch.object(pack, "read_json", cycle), self.assertRaisesRegex(ValueError, "cycle"):
            pack.validate_content()

    def test_reject_mods_doc_drift(self):
        self.lock["mods"][0]["number"] = "999.0.0"
        with self.assertRaisesRegex(ValueError, "MODS.md drift"):
            pack.validate_mods_doc(self.lock)

    def test_reject_invalid_advancement_icon(self):
        read = pack.read_json

        def bad_icon(path):
            value = read(path)
            if path.name == "kitchen.json":
                value["display"]["icon"]["item"] = "BAD ICON"
            return value

        with patch.object(pack, "read_json", bad_icon), self.assertRaisesRegex(ValueError, "Invalid advancement icon"):
            pack.validate_content()

    def test_reject_empty_translation_value(self):
        read = pack.read_json

        def empty_lang(path):
            value = read(path)
            if path.name == "zh_cn.json" and path.parent.parent.name == "balm":
                value["tag.item.balm.eggs"] = "   "
            return value

        with patch.object(pack, "read_json", empty_lang), self.assertRaisesRegex(ValueError, "Empty translation"):
            pack.validate_content()

    def test_reject_broken_doc_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            md = Path(tmp) / "BROKEN.md"
            md.write_text("[missing](does-not-exist.md)\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Broken doc link"):
                pack.validate_doc_links([md])

    def test_managed_configs_design_invariants(self):
        lootr = tomllib.loads((pack.ROOT / "server/config/lootr-common.toml").read_text("utf-8"))
        self.assertTrue(lootr["blast_resistant"])
        waystones = tomllib.loads((pack.ROOT / "server/config/waystones-common.toml").read_text("utf-8"))
        self.assertGreater(waystones["xpCost"]["waystoneXpCostMultiplier"], 0.0)
        self.assertGreater(waystones["xpCost"]["dimensionalWarpXpCost"], 0)
        rpf = tomllib.loads((pack.ROOT / "server/config/readyplayerfun-common.toml").read_text("utf-8"))
        self.assertEqual(rpf["Server"]["pauseWhileEmptySeconds"], 15)
        tectonic = pack.read_json(pack.ROOT / "server/config/tectonic.json")
        self.assertGreaterEqual(tectonic["continents"]["flat_terrain_skew"], 0.2)
        self.assertEqual(tectonic["global_terrain"]["max_y"], 320)
        es = tomllib.loads((pack.ROOT / "server/config/eclipticseasons-common.toml").read_text("utf-8"))
        self.assertEqual(es["Core"]["SeasonalSimulationLevel"], "CUSTOM")
        self.assertFalse(es["Temperature"]["HeatStroke"])
        self.assertFalse(es["Crop"]["EnableCropHumidityControl"])
        self.assertFalse(es["Crop"]["RestrictBoneMeal"])
        self.assertFalse(es["Season"]["RealWorldSolarTerms"])
        self.assertTrue(es["Compat"]["SereneSeasonsCropTag"])
        self.assertTrue(es["Compat"]["ShowCropGrowthInfoInProbe"])
        lithium = (pack.ROOT / "server/config/lithium.properties").read_text("utf-8")
        self.assertIn("mixin.world.temperature_cache=false", lithium)

    def test_reject_winter_crop_halt_in_datapack(self):
        read = pack.read_json

        def halted(path):
            value = read(path)
            if path.name == "summer.json" and "crop" in path.parts:
                value["solar_terms"]["winter_solstice"]["grow_chance"] = 0.0
            return value

        with patch.object(pack, "read_json", halted), self.assertRaisesRegex(ValueError, "crop halt"):
            pack.validate_mild_seasons_datapack()

    def test_build_mrpack_contains_mods_lang_and_shared_configs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = pack.build(self.lock, "0.1.0-test", out_dir=tmp)
            with zipfile.ZipFile(out) as archive:
                names = set(archive.namelist())
                index = json.loads(archive.read("modrinth.index.json"))
                client_mods = [m for m in self.lock["mods"] if "client" in m["sides"]]
                self.assertEqual(len(index["files"]), len(client_mods))
                self.assertIn("overrides/resourcepacks/WinterTown-ZH/pack.mcmeta", names)
                for rel in pack.SHARED_CONFIGS:
                    self.assertIn("overrides/" + rel, names)
                self.assertNotIn("overrides/config/readyplayerfun-common.toml", names)
                self.assertFalse(any(name.endswith(".jar") or "ftbquests" in name for name in names))
                self.assertTrue(alpha.ADDONS.isdisjoint(Path(m["path"]).name for m in index["files"]))


class AlphaTests(unittest.TestCase):
    def test_book_and_both_inventories(self):
        with patch.object(alpha, "copy_check", wraps=alpha.copy_check) as checked:
            alpha.check_book()
            self.assertGreaterEqual(checked.call_count, len(alpha.CHAPTERS))
        self.assertEqual(alpha.check_book(), 1080)
        for side, size in (("client", 56), ("server", 53)):
            mods = alpha.inventory(side)
            self.assertEqual(len(mods), size)
            self.assertTrue(alpha.ADDONS <= mods.keys())

    def test_source_chapters_and_quest_layout(self):
        chapters = sorted((alpha.BOOK / "chapters").glob("*.snbt"))
        self.assertEqual(len(chapters), 18)
        self.assertEqual(sum(map(len, alpha.GRANTS.values())), 58)
        # Boss grants have alternative allowed items. Count the actual quest rewards.
        rewards = 0
        for path in chapters:
            chapter = pack.read_json(path)
            positions = set()
            for quest in chapter["quests"]:
                rewards += len(quest.get("rewards", []))
                with self.subTest(chapter=path.stem, quest=quest["id"]):
                    subtitle = quest.get("subtitle")
                    self.assertIsInstance(subtitle, str)
                    self.assertTrue(subtitle.strip())
                    self.assertNotIn("can_repeat", quest)
                    self.assertEqual("rewards" in quest,
                                     quest["id"] in alpha.GRANTS.get(path.stem, {}))
                    self.assertTrue(set(quest.get("dependencies", [])) <=
                                    {q["id"] for q in chapter["quests"]})
            for node in chapter["quests"] + chapter.get("quest_links", []):
                xy = node["x"], node["y"]
                self.assertNotIn(xy, positions, f"{path.name}: overlapping node {node['id']} at {xy}")
                positions.add(xy)
        self.assertEqual(rewards, 68)

    def test_legacy_quest_ids_and_parents(self):
        # Frozen from e2beeca. Keep this test usable without Git history.
        legacy = pack.read_json(Path(__file__).with_name("legacy_quest_ids.json"))
        self.assertEqual(len(legacy), 149)
        groups = pack.read_json(alpha.BOOK / "chapter_groups.snbt")["chapter_groups"]
        current = {g["id"]: "group" for g in groups}
        for path in (alpha.BOOK / "chapters").glob("*.snbt"):
            chapter = pack.read_json(path)
            current[chapter["id"]] = path.stem
            for link in chapter.get("quest_links", []):
                current[link["id"]] = "link:" + link["linked_quest"]
            for quest in chapter["quests"]:
                current[quest["id"]] = "quest:" + path.stem
                for task in quest["tasks"]:
                    current[task["id"]] = "task:" + quest["id"]
                for reward in quest.get("rewards", []):
                    current[reward["id"]] = "reward:" + quest["id"]
        self.assertEqual(len(current), 2329)
        baseline = pack.read_json(Path(__file__).with_name("v052_quest_ids.json"))
        self.assertEqual(len(baseline), 2243)
        self.assertTrue(baseline.items() <= current.items())
        frozen = pack.read_json(Path(__file__).with_name("v051_quest_ids.json"))
        self.assertEqual(len(frozen), 1365)
        self.assertTrue(frozen.items() <= current.items())
        previous = pack.read_json(Path(__file__).with_name("v05_quest_ids.json"))
        self.assertEqual(len(previous), 1290)
        self.assertEqual(previous, {key: current.get(key) for key in previous})
        # Frozen from e5886b6 before the v0.5 quest merge.
        old = pack.read_json(Path(__file__).with_name("v04_quest_ids.json"))
        self.assertEqual(len(old), 907)
        self.assertEqual(old, {key: current.get(key) for key in old})
        self.assertEqual(legacy, {key: current.get(key) for key in legacy})

    def test_reject_cross_chapter_and_cyclic_dependencies(self):
        for name in sorted(alpha.CHAPTERS):
            path = alpha.BOOK / f"chapters/{name}.snbt"
            chapter = pack.read_json(path)
            foreign = "a02" if name == "a01" else "a01"
            other = pack.read_json(alpha.BOOK / f"chapters/{foreign}.snbt")
            for target in (other["quests"][0]["id"], chapter["quests"][0]["id"]):
                chapter["quests"][0]["dependencies"] = [target]
                with self.subTest(name=name, target=target), patch.object(
                        alpha, "read_json", lambda p: chapter if p == path else pack.read_json(p)):
                    with self.assertRaisesRegex(ValueError, "Invalid dependencies|cycle"):
                        alpha.check_book()

    def test_reject_wrong_b00_route_and_item_consumption(self):
        path = alpha.BOOK / "chapters/b00.snbt"
        for bad in ("route", "consume"):
            chapter = pack.read_json(path)
            if bad == "route":
                links = chapter["quest_links"]
                links[1]["linked_quest"] = links[0]["linked_quest"]
            else:
                chapter["quests"][0]["tasks"][0]["consume_items"] = True
            with patch.object(alpha, "read_json", lambda p: chapter if p == path else pack.read_json(p)):
                with self.assertRaises(ValueError):
                    alpha.check_book()

    def test_reject_wrong_dimension_and_missing_art(self):
        for name in ("a03", "a04", "c01"):
            path = alpha.BOOK / f"chapters/{name}.snbt"
            chapter = pack.read_json(path)
            task = chapter["quests"][0]["tasks"][0]
            task.update(type="dimension", dimension="aether:the_aether")
            with patch.object(alpha, "read_json", lambda p: chapter if p == path else pack.read_json(p)):
                with self.assertRaises(ValueError):
                    alpha.check_book()
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, "ART", Path(tmp)):
            with self.assertRaisesRegex(ValueError, "Invalid background"):
                alpha.check_book()

    def test_reject_orphan_and_overlapping_links(self):
        home = alpha.BOOK / "chapters/g00.snbt"
        for change in ({"linked_quest": "1010000000000777"}, {"x": 0, "y": 0}):
            data = pack.read_json(home)
            data["quest_links"][0].update(change)
            with patch.object(alpha, "read_json", lambda p: data if p == home else pack.read_json(p)):
                with self.assertRaises(ValueError):
                    alpha.check_book()

    def test_shared_sites_do_not_require_moving_equipment(self):
        for name in ("l01", "l02"):
            chapter = pack.read_json(alpha.BOOK / f"chapters/{name}.snbt")
            tasks = chapter["quests"][1]["tasks"]
            self.assertEqual([t["type"] for t in tasks if not t.get("optional_task")], ["checkmark"])
            self.assertTrue(all(not t.get("consume_items") for t in tasks))

    def test_no_write_to_existing_instance(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            with self.assertRaisesRegex(ValueError, "new directory"):
                alpha.stage("client", folder, folder)
            self.assertEqual(list(folder.iterdir()), [])

    def test_missing_mod_rejected_before_staging(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            dest = folder / "test"
            with self.assertRaisesRegex(ValueError, "missing JARs"):
                alpha.stage("server", folder, dest)
            self.assertFalse(dest.exists())

    def test_local_server_defaults_and_datapack(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(alpha, "inventory", return_value={}):
            root = Path(tmp)
            dest = root / "test"
            alpha.stage("server", root, dest)
            config = (dest / "server.properties").read_text("ascii").splitlines()
            for line in ("level-name=WinterTownTrial", "level-seed=20261224", "server-ip=127.0.0.1",
                         "server-port=25673", "online-mode=true", "white-list=true",
                         "enforce-whitelist=true", "enable-rcon=false"):
                self.assertIn(line, config)
            self.assertTrue((dest / "WinterTownTrial/datapacks/wintertown/pack.mcmeta").is_file())
            self.assertFalse((dest / "eula.txt").exists())


if __name__ == "__main__":
    unittest.main()
