"""Regression checks for the reviewed WinterTown 0.7.5 release content."""
import hashlib
from pathlib import Path
import stat
import struct
import tempfile
import unittest
import zipfile

from v070_release import ROOT, read
import v07_quests
from v075_release import ART, FX, MENU, SERVER_SHELL, archive_server, stage_server_launcher
from v06_sound import COMBAT_CUES


class ReleaseContent(unittest.TestCase):
    def test_server_zip_launcher_has_lf_and_unix_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/"checkout.sh"
            source.write_bytes(b"#!/bin/sh\r\nset -eu\rprintf 'ready'\r\n")
            stage = root/"server"
            stage.mkdir()
            stage_server_launcher(source, stage/SERVER_SHELL)
            destination = root/"server.zip"
            archive_server(stage, destination)
            with zipfile.ZipFile(destination) as package:
                payload = package.read(SERVER_SHELL)
                self.assertNotIn(b"\r", payload)
                self.assertEqual(payload, b"#!/bin/sh\nset -eu\nprintf 'ready'\n")
                entry = package.getinfo(SERVER_SHELL)
                self.assertEqual(entry.create_system, 3)
                self.assertEqual(stat.S_IMODE(entry.external_attr >> 16), 0o755)

    def test_server_zip_rejects_carriage_return(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            stage = root/"server"
            stage.mkdir()
            (stage/SERVER_SHELL).write_bytes(b"#!/bin/sh\nset -eu\r\n")
            with self.assertRaisesRegex(ValueError, "must use LF in the ZIP"):
                archive_server(stage, root/"server.zip")

    def test_story_manifest(self):
        path = ROOT/"combatfx/resources/assets/wintertown_combatfx/story/cinematic_subtitles.json"
        self.assertFalse(path.read_bytes().startswith(b"\xef\xbb\xbf"))
        story = read(path)
        groups = [(story[k],name,n) for k,name,n in (("dimensions","trigger_dimension",9),
            ("boss_encounters","entity_id",21),("moments","trigger_event",6))]
        ids, triggers = set(), set()
        for rows,key,count in groups:
            self.assertEqual(len(rows),count)
            for row in rows:
                with self.subTest(row=row["id"]):
                    self.assertNotIn(row["id"],ids)
                    self.assertNotIn(row[key],triggers)
                    ids.add(row["id"])
                    triggers.add(row[key])
                    for field in ("title","subtitle"):
                        self.assertRegex(row[field],r"^[\u3400-\u9fff\u3001\u3002\uff0c\uff01\uff1f\uff1b\uff1a]+$")
        self.assertEqual(len(ids),36)

    def test_reviewed_pngs_and_controls(self):
        menu = ROOT/"v07/client"/MENU
        anchors = ((1920,1080,2),(880,176,6),(400,40,6),(400,40,6))
        for name,(w,h,color_type) in zip(ART,anchors,strict=True):
            data = (menu/"assets"/name).read_bytes()
            self.assertEqual(data[:8],b"\x89PNG\r\n\x1a\n")
            self.assertEqual(struct.unpack(">II",data[16:24]),(w,h))
            self.assertEqual(data[25],color_type)
        layout = (menu/"customization/wintertown_title.txt").read_text("utf8")
        self.assertEqual(layout.count("width = 192"),5)
        self.assertEqual(layout.count("is_hidden = true"),3)
        self.assertTrue(all("/assets/"+asset in layout for asset in ART))
        self.assertTrue(all(name in layout for name in ("title_screen","minecraft_splash_widget",
                                                       "mc_titlescreen_realms_button")))

    def test_legacy_cues_and_quest_counts(self):
        sounds=ROOT/"client"/FX/"assets/wintertown"/"sounds/fx"
        old=read(ROOT/"tools/v070_audio_baseline.json")
        self.assertEqual(len(old),25)
        for name, digest in old.items():
            self.assertEqual(hashlib.sha256((sounds/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(len(COMBAT_CUES),12)
        _, _, _, report = v07_quests.load()
        self.assertEqual((report["chapters"],report["quests"]), (23,1122))


if __name__ == "__main__":
    unittest.main()
