"""Portable tests for order_releases; synthetic JARs live only in temp dirs."""
import json
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import mock

import order_releases


def _mods_toml(mod, placeholder=""):
    lines = [
        f'modLoader = "{mod["loader"]}"',
        'loaderVersion = "[1,)"',
        f'license = "{mod["license"]}"',
        placeholder and f'description = "{placeholder}"',
        "[[mods]]",
        f'modId = "{mod["id"]}"',
        f'version = "{mod["number"]}"',
        f'displayName = "{mod["id"]}"',
    ]
    for key, deps in (("requires", True), ("optional", False)):
        for dep_id, version_range in mod[key].items():
            lines += [
                f'[[dependencies."{mod["id"]}"]]',
                f'modId = "{dep_id}"',
                f"mandatory = {'true' if deps else 'false'}",
                f'versionRange = "{version_range}"',
            ]
    return "\n".join(lines) + "\n"


def _write_jar(cache, mod, placeholder=""):
    with zipfile.ZipFile(cache / mod["filename"], "w") as archive:
        archive.writestr("META-INF/mods.toml", _mods_toml(mod, placeholder))


class OrderReleasesTests(unittest.TestCase):
    def setUp(self):
        self.lock = json.loads(order_releases.LOCK.read_text("utf8"))

    def test_check_pins_four_mods_and_default_path(self):
        mods = order_releases.check(self.lock)
        self.assertEqual([m["id"] for m in mods],
                         ["contactquests", "oelib", "ftbquests", "ftblibrary"])
        self.assertEqual(order_releases.check(), mods)

    def test_check_rejects_lock_drift(self):
        for mutate in (
            lambda lock: lock["dependencies"].update(forge="47.4.31"),
            lambda lock: lock["mods"].pop(),
            lambda lock: lock["mods"][0].update(sha512="0" * 128),
            lambda lock: lock["mods"][1]["requires"].update(oelib="[0.3.0,)"),
            lambda lock: lock["mods"][2]["optional"].update(extra="[1,)"),
        ):
            lock = json.loads(json.dumps(self.lock))
            mutate(lock)
            with self.subTest(lock=lock), self.assertRaises(ValueError):
                order_releases.check(lock)

    def test_verify_reads_metadata_and_reports(self):
        mod = self.lock["mods"][0]
        with TemporaryDirectory() as tmp, mock.patch.object(
                order_releases, "verify_file") as checked:
            _write_jar(Path(tmp), mod)
            report = order_releases.verify(tmp, [mod])
            self.assertEqual(report[mod["filename"]]["id"], mod["id"])
            self.assertEqual(checked.call_count, 2)

    def test_verify_rejects_hash_and_bad_zip(self):
        mod = self.lock["mods"][1]
        with TemporaryDirectory() as tmp:
            (Path(tmp) / mod["filename"]).write_bytes(b"not the locked jar")
            with self.assertRaises(ValueError):
                order_releases.verify(tmp, [mod])
        with TemporaryDirectory() as tmp, mock.patch.object(
                order_releases, "verify_file"):
            (Path(tmp) / mod["filename"]).write_bytes(b"not a zip")
            with self.assertRaises(ValueError):
                order_releases.verify(tmp, [mod])

    def test_verify_rejects_metadata_drift(self):
        mod = self.lock["mods"][0]
        cases = (
            ("placeholder", {"placeholder": "${file.jarVersion}"}),
            ("mandatory", {"mod": {**mod, "requires": {**mod["requires"],
                                                       "oelib": "[0.3.1,)"}}}),
            ("optional", {"mod": {**mod, "optional": {**mod["optional"],
                                                      "jade": "[1,)"}}}),
            ("license", {"mod": {**mod, "license": "MIT"}}),
        )
        for name, case in cases:
            case_mod = case.get("mod", mod)
            with self.subTest(name), TemporaryDirectory() as tmp, mock.patch.object(
                    order_releases, "verify_file"):
                _write_jar(Path(tmp), mod, case.get("placeholder", ""))
                with self.assertRaises(ValueError):
                    order_releases.verify(tmp, [case_mod])


if __name__ == "__main__":
    unittest.main()
