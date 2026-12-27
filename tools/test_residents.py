"""Offline checks for the optional residents. No game files or network needed."""
import copy
import gzip
import hashlib
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import uuid
import zipfile

from pack import read_json
import resident_pack as pack
import resident_world as world
from test_v051 import decode
from v06_arch_blueprints import SRC

ACTORS = read_json(world.ROSTER)
ORIGINS = [(-32, 220, 64), (0, 220, 64), (32, 220, 64)]


class Residents(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.out = self.base / "new"

    def test_both_sides(self):
        mod = pack.check()
        self.assertEqual(mod["sides"], ["client", "server"])
        for side, count in pack.TOTAL.items():
            self.assertEqual(len(pack.v06.inventory(side)), count)
        self.assertEqual(mod["source"].split("/")[-1], mod["release"])

    def test_wrong_locks(self):
        for key, value in [("id", "other"), ("sha512", "bad"), ("sha1", ""), ("sides", ["client"]),
                           ("sha1", "0" * 40), ("sha512", "0" * 128), ("source", "wrong"),
                           ("mods_toml", {"sha512": "0" * 128, "ignored_line": 80}),
                           ("requires", {}), ("download", "file:wrong"), ("optional", {})]:
            lock = copy.deepcopy(read_json(pack.LOCK))
            lock["mods"][0][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                pack.check(lock)

    def test_only_verified_comment_is_skipped(self):
        raw = b"\n" * 79 + b"# bad \xd0\n[ok]\nvalue=3\n"
        meta = {"sha512": hashlib.sha512(raw).hexdigest(), "ignored_line": 80}
        self.assertEqual(pack.manifest(raw, meta), {"ok": {"value": 3}})
        with self.assertRaises(ValueError):
            pack.manifest(raw + b"\n", meta)
        for bad in [raw.replace(b"# ", b"xx"), raw + b"# \xd0\n"]:
            with self.assertRaises(ValueError):
                pack.manifest(bad, dict(meta, sha512=hashlib.sha512(bad).hexdigest()))

    def test_reject_incomplete_base_or_overwrite(self):
        mods = self.base / "mods"
        mods.mkdir()
        jar = self.base / "test.jar"
        jar.write_bytes(b"not a mod")
        for out in [mods / "subdir", self.out]:
            with self.assertRaises(ValueError):
                pack.stage("server", mods, jar, out)
            self.assertFalse(out.exists())
        self.out.mkdir()
        keep = self.out / "keep"
        keep.write_text("original")
        with self.assertRaises(ValueError):
            pack.stage("client", mods, jar, self.out)
        self.assertEqual(keep.read_text(), "original")

    def test_bad_jar_no_output(self):
        mods = self.base / "mods"
        mods.mkdir()
        jar = self.base / "test.jar"
        jar.write_bytes(b"not a mod")
        mod = pack.check()
        with patch.object(pack, "check", return_value=mod), patch.object(pack.v06, "inventory", return_value={}):
            with self.assertRaisesRegex(ValueError, "Wrong size"):
                pack.stage("client", mods, jar, self.out)
        self.assertFalse(self.out.exists())

    def test_stage_only_copies_verified_jar(self):
        # Synthetic file. The real baseline verification is covered in test_v05.
        mods = self.base / "mods"
        mods.mkdir()
        (mods / "original.jar").write_bytes(b"original")
        rows = {"original.jar": ("dummy", 8)}
        jar = self.base / "addon.jar"
        raw = b"\n" * 79 + b"# \xd0\n" + b"""
modLoader = "javafml"
license = "All Rights Reserved"
[[mods]]
modId = "wh_npcs"
version = "1.0.3"
[[dependencies.wh_npcs]]
modId = "minecraft"
mandatory = true
versionRange = "[1.20.1]"
[[dependencies.wh_npcs]]
modId = "forge"
mandatory = true
versionRange = "[47.3.19,)"
[[dependencies.wh_npcs]]
modId = "ftbquests"
mandatory = false
versionRange = "[2001.2.1,)"
"""
        with zipfile.ZipFile(jar, "w") as z:
            z.writestr("META-INF/mods.toml", raw)
        data = jar.read_bytes()
        mod = dict(pack.check(), fileSize=len(data), sha1=hashlib.sha1(data).hexdigest(),
                   sha512=hashlib.sha512(data).hexdigest(),
                   mods_toml={"sha512": hashlib.sha512(raw).hexdigest(), "ignored_line": 80})
        with (patch.object(pack, "check", return_value=mod),
              patch.object(pack.v06, "inventory", return_value=rows),
              patch.object(pack.v05, "verify_folder") as verify):
            result = pack.stage("server", mods, jar, self.out, wh_only=True)
            verify.assert_called_once_with("server", mods, rows=rows)
            jar.write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
            with self.assertRaisesRegex(ValueError, "Hash mismatch"):
                pack.stage("client", mods, jar, self.base / "corrupt")
            self.assertFalse((self.base / "corrupt").exists())
        self.assertEqual(result, self.out / "mods" / mod["filename"])
        self.assertEqual(result.read_bytes(), data)
        self.assertEqual([p for p in self.out.rglob("*") if p.is_file()], [result])
        self.assertEqual({p.name: p.read_bytes() for p in mods.iterdir()}, {"original.jar": b"original"})

    def test_route_on_actual_blueprints(self):
        self.assertEqual(set(ACTORS), set(world.ROLES))
        times = set()
        for role, row in ACTORS.items():
            data = decode(gzip.decompress((SRC / (row["building"] + ".nbt")).read_bytes()))
            blocks = {tuple(item["pos"]): data["palette"][item["state"]]["Name"]
                      for item in data["blocks"]}
            *anchor, expected = row["landmark"]
            self.assertEqual(blocks[tuple(anchor)], "minecraft:" + expected)
            self.assertEqual(len(row["route"]), 3)
            minutes = []
            for when, _, x, y, z in row["route"]:
                minutes.append(world.minutes(when))
                self.assertEqual(blocks[x, y - 1, z], "minecraft:" + world.FLOOR[role])
                self.assertNotIn((x, y, z), blocks)
                self.assertNotIn((x, y + 1, z), blocks)
            self.assertEqual(minutes, sorted(minutes))
            times.update(minutes)
        self.assertEqual(len(times), 9)

    def test_profile_coordinates_and_guards(self):
        world.generate(self.out, ORIGINS, [0] * 3)
        self.assertFalse(list(self.out.rglob("*.nbt")))
        profiles = [read_json(p) for p in (self.out / "wh_npcs/profiles").glob("*.json")]
        self.assertEqual(len(profiles), 3)
        place, = self.out.rglob("place.mcfunction")
        self.assertFalse(list(self.out.rglob("tick.json")) + list(self.out.rglob("load.json")))
        lines = place.read_text("utf8").splitlines()
        self.assertEqual(len(lines), 6)
        for role, origin, line, hint in zip(world.ROLES, ORIGINS, lines[::2], lines[1::2], strict=True):
            actor = ACTORS[role]
            self.assertIn("run tellraw @s", hint)
            self.assertIn(actor["title"], hint)
            profile, = [p for p in profiles if p["name"] == actor["name"]]
            self.assertTrue(profile["schedule_enabled"])
            self.assertFalse(profile["schedule_global"])
            self.assertEqual(profile["schedule_walk"], 24)
            self.assertIn("unless data storage wintertown_residents:placed {" + role + ":1b}", line)
            self.assertIn("unless entity @e[type=wh_npcs:companion,tag=wt_resident_" + role, line)
            self.assertIn("store success storage wintertown_residents:placed " + role, line)
            values = struct.unpack(">iiii", uuid.UUID(profile["id"]).bytes)
            self.assertIn("ProfileId:[I;" + ",".join(map(str, values)) + "]", line)
            self.assertEqual(line.count("if loaded "), 4)
            for (_, _, x, y, z), point in zip(actor["route"], profile["schedule"], strict=True):
                px, py, pz = (i + j for i, j in zip(origin, (x, y, z)))
                self.assertEqual([point[k] for k in "xyz"], [px, py, pz])
                self.assertEqual((point["radius"], point["no_path"]), (1, "wait"))
                self.assertIn(f"if block {px} {py} {pz} minecraft:air", line)

    def test_rotation_about_structure_origin(self):
        for turns in range(4):
            angles = [(turns + i) % 4 * 90 for i in range(3)]
            out = self.out / str(turns)
            world.generate(out, ORIGINS, angles)
            lines = next(out.rglob("place.mcfunction")).read_text("utf8").splitlines()[::2]
            profiles = [read_json(p) for p in (out / "wh_npcs/profiles").glob("*.json")]
            for role, origin, angle, line in zip(world.ROLES, ORIGINS, angles, lines, strict=True):
                def position(x, y, z):
                    dx, dz = [(x, z), (-z, x), (-x, -z), (z, -x)][angle // 90]
                    return origin[0] + dx, origin[1] + y, origin[2] + dz

                actor = ACTORS[role]
                profile, = [p for p in profiles if p["name"] == actor["name"]]
                a, b, c, block = actor["landmark"]
                px, py, pz = position(a, b, c)
                self.assertIn(f"if block {px} {py} {pz} minecraft:{block}", line)
                stops = [position(*row[2:]) for row in actor["route"]]
                self.assertEqual([tuple(p[k] for k in "xyz") for p in profile["schedule"]], stops)
                x, y, z = stops[0]
                yaw = angle + (-90 if role == "smith" else 90)
                self.assertIn(f"byte 1 run summon wh_npcs:companion {x + .5} {y} {z + .5}", line)
                self.assertIn(f"OriginPos:[I;{x},{y},{z}],OriginYaw:{yaw}f", line)
                self.assertIn(f"PlaceX:{x + .5}d,PlaceY:{y}d,PlaceZ:{z + .5}d,PlaceYaw:{yaw}f", line)
                self.assertIn(f"Rotation:[{yaw}f,0f]", line)
                self.assertIn('HandItems:[{id:"minecraft:' + actor["hand"] + '"', line)
                self.assertIn("display:{color:" + str(int(actor["apron"], 16)), line)

    def test_opt_in_templates_match_06(self):
        world.generate(self.out, ORIGINS, [0] * 3, templates=True)
        files = {p.stem: p.read_bytes() for p in self.out.rglob("*.nbt")}
        self.assertEqual(set(files), set(world.ROLES))
        for role, data in files.items():
            self.assertEqual(data, (SRC / (ACTORS[role]["building"] + ".nbt")).read_bytes())

    def test_explicit_order_callbacks(self):
        world.generate(self.out, ORIGINS, [0] * 3)
        folder = next(self.out.rglob("place.mcfunction")).parent / "orders"
        files = {p.stem: p.read_text("utf8").splitlines() for p in folder.glob("*.mcfunction")}
        self.assertEqual(set(files), {"bread", "soup", "lamps", "depart"})
        for event, keys in (("bread", ["meals"]), ("soup", ["soup"]), ("lamps", ["lamps"])):
            self.assertEqual(files[event], ["execute if entity @s[type=minecraft:player] "
                                            "run whc flags set @s wt_snow_" + key for key in keys])
        self.assertEqual(files["depart"], ["whc var world set wt_snow_train departed"])

    def test_invalid_and_existing_destinations(self):
        for origins, angles in [(ORIGINS, [15, 0, 0]), ([(1, 319, 1)] * 3, [0] * 3),
                                ([(1, 20, 1), (4, 20, 4), (8, 20, 8)], [0] * 3)]:
            with self.assertRaises(ValueError):
                world.generate(self.out, origins, angles)
            self.assertFalse(self.out.exists())
        world.generate(self.out, ORIGINS, [0] * 3)
        with self.assertRaises(FileExistsError):
            world.generate(self.out, ORIGINS, [0] * 3)

    def test_entry_tree_and_order_boundary(self):
        world.generate(self.out, ORIGINS, [0] * 3)
        root = self.out / "wh_npcs"
        graphs = {p.stem: read_json(p) for p in (root / "dialogues").glob("*.json")}
        self.assertEqual(len(graphs), 18)
        for role, actor in ACTORS.items():
            entries, _ = world.dialogue(role, actor)
            ids = [e["dialogue"] for e in entries]
            self.assertEqual(ids, [f"wt_{role}_{k}" for k in ("thanks", "departed", "helped", "return", "greeting")])
            self.assertEqual(entries[0]["conditions"], entries[1]["conditions"] + entries[2]["conditions"])
            self.assertEqual(entries[1]["conditions"][0]["scope"], "world")
            self.assertEqual(entries[2]["conditions"][0]["flag"], "wt_snow_" + actor["contribution"])
            self.assertEqual(entries[3]["conditions"][0]["flag"], "wt_met_" + role)
            self.assertEqual(entries[4]["conditions"], [])
            for key in ids:
                graph = graphs[key]
                self.assertEqual(graph["id"], key)
                self.assertIn(graph["start"], graph["nodes"])
                hello = graph["nodes"][graph["start"]]
                self.assertTrue(hello["pages"][0])
                team, personal = hello["choices"]
                self.assertEqual(team["next"], "")
                actions = team["actions"]
                self.assertEqual(actions[-1], {"type": "goto_dialogue", "dialogue": f"wt_{role}_order"})
                for action in actions[:-1]:
                    self.assertEqual(action["type"], "set_flag")
                    self.assertIn(action["flag"], ["wt_met_" + role, "wt_snow_note"])
                self.assertEqual(personal["actions"], [{"type": "set_flag", "flag": "wt_met_" + role,
                                                        "value": True}])
                self.assertEqual(graph["nodes"][personal["next"]],
                                 {"pages": ["{wintertown_daily:" + role + "}"], "choices": []})
            self.assertEqual(graphs[f"wt_{role}_order"]["start"], "note")
            self.assertFalse(graphs[f"wt_{role}_order"]["nodes"]["note"]["choices"])


if __name__ == "__main__":
    unittest.main()
