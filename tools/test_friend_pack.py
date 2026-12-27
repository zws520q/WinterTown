"""Offline checks for the friends overlay using synthetic JARs and temporary instances."""
import copy
import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from pack import read_json
import friend_pack as pack
import resident_pack


def make_mod(cache, mod_id="oelib", version="0.2.4.1", deps=None, *, optional=None,
             filename="test.jar", include_lang=True, include_toml=True, lang_data=None,
             lang_bytes=None, mods_toml=None, recipe=None):
    cache.mkdir(parents=True, exist_ok=True)
    if deps is None:
        deps = {"forge": "[47,)", "minecraft": "[1.20.1,)"}
    if mods_toml is None:
        lines = [
            'modLoader = "javafml"',
            'loaderVersion = "[47,)"',
            'license = "MIT"',
            "[[mods]]",
            f'modId = "{mod_id}"',
            f'version = "{version}"',
        ]
        for dep_id, version_range in [*deps.items(), *(optional or {}).items()]:
            lines += [
                f"[[dependencies.{mod_id}]]",
                f'modId = "{dep_id}"',
                "mandatory = " + ("true" if dep_id in deps else "false"),
                f'versionRange = "{version_range}"',
            ]
        mods_toml = "\n".join(lines) + "\n"
    jar = cache / filename
    with zipfile.ZipFile(jar, "w") as archive:
        if recipe is not None:
            archive.writestr(pack.ENVELOPE, json.dumps(recipe))
        if include_toml:
            archive.writestr("META-INF/mods.toml", mods_toml)
        if include_lang:
            if lang_bytes is None:
                data = lang_data if lang_data is not None else {"item.test": "测试"}
                lang_bytes = json.dumps(data, ensure_ascii=False).encode("utf8")
            archive.writestr(f"assets/{mod_id}/lang/zh_cn.json", lang_bytes)
    raw = jar.read_bytes()
    return {
        "id": mod_id,
        "number": version,
        "filename": filename,
        "sha1": hashlib.sha1(raw).hexdigest(),
        "sha512": hashlib.sha512(raw).hexdigest(),
        "fileSize": len(raw),
        "requires": dict(deps),
    }


class Friends(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_lock_and_base_requirements(self):
        lock = read_json(pack.LOCK)
        mods = pack.check(lock)
        self.assertEqual([m["id"] for m in mods], ["contact", "hardcorerevival"])
        for field, value in [("id", "contactquests"), ("number", "0"), ("sides", ["client"]),
                             ("sha1", "0" * 40), ("sha512", ""), ("filename", "../bad.jar"),
                             ("requires", {}), ("source", "other"), ("download", "other")]:
            bad = copy.deepcopy(lock)
            bad["mods"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                pack.check(bad)
        with self.assertRaises(ValueError):
            pack.check(dict(lock, mods=mods + [mods[0]]))
        with patch.object(pack.v06, "inventory", return_value={}), self.assertRaises(ValueError):
            pack.check()

    def test_config_and_recipe(self):
        copy = self.root / "copy"
        shutil.copytree(pack.OVERRIDES, copy)
        self.assertEqual(len(pack.overrides(copy)), 3)
        for relative, data in [(pack.RESCUE, "rescueActionTicks = 40\nticksUntilDeath = 2400"),
                               (pack.RESCUE, "rescueActionTicks = 140\nticksUntilDeath = 140"),
                               (pack.PACK / "pack.mcmeta", '{"pack":{"pack_format":10}}'),
                               (pack.PACK / pack.ENVELOPE, json.dumps(pack.ENVELOPE_RECIPE))]:
            path = copy / relative
            path.write_text(data, encoding="utf8")
            with self.subTest(file=relative), self.assertRaises(ValueError):
                pack.overrides(copy)
            shutil.copyfile(pack.OVERRIDES / relative, path)

    def test_contact_source_recipe(self):
        base = pack.ENVELOPE_RECIPE
        for recipe in (None, dict(base, pattern=["xxx"]), dict(base, result={"item": "contact:letter"})):
            mod = make_mod(self.root, "contact", recipe=recipe)
            with self.subTest(recipe=recipe), self.assertRaises(ValueError):
                pack.verify(self.root, [mod])

    def test_stage_only_selected_files_and_reject_missing_mod(self):
        cache = self.root / "cache"
        mods = self.root / "mods"
        mods.mkdir()
        records = [make_mod(cache, m["id"], m["number"], m["requires"], filename=m["filename"],
                            recipe=pack.ENVELOPE_RECIPE if m["id"] == "contact" else None)
                   for m in pack.check()]
        (cache / "contactquests.jar").write_bytes(b"excluded")
        wh = cache / "wh.jar"
        wh.write_bytes(b"verified separately")
        original = resident_pack.REPLACE | resident_pack.PROVIDERS | {"keep.jar"}
        for name in original:
            (mods / name).write_bytes(b"keep")
        rows = dict.fromkeys(original, (hashlib.sha512(b"keep").hexdigest(), 4))
        releases = resident_pack.order_releases.check()
        for record in releases:
            (cache / record["filename"]).write_bytes(b"locked")

        def build(libs, jars, dest, *, client_srg):
            names = {p.name for p in jars}
            self.assertTrue(resident_pack.PROVIDERS <= names)
            self.assertTrue(names.isdisjoint(resident_pack.REPLACE))
            dest.write_bytes(b"bridge")

        out = self.root / "out"
        with (patch.object(resident_pack, "check", return_value={"filename": wh.name}),
              patch.object(resident_pack, "verify_wh"),
              patch.object(resident_pack.v06, "inventory", return_value=rows),
              patch.object(resident_pack.v05, "verify_folder"),
              patch.object(resident_pack.order_releases, "verify"),
              patch.object(resident_pack.order_bridge, "build", side_effect=build) as compile_bridge,
              patch.object(pack, "check", return_value=records)):
            resident_pack.stage("server", mods, wh, out)
            expected = ({m["filename"] for m in records + releases}
                        | {wh.name, resident_pack.order_bridge.JAR} | (original - resident_pack.REPLACE))
            self.assertEqual({f.relative_to(out) for f in out.rglob("*") if f.is_file()},
                             {Path("mods") / name for name in expected} | set(pack.overrides())
                             | set(resident_pack.resident_orders.files()))
            self.assertEqual({f.name for f in mods.iterdir()}, original)
            self.assertTrue(all(f.read_bytes() == b"keep" for f in mods.iterdir()))
            with self.assertRaisesRegex(ValueError, "Missing JAR"):
                resident_pack.stage("client", mods, wh, self.root / "invalid", cache=mods)
            compile_bridge.side_effect = ValueError("No javac")
            with self.assertRaisesRegex(ValueError, "No javac"):
                resident_pack.stage("client", mods, wh, self.root / "invalid")
            self.assertFalse((self.root / "invalid").exists())


class Verify(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.count = 0

    def make(self, **kwargs):
        self.count += 1
        folder = self.base / str(self.count)
        return folder, make_mod(folder, **kwargs)

    def test_accepts_valid_jar_and_ignores_optional_dependency(self):
        folder, mod = self.make(optional={"ftbquests": "[2001.2.1,)"})
        report = pack.verify(folder, [mod])
        self.assertEqual(list(report), [mod["filename"]])
        self.assertEqual(report[mod["filename"]]["id"], mod["id"])
        self.assertEqual(report[mod["filename"]]["zh_cn"], 1)

    def test_rejects_size_hashes_and_missing_files(self):
        folder, mod = self.make()
        for bad, message in ((dict(mod, fileSize=mod["fileSize"] + 1), "Wrong size"),
                             (dict(mod, sha512="0" * 128), "Hash mismatch"),
                             (dict(mod, sha1="0" * 40), "Hash mismatch")):
            with self.subTest(message=message, bad=bad), \
                    self.assertRaisesRegex(ValueError, message):
                pack.verify(folder, [bad])
        with self.assertRaises(ValueError):
            pack.verify(folder, [dict(mod, filename="missing.jar")])
        with self.assertRaises(ValueError):
            pack.verify(folder, [dict(mod, filename="../test.jar")])
        with self.assertRaises(ValueError):
            pack.verify(self.base / "missing", [mod])
        with self.assertRaises(ValueError):
            pack.verify(folder, [])
        data = (folder / mod["filename"]).read_bytes()
        (folder / mod["filename"]).write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        with self.assertRaisesRegex(ValueError, "Hash mismatch"):
            pack.verify(folder, [mod])

    def test_rejects_wrong_mod_identity_and_loader(self):
        folder, mod = self.make()
        for bad in (dict(mod, id="other"), dict(mod, number="9.9.9")):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                pack.verify(folder, [bad])
        bad_toml = ('modLoader = "lowcodefml"\nlicense = "MIT"\n[[mods]]\n'
                    'modId = "oelib"\nversion = "0.2.4.1"\n')
        folder, mod = self.make(mods_toml=bad_toml)
        with self.assertRaises(ValueError):
            pack.verify(folder, [mod])
        extra_toml = ('modLoader = "javafml"\nlicense = "MIT"\n'
                      '[[mods]]\nmodId = "oelib"\nversion = "0.2.4.1"\n'
                      '[[mods]]\nmodId = "extra"\nversion = "1"\n')
        folder, mod = self.make(mods_toml=extra_toml)
        with self.assertRaises(ValueError):
            pack.verify(folder, [mod])

    def test_rejects_mandatory_dependency_drift(self):
        folder, mod = self.make()
        with self.assertRaises(ValueError):
            pack.verify(folder, [dict(mod, requires={"forge": "[47,)"})])

    def test_requires_mods_toml_and_nonempty_zh_cn(self):
        cases = (
            {"include_toml": False},
            {"include_lang": False},
            {"lang_bytes": b"{bad"},
            {"lang_data": {}},
            {"lang_data": {"item.test": "  "}},
            {"lang_data": {"item.test": 3}},
        )
        for kwargs in cases:
            folder, mod = self.make(**kwargs)
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                pack.verify(folder, [mod])


if __name__ == "__main__":
    unittest.main()
