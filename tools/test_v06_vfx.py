"""Static contracts for WinterTown FX, with isolated Forge and vanilla checks."""
import hashlib
import json
import os
import operator
import re
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path

import numpy as np

from extract_catalog import registry
from v06_vfx import DATA, NS, BOSSES, PALETTE, GATES, Pack, BUDGET, AETHER
from v06_shield import BOSSES as SHIELD_BOSSES
from v06_sound import ASSETS, BREAK_CUES, COMBAT_CUES, CUES, RATE

LAB = Path.home() / "WinterTownLab/v06-gate"
CLIENT = Path(os.getenv("WT_VFX_CLIENT", LAB / "client"))
MODS = CLIENT / "mods"
LEVEL = LAB / "s7/WinterTownTrial/level.dat"
ADDONS = {"ancient_aether:mutated_aechor_plant", "deep_aether:eots_controller",
          "lost_aether_content:aerwhale_king"}
OLD = DATA / "wintertown_adventure"
NEW = DATA / NS
LEGACY = "warn guard_break boss_slain player_death chest_gather".split()
JARS = {"twilightforest": ("twilightforest-", "TFEntities"),
        "cataclysm": ("L_Enders_Cataclysm-", "ModEntities"),
        "goety": ("goety-", "ModEntityType"),
        "undergarden": ("The_Undergarden-", "UGEntityTypes"),
        "aether": ("aether-1.20.1-", "AetherEntityTypes")}
FUNCTIONS = {p.relative_to(DATA).parts[0] + ":" +
             p.relative_to(DATA).with_suffix("").as_posix().split("/", 2)[2]: p.read_text("utf8")
             for p in DATA.glob("*/functions/**/*.mcfunction")}


def read(path):
    return json.loads(path.read_text("utf8"))


def has_entry(jar, lang, key):
    with zipfile.ZipFile(jar) as z:
        return lang in z.namelist() and key in json.loads(z.read(lang).decode("utf-8-sig"))


def fn(key):
    return FUNCTIONS[NS+":"+key]


def positions(key):
    """Read actual spawn centers, including auxiliary particle commands."""
    return np.array([[float(c.removeprefix("~") or 0) for c in line.split()[-10:-7]]
                     for line in fn(key).splitlines() if line.startswith("particle ")])


def radii(points):
    return np.hypot(points[:, 0], points[:, 2])


def particles(line):
    parts = line.split("particle ")[-1].split()
    name = parts.pop(0).removeprefix("minecraft:")
    n = {"dust_color_transition": 7, "dust": 4}.get(name, 0)
    if n:
        values = list(map(float, parts[:n]))
        scale = values.pop(3)
        if not 0 < scale <= 4 or not all(0 <= v <= 1 for v in values):
            raise ValueError(line)
    x, y, z, dx, dy, dz, speed, count, mode, viewer = parts[n:]
    if sum(c.startswith("^") for c in (x, y, z)) not in (0, 3):
        raise ValueError(line)
    for coord in (x, y, z):
        float(coord.lstrip("~^") or 0)
    if not (all(float(v) >= 0 for v in (dx, dy, dz, speed)) and 0 < int(count) <= 64
            and mode == "normal" and "tag=!wt_quiet" in viewer):
        raise ValueError(line)
    return name, int(count)


class Vfx(unittest.TestCase):
    def test_brigadier(self):
        jar = Path(os.getenv("WT_VFX_SERVER", LEVEL.parents[1] /
                             "libraries/net/minecraft/server/1.20.1/server-1.20.1.jar"))
        self.assertEqual(hashlib.sha256(jar.read_bytes()).hexdigest(),
                         "3af73a9dc5a102e38147946360dd27d4d70bae7055bf91cf2151cd5d121b79e0")
        java = Path(os.getenv("WT_VFX_JAVA", "java"))
        probe = Path(__file__).resolve().parent / "v06/VfxSyntax.java"
        with tempfile.TemporaryDirectory() as tmp, zipfile.ZipFile(jar) as z:
            for item in z.namelist():
                if item.endswith(".jar"):
                    (Path(tmp)/Path(item).name).write_bytes(z.read(item))
            result = subprocess.run([str(java), "-Xmx300m", "-XX:ActiveProcessorCount=2",
                                     "-cp", str(Path(tmp)/"*"), str(probe), str(DATA)],
                                    cwd=tmp, capture_output=True, timeout=120)
            self.assertEqual(result.returncode, 0, (result.stdout+result.stderr)[-2400:])
            self.assertIn(f"Parsed {len(FUNCTIONS)} functions".encode(), result.stdout)

    def test_compiler_and_hooks(self):
        files = Pack().compile()
        self.assertEqual(set(files), {p.relative_to(NEW).as_posix() for p in NEW.rglob("*") if p.is_file()})
        for path, expected in files.items():
            self.assertEqual((NEW/path).read_text("utf8"), expected, path)
        for entry in ("load", "tick"):
            self.assertEqual(read(DATA/f"minecraft/tags/functions/{entry}.json")["values"],
                             ["wintertown_adventure:"+entry, NS+":"+entry])
        self.assertNotRegex(fn("load"), "wt_|@a")
        self.assertIn("unless dimension eternal_starlight:starlight", fn("tick"))
        for file in DATA.glob("*/advancements/**/*.json"):
            target = read(file).get("rewards", {}).get("function")
            if target:
                self.assertIn(target, FUNCTIONS)

    def test_sky_dispatch(self):
        sky = read(NEW / "tags/entity_types/aether_bosses.json")["values"]
        base = {"aether:slider", "aether:sun_spirit", "aether:valkyrie_queen"}
        self.assertCountEqual(sky, base | ADDONS)
        tracked = read(NEW / "tags/entity_types/tracked_bosses.json")["values"]
        self.assertEqual(len(tracked), len(set(tracked)))
        self.assertEqual(tracked.count(AETHER), 1)
        self.assertFalse(set(sky) & set(tracked))
        self.assertIn("type=#wintertown_fx:tracked_bosses", fn("tick"))
        self.assertEqual(sum(k.startswith(NS + ":") and ":break/" not in k
                             and ":draw/break/" not in k for k in FUNCTIONS), 291)
        slay = read(NEW / "advancements/slay/sky.json")
        self.assertEqual(slay["criteria"]["kill"]["conditions"]["entity"], {"type": AETHER})
        self.assertEqual(slay["rewards"]["function"], NS + ":slay/sky")
        kind = re.search(r"type=#wintertown_fx:aether_bosses\] run scoreboard players set @s wf_kind (\d+)",
                         fn("identify"))[1]
        self.assertIn("wf_kind=" + kind + "}", fn("slay/sky"))
        # Both per-tick combat and the player-kill advancement must reach
        # the dispatchers. A generated but unreferenced dispatcher is not enough.
        for chain in ("tick visit watch identify", "watch wake", "watch combat",
                      "combat sample thresholds hit", "slay/sky candidate finish end",
                      "tick cleanup age end"):
            path = chain.split()
            for parent, child in zip(path, path[1:]):
                self.assertRegex(fn(parent), rf"(?m)\bfunction {NS}:{child}$")
        style = list(PALETTE).index("halo") + 1
        for boss in sky:
            with self.subTest(boss=boss):
                routes = [line for line in fn("identify").splitlines() if "wf_style" in line and
                          any(f"type={t}]" in line for t in (boss, AETHER))]
                self.assertEqual(routes, [f"execute if entity @s[type={AETHER}] run "
                                          f"scoreboard players set @s wf_style {style}"])
                for stage in ("wake", "live", "hit", "end"):
                    command = f"execute if score @s wf_style matches {style} run function {NS}:halo/{stage}"
                    self.assertEqual(fn("combat" if stage == "live" else stage).splitlines().count(command), 1)
                    self.assertTrue(fn("halo/" + stage).strip())

    def test_installed_ids(self):
        ids = {namespace+":"+name for namespace, mobs in BOSSES.items() for name in mobs}
        tracked = set(read(NEW/"tags/entity_types/tracked_bosses.json")["values"])
        self.assertIn(AETHER, tracked)
        tracked.remove(AETHER)
        sky = read(NEW/"tags/entity_types/aether_bosses.json")["values"]
        self.assertEqual(len(sky), len(set(sky)))
        tracked.update(sky)
        self.assertTrue(ids <= tracked | {"minecraft:wither_skeleton"})
        self.assertEqual(tracked - ids, set(sky) - ids)
        self.assertEqual(len(ids), 26)
        used = set(re.findall(r"\btype=!?([\w:]+)", "\n".join(FUNCTIONS.values())))
        used = {x if ":" in x else "minecraft:"+x for x in used}
        for path in DATA.glob("*/tags/entity_types/*.json"):
            used.update(v for v in read(path)["values"] if isinstance(v, str) and not v.startswith("#"))
        self.assertEqual(set(read(LAB / "v06_catalog.json")["bosses"]), ADDONS)
        world = (LAB / "s7/world.tsv").read_bytes()
        self.assertEqual(hashlib.sha512(world).hexdigest(),
                         read(DATA.parents[2]/"v06/registry.json")["probe_sha512"]["world.tsv"])
        entities = {row.split("\t")[1] for row in world.decode().splitlines() if row.startswith("entity\t")}
        self.assertFalse(used - entities)
        self.assertFalse(used - registry(LEVEL)["entity_type"])
        for extra in tracked - ids:
            ns, name = extra.split(":")
            self.assertTrue(any(has_entry(jar, f"assets/{ns}/lang/en_us.json", f"entity.{ns}.{name}")
                                for jar in MODS.glob("*.jar")), extra)
        for ns, (prefix, registrar) in JARS.items():
            jar, = MODS.glob(prefix+"*.jar")
            with zipfile.ZipFile(jar) as z:
                path, = [k for k in z.namelist() if k.endswith("/"+registrar+".class")]
                cls = z.read(path)
                lang = json.loads(z.read(f"assets/{ns}/lang/en_us.json").decode("utf-8-sig"))
                for name in BOSSES[ns]:
                    key = name.upper() if ns == "twilightforest" else name
                    self.assertIn(b"\x01\x00"+bytes([len(key)])+key.encode(), cls, key)
                    self.assertIn(f"entity.{ns}.{name}", lang)
                for dim, *_ in GATES.values():
                    if dim.startswith(ns+":"):
                        self.assertIn(f"data/{ns}/dimension/{dim.split(':')[1]}.json", z.namelist())
        with zipfile.ZipFile(next(MODS.glob("EternalStarlight-*.jar"))) as z:
            self.assertIn("data/eternal_starlight/dimension/starlight.json", z.namelist())
            self.assertIn("lit=false", json.loads(z.read(
                "assets/eternal_starlight/blockstates/energy_block.json"))["variants"])
        vanilla = Path(os.getenv("WT_VFX_VANILLA", LAB / "wave2a/client.jar"))
        self.assertEqual(hashlib.sha1(vanilla.read_bytes()).hexdigest(), "0c3ec587af28e5a785c0b4a7b8a30f9a8f78f838")
        with zipfile.ZipFile(vanilla) as z:
            self.assertIn("data/minecraft/loot_tables/entities/wither_skeleton.json", z.namelist())
            for dim in ("the_nether", "the_end"):
                self.assertIn(f"data/minecraft/dimension_type/{dim}.json", z.namelist())
            self.assertIn("assets/minecraft/textures/particle/flash.png", z.namelist())
            sprites = {p.split("/")[-1][:-5] for p in z.namelist() if p.startswith("assets/minecraft/particles/")}
            self.assertFalse({particles(l)[0] for code in FUNCTIONS.values() for l in code.splitlines()
                              if "particle " in l} - sprites)
        legacy = set(read(OLD/"tags/entity_types/legacy_slain.json")["values"])
        self.assertFalse(legacy & ids)
        self.assertFalse(set(read(OLD/"tags/entity_types/ordinary.json")["values"]) - ids - legacy)

    def test_commands_and_call_graph(self):
        sizes = {"scoreboard": (5, 6, 8), "time": (3,), "data": (5, 6, 10), "tp": (5, 7),
                 "effect": (7,), "schedule": (5,), "tag": (4,), "advancement": (5,), "playsound": (10,),
                 "summon": (6,), "loot": (5,), "attribute": (5,), "kill": (2,), "function": (2,)}
        edges = {}
        events = read(ASSETS/"sounds.json")
        for path, body in FUNCTIONS.items():
            edges[path] = []
            for line in body.splitlines():
                if not line or line.startswith("#"):
                    continue
                self.assertFalse(line.startswith("/"), line)
                self.assertEqual(line.count("["), line.count("]"), line)
                self.assertEqual(line.count("{"), line.count("}"), line)
                if line.startswith("execute "):
                    self.assertIn(" run ", line)
                cmd = line.split(" run ")[-1]
                op, *args = cmd.split()
                if op in sizes:
                    self.assertIn(len(args)+1, sizes[op], line)
                elif op not in ("particle", "title", "tellraw", "setblock"):
                    self.fail(line)
                if op == "function":
                    edges[path].append(args[0])
                elif op == "schedule":
                    self.assertIn(args[1], FUNCTIONS)
                    self.assertRegex(args[2], r"^[1-9]\d*t$")
                elif op == "particle":
                    particles(cmd)
                    if path.startswith(NS+":"):
                        self.assertTrue(cmd.endswith("normal @s[tag=!wt_quiet]"))
                elif op == "playsound":
                    self.assertIn(args[0].removeprefix("wintertown:"), events)
                    self.assertIn("tag=!wt_mute", args[2])
                    self.assertTrue(0 < float(args[-2]) <= 2)
                elif op == "title":
                    self.assertIn("tag=!wt_quiet", args[0])
                    if args[1] != "times":
                        json.loads(cmd.split(" ", 3)[3])
        visited = set()

        def visit(name, stack):
            self.assertNotIn(name, stack)
            if name not in visited:
                for child in edges[name]:
                    visit(child, stack | {name})
                visited.add(name)
        for path in edges:
            visit(path, set())
        for bad in ("particle dust 2 0 0 1 ~ ~ ~ 0 0 0 0 1 normal @s[tag=!wt_quiet]",
                    "particle flash ~ ~ ~ 1 0 0 1 normal @s[tag=!wt_quiet]"):
            with self.assertRaises(ValueError):
                particles(bad)

    def test_budgets(self):
        self.assertIn("matches 6..", fn("tick"))
        self.assertIn("distance=..48", fn("tick"))
        self.assertIn("distance=..36", fn("watch"))
        self.assertIn("unless score @s wf_seen = #now wf_time", fn("visit"))
        self.assertEqual(BUDGET, 104)
        code = "\n".join(FUNCTIONS.values())
        for key, body in FUNCTIONS.items():
            if not key.startswith(NS+":"):
                continue
            count = sum(particles(l)[1] for l in body.splitlines() if "particle " in l)
            if not count:
                continue
            if ":draw/" in key:
                self.assertLessEqual(count, 62)
                self.assertTrue(body.startswith(f"scoreboard players remove @s wf_budget {count}\n"))
                refs = [l for l in code.splitlines() if l.endswith("function "+key)]
                self.assertTrue(refs)
                for ref in refs:
                    self.assertIn(f"distance=..48,tag=!wt_quiet,scores={{wf_budget={count}..}}", ref)
            else:
                self.assertIn(":gate/", key)
                self.assertLessEqual(count, 24)
        for gate in GATES:
            step = fn(f"gate/{gate}/step")
            self.assertIn("matches 41 if score #beat wf_time matches 0", step)
            self.assertEqual(particles(next(l for l in step.splitlines() if "particle " in l))[1], 1)
            self.assertEqual([int(k) for k in re.findall(r"matches (\d+)", fn(f"gate/{gate}/animate"))],
                             list(range(0, 41, 4)))
        for gate, clearance in (("halo", 1.35), ("orbit", 2.32)):
            for i in range(11):
                xyz = positions(f"gate/{gate}/f{i}")
                self.assertEqual(len(xyz), 18)
                self.assertGreaterEqual(radii(xyz).min(), clearance)
                self.assertGreater(np.hypot(xyz[:, 0], .5*xyz[:, 2]-.866*(xyz[:, 1]-1.25)).min(), .9)
        for style in PALETTE:
            self.assertEqual(fn(style+"/live").count("#beat wf_time matches 0"), 3)
            base = f"draw/{style}/"
            for i in range(3):
                self.assertEqual(fn(f"draw/{style}/intro{i}").count("dust_color_transition"), 24)
                self.assertLessEqual(fn(f"draw/{style}/orbit{i}").count("particle "), 5)
                intro = positions(base+f"intro{i}")
                self.assertAlmostEqual(radii(intro[:24]).max(), 1.6+.7*i, delta=.001)
                np.testing.assert_allclose(intro[24:28, ::2], -intro[28:, ::2], atol=.001)
                arc = positions(base+f"orbit{i}")
                angles = np.arctan2(arc[:, 2], arc[:, 0])
                self.assertTrue(np.all(np.diff(angles[:3]) > 0) and angles[3] > angles[4])
                wave = radii(positions(base+f"wave{i}"))
                np.testing.assert_allclose(wave[:24], 3.6+2.4*i, atol=.001)
                np.testing.assert_allclose(wave[24:48], 2.7+1.8*i, atol=.001)
            rays = radii(positions(base+"hit")[:36]).reshape(6, 6)
            self.assertTrue((np.diff(rays, axis=1) > .4).all())
            shell = positions(base+"end8")[:56] - [0, 5, 0]
            np.testing.assert_allclose(np.linalg.norm(shell, axis=1), 4.75, atol=.001)
            self.assertEqual(positions(base+"end16")[:, 1].max(), 12)
            self.assertEqual(fn(f"draw/{style}/end8").count("dust_color_transition"), 56)
            for age in (0, 4, 8, 16):
                self.assertIn(f"wf_age matches {age} run", fn(style+"/end"))

    def test_lifetimes_and_phases(self):
        code = "\n".join(v for k, v in FUNCTIONS.items() if k.startswith(NS+":"))
        self.assertNotIn("area_effect_cloud", code)
        self.assertEqual(code.count("summon "), 1)
        self.assertIn("summon minecraft:marker run function wintertown_fx:pin", fn("follow"))
        self.assertIn("tag @s add wf_pin", fn("pin"))
        self.assertIn("tag @s remove wf_pin\ntag @s add wf_burst", fn("finish"))
        self.assertTrue(fn("tick").endswith("function wintertown_fx:cleanup\n"
                                            "function wintertown_fx:break/hud\n"))
        self.assertIn("wf_pin] unless score @s wf_stamp = #now wf_time run kill @s", fn("cleanup"))
        self.assertIn("wf_burst] at @s run function wintertown_fx:age", fn("cleanup"))
        self.assertIn("unless score @s wf_age matches 0..15 run kill @s", fn("age"))
        for retired in ("wf_66", "wf_33", "wf_queue", "wf_wave", "????"):
            self.assertNotIn(retired, code)
        for retired in ("high", "low", "phase", *(style+"/phase" for style in PALETTE)):
            self.assertTrue(fn(retired).startswith("# Retired"))
        legacy = "wintertown_adventure:fx/"
        self.assertNotIn("HurtTime", FUNCTIONS[legacy+"naga/contact"])
        self.assertEqual(FUNCTIONS[legacy+"stun/frame"].strip(), "kill @s")
        self.assertNotIn("ignis/phase", FUNCTIONS[legacy+"ignis/watch"])
        self.assertIn("generic.max_health get 1000", fn("sample"))
        self.assertIn("Health 1000", fn("sample"))
        self.assertIn("if score #loss wf_math >= #line", fn("thresholds"))
        self.assertIn("unless score @s wf_seen = #last wf_time run scoreboard players reset @s wf_prev", fn("watch"))
        toggle = FUNCTIONS["wintertown_adventure:fx/toggle"]
        self.assertIn("wt_mode=1..}] add wt_quiet", toggle)
        self.assertIn("wt_mode=2}] add wt_mute", toggle)

    def test_audio_and_legacy_hashes(self):
        old = sorted(p for p in ASSETS.rglob("*") if p.is_file() and
                     (p.name == "fx.json" or p.stem in LEGACY))
        self.assertEqual(hashlib.sha256(b"".join(p.read_bytes() for p in old)).hexdigest(),
                         "3d7cd107693ebbc94ecab9ea02f528be7fd18b861c0586a15c582af500439aac")
        events = read(ASSETS/"sounds.json")
        expected = {"fx."+s: {"sounds": ["wintertown:fx/"+s]} for s in [*LEGACY, *CUES, *BREAK_CUES]}
        expected.update({"fx."+s: {"subtitle": "subtitles.wintertown."+cue[4],
                                   "sounds": ["wintertown:fx/"+s]} for s, cue in COMBAT_CUES.items()})
        self.assertEqual(events, expected)
        for name in CUES:
            path = ASSETS/f"sounds/fx/{name}.ogg"
            self.assertTrue(10240 <= path.stat().st_size <= 35000)
            self.assertTrue(path.read_bytes().startswith(b"OggS"))
            pcm = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-xerror", "-i", str(path),
                                           "-f", "f32le", "-"])
            samples = np.frombuffer(pcm, "<f4")
            self.assertTrue(len(samples) > 44100 and .05 < abs(samples).max() < 1, name)


    def test_combat_audio(self):
        baseline = read(ASSETS.parents[4] / "tools/v070_audio_baseline.json")
        self.assertEqual(len(baseline), 25)
        files = {p.name: p for p in (ASSETS / "sounds/fx").glob("*.ogg")}
        self.assertEqual(files.keys(), baseline.keys() | {name + ".ogg" for name in COMBAT_CUES})
        for name, digest in baseline.items():
            self.assertEqual(hashlib.sha256(files[name].read_bytes()).hexdigest(), digest, name)
        for name, (duration, _, _, ceiling, _) in COMBAT_CUES.items():
            path = files[name + ".ogg"]
            info = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_name,channels,sample_rate",
                "-of", "json", str(path)]))
            self.assertEqual(info["streams"], [dict(codec_name="vorbis", channels=1, sample_rate=str(RATE))])
            self.assertAlmostEqual(float(info["format"]["duration"]), duration, delta=.005)
            pcm = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-xerror", "-i", str(path),
                                           "-ar", str(4*RATE), "-f", "f32le", "-"])
            peak = 20*np.log10(abs(np.frombuffer(pcm, "<f4")).max())
            self.assertLessEqual(peak, ceiling, name)
            self.assertGreaterEqual(peak, ceiling - 4.5, name)
            self.assertLessEqual(peak, -1.0, name)

    def test_shield_audio(self):
        # Includes all 17 prior cues plus the legacy font and its textures.
        old = sorted(p for p in ASSETS.rglob("*") if p.is_file()
                     and p.parent.name != "lang" and p.name != "sounds.json" and p.stem not in BREAK_CUES and p.stem not in COMBAT_CUES)
        self.assertEqual(len([p for p in old if p.suffix == ".ogg"]), 17)
        self.assertEqual(hashlib.sha256(b"".join(p.read_bytes() for p in old)).hexdigest(),
                         "0f34974735d9f99378903dfb60e0a3ad5fd146f799894508a574f8e524eb07e8")
        rendered = set()
        for name, (duration, *_) in BREAK_CUES.items():
            path = ASSETS / f"sounds/fx/{name}.ogg"
            self.assertTrue(path.read_bytes().startswith(b"OggS"))
            info = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries",
                "format=duration:stream=codec_name,channels,sample_rate", "-of", "json", str(path)]))
            self.assertEqual(info["streams"], [dict(codec_name="vorbis", channels=1, sample_rate=str(RATE))])
            self.assertAlmostEqual(float(info["format"]["duration"]), duration, delta=.01)
            pcm = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-xerror", "-i", str(path),
                                           "-f", "f32le", "-"])
            samples = np.frombuffer(pcm, "<f4")
            self.assertTrue(np.isfinite(samples).all())
            self.assertTrue(.05 < abs(samples).max() < .92, name)
            rendered.add(hashlib.sha256(pcm).hexdigest())
        self.assertEqual(len(rendered), len(BREAK_CUES))

    def test_shield_dispatch(self):
        tick = fn("tick")
        poll = next(l for l in tick.splitlines() if "function wintertown_fx:break/visit" in l)
        self.assertIn("unless dimension eternal_starlight:starlight", poll)
        self.assertIn("tag=!wt_mute,gamemode=!spectator", poll)
        self.assertLess(tick.index("break/visit"), tick.index("run function wintertown_fx:visit"))
        self.assertIn("nbt=!{ShadowClone:0b}", fn("break/visit"))
        self.assertIn("unless score @s wb_tick = #now wf_time", fn("break/visit"))
        self.assertIn("#last wf_time run function wintertown_fx:break/invalidate", fn("break/watch"))
        self.assertIn("reset * wb_tick", fn("load"))
        self.assertIn("unless score @s wb_hp matches 1..", fn("break/watch"))
        self.assertIn("reset @s wb_prev_aux", fn("break/invalidate"))
        self.assertIn("set @s wb_tail 0", fn("break/invalidate"))
        self.assertIn("unless score @s wb_hit = #now wf_time", fn("thresholds"))
        self.assertCountEqual(read(NEW/"tags/entity_types/shield_bosses.json")["values"],
                              [entity for _, entity, _, _ in SHIELD_BOSSES])
        for boss, entity, field, bounds in SHIELD_BOSSES:
            self.assertIn(f"type={entity}] run function wintertown_fx:break/{boss}/sample", fn("break/watch"))
            sample = fn(f"break/{boss}/sample")
            self.assertIn(f"data get entity @s {field} 1", sample)
            self.assertIn(f"if score @s wb_ok matches 1 if score @s wb_now matches {bounds}", sample)
            self.assertIn("if score @s wb_valid matches 0 run function wintertown_fx:break/invalidate", sample)
        self.assertIn("data get entity @s Is_Shield_Break 1", fn("break/ignis/sample"))
        self.assertLess(tick.index("wintertown_fx:cleanup"), tick.index("wintertown_fx:break/hud"))
        self.assertIn("tag=!wt_quiet,scores={wb_notice=1,wb_hud=0}", fn("break/hud"))
        for body in FUNCTIONS.values():
            for line in body.splitlines():
                if " run data " in line and "wb_" in line:
                    self.assertIn(" run data get ", line)

    def test_shield_transitions(self):
        def dispatched(boss, old, now, prev_aux=None, aux=None):
            scores = {"old": old, "now": now, "prev_aux": prev_aux, "aux": aux}
            result = []
            for command in fn(f"break/{boss}/update").splitlines():
                if not command.startswith("execute ") or "run function wintertown_fx:break/" not in command:
                    continue
                conditions, event = command.split(" run function wintertown_fx:break/")
                if event == "lich/tail":
                    continue
                matched = []
                for field, op, value in re.findall(r"if score @s wb_(\w+) (matches|[<>]) ((?:@s wb_\w+)|[\d.]+)",
                                                   conditions):
                    score = scores[field]
                    if op == "matches":
                        low, separator, high = value.partition("..")
                        matched.append(score is not None and int(low) <= score and
                                       (not separator and score == int(low)
                                        or separator and (not high or score <= int(high))))
                    else:
                        other = scores[value.removeprefix("@s wb_")]
                        compare = operator.lt if op == "<" else operator.gt
                        matched.append(score is not None and other is not None and compare(score, other))
                self.assertEqual(len(matched), conditions.count("if score"), command)
                if all(matched):
                    result.append(event)
            return result

        def expect(boss, old, now, event=None, *, previous_flag=None, flag=None):
            self.assertEqual(dispatched(boss, old, now, previous_flag, flag),
                             [f"{boss}/{event}"] if event else [], (boss, old, now, previous_flag, flag))

        for layer in range(6, 1, -1):
            expect("lich", layer, layer-1, "chip")
        for old, now, event in ((1, 0, "final"), (4, 2, "chip"), (2, 0, "final"),
                                (None, 4, None), (2, 6, None), (0, 0, None)):
            expect("lich", old, now, event)
        for old, now in ((0, 1), (1, 2), (2, 3)):
            expect("ignis", old, now, "chip", previous_flag=0, flag=0)
        expect("ignis", 0, 3, "down", previous_flag=0, flag=1)
        expect("ignis", 3, 3, "down", previous_flag=0, flag=1)
        expect("ignis", 1, 2, previous_flag=None, flag=0)
        expect("ignis", 3, 3, previous_flag=1, flag=1)
        for boss, old, now in (("whale", 0, 60), ("staff", 1, 0), ("helmet", 0, 1), ("hydra", 5, 3)):
            expect(boss, old, now, "react")
            expect(boss, now, now)
            expect(boss, None, now)
            expect(boss, now, old)

    def test_shield_budgets(self):
        def cost(path):
            return sum(particles(line)[1] for line in fn(f"draw/break/{path}").splitlines()
                       if line.startswith("particle "))

        for layer in range(1, 6):
            self.assertLessEqual(cost(f"lich/chip{layer}") + cost("lich/extra"), 24)
        self.assertLessEqual(cost("lich/final") + cost("lich/final_extra"), 48)
        self.assertLessEqual(max(cost("lich/rings"), cost("lich/embers")), 32)
        for effect in ("ignis/chip", "ignis/full_crack", "whale", "staff", "helmet", "hydra"):
            self.assertLessEqual(cost(effect), 24)


if __name__ == "__main__":
    unittest.main()
