"""Portable checks for the CombatFX staging contract."""
import json
from pathlib import Path
import re
import tempfile
import tomllib
import unittest
from unittest.mock import patch

import combatfx


class CombatFxPack(unittest.TestCase):
    def test_optional_runtime_dependencies(self):
        meta = tomllib.loads((combatfx.SOURCE / "resources/META-INF/mods.toml").read_text("utf8"))
        self.assertEqual("wintertown_combatfx", meta["mods"][0]["modId"])
        deps = {row["modId"]: row["mandatory"] for row in meta["dependencies"]["wintertown_combatfx"]}
        self.assertEqual({"minecraft": True, "forge": True,
                          "hardcorerevival": False, "twilightforest": False}, deps)

    def test_lock(self):
        lock = json.loads(combatfx.LOCK.read_text("utf8"))
        self.assertEqual(combatfx.JAR, lock["name"])
        self.assertRegex(lock["sha512"], re.compile(r"^[0-9a-f]{128}$"))
        self.assertGreater(lock["size"], 0)

    def test_stage_rejects_wrong_bytes_and_does_not_replace(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            jar = root / combatfx.JAR
            jar.write_bytes(b"known")
            stage = root / "trial"
            (stage / "mods").mkdir(parents=True)
            lock = root / "lock.json"
            lock.write_text(json.dumps({"name": jar.name, "sha512": combatfx.digest(jar)}), "utf8")
            with patch.object(combatfx, "LOCK", lock):
                target = combatfx.install(jar, stage)
                self.assertEqual(b"known", target.read_bytes())
                self.assertEqual(target, combatfx.install(jar, stage))
                target.write_bytes(b"foreign")
                with self.assertRaisesRegex(ValueError, "existing"):
                    combatfx.install(jar, stage)
                self.assertEqual(b"foreign", target.read_bytes())
                with self.assertRaisesRegex(ValueError, "isolated"):
                    combatfx.install(jar, root / ".minecraft" / "versions")
                previous = stage / "mods" / "wintertown-combatfx-1.20.1-0.1.0.jar"
                previous.write_bytes(b"previous")
                with self.assertRaisesRegex(ValueError, "already staged"):
                    combatfx.install(jar, stage)
                self.assertEqual(b"previous", previous.read_bytes())
                jar.write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "checksum"):
                    combatfx.install(jar, stage)


if __name__ == "__main__":
    unittest.main()
