"""Read-only checks for the WinterTown chapter art and synthetic PNG proofs."""
import json
import re
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

DOC = Path(__file__).resolve().parent
PACK = DOC.parents[2] / "client/resourcepacks/WinterTown-Quests-Art"
ASSETS = PACK / "assets"
THEME = ASSETS / "ftbquests/ftb_quests_theme.txt"
TAG = "wintertown_quest_art"
CODES = "g00 b00 a01 a02 a03 a04 l01 l02 l03 l04 l05 c01 c02 a05 a06 l00 c03 c04".split()
BASE = np.array([26, 36, 49])
FX = PACK.with_name("WinterTown-Boss-FX")
EVENTS = ("warn", "guard_break", "boss_slain", "player_death", "chest_gather")


def read_json(path):
    def unique(pairs):
        obj = dict(pairs)
        assert len(obj) == len(pairs), f"Duplicate key in {path}"
        return obj

    def invalid(value):
        raise ValueError(f"{path}: invalid JSON value {value}")

    return json.loads(path.read_text("utf-8"), object_pairs_hook=unique, parse_constant=invalid)


def check_sound(path):
    info = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=format_name,duration:stream=codec_name,channels,sample_rate",
        "-of", "json", str(path),
    ])
    media = json.loads(info)
    assert media["format"]["format_name"] == "ogg"
    assert media["streams"] == [dict(codec_name="vorbis", channels=1, sample_rate="44100")]
    size = path.stat().st_size
    duration = float(media["format"]["duration"])
    assert 0 < size <= 80000 and 0 < duration <= 2.5, path
    decode = subprocess.run([
        "ffmpeg", "-nostdin", "-hide_banner", "-xerror", "-i", str(path),
        "-af", "ebur128=peak=true:framelog=verbose", "-f", "f32le", "-",
    ], capture_output=True, check=True)
    pcm = np.frombuffer(decode.stdout, dtype="<f4")
    # Short Vorbis clips can retain a final half-block after the declared granule.
    tolerance = 1024 if duration < 1 else 441
    assert abs(len(pcm) - round(duration * 44100)) <= tolerance and np.isfinite(pcm).all(), path
    report = decode.stderr.decode(errors="replace").rsplit("Summary:", 1)[-1]
    loudness = float(re.search(r"I:\s+([-\d.]+) LUFS", report)[1])
    peak = float(re.search(r"Peak:\s+([-\d.]+) dBFS", report)[1])
    assert -23 <= loudness <= -19 and peak < -1, path
    print(f"fx.{path.stem} {size} B {duration:.2f} s {loudness:.1f} LUFS {peak:.1f} dBTP")


def check_fx():
    assets = FX / "assets/wintertown"
    font = read_json(assets / "font/fx.json")
    sounds = read_json(assets / "sounds.json")
    credits = (FX / "CREDITS.md").read_text("utf-8")
    assert len(font["providers"]) == len(list(FX.rglob("*.png"))) == 4
    assert len(sounds) == len(list(FX.rglob("*.ogg"))) >= 5
    assert set("fx." + name for name in EVENTS) <= sounds.keys()
    glyphs = set()
    for code, (name, provider) in enumerate(zip(EVENTS, font["providers"]), 0xE001):
        assert provider == dict(type="bitmap", file=f"wintertown:font/{name}.png",
                                height=18, ascent=18, chars=[chr(code)]), name
        path = assets / "textures/font" / f"{name}.png"
        assert path.name in credits and f"U+{code:04X}" in credits
        with Image.open(path) as im:
            assert im.format == "PNG" and im.mode == "RGBA"
            pixels = np.asarray(im)
            alpha = pixels[:, :, 3]
            if name == "boss_slain":
                assert im.size == (1228, 311) and set(np.unique(alpha)) == {0, 255}, path
                assert (pixels[:, :, :3][alpha == 255] == (244, 244, 237)).all(), path
                repo = FX.parents[2]
                jar_assets = repo / "combatfx/resources/assets/wintertown_combatfx"
                assert path.read_bytes() == (jar_assets / "textures/gui/victory.png").read_bytes()
                with Image.open(jar_assets / "textures/gui/victory_fog.png") as fog:
                    assert fog.mode == "RGBA" and fog.size == (1920, 1080)
                    fog_alpha = np.asarray(fog)[:, :, 3]
                    assert not fog_alpha[[0, -1]].any() and fog_alpha.max() == 154
                    assert np.array_equal(fog_alpha[:, 0], fog_alpha[:, -1]) and fog_alpha[:, 0].max() == 92
                license_name = "ZhiMangXing-OFL.txt"
                license_text = (FX / license_name).read_bytes()
                assert license_text == (jar_assets / license_name).read_bytes()
                assert b"SIL OPEN FONT LICENSE Version 1.1" in license_text
            else:
                assert im.size == (240 if code == 0xE002 else 128, 128), path
                assert not alpha[[0, -1]].any() and not alpha[:, [0, -1]].any()
            assert (alpha == 255).sum() > 1000, path
            glyphs.add(im.tobytes())
            print(f"U+{code:04X} {path.name} {im.width}x{im.height} {path.stat().st_size} B")
    assert len(glyphs) == 4
    for name in (event.removeprefix("fx.") for event in sounds):
        path = assets / "sounds/fx" / f"{name}.ogg"
        assert path.name in credits
        event = sounds[f"fx.{name}"]
        if "subtitle" in event:
            # The 0.3 short cues use peak and duration limits instead of integrated LUFS.
            # Their per-cue thresholds and all original hashes are checked by test_v06_vfx.
            assert set(event) == {"subtitle", "sounds"}
            assert event["sounds"] == [f"wintertown:fx/{name}"]
            assert event["subtitle"].startswith("subtitles.wintertown.")
            assert path.is_file()
        else:
            assert event == {"sounds": [f"wintertown:fx/{name}"]}
            check_sound(path)
    for scene in ("dark", "light"):
        with Image.open(DOC / "previews" / f"fx_{scene}.png") as im:
            assert im.size == (1280, 720) and im.mode == "RGB"
            im.load()


def luminance_offset(rgb):
    c = np.asarray(rgb) / 255
    linear = np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)
    return linear @ [.2126, .7152, .0722] + .05


def routes(code, width):
    """Sample geometry only. Draw both line colors across the entire mask."""
    image = Image.new("L", (1024, 576))
    draw = ImageDraw.Draw(image)
    step = 1024 / width * 7 / 6

    def connect(*points):
        pixels = [(round(512 + x * step), round(288 + y * step)) for x, y in points]
        for start, end in zip(pixels, pixels[1:]):
            draw.line([start, end], 255, 6)

    if code == "b00":
        for x in (-6, -3, 0, 3):
            connect((x, -2), (x, 0))
        for x in (-6, -3):
            connect((x, 0), (x, 2))
        for x in (2, 3, 4):
            connect((3, 0), (x, 2), (3, 4))
    elif code == "l00":
        for point in [(-3, -3.2), (3, -3.2), (-5, 0), (5, 0), (-4, 2.2), (0, 2.2),
                      (4, 2.2), (-2.2, 4), (2.2, 4), (-2, -.85), (2, -.85), (0, -2)]:
            connect((0, 0), point)
    elif code.startswith("c"):
        for y in (-2, 0, 2):
            connect(*[(x, y) for x in range(-6, 7, 2)])
    else:
        for y in (-1.7, 1.7):
            connect((-6, 0), (-3, 0), (-1.5, y), (1.5, y), (3, 0), (6, 0))
    return np.asarray(image) > 0


def check(code, entry, credits):
    assert entry["tags"] == [TAG]
    layer, = entry["images"]
    name = layer["image"].removeprefix("wintertown:textures/quests/bg/")
    assert name.startswith(f"bg_{code}_") and Path(name).name == name
    assert name in credits and layer["image"] == "wintertown:textures/quests/bg/" + name
    path = ASSETS / "wintertown/textures/quests/bg" / name
    assert path.stat().st_size <= 500000
    width = 24 if code == "b00" else 22
    assert layer == dict(x=0, y=0, width=width, height=width*9/16, rotation=0,
                         image=layer["image"], alpha=125, order=-10)
    with Image.open(path) as im:
        assert im.format == "PNG" and im.mode == "RGBA" and im.size == (1024, 576)
        pixels = np.asarray(im)
    alpha = pixels[:, :, 3]
    assert not alpha[[0, -1]].any() and not alpha[:, [0, -1]].any()
    assert alpha.max() == 255 and np.any((alpha > 0) & (alpha < 255))
    opacity = alpha[:, :, None].astype(float) * layer["alpha"] / 255**2

    def blend(color):
        return np.rint(color * (1 - opacity) + pixels[:, :, :3] * opacity)

    background = blend(BASE)
    light = luminance_offset(background)
    mask = routes(code, width)
    done = blend([149, 247, 188])
    todo = blend([232, 204, 178])
    control = blend(np.rint((np.array([204, 163, 163]) * 180 + BASE * 75) / 255))
    with Image.open(DOC / "previews" / f"{code}.png") as preview:
        assert preview.size == (1024, 576) and preview.mode == "RGB"
        proof = np.asarray(preview)
        for rgb in (done, todo):
            assert np.count_nonzero(mask & np.all(proof == rgb, axis=2)) > 100
        assert np.mean(np.all(proof == background, axis=2)) > .85
        for color in ([255]*3, [146, 255, 168]):
            assert np.all(proof == color, axis=2).any()
    text = [luminance_offset(c)/light.max() for c in ([255]*3, [146, 255, 168])]
    lines = [(luminance_offset(c)/light)[mask].min() for c in (done, todo, control)]
    assert text[0] >= 6.66 and min(text[1:] + lines[:2]) >= 4.5, code
    print(code, path.stat().st_size, *(f"{n:.2f}" for n in text + lines))


def main():
    if not __debug__:
        raise RuntimeError("Run without -O to enable validation")
    for pack in (PACK, FX):
        assert read_json(pack / "pack.mcmeta")["pack"]["pack_format"] == 15
        for path in pack.rglob("*.json"):
            read_json(path)
    check_fx()
    assert THEME.read_text("utf-8").splitlines() == [
        f"[#{TAG}]",
        "dependency_line_completed_color: #95F7BC",
        "dependency_line_uncompleted_color: #E8CCB2",
    ]
    assert len(list((ASSETS / "wintertown/textures/quests/bg").glob("*.png"))) == len(CODES)
    with Image.open(ASSETS / "wintertown/textures/quests/c03_signposts.png") as signs:
        assert signs.mode == "RGBA" and signs.size == (1024, 576)
        assert signs.getchannel("A").getextrema() == (0, 255)
    entries = read_json(DOC / "images.json")
    assert set(entries) == set(CODES)
    credits = (PACK / "CREDITS.md").read_text("utf-8")
    print("code bytes white check completed uncompleted default_uncompleted")
    for code in CODES:
        check(code, entries[code], credits)


if __name__ == "__main__":
    main()
