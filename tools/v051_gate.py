"""Launch once in a fresh isolated directory. Capture errors even if the probe fails."""
import argparse
import re
import subprocess
import time
import tomllib
import zipfile
from pathlib import Path

import v051
from pack import require, read_json
from v05 import dump
from extract_catalog import registry


def run(server):
    v051.isolated(server)
    require(not (server / "console.log").exists() and not (server / "registry.request").exists()
            and not (server / "WinterTownTrial/level.dat").exists(), "Use a fresh server")
    props = (server / "server.properties").read_text().splitlines()
    require("server-ip=127.0.0.1" in props and "level-name=WinterTownTrial" in props, "Local only")
    for side, dest in [("client", v051.GATE / "client"), ("server", server)]:
        hashes = v051.audit(side, dest)["sha512"]
        require(hashes == read_json(dest / "sha512.json"), side)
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


def audit(server):
    record = read_json(server / "process.json")
    text = (server / "console.log").read_text("utf8", errors="replace")
    require(record["done"] and record["done"] in text and record["exit"] == 0
            and record["sent"] == ["datapack list enabled", "stop"]
            and all(s in text for s in ["Stopping server", "All dimensions are saved", "47.4.32",
                "15 chapters, 594 quests", "wintertown (paxi)", "wintertown_create (paxi)",
                "wintertown_adventure (paxi)"]), "Incomplete start or shutdown")
    world = server / "WinterTownTrial"
    config = world / "serverconfig/solcarrot-server.toml"
    require(tomllib.loads(config.read_text("utf8")) ==
            tomllib.loads((server / v051.CONFIG).read_text("utf8")), "Effective config")
    ids = registry(world / "level.dat")
    observed = {"item": set(), "block": set()}
    for line in (server / "registry.tsv").read_text("utf8").splitlines():
        kind, key, _ = line.split("\t", 2)
        if kind in observed:
            observed[kind].add(key)
    for k in observed:
        require(ids[k] == observed[k], f"Registry mismatch {k} {len(ids[k] ^ observed[k])}")
    errors = [line for line in text.splitlines() if "/ERROR]" in line or "/FATAL]" in line]
    dump(server / "audit.json", dict(record=record, counts={k: len(v) for k, v in observed.items()},
                                     errors=errors))
    require(not re.search(r"/FATAL]|Parsing error loading|Couldn't parse loot table|Failed to load function"
                          r"|/ERROR].*(recipe|mixin)", text, re.I), "Inspect server errors")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", default="server", nargs="?")
    parser.add_argument("--audit", action="store_true")
    parser.add_argument("--regress", action="store_true")
    args = parser.parse_args()
    if args.regress:
        from v05_gate import regress
        regress(v051.isolated(v051.GATE / "evidence" / args.name),
                extra=[("test_v051", ["-v"], 10), ("v051", ["check"], 0),
                       ("v051_schematics", ["check"], 0)])
    else:
        (audit if args.audit else run)(v051.isolated(v051.GATE / args.name))
