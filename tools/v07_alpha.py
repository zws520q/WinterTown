"""Assemble an isolated resident-based 0.7.0-alpha stage from verified inputs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tomllib
import zipfile

import alpha
import combatfx
import friend_pack
import order_bridge
import order_releases
from pack import ROOT, read_json, require
import resident_orders
import resident_pack
import v06

RELEASE = ROOT / "v07-alpha"
ORDER = ["wintertown", "wintertown_create", "wintertown_adventure",
         "wintertown_aether_compat", "wintertown_friends"]
TOTAL = {"client": 139, "server": 128}
EXCLUDED = re.compile(r"valkyrien|clockwork|kelvin|loot.?beams|muoniumplayer|(^|[-_])sable([-_]|$)", re.I)


def sha(path, algorithm="sha512"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def match(path, digest, size):
    require(path.is_file() and not path.is_symlink() and not path.is_junction()
            and path.stat().st_size == size and sha(path) == digest, str(path))


def copy_new(source, target):
    require(not target.exists() and not target.is_symlink(), str(target))
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def resident_pins(side, receipt):
    pins = v06.inventory(side)
    pins = {name: item for name, item in pins.items() if name not in resident_pack.REPLACE}
    for row in [resident_pack.check(), *friend_pack.check(), *order_releases.check()]:
        pins[row["filename"]] = row["sha512"], row["fileSize"]
    pins[order_bridge.JAR] = tuple(receipt[order_bridge.JAR])
    require(pins == {name: tuple(value) for name, value in receipt.items()},
            "Resident receipt differs from the merged baseline locks")
    return pins


def assemble(side, base, resident, receipt, cache, artifact, dest):
    require(not dest.exists() and not dest.is_symlink(), "Use a fresh isolated stage")
    require(not any(".minecraft" in path.resolve().parts for path in (base, resident, cache, artifact, dest)),
            "Assemble from Lab caches, outside of live instances")
    base_pins = v06.inventory(side)
    require(set(path.name for path in (base/"mods").glob("*.jar")) == base_pins.keys(), "Base JAR inventory")
    for name, (digest, size) in base_pins.items():
        match(base/"mods"/name, digest, size)

    pins = resident_pins(side, receipt)
    require(set(path.name for path in resident.glob("*.jar")) == pins.keys(), "Resident JAR inventory")
    dest.mkdir(parents=True)
    for directory in ("config", "defaultconfigs", "resourcepacks", "schematics"):
        if (base/directory).is_dir():
            shutil.copytree(base/directory, dest/directory)
    if side == "client":
        copy_new(base/"options.txt", dest/"options.txt")

    for relative in friend_pack.overrides():
        copy_new(friend_pack.OVERRIDES / relative, dest / relative)
    resident_orders.write(dest)
    paxi = dest / "config/paxi"
    order_file = paxi / "datapack_load_order.json"
    require(read_json(order_file)["loadOrder"] == ORDER[:-1], "Base Paxi order")
    order_file.write_text(json.dumps({"loadOrder": ORDER}, indent=2) + "\n", encoding="utf-8")
    for source in sorted((RELEASE/"datapack").rglob("*.json")):
        copy_new(source, paxi/"datapacks/wintertown_friends"/source.relative_to(RELEASE/"datapack"))

    for relative in ("config/combatroll/server.json5", "defaultconfigs/rehooked-server.toml"):
        copy_new(RELEASE / relative, dest / relative)
    for name, (digest,size) in pins.items():
        source = resident / name
        match(source, digest, size)
        copy_new(source, dest/"mods"/name)
    with zipfile.ZipFile(dest/"mods"/order_bridge.JAR) as jar:
        require(jar.testzip() is None, "Resident order bridge ZIP")
        for resource in (order_bridge.BRIDGE/"resources").rglob("*"):
            if resource.is_file():
                relative = resource.relative_to(order_bridge.BRIDGE/"resources").as_posix()
                if relative == "META-INF/mods.toml":
                    require(jar.read(relative).splitlines() == resource.read_bytes().splitlines(), relative)
                else:
                    require(jar.read(relative) == resource.read_bytes(), relative)
    for entry in read_json(RELEASE/"versions.lock.json")["mods"]:
        name = entry["filename"]
        require(not EXCLUDED.search(name) and entry["group"] != "aviation", name)
        if entry["install"] == "baseline":
            require(pins[name] == (entry["sha512"], entry["fileSize"]), name)
            continue
        if entry["install"] != "both" and side != "client":
            continue
        require(name not in pins, name)
        source = cache / name
        match(source, entry["sha512"], entry["fileSize"])
        require(sha(source, "sha1") == entry["sha1"], name)
        copy_new(source, dest/"mods"/name)
        pins[name] = entry["sha512"], entry["fileSize"]
    fx = combatfx.install(artifact, dest)
    pins[fx.name] = sha(fx), fx.stat().st_size
    verify(dest, side, pins)
    return pins


def verify(root, side, pins):
    mods = {path.name:path for path in (root/"mods").glob("*.jar")}
    require(len(mods) == TOTAL[side] and mods.keys() == pins.keys(), "Final JAR inventory")
    for name, (digest,size) in pins.items():
        require(not EXCLUDED.search(name), name)
        match(mods[name], digest, size)
    require(sum(name.lower().startswith("structure_gel-") for name in mods) == 1, "Structure Gel duplicate")
    require(any(name == "ftb-quests-forge-2001.4.22.jar" for name in mods)
            and any(name == "ftb-library-forge-2001.2.13.jar" for name in mods)
            and not {"ftb-quests-forge-2001.4.18.jar", "ftb-library-forge-2001.2.9.jar"} & mods.keys(),
            "Resident FTB versions")
    ime = {name for name in mods if name.lower().startswith(("imblocker-", "jecharacters-"))}
    require(len(ime) == (2 if side == "client" else 0), "IME side")
    packs = root/"config/paxi/datapacks"
    require(set(path.name for path in packs.iterdir()) == set(ORDER)
            and read_json(packs.parent/"datapack_load_order.json")["loadOrder"] == ORDER, "Paxi")
    category = packs/"wintertown_friends/data/rpg_skill_tree/puffish_skills/categories/class/category.json"
    require(read_json(category)["exclusive_root"] and read_json(category)["spent_points_limit"] == 8, "Class rules")
    book = root/"config/ftbquests/quests"
    chapters = list((book/"chapters").glob("*.snbt"))
    resident_chapters = {path.name for path in resident_orders.CHAPTERS}
    base_count = sum(len(read_json(path)["quests"]) for path in chapters if path.name not in resident_chapters)
    require(len(chapters) == 21 and base_count == 1080, "Quest counts")
    for path, expected in resident_orders.files().items():
        require((root / path).read_text(encoding="utf-8") == expected, f"Resident quest content: {path}")
    source = read_json(alpha.BOOK/"chapters/l04.snbt")
    actual = read_json(book/"chapters/l04.snbt")
    for old,new in zip(source["quests"], actual["quests"], strict=True):
        require({k:v for k,v in old.items() if k!="rewards"} == {k:v for k,v in new.items() if k!="rewards"},
                "L04 compass guide differs")
    require(len(list((book/"reward_tables").glob("*.snbt"))) == 4, "Scheme A reward boxes")
    hooks = tomllib.loads((root/"defaultconfigs/rehooked-server.toml").read_text(encoding="utf-8"))["hook_stats"]
    require(len(hooks) == 6 and all(row["count"] == 1 and not row["creativeFlight"] for row in hooks.values()),
            "Hook rules")
    require(read_json(root/"config/combatroll/server.json5")["invulnerable_ticks_upon_roll"] == 4, "Roll rules")
    if side == "client":
        zh = root/"resourcepacks/WinterTown-ZH/assets"
        skills = [read_json(zh/f"{namespace}/lang/zh_cn.json") for namespace in
                  ("wintertown", "puffish_skills", "puffish_attributes")]
        require(sum(map(len, skills)) == 210, "RPG language coverage")
        require(all(re.search(r"[\u4e00-\u9fff]", value) and
                    not re.search(r"[A-Za-z]", re.sub(r"%(?:\d+\$)?[a-z]", "", value))
                    for translations in skills for value in translations.values()), "RPG language values")
        require(len(list((root/"resourcepacks/WinterTown-Boss-FX/assets/wintertown/sounds/fx").glob("*.ogg"))) == 25,
                "Boss sounds")
        require(len(list((root/"schematics").glob("*.nbt"))) == 32
                and len(list((root/"schematics/wintertown_starter").glob("*.nbt"))) == 6, "Blueprints")
        options = dict(line.split(":",1) for line in (root/"options.txt").read_text(encoding="utf-8").splitlines() if ":" in line)
        require(options["lang"] == "zh_cn" and options["key_key.ftbquests.quests"] == "key.keyboard.k",
                "Language and quest keys")
        require({name[5:] for name in json.loads(options["resourcePacks"]) if name.startswith("file/")}
                == {path.name for path in (root/"resourcepacks").iterdir()}, "Resource pack activation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=TOTAL)
    parser.add_argument("base", type=Path)
    parser.add_argument("resident_mods", type=Path)
    parser.add_argument("receipt", type=Path)
    parser.add_argument("official_jars", type=Path)
    parser.add_argument("combatfx_jar", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--pins", type=Path, required=True)
    args = parser.parse_args()
    pins = assemble(args.side, args.base, args.resident_mods,
                    read_json(args.receipt)[f"residents/{args.side}"]["entries"],
                    args.official_jars, args.combatfx_jar, args.out)
    with args.pins.open("x", encoding="utf-8") as stream:
        json.dump(pins, stream, indent=2)
        stream.write("\n")
    print(args.side, len(pins), args.out)
