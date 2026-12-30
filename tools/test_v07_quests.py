"""Portable regressions for the 0.7 staged quest overlay."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import alpha
from pack import read_json
import resident_orders
import v05
import v06_loot_rewards as loot
import v07_quests as book


class QuestOverlay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.other, cls.overlay, cls.report = book.load()
        cls.items = set(read_json(book.LOCK)["items"])

    def stage(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        target = root / book.BOOK
        shutil.copytree(alpha.BOOK, target)
        for path, data in loot.book_plan(target, read_json(loot.DESIGN)).items():
            v05.dump(path, data)
        resident_orders.write(root)
        return root

    def test_legacy_objects_and_native_snbt(self):
        root = self.stage()
        folder = root / book.BOOK
        snapshot = {p: p.read_bytes() for p in folder.rglob("*.snbt")}
        book.install(root)
        for path, raw in snapshot.items():
            if path.stem in book.BRANCHES:
                current = read_json(path)
                del current["quests"][-book.COUNTS[path.stem]:]
                self.assertEqual(current, json.loads(raw))
            else:
                self.assertEqual(path.read_bytes(), raw)
        self.assertEqual((self.report["chapters"], self.report["quests"]), (23, 1128))
        self.assertEqual(self.report["tasks"], {"item": 13, "checkmark": 23})
        self.assertEqual(self.report["rewards"], {"wt_daily_v1": 16, "wt_expedition_v1": 11,
                                                  "wt_boss_v2": 4, "wt_curio_v1": 3})
        with self.assertRaisesRegex(ValueError, "inventory"):
            book.install(root)

    def test_reject_modified_base_before_writing(self):
        root = self.stage()
        chapters = root / book.BOOK / "chapters"
        path = chapters / "l03.snbt"
        chapter = read_json(path)
        chapter["quests"][0]["rewards"] = []
        v05.dump(path, chapter)
        with self.assertRaisesRegex(ValueError, "drift"):
            book.install(root)
        self.assertFalse((chapters / "a07.snbt").exists())
        self.assertEqual(read_json(chapters / "l02.snbt"), self.base["l02"])

    def test_complete_geometry(self):
        for name, stats in self.report["geometry"].items():
            with self.subTest(chapter=name):
                self.assertFalse(any(stats["details"].values()))
                self.assertFalse(stats["long_diagonals"])
                self.assertFalse(stats["bg_coverage"]["outside"])
                self.assertLessEqual(stats["max_edge_len"], 3.6)

    def test_reject_invalid_ids_dependencies_layout_and_copy(self):
        for field, value in [
                ("id", self.base["wintertown_orders"]["id"]), ("id", "8000000000000000"),
                ("dependencies", ["1111111111111111"]), ("icon", "contact:mailbox"),
                ("subtitle", "按 R 键"), ("description", ["括号（English）"]), ("x", -10)]:
            with self.subTest(field=field, value=value):
                data = deepcopy(self.overlay)
                data["a07"]["quests"][0][field] = value
                with self.assertRaises(ValueError):
                    book.validate(self.base, self.other, data, self.items)

    def test_reject_mismatched_trophy_and_reward(self):
        for field in ("tasks", "rewards"):
            with self.subTest(field=field):
                data = deepcopy(self.overlay)
                row = data["a07"]["quests"][3][field][0]
                if field == "tasks":
                    row["item"] = "blue_skies:summoner"
                else:
                    row["item"]["tag"]["type"] = "unknown"
                with self.assertRaises(ValueError):
                    book.validate(self.base, self.other, data, self.items)


if __name__ == "__main__":
    unittest.main()
