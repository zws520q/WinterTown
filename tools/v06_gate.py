"""Audit a stopped s7 server, staged client and their exported evidence without starting Minecraft."""
import hashlib
import argparse
from pathlib import Path
from itertools import combinations
import json
import re
import tomllib
import zipfile

import alpha
import v05
import v06
from pack import read_json, require


def verify_release(gate):
    releases = {}
    for path in (gate / "meta").glob("*.json"):
        # Modrinth project version lists are arrays. Ignore unrelated GitHub/search responses.
        with path.open("rb") as stream:
            if not stream.read(64).lstrip().startswith(b"["):
                continue
        data = read_json(path)
        if isinstance(data, list):
            releases.update({m["id"]: m for m in data if isinstance(m, dict) and "files" in m})
    result = {}
    for m in read_json(v06.LOCK)["mods"]:
        release = releases[m["release"]]
        require(release["project_id"] == m["project"] and "1.20.1" in release["game_versions"]
                and "forge" in release["loaders"] and release["loaders"] == m["loaders"], m["id"])
        [f] = [j for j in release["files"] if j["filename"] == m["filename"]]
        require(f["hashes"]["sha512"] == m["sha512"] and f["size"] == m["fileSize"]
                and f["url"] == m["download"], m["filename"])
        result[m["id"]] = dict(version=release["version_number"], channel=release["version_type"],
                               metadata="https://api.modrinth.com/v2/version/" + release["id"],
                               file=f["url"], sha512=f["hashes"]["sha512"], sides=m["sides"],
                               dependencies=m["dependencies"])
    return result


def client_static(client):
    classes, configs = {}, {}
    for prefix in ("Forgematica-", "MaFgLib-", "embeddium-", "create-1.20.1-"):
        [jar] = list((client / "mods").glob(prefix + "*.jar"))
        with zipfile.ZipFile(jar) as z:
            classes[jar.name] = {k for k in z.namelist() if k.endswith(".class") and "/" in k}
            configs[jar.name] = {}
            for path in z.namelist():
                if "/" not in path and "mixin" in path and path.endswith(".json") and "refmap" not in path:
                    raw = json.loads(z.read(path))
                    configs[jar.name][path] = {k: raw.get(k) for k in ("required", "package", "client", "mixins")}
    return dict(configs=configs, common_classes={a+" / "+b: sorted(classes[a] & classes[b])
                for a, b in combinations(classes, 2)}, limits="静态类名与 Mixin 声明核对，未运行客户端注入、渲染或热键。")


def verify_kills(server):
    registered = set((server / "runtime-advancements.txt").read_text("utf8").splitlines())
    expected = {"ancient_aether": "mutated_aechor_plant", "deep_aether": "eots_controller",
                "lost_aether_content": "aerwhale_king"}
    kills = {}
    for key in alpha.AETHER_KILLS:
        namespace, path = key.split(":")
        [jar] = (server / "mods").glob(namespace + "-*.jar")
        with zipfile.ZipFile(jar) as z:
            data = json.loads(z.read(f"data/{namespace}/advancements/{path}.json"))
        [criterion] = data["criteria"].values()
        entity = namespace + ":" + expected[namespace]
        require(key in registered and criterion == {
            "trigger": "minecraft:player_killed_entity",
            "conditions": {"entity": [{"condition": "minecraft:entity_properties",
                                       "entity": "this", "predicate": {"type": entity}}]},
        }, key)
        kills[key] = entity
    return kills


def audit(gate, report_path=None):
    server, client = gate / "s7", gate / "client"
    evidence = gate / "evidence"
    snapshot = read_json(v06.LOCK.with_name("registry.json"))
    summary = dict(releases=verify_release(gate), static=client_static(client), runs={}, inventories={})
    for side, dest in (("client", client), ("server", server)):
        rows = v06.inventory(side)
        # The archived client was staged before the drop-rendering hotfix.
        if side == "client":
            legacy = v06.excluded_client_jars(read_json(v06.LOCK))
            original = v06.v051.inventory("client")
            old_files = {path.name for path in (dest / "mods").glob("*.jar")}
            if old_files == rows.keys() | legacy:
                rows.update({name: original[name] for name in legacy})
                summary["historical_client_only"] = sorted(legacy)
        actual = v05.verify_folder(side, dest / "mods", rows=rows)["sha512"]
        require(actual == read_json(dest / "sha512.json"), side)
        if side == "server":
            require(actual == snapshot["server"], "Probe and installed JARs differ")
        summary["inventories"][side] = actual
        require(read_json(dest / "config/paxi/datapack_load_order.json")["loadOrder"] ==
                ["wintertown", "wintertown_create", "wintertown_adventure", "wintertown_aether_compat"], side)
        [cookery] = [m for m in read_json(v06.LOCK)["mods"] if m["id"] == v06.COOKERY]
        expected = dict(v06.crafting_overrides(dest / "mods" / cookery["filename"]))
        pack = dest / v06.COMPAT
        actual_recipes = {p.relative_to(pack).as_posix(): read_json(p)
                          for p in (pack / "data" / v06.COOKERY / "recipes").rglob("*.json")}
        require(actual_recipes == expected, f"{side} cookery overrides")
    for file, expected in snapshot["probe_sha512"].items():
        require(hashlib.sha512((server / file).read_bytes()).hexdigest() == expected, file)
    summary["kill_advancements"] = verify_kills(server)
    summary["source_quests"] = alpha.check_book()
    # The stopped s7 log captures the pre-expansion 1042-quest snapshot.
    # It proves registry loading only, not in-game acceptance of today's book.
    for run, log in (("process.json", "console.log"), ("final-process.json", "final.log")):
        report = read_json(server / run)
        text = (server / log).read_text("utf8", errors="replace")
        require(report["exit"] == 0 and report["done"] in text and "All dimensions are saved" in text
                and "18 chapters, 1042 quests" in text and "wintertown_aether_compat" in text, run)
        errors = [line for line in text.splitlines() if re.search("/(ERROR|FATAL)", line)]
        require(all(("RuntimeDistCleaner" in line and "gui/screens/Screen" in line) or
                    "File /things/.mcassetsroot" in line for line in errors), log)
        require(not re.search(r"Feature order cycle|Exception generating|Failed to (?:load registries|place feature)|"
                              r"Exception ticking world|Error loading registry|Errors in registry", text, re.I), log)
        summary["runs"][log] = dict(done=report["done"], exit=report["exit"], errors=errors)
    chunks = read_json(server / "chunks.json")
    dims = {s.split("\t")[1] for s in (server / "world.tsv").read_text("utf8").splitlines()
            if s.startswith("dimension\t")}
    require(len(dims) == 7 and {r["dimension"] for r in chunks} == dims and all(
        r["status"] == "minecraft:full" and re.fullmatch("[a-f0-9]{64}", r["sha256"]) for r in chunks), "Chunks")
    cfg = tomllib.loads((server / "config/explorerscompass-common.toml").read_text("utf8"))
    summary.update(samples=chunks, compass_config=cfg, dimensions=sorted(dims))
    v05.dump(report_path or evidence / "audit.json", summary)
    print("Verified releases", len(summary["releases"]), "client/server",
          *(len(items) for items in summary["inventories"].values()), "dimensions", len(dims), "samples", len(chunks))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path)
    audit(v06.GATE, parser.parse_args().report)
