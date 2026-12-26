"""Generate/check Create structures, verify s6 data, or stage into a package root."""
import argparse
import gzip
import json
from pathlib import Path

from pack import ROOT, read_json, require
from test_v051 import decode
from v051 import GATE
from v051_schematics import sha, state, structure
from v06_create_guide import GUIDE, PLACE, materials
from v06_create_layouts import layouts
from v06_create_physics import INPUTS, audit

SRC = ROOT / "client/schematics/wintertown_create"
REF = ROOT / "v06/create_states.json"
JAR = "create-1.20.1-6.0.8.jar"


def extract(server):
    keys = {k for b in layouts() for k, _ in b.cells.values()}
    raw = (server / "registry.tsv").read_bytes()
    digest = sha((server / "mods" / JAR).read_bytes())
    require(digest == read_json(server / "sha512.json")[JAR] ==
            read_json(ROOT / "v051/states.json")["server_jars"][JAR], "Create jar drift")
    states = {}
    for line in raw.decode().splitlines():
        kind, key, *fields = line.split("\t")
        if kind == "block" and key in keys:
            _, default, options = fields
            states[key] = dict(default=state(key, default),
                               states=[state(key, t) for t in options[1:-1].split(", ")])
    require(states.keys() == keys, f"Missing blocks {keys-states.keys()}")
    return dict(source="LifeProbe s6 / 1.20.1 / Forge 47.4.32 / Create 6.0.8",
                registry_sha512=sha(raw), create_sha512=digest, blocks=states)


def safe(path):
    require(path.is_absolute() and path.resolve() == path and not path.is_symlink() and
            ".minecraft" not in str(path).lower() and "saves" not in path.parts, str(path))


def templates(folder=SRC, generate=False):
    states = read_json(REF)["blocks"]
    report = {}
    if generate:
        safe(folder)
        folder.mkdir(parents=True, exist_ok=True)
    for i, (b, notes) in enumerate(zip(layouts(), GUIDE, strict=True), 1):
        raw, obj = structure(b, states)
        path = folder / b.name
        if generate and not path.exists():
            with path.open("xb") as stream:
                stream.write(gzip.compress(raw, mtime=0))
        safe(path)
        data = path.read_bytes()
        unpacked = gzip.decompress(data)
        stored = decode(unpacked)
        flow = audit(i, stored, states)
        require(len(data) < 262144 and raw == unpacked and stored == obj, f"Layout drift {b.name}")
        title, tools, *steps = notes
        row = {"名称": title, "尺寸": stored["size"], "方块数": len(stored["blocks"]),
               "实体数": len(stored["entities"]), "合法状态数": len(stored["palette"]),
               "材料清单": materials(stored), "另备": tools, "摆放与启动": [PLACE, *steps],
               "动力输入坐标" if 2 <= i <= 10 else "动力源或引擎轴坐标": INPUTS[i],
               "校验": "静态通过，打印与连续运行待实测", "sha512": sha(data)}
        if flow:
            row["理论供水每刻毫桶"] = flow
        report[b.name] = row
    manifest = folder / "manifest.json"
    safe(manifest)
    require({p.name for p in folder.glob("*.nbt")} == report.keys(), "Unexpected blueprint")
    serialized = json.dumps(report, ensure_ascii=False, indent=2)
    if generate and not manifest.exists():
        with manifest.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(serialized+"\n")
    require(read_json(manifest) == json.loads(serialized), "Manifest drift")
    return report


def stage(client, source=SRC):
    """Caller passes the staging root. Preflight all collisions before writing any files."""
    target = client / "schematics"
    safe(target)
    report = templates(source)
    files = {target / name: (source / name).read_bytes() for name in report}
    for path, data in files.items():
        safe(path)
        require(not path.exists() or path.is_file() and path.read_bytes() == data, f"Collision {path}")
    target.mkdir(parents=True, exist_ok=True)
    for path, data in files.items():
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
        require(path.read_bytes() == data, f"Copy failed {path}")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["generate", "check", "stage"])
    parser.add_argument("--source", type=Path, default=SRC)
    parser.add_argument("--client", type=Path)
    parser.add_argument("--live", action="store_true", help="Compare against the read-only s6 export")
    args = parser.parse_args()
    if args.live:
        require(extract(GATE / "s6") == read_json(REF), "s6 registry drift")
    if args.action == "stage":
        require(args.client, "Supply absolute --client packaging root")
        result = stage(args.client, args.source)
    else:
        result = templates(args.source, args.action == "generate")
    for name, row in result.items():
        print(name, row["尺寸"], row["方块数"], row["合法状态数"])
    print("states", sum(r["合法状态数"] for r in result.values()))
