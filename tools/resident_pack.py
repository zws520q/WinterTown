"""Build the trial mod set and config overlay from a clean WinterTown 0.6.0 instance."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile
import tomllib
import zipfile

from pack import ROOT, read_json, require
from prepare import verify
import friend_pack
import order_bridge
import visitor_catalog
import order_releases
import resident_orders
import v05
import v06

LOCK = ROOT / "residents/versions.lock.json"
TOTAL = {"client": 119, "server": 110}
REPLACE = {"ftb-quests-forge-2001.4.18.jar", "ftb-library-forge-2001.2.9.jar"}
PROVIDERS = {"ftb-teams-forge-2001.3.2.jar", "architectury-9.2.14-forge.jar",
             "kotlinforforge-4.13.0-all.jar", "create-1.20.1-6.0.8.jar"}
# This release alone needs the comment exception in manifest(). Pin the exact
# file and manifest even in offline checks, before trusting any local input.
SHA1 = "4c3063bb23d2e0262f0affbdf5b0f3047fd08198"
SHA512 = ("fca0fad36b0380cafcfd89aeda92e1bd38642572fc665a0034d85af7e08f23d9"
          "ca454bc6dd966f7708e617ff5598076a6d758de56e2477f2c0e9355e8eca26ad")
MANIFEST_SHA512 = ("cb8f0c6648a565768f920cbb32a426acc29e1a41172fce6b17e7d6fe9e48d1cc"
                   "8ca109467de82487638c17e12229d3b535189f7ec2a09957b2983ad8c46dfb46")


def check(lock=None):
    lock = read_json(LOCK) if lock is None else lock
    require(lock["dependencies"] == read_json(v06.LOCK)["dependencies"]
            and lock["version"] == "1.0.3" and len(lock["mods"]) == 1, "Residents version drift")
    mod = lock["mods"][0]
    require(mod["id"] == "wh_npcs" and mod["sides"] == list(TOTAL)
            and mod["number"] == lock["version"] and mod["license"] == "All Rights Reserved"
            and mod["filename"] == "wh_npcs-forge-1.20.1-1.0.3.jar"
            and (mod["project"], mod["release"]) == ("z3LQpsHg", "z6IB3dQA")
            and mod["source"] == "https://modrinth.com/mod/without-honor-npcs/version/" + mod["release"]
            and mod["download"] == "https://cdn.modrinth.com/data/{project}/versions/{release}/{filename}".format(**mod)
            and mod["fileSize"] == 6207573 and mod["sha1"] == SHA1 and mod["sha512"] == SHA512
            and mod["mods_toml"] == {"sha512": MANIFEST_SHA512, "ignored_line": 80},
            "WH distribution drift")
    require(mod["requires"] == {"minecraft": "[1.20.1]", "forge": "[47.3.19,)"}
            and mod["optional"] == {"ftbquests": "[2001.2.1,)"}
            and lock["dependencies"] == {"minecraft": "1.20.1", "forge": "47.4.32"},
            "WH requirements changed")
    for side, count in TOTAL.items():
        rows = v06.inventory(side)
        require(len(rows) == count and mod["filename"] not in rows
                and REPLACE | PROVIDERS <= rows.keys(), f"{side} baseline changed")
    return mod


def manifest(raw, meta):
    # This release has a non-UTF-8 byte in a comment. Pin the entire manifest before
    # dropping that one line in memory. The original JAR is copied byte for byte.
    require(hashlib.sha512(raw).hexdigest() == meta["sha512"], "Unexpected WH manifest")
    lines = raw.splitlines(keepends=True)
    require(meta["ignored_line"] == 80 and len(lines) >= 80 and lines[79].startswith(b"# "),
            "Unexpected WH comment")
    return tomllib.loads(b"".join(lines[:79] + lines[80:]).decode("utf8"))


def verify_wh(jar, mod):
    for algorithm in ("sha512", "sha1"):
        verify(jar, algorithm, mod[algorithm], mod["fileSize"])
    with zipfile.ZipFile(jar) as archive:
        info = manifest(archive.read("META-INF/mods.toml"), mod["mods_toml"])
    require(info["modLoader"] == "javafml" and info["license"] == mod["license"]
            and [(item["modId"], item["version"]) for item in info["mods"]] ==
            [(mod["id"], mod["number"])], "Unexpected WH JAR")
    deps = info["dependencies"][mod["id"]]
    require({d["modId"]: d["versionRange"] for d in deps if d["mandatory"]} == mod["requires"],
            "WH mandatory dependencies changed")
    optional = {d["modId"]: d["versionRange"] for d in deps if not d["mandatory"]}
    require(mod["optional"].items() <= optional.items(), "WH integration changed")


def stage(side, mods, jar, out, *, cache=None, wh_only=False, libraries=None, client_srg=None):
    mod = check()
    require(side in TOTAL and mods.is_dir() and jar.is_file(), "Check the side, mods and WH file")
    require(not out.exists() and not out.is_symlink() and not out.resolve().is_relative_to(mods.resolve()),
            "Choose a new directory outside the baseline mods folder")
    rows = v06.inventory(side)
    require({p.name for p in mods.iterdir() if p.suffix.lower() == ".jar"} == rows.keys(),
            f"Expected the unmodified 0.6.0 {side} JARs. Check side and duplicate WH files")
    verify_wh(jar, mod)
    v05.verify_folder(side, mods, rows=rows)
    target = out / "mods" / mod["filename"]
    if wh_only:
        target.parent.mkdir(parents=True)
        shutil.copyfile(jar, target)
        verify_wh(target, mod)
        return target

    cache = jar.parent if cache is None else cache
    libraries = mods.parent / "libraries" if libraries is None else libraries
    friends, releases = friend_pack.check(), order_releases.check()
    friend_pack.verify(cache, friends)
    order_releases.verify(cache, releases)
    files = friend_pack.overrides()
    additions = {m["filename"]: cache / m["filename"] for m in friends + releases}
    additions[mod["filename"]] = jar
    require(len(additions) == len(friends) + len(releases) + 1 and REPLACE <= rows.keys()
            and rows.keys().isdisjoint(additions), "Review duplicate or missing mods")
    # Build first. A failed compile leaves no apparent installable instance.
    with tempfile.TemporaryDirectory() as tmp:
        bridge = Path(tmp) / order_bridge.JAR
        classpath = [mods / name for name in sorted(PROVIDERS)] + list(additions.values())
        order_bridge.build(libraries, classpath, bridge, client_srg=client_srg)
        target.parent.mkdir(parents=True)
        shutil.copyfile(bridge, target.parent / bridge.name)
    for name in sorted(rows.keys() - REPLACE):
        shutil.copyfile(mods / name, target.parent / name)
        sha, size = rows[name]
        verify(target.parent / name, "sha512", sha, size)
    for name, path in additions.items():
        shutil.copyfile(path, target.parent / name)
    verify_wh(target, mod)
    friend_pack.verify(target.parent, friends)
    order_releases.verify(target.parent, releases)
    for path in files:
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(friend_pack.OVERRIDES / path, out / path)
    friend_pack.overrides(out)
    resident_orders.write(out)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("side", choices=["check", *TOTAL])
    parser.add_argument("mods", nargs="?", type=Path)
    parser.add_argument("--jar", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--libraries", type=Path, help="Installed Forge 47.4.32 server libraries")
    parser.add_argument("--client-srg", type=Path, help="Installed Forge 1.20.1 client SRG jar (compile only)")
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--cache", type=Path, help="Friends and orders JAR directory (default: next to WH)")
    options.add_argument("--wh-only", action="store_true", help="Stage just WH for comparison")
    args = parser.parse_args()
    try:
        if args.side == "check":
            if args.mods or args.jar or args.out or args.cache or args.wh_only or args.libraries or args.client_srg:
                parser.error("check takes no paths")
            records = [check(), *friend_pack.check(), *order_releases.check()]
            friend_pack.overrides()
            resident_orders.files()
            visitor_catalog.catalog()
            print(*(m["filename"] for m in records), order_bridge.JAR, sep="\n")
            delta = len(records) + 1 - len(REPLACE)
            print(" / ".join(f"{n + delta} {side}" for side, n in TOTAL.items()))
        elif args.mods and args.jar and args.out:
            stage(args.side, args.mods, args.jar, args.out, cache=args.cache,
                  wh_only=args.wh_only, libraries=args.libraries, client_srg=args.client_srg)
            print("Staged", "WH only" if args.wh_only else "full mods directory and config overlay",
                  "in", args.out)
            print("Use paper on a bell and a bed while sneaking. See residents/README.md.")
        else:
            parser.error("expected MODS --jar WH_FILE --out NEW_DIRECTORY")
    except (ValueError, OSError, zipfile.BadZipFile) as exc:
        parser.error(str(exc))
