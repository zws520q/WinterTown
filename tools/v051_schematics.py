"""Generate deterministic Java 1.20.1 Structure templates and check exact Forge states."""
import argparse
import gzip
import hashlib
import re
import struct
from pathlib import Path

from pack import ROOT, read_json, require
from v05 import dump
from v051 import BASE, GATE, isolated
from v051_layouts import layouts

REL = Path("schematics/wintertown_starter")
SRC = ROOT / "client" / REL
STATES = BASE / "states.json"
MANIFEST = "manifest.json"


def sha(data):
    return hashlib.sha512(data).hexdigest()


def string(value):
    raw = value.encode("ascii")
    return struct.pack(">H", len(raw)) + raw


def tag(value):
    if isinstance(value, float):
        return b"\x06", struct.pack(">d", value)
    if isinstance(value, int):
        return b"\x03", struct.pack(">i", value)
    if isinstance(value, str):
        return b"\x08", string(value)
    if isinstance(value, list):
        children = [tag(x) for x in value]
        kind = children[0][0] if children else b"\x0a"
        require(all(k == kind for k, _ in children), "Mixed NBT list")
        return b"\x09", kind + struct.pack(">i", len(value)) + b"".join(v for _, v in children)
    out = bytearray()
    for key, child in value.items():
        kind, data = tag(child)
        out.extend(kind + string(key) + data)
    return b"\x0a", bytes(out) + b"\0"


def structure(layout, states):
    palette, blocks = [], []
    size = [1 + max(pos[i] for pos in layout.cells) for i in range(3)]
    for pos, (key, changes) in sorted(layout.cells.items(), key=lambda pair: pair[0][1]):
        ref = states[key]
        props = ref["default"] | changes
        # Check a whole state, including omitted defaults, against the online enumeration.
        require(props in ref["states"], f"{layout.name}: {key} {props}")
        entry = {"Name": key}
        if props:
            entry["Properties"] = props
        if entry not in palette:
            palette.append(entry)
        blocks.append(dict(pos=list(pos), state=palette.index(entry)))
    obj = dict(DataVersion=3465, size=size, palette=palette, blocks=blocks,
               entities=getattr(layout, "entities", []))
    kind, payload = tag(obj)
    return kind + string("") + payload, obj


def state(key, value):
    match = re.fullmatch(r"Block\{" + re.escape(key) + r"\}(?:\[([^]]+)\])?", value)
    require(match, value)
    return dict(s.split("=") for s in match[1].split(",")) if match[1] else {}


def extract(server):
    keys = {k for layout in layouts() for k, _ in layout.cells.values()}
    raw = (server / "registry.tsv").read_bytes()
    selected = {}
    for line in raw.decode().splitlines():
        kind, key, *rest = line.split("\t")
        if kind != "block" or key not in keys:
            continue
        _, default, options = rest
        values = [state(key, value) for value in options[1:-1].split(", ")]
        selected[key] = dict(default=state(key, default), states=values)
    require(selected.keys() == keys, str(keys - selected.keys()))
    return dict(source="Forge 47.4.32 / LifeProbe / Block.m_49965_().m_61056_()",
                registry_sha512=sha(raw), server_jars=read_json(server / "sha512.json"),
                blocks=selected)


def templates(ref, folder, generate=False):
    report = {}
    for layout in layouts():
        raw, obj = structure(layout, ref["blocks"])
        path = folder / layout.name
        if generate:
            path.write_bytes(gzip.compress(raw, mtime=0))
        data = path.read_bytes()
        require(len(data) < 256 * 1024 and gzip.decompress(data) == raw, layout.name)
        report[path.name] = dict(size=obj["size"], blocks=len(obj["blocks"]),
                                 valid=len(obj["palette"]), palette=len(obj["palette"]),
                                 sha512=sha(data))
    if generate:
        dump(folder / MANIFEST, report)
    require(report == read_json(folder / MANIFEST), "Manifest mismatch")
    return report


def check(server=None):
    ref = read_json(STATES)
    if server:
        live = extract(server)
        # Forge may iterate unrelated entries in a different order between boots.
        if live["registry_sha512"] != ref["registry_sha512"]:
            original = (GATE.with_name("v051-gate") / "final/registry.tsv").read_bytes()
            require(sha(original) == ref["registry_sha512"] and sorted(original.splitlines()) ==
                    sorted((server / "registry.tsv").read_bytes().splitlines()), "Registry drift")
        require(live["server_jars"] == ref["server_jars"] and live["blocks"] == ref["blocks"],
                "Regenerate against installed Forge states")
    return templates(ref, SRC)


def stage(client):
    """Never overwrite or remove an existing player file, including a managed-name collision."""
    report = check()
    dest = client / REL
    require(client.is_absolute() and dest.resolve() == dest and not dest.is_symlink(), str(dest))
    targets = {dest / name: (SRC / name).read_bytes() for name in [*report, MANIFEST]}
    for path, data in targets.items():
        require(path.resolve() == path and not path.is_symlink() and
                (not path.exists() or (path.is_file() and path.read_bytes() == data)), str(path))
    dest.mkdir(parents=True, exist_ok=True)
    for path, data in targets.items():
        if not path.exists():
            with path.open("xb") as stream:
                stream.write(data)
    return templates(read_json(STATES), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["generate", "check", "stage"])
    parser.add_argument("--server", default="s6")
    parser.add_argument("--v06", action="store_true", help="Check the full 0.6 server against the original states")
    parser.add_argument("--offline", action="store_true", help="Check only the committed registry snapshot")
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    gate = GATE
    if args.offline:
        require(args.action == "check" and not args.v06, "Offline checks use only the committed registry")
        server = None
    elif args.v06:
        import v06
        require(args.action == "check", "0.6 supports read-only verification")
        gate = v06.GATE
        server = isolated(gate / "s7", gate)
    else:
        server = isolated(GATE / args.server)
    if args.action == "generate":
        snapshot = extract(server)
        target = isolated(GATE / "evidence/prototype")
        target.mkdir(exist_ok=True)
        templates(snapshot, target, True)
        dump(STATES, snapshot)
        SRC.mkdir(parents=True, exist_ok=True)
        for name in [*(layout.name for layout in layouts()), MANIFEST]:
            (SRC / name).write_bytes((target / name).read_bytes())
    if args.v06:
        ref = read_json(STATES)
        live = extract(server)
        require(live["server_jars"] == {k: v[0] for k, v in v06.inventory("server").items()}
                and ref["server_jars"].items() <= live["server_jars"].items()
                and live["blocks"] == ref["blocks"], "0.6 installed block state or JAR drift")
        report = templates(live, SRC)
    else:
        report = check(server)
    if args.action == "stage":
        report = stage(isolated(GATE / "client"))
    if args.report:
        dump(args.report, report)
    elif not args.offline:
        dump(gate / "evidence/schematics.json", report)
    for name, row in report.items():
        print(name, row["valid"], "/", row["palette"], row["blocks"])
