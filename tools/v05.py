"""Local-only 1.20.1 overlay. Never start Java, accept terms or edit an existing game."""
import argparse
import hashlib
import io
import json
import re
import shutil
import tomllib
import zipfile
from pathlib import Path

import alpha
import v04
import v05_book
from pack import ROOT, read_json, require
from prepare import verify

BASE = ROOT / "v05"
GATE = Path(r"C:\Users\hp\WinterTownLab\v05-gate")
LOCK = BASE / "versions.lock.json"
PACK = BASE / "wintertown_adventure"
SIDES = ["client", "server"]
BOTH = set("betterendisland yungsextras paxi cataclysm lionfishapi goety patchouli".split())
CLIENT = set("lootbeams enhanced_boss_bars nirvana_lib commonnetworking".split())
TIERS = ["tier_1_overworld", "tier_2_expedition", "tier_3_frontier", "tier_4_endgame"]


def dump(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", "utf8")


def isolated(path):
    require(GATE.is_absolute() and GATE.resolve() == GATE and path.resolve() == path
            and path.is_relative_to(GATE) and path != GATE, f"Outside lab: {path}")
    return path


def inventory(side):
    require(side in SIDES, side)
    rows = v04.inventory(side)
    lock = read_json(LOCK)
    require(lock["version"] == "0.5.0" and lock["dependencies"] ==
            {"forge": "47.4.32", "minecraft": "1.20.1"}, "Wrong release")
    prior = [m for root in (ROOT, v04.V04) for m in read_json(root / LOCK.name)["mods"]]
    projects = {m["project"] for m in prior + lock["mods"] if side in m["sides"]}
    added = set()
    for m in lock["mods"] + lock["resourcepacks"]:
        name = m["filename"]
        require(re.fullmatch(r"[\w. +\[\]-]+\.(jar|zip)", name) and m["fileSize"] > 0
                and re.fullmatch("[a-f0-9]{128}", m["sha512"]) and m["license"]
                and m["download"].startswith(f"https://cdn.modrinth.com/data/{m['project']}/versions/")
                and m["source"].endswith("/version/" + m["download"].split("/")[-2]), name)
        if name.endswith(".zip"):
            require(m in lock["resourcepacks"] and m["sides"] == ["client"], name)
            continue
        key, = m["ids"]
        require(key not in added and m["sides"] == (SIDES if key in BOTH else ["client"]), key)
        added.add(key)
        if side in m["sides"]:
            require(name not in rows and set(m["required"]) <= projects, name)
            rows[name] = m["sha512"], m["fileSize"]
    require(added == BOTH | CLIENT and len(lock["resourcepacks"]) == 1, "Unexpected delta")
    return rows


def manifests(archive, name):
    if "META-INF/mods.toml" in archive.NameToInfo:
        yield name, tomllib.loads(archive.read("META-INF/mods.toml").decode("utf-8-sig"))
    metadata = "META-INF/jarjar/metadata.json"
    if metadata in archive.NameToInfo:
        for child in json.loads(archive.read(metadata))["jars"]:
            entry = child["path"]
            with zipfile.ZipFile(io.BytesIO(archive.read(entry))) as nested:
                yield from manifests(nested, name + "!" + entry)


def verify_folder(side, folder, *, rows=None):
    if rows is None:
        rows = inventory(side)
    require({p.name for p in folder.glob("*.jar")} == rows.keys(), "JAR set mismatch")
    owners = {"minecraft": "1.20.1", "forge": "47.4.32"}
    edges = []
    for name, (sha, size) in rows.items():
        verify(folder / name, "sha512", sha, size)
        with zipfile.ZipFile(folder / name) as z:
            for source, info in manifests(z, name):
                for mod in info["mods"]:
                    owners[mod["modId"]] = source
                for group in info.get("dependencies", {}).values():
                    for dep in group:
                        if dep.get("mandatory") and dep.get("side", "BOTH") in ("BOTH", side.upper()):
                            edges.append((source, dep["modId"], dep.get("versionRange", "")))
    missing = {key for _, key, _ in edges} - owners.keys()
    require(not missing, f"Missing mandatory providers: {missing}")
    for m in read_json(LOCK)["mods"]:
        if m["filename"] not in rows:
            continue
        require(owners[m["ids"][0]] == m["filename"], m["filename"])
        for dep in m["dependencies"]:
            if dep["side"] in ("BOTH", side.upper()):
                require(dep["id"] in owners, dep["id"])
    require(owners["yungsapi"] == "YungsApi-1.20-Forge-4.0.6.jar", "Review YUNG API")
    return {"sha512": {k: v[0] for k, v in rows.items()}, "providers": owners, "edges": edges}


def inject(folder, pack):
    """Append one pool to each original table in the private copy. Never ship upstream JSON."""
    targets = read_json(BASE / "tables.json")
    matched = {}
    vanilla = (GATE.parent / "v04-gate/forge/libraries/net/minecraft/server/"
               "1.20.1-20230612.114412/server-1.20.1-20230612.114412-extra.jar")
    for path in [*folder.glob("*.jar"), vanilla]:
        with zipfile.ZipFile(path) as z:
            for key, tier in targets.items():
                ns, name = key.split(":")
                entry = f"data/{ns}/loot_tables/{name}.json"
                if entry not in z.NameToInfo:
                    continue
                require(key not in matched and ".." not in entry, key)
                raw = z.read(entry)
                if path == vanilla:
                    require(hashlib.sha512(raw).hexdigest() ==
                            "577499752c3f0d131e859f1cc450e4133b20ef72a873d9747565f6bb81f07104"
                            "f98ebe01789f94a1fd511ea92a7b834b8860e955eca12703b54f19dd61e2ccff", key)
                obj = json.loads(raw)
                obj.setdefault("pools", []).append({
                    "name": "wintertown_adventure", "rolls": 1, "entries": [{
                        "type": "minecraft:loot_table",
                        "name": "wintertown_adventure:inject/" + TIERS[tier-1]}]})
                dump(pack / entry, obj)
                matched[key] = {"source": path.name, "tier": tier}
    require(matched.keys() == targets.keys(), str(targets.keys() - matched.keys()))
    return matched


FX = alpha.ART.with_name("WinterTown-Boss-FX")
RESOURCE_DIRS = (alpha.LANG, alpha.ART, FX)


def client_options(dest, lock):
    """Retain launcher/keybind lines and extend the inherited resource list once."""
    shutil.copytree(FX, dest / "resourcepacks" / FX.name)
    path = dest / "options.txt"
    lines = path.read_text("utf-8-sig").splitlines()
    keys = [i for i, line in enumerate(lines) if line.startswith("resourcePacks:")]
    require(len(keys) == 1, "Expected one resourcePacks setting")
    index = keys[0]
    enabled = json.loads(lines[index].partition(":")[2])
    required = ["file/" + src.name for src in RESOURCE_DIRS]
    required.extend("file/" + m["filename"] for m in lock["resourcepacks"])
    for pack in required:
        if pack not in enabled:
            enabled.append(pack)
    require(len(enabled) == len(set(enabled)), "Duplicate resource pack")
    lines[index] = "resourcePacks:" + json.dumps(enabled, separators=(",", ":"))
    pending = path.with_suffix(".new")
    with pending.open("x", encoding="utf8") as stream:
        stream.write("\n".join(lines) + "\n")
    pending.replace(path)
    return verify_client(dest, lock)


def verify_client(dest, lock):
    options = (dest / "options.txt").read_bytes()
    require(not options.startswith(b"\xef\xbb\xbf"), "BOM in options.txt")
    lines = options.decode("utf8").splitlines()
    other = [line for line in lines if not line.startswith("resourcePacks:")]
    source = (alpha.ALPHA / "options.txt").read_text("utf-8-sig").splitlines()
    require(other == [line for line in source if not line.startswith("resourcePacks:")],
            "Changed launcher options")
    settings = [line for line in lines if line.startswith("resourcePacks:")]
    require(len(settings) == 1, "Expected one resourcePacks setting")
    enabled = json.loads(settings[0].partition(":")[2])
    require(enabled[:2] == ["vanilla", "mod_resources"] and len(set(enabled)) == len(enabled),
            "Invalid resource order")
    resources = dest / "resourcepacks"
    hashes = {}
    for src in RESOURCE_DIRS:
        require("file/" + src.name in enabled, src.name)
        target = resources / src.name
        require(read_json(target / "pack.mcmeta")["pack"]["pack_format"] == 15, src.name)
        for path in src.rglob("*"):
            if path.is_file():
                rel = path.relative_to(src.parent)
                data = (resources / rel).read_bytes()
                require(data == path.read_bytes(), str(rel))
                hashes[rel.as_posix()] = hashlib.sha512(data).hexdigest()
    for m in lock["resourcepacks"]:
        require("file/" + m["filename"] in enabled, m["filename"])
        verify(resources / m["filename"], "sha512", m["sha512"], m["fileSize"])
    art = resources / alpha.ART.name / "assets/wintertown/textures/quests/bg"
    fx = resources / FX.name / "assets/wintertown"
    providers = read_json(fx / "font/fx.json")["providers"]
    events = read_json(fx / "sounds.json")
    names = ("warn", "guard_break", "boss_slain", "player_death", "chest_gather")
    require(len(list(art.glob("*.png"))) == 18 and len(providers) == 4
            and len(events) == len(list((fx / "sounds/fx").glob("*.ogg"))) >= 5,
            "Unexpected art or FX count")
    for event, spec in events.items():
        stem = event.removeprefix("fx.")
        require(event == "fx." + stem and re.fullmatch("[a-z_]+", stem)
                and spec == {"sounds": ["wintertown:fx/" + stem]}
                and (fx / f"sounds/fx/{stem}.ogg").read_bytes().startswith(b"OggS"), event)
    for i, name in enumerate(names):
        if i < 4:
            provider = providers[i]
            require(provider["type"] == "bitmap" and provider["chars"] == [chr(0xE001 + i)]
                    and provider["file"] == f"wintertown:font/{name}.png"
                    and (fx / f"textures/font/{name}.png").is_file(), name)
        require(events["fx." + name]["sounds"] == ["wintertown:fx/" + name]
                and (fx / f"sounds/fx/{name}.ogg").read_bytes().startswith(b"OggS"), name)
    book = dest / "config/ftbquests/quests"
    v05_book.overlay(book)
    return dict(enabled=enabled, bom=False, backgrounds=18, glyphs=4, sounds=len(events),
                options_sha512=hashlib.sha512(options).hexdigest(), assets=hashes,
                chapters=len(list((book / "chapters").glob("*.snbt"))), quests=alpha.check_book(book))


def stage(side, dest):
    isolated(dest)
    _stage_base(side, dest)


def _stage_base(side, dest, *, excluded=()):
    """Caller validates the isolated release root before staging."""
    require(not dest.exists(), "Use an unused lab directory")
    cache = isolated(GATE / "jars")
    lock = read_json(LOCK)
    v04.stage(side, GATE.parent / "v04-gate/jars", dest)
    for m in lock["mods"] + lock["resourcepacks"]:
        if side in m["sides"] and m["filename"] not in excluded:
            src = isolated(cache / m["filename"])
            verify(src, "sha512", m["sha512"], m["fileSize"])
            target = dest / ("mods" if src.suffix == ".jar" else "resourcepacks") / src.name
            shutil.copyfile(src, target)
            verify(target, "sha512", m["sha512"], m["fileSize"])
    rows = {name: row for name, row in inventory(side).items() if name not in excluded}
    report = verify_folder(side, dest / "mods", rows=rows)
    v05_book.overlay(dest / "config/ftbquests/quests")
    shutil.copytree(BASE / "config", dest / "config", dirs_exist_ok=True)
    if side == "client":
        shutil.copytree(BASE / "client", dest / "config", dirs_exist_ok=True)
        report["client"] = client_options(dest, lock)
    packs = dest / "config/paxi/datapacks"
    packs.mkdir(parents=True)
    staged = dest / ("WinterTownTrial/datapacks" if side == "server" else "datapacks")
    if side == "server":
        (staged / "wintertown").rename(packs / "wintertown")
    else:
        shutil.copytree(alpha.DATA, packs / "wintertown")
    create = packs / "wintertown_create"
    (staged / create.name).rename(create)
    meta = read_json(create / "pack.mcmeta")
    filters = meta["filter"]["block"]
    filters[:] = [x for x in filters if "buildinggadgets2" not in x["namespace"]]
    dump(create / "pack.mcmeta", meta)
    shutil.copytree(PACK, packs / PACK.name)
    for path, entry in v05_book.collection_entries(dest / "config/ftbquests/quests", packs / PACK.name):
        dump(path, entry)
    report["loot"] = inject(dest / "mods", packs / PACK.name)
    dump(packs.parent / "datapack_load_order.json",
         {"loadOrder": ["wintertown", create.name, PACK.name]})
    dump(dest / "sha512.json", report["sha512"])
    dump(dest / "verification.json", report)


def check():
    for side in SIDES:
        print(side, len(inventory(side)))
    for path in PACK.rglob("*.json"):
        read_json(path)
    for path in BASE.rglob("*.toml"):
        tomllib.loads(path.read_text("utf8"))
    tables = read_json(BASE / "tables.json")
    require(len(tables) == 74 and set(tables.values()) == {1, 2, 3, 4}, "Loot tier drift")
    root = PACK / "data/wintertown_adventure"
    v05_book.overlay(alpha.BOOK)
    require(len(dict(v05_book.collection_entries(alpha.BOOK, PACK))) == 815, "Collection IDs")
    for slot in read_json(BASE / "slots.json"):
        if "advancement" in slot:
            path = slot["advancement"].partition(":")[2]
            require((root / f"advancements/{path}.json").is_file(), path)
    functions = root / "functions"
    for path in functions.rglob("*.mcfunction"):
        code = path.read_text("utf8")
        for link in re.findall(r"function wintertown_adventure:([a-z0-9_/]+)", code):
            require((functions / (link + ".mcfunction")).is_file(), link)
    for path in (root / "advancements").rglob("*.json"):
        fn = read_json(path).get("rewards", {}).get("function")
        if fn:
            require((functions / (fn.split(":")[1] + ".mcfunction")).is_file(), fn)
    for tier in TIERS:
        pools = read_json(PACK / f"data/wintertown_adventure/loot_tables/inject/{tier}.json")["pools"]
        require(len(pools) == 2 and all(p["rolls"] == 1 and p["entries"] for p in pools)
                and len(pools[1]["entries"]) > 1, tier)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["check", "catalog", *SIDES])
    parser.add_argument("path", nargs="?", type=Path)
    args = parser.parse_args()
    check()
    if args.action == "catalog":
        from v05_catalog import export
        export(isolated(args.path))
    elif args.action in SIDES:
        stage(args.action, args.path)
