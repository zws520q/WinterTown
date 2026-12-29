"""Generate or check the local 0.7.5 set against a pinned LifeProbe extract."""
import argparse
import gzip
import hashlib
import json
from collections import Counter
from pathlib import Path

import v06_arch_blueprints as arch
from pack import require
from test_v051 import decode
from v06_create_blueprints import safe
from v075_layouts import plans

SOURCE = arch.SRC.parent
REF = Path(__file__).with_name("v075_states.json")
S7 = json.loads((arch.ROOT/"v06/registry.json").read_bytes())["probe_sha512"]["registry.tsv"]
ITEMS = {"create:brass_belt_funnel": "create:brass_funnel", "create:belt": "create:belt_connector"}


def extract(registry, inventory):
    raw = registry.read_bytes()
    require(hashlib.sha512(raw).hexdigest() == S7, "Unexpected LifeProbe dump")
    keys = {k for p in plans() for k, _ in p.cells.values()}
    blocks, items = {}, set()
    for line in raw.decode().splitlines():
        kind, key, *fields = line.split("\t")
        if kind == "item":
            items.add(key)
        if kind != "block" or key not in keys:
            continue
        _, default, options = fields
        rows = [arch.state(key, t) for t in options[1:-1].split(", ")]
        initial = arch.state(key, default)
        domains = {k: sorted({row[k] for row in rows}) for k in initial}
        block = dict(default=initial, domains=domains)
        expanded = arch.expand({"blocks": {key: block.copy()}})[key]["states"]
        require(initial in rows and sorted(map(sorted_items, expanded)) == sorted(map(sorted_items, rows)), key)
        blocks[key] = block
    require(keys == blocks.keys(), str(keys-blocks.keys()))
    materials = {ITEMS.get(k, k) for k in keys} | {"minecraft:armor_stand"}
    current = set(inventory.read_text("utf8").splitlines())
    require(materials <= items & current, str(materials-(items & current)))
    return dict(source="LifeProbe s7 / WinterTown 0.6.0", registry_sha512=S7,
                alpha_items_sha512=hashlib.sha512(inventory.read_bytes()).hexdigest(),
                materials=sorted(materials), blocks=blocks)


def sorted_items(row):
    return sorted(row.items())


def materials(obj):
    counts = Counter()
    for entry in obj["blocks"]:
        state = obj["palette"][entry["state"]]
        key, props = state["Name"], state.get("Properties", {})
        if key == "create:belt":
            if props["part"] != "start":
                continue
            counts["create:shaft"] += 2
        if (key.endswith("_door") and props["half"] == "upper") or props.get("part") == "head":
            continue
        counts[ITEMS.get(key, key)] += 1
    counts.update(e["nbt"]["id"] for e in obj["entities"])
    return dict(sorted(counts.items()))


def save(path, data, generate):
    safe(path)
    if generate and not path.exists():
        with path.open("xb") as stream:
            stream.write(data)
    return path.read_bytes()


def dump(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=2)+"\n").encode()


def templates(folder=SOURCE, generate=False, reference=REF):
    safe(folder)
    if generate:
        folder.mkdir(parents=True, exist_ok=True)
    ref = json.loads(reference.read_bytes())
    require(ref["registry_sha512"] == S7, "Registry drift")
    states = arch.expand(ref)
    manifest = {}
    for p in plans():
        data, obj = arch.encoded(p, states)
        stored = save(folder/p.name, data, generate)
        raw = gzip.decompress(stored)
        require(raw == gzip.decompress(data) and decode(raw) == obj and len(stored) < 262144, p.name)
        bom = materials(obj)
        require(set(bom) <= set(ref["materials"]), "Unregistered item")
        manifest[p.name] = dict(title=p.title, use=p.use, size=obj["size"], blocks=len(p.cells),
                                states=len(obj["palette"]), entry=list(p.entry), materials=bom,
                                sha512=hashlib.sha512(stored).hexdigest())
    require({f.name for f in folder.glob("*.nbt")} == manifest.keys(), "Unexpected root set")
    require(json.loads(save(folder/"v075.json", dump(manifest), generate)) == manifest, "Manifest drift")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=SOURCE)
    parser.add_argument("--reference", type=Path, default=REF)
    parser.add_argument("--probe", type=Path, help="Folder containing registry.tsv and registry_v070.txt")
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    if args.probe:
        ref = extract(args.probe/"registry.tsv", args.probe/"registry_v070.txt")
        require(json.loads(save(args.reference, dump(ref), args.generate)) == ref, "Probe drift")
    for name, row in templates(args.output, args.generate, args.reference).items():
        print(name, row["size"], row["blocks"], row["states"])
