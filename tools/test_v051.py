"""Offline mutation and round-trip checks. No game instance required."""
import copy
import gzip
import hashlib
import io
from pathlib import Path
import struct
import tempfile
import tomllib
import unittest

import alpha
import quest_policy as policy
import v051
import v051_book
import v051_gate
import v051_schematics as bp
from pack import read_json


def decode(data):
    """Independent reader for our Structure NBT subset."""
    stream = io.BytesIO(data)

    def number(fmt):
        return struct.unpack(fmt, stream.read(struct.calcsize(fmt)))[0]

    def string():
        return stream.read(number(">H")).decode("ascii")

    def read(kind):
        if kind == 6:
            return number(">d")
        if kind == 3:
            return number(">i")
        if kind == 8:
            return string()
        if kind == 9:
            subtype = number("B")
            return [read(subtype) for _ in range(number(">i"))]
        if kind != 10:
            raise ValueError(kind)
        result = {}
        while child := number("B"):
            key = string()
            result[key] = read(child)
        return result

    if number("B") != 10 or string():
        raise ValueError("Structure must start with an unnamed compound")
    root = read(10)
    if stream.read():
        raise ValueError("Trailing data")
    return root


class Release(unittest.TestCase):
    def test_lock(self):
        client, server = map(v051.inventory, ("client", "server"))
        self.assertEqual((len(client), len(server)), (109, 101))
        for m in read_json(v051.LOCK)["mods"]:
            key = m["filename"]
            self.assertEqual(client[key], server[key])
            self.assertEqual(server[key][0], read_json(bp.STATES)["server_jars"][key])

    def test_reject_lock_drift(self):
        for field, bad in (("number", "9"), ("sides", ["client"]), ("sha512", "bad"),
                           ("filename", "../mod.jar"), ("id", "bad")):
            lock = read_json(v051.LOCK)
            lock["mods"][0][field] = bad
            with self.assertRaises(ValueError):
                v051.inventory("client", lock)

    def test_carrot(self):
        config = tomllib.loads((v051.BASE / v051.CONFIG).read_text("utf8"))
        m = config["milestones"]
        self.assertEqual(m["milestones"], [6, 12, 20, 30, 42, 56, 72, 90, 110, 135])
        self.assertEqual((m["baseHearts"], m["heartsPerMilestone"]), (10, 1))
        self.assertEqual(2 * (m["baseHearts"] + len(m["milestones"]) * m["heartsPerMilestone"]), 40)
        f = config["filtering"]
        self.assertEqual((f["whitelist"], f["minimumFoodValue"]), ([], 2))
        self.assertTrue({"minecraft:rotten_flesh", "aquaculture:tuna", "minecraft:cod",
                         "mynethersdelight:slices_of_bread"} <= set(f["blacklist"]))
        self.assertNotIn("herbalbrews:green_tea", f["blacklist"])
        self.assertEqual(config["miscellaneous"], dict(resetOnDeath=False, limitProgressionToSurvival=True))

    def test_history(self):
        self.assertEqual(v051_book.check(), 1080)
        self.assertEqual(len(v051_book.history(alpha.BOOK)), 2329)

    def test_l02_copy_scope(self):
        for token in ["schematics/wintertown_starter/", "schematics/", ".nbt",
                      *(layout.name for layout in bp.layouts())]:
            policy.copy_check("预置蓝图 " + token + "。", "l02")
            for other in alpha.CHAPTERS - {"l02"}:
                with self.assertRaises(ValueError):
                    policy.copy_check(token, other)
            with self.assertRaises(ValueError):
                policy.copy_check("（" + token + "）", "l02")
        for text in ("蓝图 wt_07_bad.nbt", "wt_01_bad.nbt", "wt_01_bad.nbt.exe", "foo.nbt", "schematics/../",
                     "wt_01_NAME.nbt", "schematics/ English", "wt_01_a.nbt（Ignis）"):
            with self.assertRaises(ValueError, msg=text):
                policy.copy_check(text, "l02")

    def test_collection_grants(self):
        for name in ("c03", "c04"):
            quests = read_json(alpha.BOOK / f"chapters/{name}.snbt")["quests"]
            grants = [q for q in quests if "rewards" in q]
            self.assertEqual(len(grants), 4)
            for q in grants:
                reward, = q["rewards"]
                self.assertEqual((reward["item"], reward["count"]), ("minecraft:flower_pot", 1))
                for bad in ({"team_reward": True}, {"auto": "enabled"}, {"count": 2},
                            {"item": "cataclysm:infernal_forge"}):
                    with self.assertRaises(ValueError):
                        policy.check_quest(name, q | {"rewards": [reward | bad]}, id)

    def test_ftb_log(self):
        line = "[Server thread/INFO] [FTB Quests/]: Loaded 4 chapter groups, 18 chapters, 1042 quests, 0 reward tables"
        self.assertEqual(v051_gate.quest_log(line)["snbt_errors"], 0)
        for invalid in (line.replace("1042", "614"), line.replace("18 chapters", "16 chapters"),
                        line.replace("FTB Quests", "Other"), line + "\nSNBTParseException",
                        line + "\n[Server thread/ERROR] [FTB Quests/]: Failed to load l02.snbt"):
            with self.assertRaises(ValueError):
                v051_gate.quest_log(invalid)

    def test_authored_grants(self):
        ch = read_json(alpha.BOOK / "chapters/l02.snbt")
        grants = {q["id"]: {r["item"]: r["count"] for r in q["rewards"]}
                  for q in ch["quests"] if "rewards" in q}
        self.assertEqual(grants, policy.LIFE["l02"])
        self.assertEqual(sum(map(len, grants.values())), 18)
        for q in ch["quests"]:
            if "rewards" in q:
                clone = copy.deepcopy(q)
                clone["tasks"][0]["consume_items"] = True
                with self.assertRaises(ValueError):
                    policy.check_quest("l02", clone, id, life=True)

    def test_changed_parent(self):
        with tempfile.TemporaryDirectory() as tmp:
            import shutil
            import json
            book = Path(tmp) / "book"
            shutil.copytree(alpha.BOOK, book)
            path = book / "chapters/l02.snbt"
            ch = read_json(path)
            a, b = ch["quests"][:2]
            a["tasks"], b["tasks"] = b["tasks"], a["tasks"]
            path.write_text(json.dumps(ch), "utf8")
            with self.assertRaises(ValueError):
                v051_book.history(book)

    def test_life(self):
        self.assertEqual(policy.LIFE["l00"], {})
        self.assertEqual(len(policy.LIFE["l02"]), 8)
        for key, allowed in policy.LIFE["l02"].items():
            quest = dict(id=key, title="机械", subtitle="", description=["传动"],
                         tasks=[dict(type="item", consume_items=False, item="create:shaft")],
                         rewards=[dict(id=f"600000000000000{i}", type="item", item=item,
                                       count=n, team_reward=False, auto="disabled")
                                  for i, (item, n) in enumerate(allowed.items())])
            seen = []
            policy.check_quest("l02", quest, seen.append, life=True)
            self.assertEqual(len(seen), len(allowed))
            for name, life in (("l00", True), ("l02", False), ("l01", True)):
                with self.assertRaises(ValueError):
                    policy.check_quest(name, quest, seen.append, life=life)
            for field, bad in (("count", 99), ("count", True), ("auto", "enabled"),
                               ("team_reward", True), ("item", "create:steam_engine"),
                               ("item", "minecraft:netherite_sword")):
                clone = copy.deepcopy(quest)
                clone["rewards"][0][field] = bad
                with self.assertRaises(ValueError):
                    policy.check_quest("l02", clone, seen.append, life=True)
            quest["rewards"][1] = quest["rewards"][0]
            with self.assertRaises(ValueError):
                policy.check_quest("l02", quest, seen.append, life=True)

    def test_whitelist_mutation(self):
        bad = copy.deepcopy(policy.LIFE)
        next(iter(bad["l02"].values()))["create:precision_mechanism"] = 1
        with self.assertRaises(ValueError):
            policy.check_life(bad)

    def test_structures(self):
        report = bp.check()
        self.assertEqual(len(report), 6)
        states = read_json(bp.STATES)["blocks"]
        for name, row in report.items():
            raw = (bp.SRC / name).read_bytes()
            self.assertEqual(hashlib.sha512(raw).hexdigest(), row["sha512"])
            nbt = decode(gzip.decompress(raw))
            self.assertEqual(nbt["DataVersion"], 3465)
            self.assertEqual(nbt["entities"], [])
            self.assertEqual(len(nbt["palette"]), row["valid"])
            for entry in nbt["palette"]:
                self.assertIn(entry.get("Properties", {}), states[entry["Name"]]["states"])
            positions = set()
            for block in nbt["blocks"]:
                self.assertEqual(set(block), {"state", "pos"})
                self.assertIn(block["state"], range(len(nbt["palette"])))
                self.assertEqual(len(block["pos"]), 3)
                self.assertTrue(all(0 <= n < m for n, m in zip(block["pos"], nbt["size"])))
                positions.add(tuple(block["pos"]))
            self.assertEqual(len(positions), len(nbt["blocks"]))

    def test_bad_property(self):
        layout = bp.layouts()[0]
        ref = read_json(bp.STATES)["blocks"]
        for props in ({"axis": "w"}, {"unknown": "yes"}):
            layout.cells[(3, 3, 1)] = ("create:large_water_wheel", props)
            with self.assertRaises(ValueError):
                bp.structure(layout, ref)

    def test_stage_preserves_files(self):
        with tempfile.TemporaryDirectory() as folder:
            client = Path(folder).resolve()
            dest = client / bp.REL
            dest.mkdir(parents=True)
            own = dest.parent / "house.nbt"
            own.write_bytes(b"player")
            conflict = dest / bp.layouts()[-1].name
            conflict.write_bytes(b"mine")
            with self.assertRaises(ValueError):
                bp.stage(client)
            self.assertEqual(list(dest.iterdir()), [conflict])
            conflict.rename(dest / "mine.nbt")
            bp.stage(client)
            bp.stage(client)
            self.assertEqual(own.read_bytes(), b"player")
            self.assertEqual((dest / "mine.nbt").read_bytes(), b"mine")


if __name__ == "__main__":
    unittest.main()
