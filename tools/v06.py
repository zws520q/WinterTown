"""Stage the Forge 1.20.1 release from verified local caches only."""
import argparse
import json
from pathlib import Path
import re
import shutil
import tomllib
import zipfile
from collections import Counter
from urllib.parse import unquote

import v05
import v051
import v06_loot_rewards
import v06_templates
from pack import ROOT, read_json, require
from prepare import verify

GATE = v051.GATE.with_name("v06-gate")
LOCK = ROOT / "v06/versions.lock.json"
CLIENT_ONLY = {"forgematica", "mafglib"}
SHARED = {"deep_aether", "lost_aether_content", "aether_redux", "ancient_aether",
          "structure_gel", "geckolib", "aeroblender", "terrablender", "kaleidoscope_cookery"}
COMPAT = "config/paxi/datapacks/wintertown_aether_compat"
COOKERY = "kaleidoscope_cookery"
PATTERNS = {
    "table_dark_oak": (["SSS", "F F"], ["SSS", "   ", "F F"]),
    "tea_banner": (["WWW", "WWW", "S  "], ["WW ", "WW ", "WWS"]),
}


def crafting_overrides(cookery):
    """Only move the two shaped recipes which mask Cluttered and Supplementaries."""
    with zipfile.ZipFile(cookery) as jar:
        for name, (original, replacement) in PATTERNS.items():
            path = f"data/{COOKERY}/recipes/{name}.json"
            recipe = json.loads(jar.read(path))
            require(recipe["type"] == "minecraft:crafting_shaped" and recipe["pattern"] == original
                    and recipe["result"] == {"item": f"{COOKERY}:{name}"}
                    and Counter("".join(original).replace(" ", "")) ==
                    Counter("".join(replacement).replace(" ", "")), path)
            yield path, dict(recipe, pattern=replacement)


def inventory(side, lock=None):
    lock = read_json(LOCK) if lock is None else lock
    rows = v051.inventory(side)
    require(lock["version"] == "0.6.0" and lock["dependencies"] == read_json(v051.LOCK)["dependencies"],
            "Release drift")
    require({"aether-1.20.1-1.5.2-neoforge.jar", "create-1.20.1-6.0.8.jar",
             "kotlinforforge-4.13.0-all.jar"} <= rows.keys(), "Baseline drift")
    excluded = lock["excluded_client_mods"]
    require(excluded == ["lootbeams"], "Unexpected client mod exclusions")
    if side == "client":
        for name in excluded_client_jars(lock):
            require(name in rows, f"Missing excluded client JAR: {name}")
            del rows[name]
    expected = CLIENT_ONLY | SHARED
    require(len(lock["mods"]) == len(expected) and {m["id"] for m in lock["mods"]} == expected,
            "Wrong delta")
    for mod in lock["mods"]:
        name = mod["filename"]
        require(mod["sides"] == (["client"] if mod["id"] in CLIENT_ONLY else ["client", "server"])
                and mod["loader"] == "javafml" and "forge" in mod["loaders"]
                and name not in rows and re.fullmatch(r"[\w.+-]+\.jar", name)
                and mod["fileSize"] > 0 and re.fullmatch("[a-f0-9]{128}", mod["sha512"])
                and unquote(mod["download"]) == "https://cdn.modrinth.com/data/{project}/versions/{release}/{filename}".format(**mod),
                name)
        if side in mod["sides"]:
            rows[name] = mod["sha512"], mod["fileSize"]
    require(len(rows) == v051.TOTAL[side] + len(SHARED) + (len(CLIENT_ONLY) - len(excluded) if side == "client" else 0),
            "Unexpected JAR count")
    return rows


def excluded_client_jars(lock):
    excluded = set(lock["excluded_client_mods"])
    return {
        mod["filename"] for mod in read_json(v05.LOCK)["mods"]
        if mod["sides"] == ["client"] and set(mod["ids"]) <= excluded
    }


def compat(dest, redux):
    """Stage the managed pack after the original three packs."""
    paxi = dest / "config/paxi"
    order = paxi / "datapack_load_order.json"
    packs = read_json(order)["loadOrder"]
    require(packs == ["wintertown", "wintertown_create", "wintertown_adventure"], "Paxi order")
    folder = dest / COMPAT
    v05.dump(folder / "pack.mcmeta", {"pack": {"pack_format": 15, "description": "Redux optional add-ons"}})
    with zipfile.ZipFile(redux) as z:
        tag = "data/aether_redux/tags/items/swet_jelly.json"
        values = json.loads(z.read(tag))["values"]
        require(sum(v.startswith("aether_genesis:") for v in values) == 3, tag)
        v05.dump(folder / tag, dict(replace=True, values=[
            {"id": v, "required": False} if v.startswith("aether_genesis:") else v for v in values]))
        for prefix, key in [("recipes", "recipes"), ("advancements/recipes", "advancements")]:
            path = f"data/aether_redux/{prefix}/genesis_dark_gummy_swet.json"
            data = json.loads(z.read(path))
            for branch in data[key]:
                branch["conditions"].insert(0, {"type": "forge:mod_loaded", "modid": "aether_genesis"})
            v05.dump(folder / path, data)
        for armor in ("neptune", "phoenix", "valkyrie"):
            path = f"data/aether_treasure_reforging/recipes/{armor}_upgrade_smithing_template.json"
            data = json.loads(z.read("packs/data/gravitite_ingot/" + path))
            data.setdefault("conditions", []).append(
                {"type": "forge:mod_loaded", "modid": "aether_treasure_reforging"})
            v05.dump(folder / path, data)
    [cookery] = [m for m in read_json(LOCK)["mods"] if m["id"] == COOKERY]
    for path, recipe in crafting_overrides(dest / "mods" / cookery["filename"]):
        v05.dump(folder / path, recipe)
    v05.dump(order, {"loadOrder": packs + [folder.name]})


def stage(side, dest, *, combatfx_jar=None):
    lock = read_json(LOCK)
    rows = inventory(side, lock)
    excluded = excluded_client_jars(lock) if side == "client" else ()
    v051.stage(side, dest, gate=GATE, excluded=excluded)
    for m in lock["mods"]:
        if side not in m["sides"]:
            continue
        name = m["filename"]
        src = v051.isolated(GATE / "jars" / name, GATE)
        verify(src, "sha512", *rows[name])
        target = dest / "mods" / name
        shutil.copyfile(src, target)
        with zipfile.ZipFile(target) as z:
            info = tomllib.loads(z.read("META-INF/mods.toml").decode("utf-8-sig"))
            require(info["mods"][0]["modId"] == m["id"] and info["modLoader"] == m["loader"]
                    and info.get("dependencies", {}) == m["dependencies"], name)
    [redux] = [m for m in read_json(LOCK)["mods"] if m["id"] == "aether_redux"]
    compat(dest, dest / "mods" / redux["filename"])
    if side == "client":
        v06_templates.stage(dest)
    if combatfx_jar is not None:
        import combatfx
        artifact = combatfx.install(combatfx_jar, dest)
        rows[artifact.name] = (combatfx.digest(artifact), artifact.stat().st_size)
    report = v05.verify_folder(side, dest / "mods", rows=rows)
    report["loot"] = read_json(dest / "verification.json")["loot"]
    report["loot_rewards"] = v06_loot_rewards.stage(dest)
    v05.dump(dest / "verification.json", report)
    v05.dump(dest / "sha512.json", report["sha512"])
    print(side, len(rows), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=["client", "server", "check"])
    parser.add_argument("--name")
    parser.add_argument("--combat-fx", type=Path, help="Install the locally built and locked CombatFX JAR")
    args = parser.parse_args()
    if args.side == "check":
        for side in v051.TOTAL:
            print(side, len(inventory(side)))
    else:
        stage(args.side, GATE / (args.name or args.side), combatfx_jar=args.combat_fx)
