"""Record the six offline regressions or audit an already stopped isolated pair."""
import argparse
import hashlib
import os
import re
import subprocess
import tomllib

import alpha
from pack import ROOT, read_json, require
from prepare import verify
from v05 import BASE, GATE, LOCK, PACK, dump, isolated, verify_folder


def regress(out):
    out.mkdir(exist_ok=False)
    results = {}
    for name, args, minimum in [("test_pack", ["-v"], 23), ("test_v04", ["-v"], 6),
                                ("test_v05", ["-v"], 12), ("pack", ["check"], 0),
                                ("v05", ["check"], 0), ("art", [], 0)]:
        script = "docs/wintertown/quest-art/verify.py" if name == "art" else f"tools/{name}.py"
        cmd = ["py", "-3", "-B", script, *args]
        env = dict(os.environ, TMP=str(out), TEMP=str(out), PYTHONIOENCODING="utf-8")
        log = out / f"{name}.log"
        with log.open("xb") as stream:
            run = subprocess.run(cmd, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT)
        text = log.read_text("utf8", errors="replace")
        ran = re.search(r"Ran (\d+) tests?", text)
        passed = int(ran[1]) if ran and re.search(r"^OK\s*$", text, re.M) else 0
        if not minimum:
            passed = int(run.returncode == 0)
        ok = run.returncode == 0 and passed >= max(1, minimum)
        results[name] = dict(command=cmd, exit=run.returncode, passed=passed,
                             required=max(1, minimum), log=str(log), ok=ok)
        print(name, run.returncode, passed, log)
    dump(out / "tests.json", results)
    require(all(r["ok"] for r in results.values()), "See regression logs")


def audit(client, server, out):
    out.mkdir(exist_ok=False)
    lock = read_json(LOCK)
    results = {}
    for side, dest in (("client", client), ("server", server)):
        report = verify_folder(side, dest / "mods")
        require(report["sha512"] == read_json(dest / "sha512.json"), "Installed hashes changed")
        report["added"] = sum(side in m["sides"] for m in lock["mods"])
        report["total"] = len(report["sha512"])
        book_dir = dest / "config/ftbquests/quests"
        if side == "client":
            report["quests"] = alpha.check_book(book_dir, adventure=True)
        else:
            # FTB serializes the server copy as native SNBT after loading it.
            for path in (client / "config/ftbquests/quests/chapters").glob("*.snbt"):
                text = (book_dir / "chapters" / path.name).read_text("utf8")
                ids = r'"?id"?\s*:\s*"([0-7][0-9A-F]{15})"'
                require(sorted(re.findall(ids, text)) ==
                        sorted(re.findall(ids, path.read_text("utf8"))), path.name)
                for q in read_json(path)["quests"]:
                    for task in q["tasks"]:
                        if task["type"] == "advancement":
                            require(task["advancement"] in text, task["id"])
            count = re.search(r"13 chapters, (\d+) quests", (server / "console.log").read_text(
                "utf8", errors="replace"))
            require(count and int(count[1]) == results["client"]["quests"], "FTB runtime count")
            report["quests"] = int(count[1])
        configs = [BASE / "config"]
        if side == "client":
            configs.append(BASE / "client")
            for m in lock["resourcepacks"]:
                verify(dest / "resourcepacks" / m["filename"], "sha512", m["sha512"], m["fileSize"])
                require("file/" + m["filename"] in (dest / "options.txt").read_text("utf8"), "HUD")
        report["configs"] = {}
        for base in configs:
            for src in base.rglob("*.toml"):
                key = src.relative_to(base).as_posix()
                installed = dest / "config" / key
                require(tomllib.loads(installed.read_text("utf8")) ==
                        tomllib.loads(src.read_text("utf8")), key)
                report["configs"][key] = hashlib.sha512(installed.read_bytes()).hexdigest()
        packs = dest / "config/paxi"
        require(read_json(packs / "datapack_load_order.json")["loadOrder"] ==
                ["wintertown", "wintertown_create", PACK.name], "Paxi order")
        active = packs / "datapacks" / PACK.name
        report["pack"] = {f.relative_to(active).as_posix(): hashlib.sha512(f.read_bytes()).hexdigest()
                          for f in active.rglob("*") if f.is_file()}
        for src in PACK.rglob("*"):
            if src.is_file():
                require(src.read_bytes() == (active / src.relative_to(PACK)).read_bytes(), str(src))
        for key, tier in read_json(BASE / "tables.json").items():
            ns, name = key.split(":")
            pool = read_json(active / f"data/{ns}/loot_tables/{name}.json")["pools"][-1]
            require(pool["name"] == "wintertown_adventure"
                    and f"tier_{tier}_" in pool["entries"][0]["name"], key)
        results[side] = report
        print(side, report["added"], report["total"], len(report["edges"]), report["quests"])
    require(results["client"]["pack"] == results["server"]["pack"], "Paxi content mismatch")
    trial = read_json(GATE / "trial.json")
    rejected = GATE / "runs/trial"
    verify(rejected / "mods" / trial["filename"], "sha512", trial["sha512"], trial["fileSize"])
    require("geckolib/animatable/GeoItem" in (rejected / "console.log").read_text(errors="replace")
            and all(trial["filename"] not in s["sha512"] for s in results.values()), "Trial exclusion")
    process = read_json(server / "process.json")
    log = (server / "console.log").read_text("utf8", errors="replace")
    require(process["done"] in log and process["exit"] == 0 and process["sent"][-1] == "stop"
            and "All dimensions are saved" in log and "Stopping server" in log, "Shutdown")
    for key in ("wintertown (paxi)", "wintertown_create (paxi)", "wintertown_adventure (paxi)",
                "452 quests", "mobGriefing is currently set to: true",
                'LootTable: "wintertown_adventure:chests/naga"', 'LootTable: "wintertown_adventure:chests/twilight_crown_reward"',
                *[f"#{k} has 1 [wt_seen]" for k in ("guard", "phase", "ritual", "stun")]):
        require(key in log, key)
    require(not re.search(r"wt_\w+_leak|Unknown function|Failed to load function|Parsing error loading"
                          r"|Couldn't parse loot table|/FATAL\]", log, re.I), "Inspect console")
    book = read_json(GATE / "catalog/catalog.json")
    md = (GATE / "catalog/catalog.md").read_text("utf8")
    require(book["server"] == str(server) and len(book["bosses"]) == 30, "Catalog source")
    require(all(row["id"] in md for group in book["registered"].values() for row in group)
            and all(row["id"] in md for row in book["loot_tables"])
            and all(k in md for source in book["zh_cn"].values() for k in source), "Catalog coverage")
    dump(out / "audit.json", dict(sides=results, server=str(server), client=str(client),
                                  trial=trial, done=process["done"], exit=process["exit"],
                                  errors=[l for l in log.splitlines() if "/ERROR]" in l],
                                  evidence="Console fixtures only. Natural triggers and client AV pending."))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("regress", "audit"))
    parser.add_argument("out")
    parser.add_argument("--client", default="client2")
    parser.add_argument("--server", default="final2")
    args = parser.parse_args()
    dest = isolated(GATE / args.out)
    if args.action == "regress":
        regress(dest)
    else:
        audit(isolated(GATE / args.client), isolated(GATE / "runs" / args.server), dest)
