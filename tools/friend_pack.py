"""Validate the optional friends add-on: lock records and local release JARs."""
import json
import re
import tomllib
import zipfile
from pathlib import Path

from pack import ROOT, read_json, require
from prepare import verify as verify_file
import v06

LOCK = ROOT / "residents/friends.lock.json"
OVERRIDES = LOCK.parent / "overrides"
RESCUE = Path("config/hardcorerevival-common.toml")
PACK = Path("config/paxi/datapacks/wintertown_friends")
# These are the tested builds. The complete download metadata lives in the lock.
RELEASES = {
    "contact": ("1.2.3", "1Oyfrkxg", "bGdlDxEX", "contact-loverekindled",
                "a817440d9bbd187392ffec33b5a6eb5ec0aed2d0"),
    "hardcorerevival": ("20.1.19", "HqKoXaXz", "7WqVfW0w", "hardcore-revival",
                        "606d42466b21a4409e9c300e561101fdfc7e9baf"),
}
ENVELOPE = "data/contact/recipes/envelope.json"
ENVELOPE_RECIPE = {
    "type": "minecraft:crafting_shaped",
    "category": "misc",
    "group": "envelope",
    "key": {"x": {"item": "minecraft:paper"}},
    "pattern": ["xxx", "xxx"],
    "result": {"count": 2, "item": "contact:envelope"},
}


def check(lock=None):
    lock = read_json(LOCK) if lock is None else lock
    require(lock.get("dependencies") == read_json(v06.LOCK)["dependencies"]
            == {"minecraft": "1.20.1", "forge": "47.4.32"}, "Friends dependencies changed")
    mods = lock.get("mods", [])
    require([m.get("id") for m in mods] == list(RELEASES), "Expected Contact and Hardcore Revival")
    for mod in mods:
        version, project, release, slug, sha1 = RELEASES[mod["id"]]
        cdn = f"https://cdn.modrinth.com/data/{project}/versions/{release}/"
        require((mod.get("number"), mod.get("project"), mod.get("release"), mod.get("sha1"))
                == (version, project, release, sha1) and mod.get("sides") == ["client", "server"]
                and re.fullmatch(r"[\w.+-]+\.jar", mod.get("filename", ""))
                and mod.get("source") == f"https://modrinth.com/mod/{slug}/version/{release}"
                and mod.get("download") == cdn + mod["filename"]
                and mod.get("fileSize", 0) > 0 and re.fullmatch("[a-f0-9]{128}", mod.get("sha512", ""))
                and mod.get("license") and mod.get("requires"), f"Invalid lock for {mod['id']}")
    require(mods[0]["requires"].get("oelib") == "[0.1.3,)"
            and mods[1]["requires"].get("balm") == "[7.3.32,)", "Review mod dependencies")
    names = {m["filename"] for m in mods}
    for side in ("client", "server"):
        base = v06.inventory(side)
        require("balm-forge-1.20.1-7.3.44.jar" in base and len(names) == len(mods)
                and names.isdisjoint(base), f"Review {side} dependencies or duplicate mods")
    return mods


def overrides(root=OVERRIDES):
    """Return only the three approved paths relative to the instance root."""
    config = tomllib.loads((root / RESCUE).read_text("utf8"))
    require(config.get("rescueActionTicks") == 140 and config.get("ticksUntilDeath") == 2400,
            "Expected a 7-second rescue action and the default 120-second countdown")
    meta = PACK / "pack.mcmeta"
    recipe = PACK / ENVELOPE
    require(read_json(root / meta)["pack"]["pack_format"] == 15, "Expected a 1.20.1 pack")
    expected = dict(ENVELOPE_RECIPE, pattern=["PPP", "   ", "PPP"], key={"P": {"item": "minecraft:paper"}})
    require(read_json(root / recipe) == expected, "Keep the envelope distinct from both Cluttered recipes")
    return RESCUE, meta, recipe


def verify(cache, mods):
    cache = Path(cache)
    require(cache.is_dir(), f"Missing cache directory: {cache}")
    mods = list(mods)
    require(mods, "Empty mod list")
    report = {}
    for mod in mods:
        require(isinstance(mod, dict) and all(key in mod for key in (
            "id", "number", "filename", "sha1", "sha512", "fileSize", "requires")),
            "Incomplete mod record")
        require(re.fullmatch(r"[\w.+-]+\.jar", mod["filename"]),
                f"Invalid filename: {mod['filename']}")
        jar = cache / mod["filename"]
        require(jar.is_file(), f"Missing JAR: {jar}")
        for algorithm in ("sha512", "sha1"):
            verify_file(jar, algorithm, mod[algorithm], mod["fileSize"])
        with zipfile.ZipFile(jar) as archive:
            require("META-INF/mods.toml" in archive.NameToInfo,
                    f"Missing mods.toml: {jar.name}")
            info = tomllib.loads(archive.read("META-INF/mods.toml").decode("utf-8-sig"))
            require(info.get("modLoader") == "javafml", f"Unexpected loader: {jar.name}")
            require([(item["modId"], item["version"]) for item in info.get("mods", [])]
                    == [(mod["id"], mod["number"])], f"Unexpected mod metadata: {jar.name}")
            mandatory = {}
            for dep in info.get("dependencies", {}).get(mod["id"], []):
                if dep.get("mandatory"):
                    require(dep["modId"] not in mandatory,
                            f"Duplicate mandatory dependency: {jar.name}")
                    mandatory[dep["modId"]] = dep.get("versionRange", "")
            require(mandatory == mod["requires"], f"Mandatory dependencies changed: {jar.name}")
            lang_path = f"assets/{mod['id']}/lang/zh_cn.json"
            require(lang_path in archive.NameToInfo, f"Missing zh_cn: {jar.name}")
            try:
                lang = json.loads(archive.read(lang_path).decode("utf-8-sig"))
            except (UnicodeDecodeError, ValueError) as exc:
                raise ValueError(f"Invalid zh_cn: {jar.name}: {exc}") from exc
            require(isinstance(lang, dict) and lang and all(
                isinstance(key, str) and key and isinstance(value, str) and value.strip()
                for key, value in lang.items()), f"Invalid zh_cn: {jar.name}")
            if mod["id"] == "contact":
                require(ENVELOPE in archive.NameToInfo and
                        json.loads(archive.read(ENVELOPE)) == ENVELOPE_RECIPE,
                        "Recheck the Contact envelope recipe before overriding it")
            report[mod["filename"]] = {"id": mod["id"], "zh_cn": len(lang)}
    return report
