"""Check the WinterTown 0.7.6 FancyMenu layout and its local resources."""

from hashlib import sha256
from pathlib import Path
import re
import unittest

from PIL import Image


CLIENT = Path(__file__).resolve().parents[1] / "v07/client"
MENU = CLIENT / "config/fancymenu"
SHOW = MENU / "slideshows/wintertown_title_v2"
ART = MENU / "assets/title-v2"
SCENES = (
    "4fa92a5438d742431c47e11ec2c7f6e22f3cb88e921bf57a20d071a77de7ce42",
    "67e08fb1cf88d4564fd9ae63a6dab6a2f407efd8a789e54e1571c547ce398439",
    "04231bd8d64edb9a3bbfd289dbe5bcb2ccc7d86a4586fc163da5b3f7ec8f74b9",
    "fe4236eeec71bbc734e95edf480d486db6656e92dfcfc8229fd0fe974cfded1e",
)


def blocks(data):
    return [(kind, dict(line.strip().split(" = ", 1) for line in body.splitlines()))
            for kind, body in re.findall(r"(?ms)^([a-z_-]+) \{\n(.*?)^\}", data)]


class TitleLayout(unittest.TestCase):
    def setUp(self):
        self.layout = (MENU / "customization/wintertown_title.txt").read_text("utf8")
        self.blocks = blocks(self.layout)

    def test_slideshow_assets_and_fade(self):
        self.assertTrue(self.layout.startswith("type = fancymenu_layout\n"))
        backgrounds = [item for kind, item in self.blocks if kind == "menu_background"]
        self.assertEqual(len(backgrounds), 1)
        self.assertEqual(backgrounds[0]["background_type"], "slideshow")
        self.assertEqual(backgrounds[0]["slideshow_name"], SHOW.name)
        self.assertIn(("customization", {"action": "backgroundoptions", "keepaspectratio": "true"}), self.blocks)
        settings = (SHOW / "properties.txt").read_text("utf8")
        self.assertTrue(settings.startswith("type = slideshow\n"))
        self.assertEqual(blocks(settings), [("slideshow-meta", {
            "name": SHOW.name, "duration": "10.8", "fadespeed": "2.78", "randomize": "false",
        })])
        images = sorted((SHOW / "images").iterdir())
        self.assertEqual([image.name for image in images], [f"scene_{n}.png" for n in range(1, 5)])
        for path, digest in zip(images, SCENES, strict=True):
            with self.subTest(asset=path.name), Image.open(path) as image:
                self.assertEqual((image.format, image.mode, image.size), ("PNG", "RGBA", (1920, 1080)))
                self.assertEqual(sha256(path.read_bytes()).hexdigest(), digest)
        options = (MENU / "options.txt").read_text("utf8")
        self.assertIn(f"S:preload_resources = '[slideshow]{SHOW.name}';", options)

    def test_scrim_has_no_step_and_has_a_constant_tint(self):
        with Image.open(SHOW / "overlay.png") as image:
            self.assertEqual((image.mode, image.size), ("RGBA", (1920, 1080)))
            self.assertEqual(image.convert("RGB").getextrema(), ((8, 8), (15, 15), (22, 22)))
            alpha = image.getchannel("A")
            for x in range(image.width):
                t = max(0, min(1, (x - 270) / 536))
                self.assertEqual(alpha.crop((x, 0, x + 1, image.height)).getextrema(),
                                 (round(199 * (1 - t*t*(3 - 2*t))),) * 2)

    def test_textured_controls_and_local_resources(self):
        widgets = dict((item["instance_identifier"], item) for kind, item in self.blocks if kind == "vanilla_button")
        custom = [item for kind, item in self.blocks if kind == "element" and item["element_type"] == "custom_button"]
        expected = ("singleplayer", "multiplayer", "options", "mods", "quit", "language", "accessibility", "realms")
        self.assertEqual([item["instance_identifier"] for item in reversed(custom)],
                         [f"wintertown_{name}_button" for name in expected])
        for item, name in zip(reversed(custom), expected, strict=True):
            widget = "titlescreen_mods_button" if name == "mods" else f"mc_titlescreen_{name}_button"
            with self.subTest(button=name):
                self.assertEqual(item["buttonaction"], "mimicbutton")
                self.assertEqual(item["value"], f"title_screen:{widget}")
                self.assertEqual(widgets[widget]["is_hidden"], "true")
                self.assertEqual(item["nine_slice_custom_background"], "false")
                assets = [item[key] for key in ("backgroundnormal", "backgroundhovered", "background_texture_inactive")]
                self.assertEqual(len(set(assets)), 3)
                for source in assets:
                    with Image.open(CLIENT / source.removeprefix("[source:local]")) as image:
                        self.assertEqual(image.mode, "RGBA")
                        self.assertEqual(image.getchannel("A").getextrema(), (0, 255))

        for resource in set(re.findall(r"\[source:local\](\S+)", self.layout)):
            with self.subTest(resource=resource):
                self.assertTrue((CLIENT / resource).is_file())
        with Image.open(ART / "logo.png") as logo:
            self.assertEqual((logo.format, logo.mode, logo.size), ("PNG", "RGBA", (660, 265)))

    def test_font_license_and_provenance_are_distributed(self):
        license_text = (ART / "GNU-Unifont-OFL-1.1.txt").read_text("utf8")
        for text in ("SIL OPEN FONT LICENSE Version 1.1", "PREAMBLE", "DEFINITIONS",
                     "PERMISSION & CONDITIONS", "TERMINATION", "DISCLAIMER", "OTHER DEALINGS IN THE FONT SOFTWARE."):
            self.assertIn(text, license_text)
        self.assertIn("GNU Unifont", (ART / "SOURCES.md").read_text("utf8"))
        self.assertFalse(list(ART.glob("*.otf")))


if __name__ == "__main__":
    unittest.main()
