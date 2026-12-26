"""Stage the Forge 1.20.1 release from verified local caches only."""
import argparse
import json
import re
import shutil
import tomllib
import zipfile
from urllib.parse import unquote

import v05
import v051
from pack import ROOT, read_json, require
from prepare import verify

GATE = v051.GATE.with_name("v06-gate")
LOCK = ROOT / "v06/versions.lock.json"
CLIENT_ONLY = {"forgematica", "mafglib"}
SHARED = {"deep_aether", "lost_aether_content", "aether_redux", "ancient_aether",
          "structure_gel", "geckolib", "aeroblender", "terrablender", "kaleidoscope_cookery"}


def inventory(side, lock=None):
    lock = read_json(LOCK) if lock is None else lock
    rows = v051.inventory(side)
    require(lock["version"] == "0.6.0" and lock["dependencies"] == read_json(v051.LOCK)["dependencies"],
            "Release drift")
    require({"aether-1.20.1-1.5.2-neoforge.jar", "create-1.20.1-6.0.8.jar",
             "kotlinforforge-4.13.0-all.jar"} <= rows.keys(), "Baseline drift")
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
    require(len(rows) == v051.TOTAL[side] + len(SHARED) + (len(CLIENT_ONLY) if side == "client" else 0),
            "Unexpected JAR count")
    return rows


def compat(dest, redux):
    """Add missing Forge conditions to optional Redux integrations without editing any JAR."""
    paxi = dest / "config/paxi"
    order = paxi / "datapack_load_order.json"
    packs = read_json(order)["loadOrder"]
    require(packs == ["wintertown", "wintertown_create", "wintertown_adventure"], "Paxi order")
    folder = paxi / "datapacks/wintertown_aether_compat"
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
    v05.dump(order, {"loadOrder": packs + [folder.name]})


def stage(side, dest):
    rows = inventory(side)
    v051.stage(side, dest, gate=GATE)
    for m in read_json(LOCK)["mods"]:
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
        if m["id"] == "aether_redux":
            compat(dest, target)
    report = v05.verify_folder(side, dest / "mods", rows=rows)
    report["loot"] = read_json(dest / "verification.json")["loot"]
    v05.dump(dest / "verification.json", report)
    v05.dump(dest / "sha512.json", report["sha512"])
    print(side, len(rows), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=["client", "server", "check"])
    parser.add_argument("--name")
    args = parser.parse_args()
    if args.side == "check":
        for side in v051.TOTAL:
            print(side, len(inventory(side)))
    else:
        stage(args.side, GATE / (args.name or args.side))
