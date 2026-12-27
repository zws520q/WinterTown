"""Launch once in a fresh isolated directory. Capture errors even if the probe fails."""
import argparse
import re
import subprocess
import time
import tomllib
import zipfile
from pathlib import Path

import alpha
import v051
import v05
import v05_book
import v051_schematics as bp
from pack import require, read_json
from v05 import dump
from extract_catalog import registry

CLIENT = v051.GATE / "client-v052-rc"


def client_audit():
    client = v051.isolated(CLIENT)
    hashes = v051.audit("client", client)["sha512"]
    require(len(hashes) == 109 and hashes == read_json(client / "sha512.json"), "Client JARs")
    report = v05.verify_client(client, read_json(v05.LOCK))
    require((report["chapters"], report["quests"]) == (18, 1042), "Client book")
    report["schematics"] = bp.templates(read_json(bp.STATES), client / bp.REL)
    require(report["schematics"] == bp.check() and len(report["schematics"]) == 6, "Starter blueprints")
    report.update(jars=len(hashes), path=str(client), mode="staging only")
    dump(client / "audit.json", report)
    print("Client staging", client, report["jars"], report["chapters"], report["quests"],
          report["enabled"], "BOM", report["bom"], "blueprints", len(report["schematics"]))


def quest_log(text):
    count = "18 chapters, 1042 quests"
    loaded = [line for line in text.splitlines()
              if "[FTB Quests/]: Loaded " in line and " chapters," in line]
    require(len(loaded) == 1 and f", {count}," in loaded[0], "Unexpected FTB quest load")
    bad = re.compile(r"(?i)(?:snbt|ftb[ _]?quests|quest(?:s| file)?).*(?:exception|error|failed|couldn.t)"
                     r"|(?:exception|error|failed|couldn.t|unable to).*(?:snbt|ftb[ _]?quests|quest file)")
    errors = [line for line in text.splitlines() if bad.search(line)]
    require(not errors, f"SNBT/quest errors: {errors[:2]}")
    return dict(loaded=loaded[0], snbt_errors=len(errors))


def run(server, *, exercise=None):
    v051.isolated(server)
    require(not (server / "console.log").exists() and not (server / "registry.request").exists()
            and not (server / "WinterTownTrial/level.dat").exists(), "Use a fresh server")
    props = (server / "server.properties").read_text().splitlines()
    require("server-ip=127.0.0.1" in props and "level-name=WinterTownTrial" in props, "Local only")
    client_audit()
    v05_book.overlay(server / "config/ftbquests/quests")
    hashes = v051.audit("server", server)["sha512"]
    require(len(hashes) == 101 and hashes == read_json(server / "sha512.json"), "Server JARs")
    src = Path(__file__).with_name("LifeProbe.java")
    build = server / "probe"
    build.mkdir()
    subprocess.run(["javac", "--release", "17", "-d", build, src], check=True)
    with zipfile.ZipFile(server / "probe.jar", "x") as z:
        z.writestr("META-INF/MANIFEST.MF", "Manifest-Version: 1.0\nPremain-Class: LifeProbe\n\n")
        z.write(build / "LifeProbe.class", "LifeProbe.class")
    cmd = ["java", "-javaagent:probe.jar", "-Xms1G", "-Xmx6G", "-XX:ActiveProcessorCount=4",
           "-Djava.io.tmpdir=" + str(server),
           "@libraries/net/minecraftforge/forge/1.20.1-47.4.32/win_args.txt", "nogui"]
    if exercise:
        cmd.insert(2, "-javaagent:trial.jar")
    log = server / "console.log"
    record = dict(command=cmd, cwd=str(server), log=str(log), sent=[], done=None)
    started = time.monotonic()
    with log.open("xb") as f, subprocess.Popen(cmd, cwd=server, stdin=subprocess.PIPE,
                                                stdout=f, stderr=subprocess.STDOUT) as proc:
        def send(command):
            proc.stdin.write((command + "\n").encode())
            proc.stdin.flush()
            record["sent"].append(command)

        try:
            while proc.poll() is None and time.monotonic() - started < 480:
                time.sleep(1)
                if record["done"] is None:
                    match = re.search(r"Done \(([\d.]+)s\)!", log.read_text("utf8", errors="replace"))
                    if match:
                        record.update(done=match[0], elapsed=round(time.monotonic() - started, 2))
                        send("datapack list enabled")
                        (server / "registry.request").touch()
                elif any((server / name).exists() for name in ("registry.tsv", "probe.error")):
                    time.sleep(2)
                    if exercise and (server / "registry.tsv").exists():
                        exercise(server, send)
                    break
        finally:
            if proc.poll() is None:
                send("stop")
            try:
                proc.wait(timeout=120)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            record.update(exit=proc.returncode, total=round(time.monotonic() - started, 2))
            dump(server / "process.json", record)
            print(record)
    audit(server)


def collection_audit(server, items):
    pack = server / "config/paxi/datapacks/wintertown_adventure"
    root = pack / "data/wintertown_adventure/advancements/collection"
    live = set((server / "runtime-advancements.txt").read_text("utf8").splitlines())
    prefix = "wintertown_adventure:collection/"
    milestones = {f"{prefix}{chapter}_{n}" for chapter in v05_book.COLLECTIONS for n in (25, 50, 75, 100)}
    seen = set()
    # FTB rewrites the installed JSON subset to general SNBT on shutdown.
    # overlay() checked the staged bytes before boot. Reconcile persistent IDs as well.
    book = server / "config/ftbquests/quests/chapters"
    pattern = r'"?id"?\s*:\s*"([0-7][0-9A-F]{15})"'
    for src in (alpha.BOOK / "chapters").glob("*.snbt"):
        require(sorted(re.findall(pattern, (book / src.name).read_text("utf8"))) ==
                sorted(re.findall(pattern, src.read_text("utf8"))), f"FTB ID mismatch: {src.name}")
    for path, value in v05_book.collection_entries(alpha.BOOK, pack):
        item = value["criteria"]["found"]["conditions"]["items"][0]["items"][0]
        require(item in items and read_json(path) == value, f"Missing or incorrect tracker: {item}")
        seen.add(prefix + path.relative_to(root).with_suffix("").as_posix())
    require(len(milestones) == 16 and len(seen) == 815 and
            {key for key in live if key.startswith(prefix)} == milestones | seen, "Live collection IDs")
    return dict(milestones=sorted(milestones), seen=len(seen))


def audit(server):
    record = read_json(server / "process.json")
    text = (server / "console.log").read_text("utf8", errors="replace")
    quests = quest_log(text)
    require(record["done"] and record["done"] in text and record["exit"] == 0
            and record["sent"] in (["datapack list enabled", "stop"], ["datapack list enabled", "reload", "stop"])
            and all(s in text for s in ["Stopping server", "All dimensions are saved", "47.4.32",
                "wintertown (paxi)", "wintertown_create (paxi)",
                "wintertown_adventure (paxi)"]), "Incomplete start or shutdown")
    world = server / "WinterTownTrial"
    config = world / "serverconfig/solcarrot-server.toml"
    effective = tomllib.loads(config.read_text("utf8"))
    require(effective == tomllib.loads((server / v051.CONFIG).read_text("utf8"))
            == tomllib.loads((v051.BASE / v051.CONFIG).read_text("utf8")), "Effective config")
    milestones = effective["milestones"]
    require(milestones["baseHearts"] == 10 and milestones["heartsPerMilestone"] == 1
            and len(milestones["milestones"]) == 10, "Carrot cap")
    ids = registry(world / "level.dat")
    observed = {"item": set(), "block": set()}
    for line in (server / "registry.tsv").read_text("utf8").splitlines():
        kind, key, _ = line.split("\t", 2)
        if kind in observed:
            observed[kind].add(key)
    for k in observed:
        require(ids[k] == observed[k], f"Registry mismatch {k} {len(ids[k] ^ observed[k])}")
    errors = [line for line in text.splitlines() if "/ERROR]" in line or "/FATAL]" in line]
    collection = collection_audit(server, observed["item"])
    dump(server / "audit.json", dict(record=record, counts={k: len(v) for k, v in observed.items()},
                                     quests=quests, milestones=milestones, errors=errors, collection=collection))
    require(not re.search(r"/FATAL]|Parsing error loading|Couldn't parse loot table|Failed to load function"
                          r"|/ERROR].*(recipe|mixin)", text, re.I), "Inspect server errors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", default="s6", nargs="?")
    parser.add_argument("--client-audit", action="store_true")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--regress", action="store_true")
    args = parser.parse_args()
    if args.client_audit:
        client_audit()
    elif args.regress:
        from v05_gate import regress
        regress(v051.isolated(v051.GATE / "evidence" / args.name),
                extra=[("test_v051", ["-v"], 10), ("v051", ["check"], 0),
                       ("v051_schematics", ["check"], 0)])
    else:
        (audit if args.audit else run)(v051.isolated(v051.GATE / args.name))
