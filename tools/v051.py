"""Local 0.5.2 gate, retaining the 0.5.1 mod lock and Forge libraries."""
import argparse
import re
import shutil
import tempfile
import tomllib
import zipfile

import v05
from pack import ROOT, read_json, require
from prepare import verify

GATE = v05.GATE.with_name("v052-gate")
BASE = ROOT / "v051"
LOCK = BASE / "versions.lock.json"
CONFIG = "defaultconfigs/solcarrot-server.toml"
VERSIONS = dict(solcarrot="1.15.1", aquaculture="2.5.7", aquaculturedelight="1.1.1",
                stardew_fishing="3.9", herbalbrews="1.0.11", doapi="1.2.15")
TOTAL = dict(server=101, client=109)


def isolated(path, gate=GATE):
    require(gate.is_absolute() and gate.resolve() == gate and path.resolve() == path
            and path.is_relative_to(gate) and path != gate, str(path))
    return path


def inventory(side, lock=None):
    rows = v05.inventory(side)
    lock = read_json(LOCK) if lock is None else lock
    require(lock["version"] == "0.5.1" and lock["dependencies"] ==
            {"minecraft": "1.20.1", "forge": "47.4.32"}, "Wrong release")
    require({"create-1.20.1-6.0.8.jar", "FarmersDelight-1.20.1-1.3.4.jar",
             "StorageDrawers-forge-1.20.1-12.15.1.jar", "architectury-9.2.14-forge.jar",
             "Ecliptic-Seasons-1.20.1-forge-0.15.6.2-all.jar"} <= rows.keys(), "Baseline")
    mods = lock["mods"]
    require(len(mods) == 6 and {m["id"]: m["number"] for m in mods} == VERSIONS, "Delta")
    for m in mods:
        name = m["filename"]
        require(name not in rows and re.fullmatch(r"[\w.-]+\.jar", name)
                and m["sides"] == v05.SIDES and m["fileSize"] > 0
                and m["providers"][m["id"]] == m["number"]
                and re.fullmatch("[0-9a-f]{128}", m["sha512"])
                and m["download"].endswith("/" + name)
                and m["download"].startswith(("https://cdn.modrinth.com/data/",
                                              "https://edge.forgecdn.net/files/")), name)
        rows[name] = m["sha512"], m["fileSize"]
    require(len(rows) == TOTAL[side], side)
    return rows


def audit(side, dest, *, excluded=()):
    folder = dest / "mods"
    rows = {name: row for name, row in inventory(side).items() if name not in excluded}
    report = v05.verify_folder(side, folder, rows=rows)
    for m in read_json(LOCK)["mods"]:
        with zipfile.ZipFile(folder / m["filename"]) as z:
            meta = tomllib.loads(z.read("META-INF/mods.toml").decode("utf-8-sig"))
            require({i["modId"]: i["version"] for i in meta["mods"]} == m["providers"]
                    and m["dependencies"] == meta["dependencies"]
                    and all(report["providers"][key] == m["filename"] for key in m["providers"]),
                    m["filename"])
    require((dest / CONFIG).read_bytes() == (BASE / CONFIG).read_bytes(), CONFIG)
    return report


def stage(side, dest, *, gate=GATE, excluded=()):
    isolated(dest, gate)
    tempfile.tempdir = str(gate)
    v05._stage_base(side, dest, excluded=excluded)
    for m in read_json(LOCK)["mods"]:
        src = isolated(gate / "jars" / m["filename"], gate)
        verify(src, "sha512", m["sha512"], m["fileSize"])
        shutil.copyfile(src, dest / "mods" / src.name)
    (dest / CONFIG).parent.mkdir(exist_ok=True)
    shutil.copyfile(BASE / CONFIG, dest / CONFIG)
    if side == "server":
        cache = gate.parent / "v04-gate"
        shutil.copytree(cache / "forge/libraries", dest / "libraries")
        shutil.copyfile(cache / "eula.txt", dest / "eula.txt")
    else:
        from v051_schematics import stage as install_templates
        install_templates(dest)
    report = audit(side, dest, excluded=excluded)
    report["loot"] = read_json(dest / "verification.json")["loot"]
    v05.dump(dest / "verification.json", report)
    v05.dump(dest / "sha512.json", report["sha512"])
    print(side, len(report["sha512"]), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=[*TOTAL, "check"])
    parser.add_argument("--name")
    args = parser.parse_args()
    if args.side == "check":
        import alpha
        import v05_book
        import v051_book
        print("quests", v051_book.check())
        trackers = dict(v05_book.collection_entries(alpha.BOOK, v05.PACK))
        require(len(trackers) == 815, "Collection tracker count")
        print("collection entries", len(trackers))
        for side in TOTAL:
            print(side, len(inventory(side)))
    else:
        stage(args.side, GATE / (args.name or args.side))
