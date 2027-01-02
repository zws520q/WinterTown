"""Regression checks for the reviewed WinterTown 0.7.5 release content."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import stat
import tempfile
import unittest
import zipfile

from PIL import Image

from v070_release import ROOT, read, validate_keys
import v07_quests
from v075_release import (CLIENT, FRIENDS, FX, MENU, NAME, SERVER_SHELL, SHADER_LOCK, TITLE_BUTTONS, TITLE_LAYOUT,
                          TITLE_BUTTON_TEXTURES, archive_server, shader_bindings,
                          stage_server_launcher, stage_shader_settings, zip_packs)
from v06_sound import COMBAT_CUES


class ReleaseContent(unittest.TestCase):
    def test_shader_settings_keep_wintertown_keys_and_move_unmodified_collisions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config").mkdir()
            shutil.copyfile(CLIENT / "config/forgematica.json", root / "config/forgematica.json")
            stage_shader_settings(CLIENT / "options.txt", root)
            validate_keys(root, shader_bindings())
            options = dict(line.split(":", 1) for line in (root / "options.txt").read_text("utf-8").splitlines())
            for binding, expected in {
                "reload": "key.keyboard.unknown",
                "toggleShaders": "key.keyboard.f7",
                "shaderPackSelection": "key.keyboard.f9",
            }.items():
                self.assertEqual(options["key_iris.keybind." + binding], expected)
                if binding != "reload":
                    self.assertEqual(list(options.values()).count(expected), 1)
            self.assertIn("shaderPack=ComplementaryUnbound_r5.10.1.zip",
                          (root / "config/oculus.properties").read_text("utf-8").splitlines())
            self.assertEqual({path.name for path in (root / "shaderpacks").iterdir()},
                             {"ComplementaryUnbound_r5.10.1.zip.txt", "photon_v1.4.zip.txt"})
            for pin in read(FRIENDS / SHADER_LOCK)["files"]:
                self.assertEqual(pin["side"], "client")
                self.assertFalse(pin["embed"])
                self.assertFalse((root / pin["directory"] / pin["filename"]).exists())

    def test_portable_archive_omits_external_files_even_after_local_install(self):
        with tempfile.TemporaryDirectory() as directory:
            lab = Path(directory)
            stage = lab / "staging"
            friends = stage / "friends"
            server = stage / "server"
            server.mkdir(parents=True)
            (server / SERVER_SHELL).write_bytes(b"#!/bin/sh\n")
            mods = friends / NAME / "mods"
            mods.mkdir(parents=True)
            for number in range(142):
                (mods / f"bundled-{number}.jar").touch()
            fancy = {"filename": "fancymenu-test.jar", "directory": "mods"}
            (friends / "CLIENT_MODS.lock.json").write_text(json.dumps({"external": fancy}), "utf-8")
            shutil.copyfile(FRIENDS / SHADER_LOCK, friends / SHADER_LOCK)
            third_party = set()
            for pin in [fancy, *read(friends / SHADER_LOCK)["files"]]:
                relative = Path(NAME) / pin["directory"] / pin["filename"]
                (friends / relative.parent).mkdir(exist_ok=True)
                for suffix in ("", ".download"):
                    member = relative.as_posix() + suffix
                    (friends / member).touch()
                    third_party.add(member)
            zip_packs(lab)
            with zipfile.ZipFile(stage / f"{NAME}-client-pcl2.zip") as package:
                self.assertTrue(third_party.isdisjoint(package.namelist()))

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
        self.assertNotIn("dimensions", story)
        groups = [(story[k],name,n) for k,name,n in (
            ("boss_encounters","entity_id",21),("moments","trigger_event",5))]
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
        self.assertEqual(len(ids),26)
        self.assertNotIn("combatfx:first_perfect_dodge", triggers)

    def test_reviewed_pngs_and_controls(self):
        menu = ROOT / "v07/client" / MENU
        assets = menu / "assets"
        for name, size in {
            "wintertown_bg.png": (1920, 1080), "left_scrim.png": (1920, 1080),
            "wintertown_logo.png": (900, 280), "v4/version.png": (180, 24),
            **dict.fromkeys(("btn_normal.png", "btn_hover.png", *TITLE_BUTTON_TEXTURES), (420, 48)),
        }.items():
            with self.subTest(asset=name), Image.open(assets / name) as image:
                self.assertEqual((image.format, image.size), ("PNG", size))
                self.assertEqual(image.mode, "RGB" if name == "wintertown_bg.png" else "RGBA")
        with Image.open(assets / "left_scrim.png") as scrim:
            self.assertIsNone(scrim.getchannel("A").crop((884, 0, 1920, 1080)).getbbox())
        with Image.open(assets / "snow_overlay.gif") as snow:
            self.assertEqual((snow.size, snow.n_frames, snow.info["loop"]), ((960, 540), 36, 0))
            self.assertIn("transparency", snow.info)
            for frame in range(snow.n_frames):
                snow.seek(frame)
                self.assertEqual(snow.info["duration"], 80)
        for state in ("normal", "hover"):
            with Image.open(assets / f"btn_{state}.png") as raw:
                for button in TITLE_BUTTONS:
                    with Image.open(assets / f"v4/{button}_{state}.png") as labeled:
                        self.assertEqual(labeled.crop((0, 0, 42, 48)).tobytes(),
                                         raw.crop((0, 0, 42, 48)).tobytes())
                        self.assertNotEqual(labeled.tobytes(), raw.tobytes())

        layout = TITLE_LAYOUT.read_text("utf8")
        self.assertTrue(layout.startswith("type = fancymenu_layout\n"))
        blocks = [(kind, dict(line.strip().split(" = ", 1) for line in body.splitlines()))
                  for kind, body in re.findall(r"(?ms)^([a-z_-]+) \{\n(.*?)^\}", layout)]
        backgrounds = [props for kind, props in blocks if kind == "menu_background"]
        self.assertEqual(len(backgrounds), 1)
        self.assertEqual(backgrounds[0]["background_type"], "image")
        self.assertTrue(backgrounds[0]["image_path"].endswith("/assets/wintertown_bg.png"))
        self.assertIn(("customization", {"action": "backgroundoptions", "keepaspectratio": "true"}), blocks)
        self.assertIn(("customization", {"action": "setscale", "scale": "2"}), blocks)
        self.assertIn(("customization", {"action": "autoscale", "basewidth": "1920", "baseheight": "1080"}), blocks)
        images = [props for kind, props in blocks if kind == "element" and props.get("element_type") == "image"]
        self.assertEqual([item["source"].split("/")[-1] for item in images],
                         ["snow_overlay.gif", "left_scrim.png", "wintertown_logo.png", "version.png"])
        for image in images[:2]:
            self.assertEqual((image["stretch_x"], image["stretch_y"]), ("true", "true"))
        self.assertEqual(tuple(images[2][key] for key in ("x", "y", "width", "height")),
                         ("56", "65", "450", "140"))
        widgets = {props["instance_identifier"]: props for kind, props in blocks
                   if kind == "vanilla_button" or props.get("element_type") == "custom_button"}
        hidden = {"minecraft_logo_widget", "minecraft_splash_widget", "minecraft_realms_notification_icons_widget",
                  "minecraft_branding_widget", "mc_titlescreen_realms_button",
                  "mc_titlescreen_language_button", "mc_titlescreen_accessibility_button", "titlescreen_mods_button",
                  "mc_titlescreen_singleplayer_button", "mc_titlescreen_multiplayer_button",
                  "mc_titlescreen_options_button", "mc_titlescreen_quit_button"}
        self.assertEqual({name for name, props in widgets.items() if props.get("is_hidden") == "true"}, hidden)
        self.assertLess(int(widgets["titlescreen_mods_button"]["x"]), -210)
        targets = ("mc_titlescreen_singleplayer_button", "mc_titlescreen_multiplayer_button",
                   "titlescreen_mods_button", "mc_titlescreen_options_button", "mc_titlescreen_quit_button")
        # FancyMenu prepends its custom widgets to the screen's focus list.
        controls = list(reversed([props for kind, props in blocks if props.get("element_type") == "custom_button"]))
        self.assertEqual([item["instance_identifier"] for item in controls],
                         [f"wintertown_{name}_button" for name in TITLE_BUTTONS])
        for name, item, target, y in zip(TITLE_BUTTONS, controls, targets, (212, 245, 277, 310, 342), strict=True):
            self.assertEqual(item["buttonaction"], "mimicbutton")
            self.assertEqual(item["value"], f"title_screen:{target}")
            self.assertEqual(tuple(item[key] for key in ("anchor_point", "x", "y", "width", "height", "label_scale")),
                             ("top-left", "59", str(y), "210", "24", "0.0"))
            self.assertTrue(item["backgroundnormal"].endswith(f"/assets/v4/{name}_normal.png"))
            self.assertTrue(item["backgroundhovered"].endswith(f"/assets/v4/{name}_hover.png"))

    def test_legacy_cues_and_quest_counts(self):
        sounds=ROOT/"client"/FX/"assets/wintertown"/"sounds/fx"
        old=read(ROOT/"tools/v070_audio_baseline.json")
        self.assertEqual(len(old),25)
        for name, digest in old.items():
            self.assertEqual(hashlib.sha256((sounds/name).read_bytes()).hexdigest(),digest)
        self.assertEqual(len(COMBAT_CUES),11)
        self.assertIn("dodge_wind", COMBAT_CUES)
        self.assertNotIn("crit_crystal", COMBAT_CUES)
        self.assertNotIn("story_dimension", COMBAT_CUES)
        _, _, _, report = v07_quests.load()
        self.assertEqual((report["chapters"],report["quests"]), (23,1128))


if __name__ == "__main__":
    unittest.main()
