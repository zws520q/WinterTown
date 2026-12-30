"""Inspect opted-in local blueprint files against an isolated LifeProbe registry.

Requires nbtlib 2.0.4. Converted files are local inspection candidates.
"""
import argparse
from collections import Counter
from copy import deepcopy
import gzip
import hashlib
import io
import json
import math
from pathlib import Path

import nbtlib as nbt

from v06_arch_blueprints import state


TARGET_VERSION = 3465
AIR = {"minecraft:air", "minecraft:cave_air", "minecraft:void_air"}


def fingerprint(name, properties):
    return name, tuple(sorted(properties.items()))


def load_registry(path, wanted):
    defaults, states = {}, set()
    with path.open(encoding="utf8") as stream:
        for line in stream:
            kind, name, *fields = line.rstrip("\n").split("\t")
            if kind != "block" or name not in wanted:
                continue
            _, default, options = fields
            defaults[name] = state(name, default)
            states.update(fingerprint(name, state(name, value)) for value in options[1:-1].split(", "))
    if not {"minecraft:air", "create:schematic_table", "create:belt"} <= defaults.keys():
        raise ValueError("Expected a WinterTown/Create LifeProbe registry")
    return defaults, states


def point(values):
    return tuple(int(values[key]) for key in "xyz")


def vector(kind, values):
    return nbt.List[kind](kind(value) for value in values)


def read_litematic(source):
    regions = source["Regions"]
    if len(regions) != 1:
        raise ValueError("Overlapping or multiple regions require a reviewed merge")
    region = next(iter(regions.values()))
    if region.get("PendingBlockTicks") or region.get("PendingFluidTicks"):
        raise ValueError("Structure NBT cannot carry pending region ticks")
    start = point(region["Position"])
    signed_size = point(region["Size"])
    minimum = tuple(min(p, p + length + (1 if length < 0 else -1))
                    for p, length in zip(start, signed_size))
    width, height, depth = dimensions = tuple(map(abs, signed_size))
    palette = region["BlockStatePalette"]
    voxels = width * height * depth
    bits = max(2, (len(palette) - 1).bit_length())
    mask = (1 << bits) - 1
    packed = [int(word) & ((1 << 64) - 1) for word in region["BlockStates"]]
    if not 0 < voxels <= 2_000_000 or len(packed) != (voxels * bits + 63) // 64:
        raise ValueError("Invalid Litematic block storage length")
    tiles = {}
    for tile in region.get("TileEntities", []):
        pos = point(tile)
        if pos in tiles:
            raise ValueError(f"Duplicate tile entity at {pos}")
        tiles[pos] = nbt.Compound({k: v for k, v in tile.items() if k not in {"x", "y", "z"}})
    entries = []
    for i in range(voxels):
        word, offset = divmod(i * bits, 64)
        index = packed[word] >> offset
        if offset + bits > 64:
            index |= packed[word + 1] << (64 - offset)
        index &= mask
        if index >= len(palette):
            raise ValueError(f"Invalid palette index at voxel {i}")
        pos = (i % width, i // (width * depth), (i // width) % depth)
        tile = tiles.pop(pos, None)
        if str(palette[index]["Name"]) in AIR and tile is None:
            continue
        entry = nbt.Compound(pos=vector(nbt.Int, pos), state=nbt.Int(index))
        if tile is not None:
            entry["nbt"] = tile
        entries.append(entry)
    if tiles:
        raise ValueError(f"Tile entities outside the region: {list(tiles)}")
    entities = []
    for entity in region.get("Entities", []):
        data = deepcopy(entity)
        # Litematica entity positions are relative to the signed region corner.
        shift = tuple(a - b for a, b in zip(start, minimum))
        pos = tuple(float(value) + offset for value, offset in zip(data["Pos"], shift))
        for index, key in enumerate(("TileX", "TileY", "TileZ")):
            if key in data:
                data[key] = nbt.Int(int(data[key]) + shift[index])
        data.pop("UUID", None)
        data["Pos"] = vector(nbt.Double, pos)
        anchor = (tuple(int(data[k]) for k in ("TileX", "TileY", "TileZ"))
                  if all(k in data for k in ("TileX", "TileY", "TileZ"))
                  else tuple(map(math.floor, pos)))
        entities.append(nbt.Compound(pos=vector(nbt.Double, pos), blockPos=vector(nbt.Int, anchor), nbt=data))
    return nbt.File({
        "DataVersion": nbt.Int(source["MinecraftDataVersion"]),
        "size": vector(nbt.Int, dimensions),
        "palette": palette,
        "blocks": nbt.List[nbt.Compound](entries),
        "entities": nbt.List[nbt.Compound](entities),
    })


def inspect(template, defaults, states):
    if "palettes" in template:
        raise ValueError("Multiple Structure NBT palettes require review")
    size = tuple(map(int, template["size"]))
    if len(size) != 3 or any(not 0 < length <= 512 for length in size):
        raise ValueError(f"Invalid structure size: {size}")
    counts, positions, missing, illegal = Counter(), set(), Counter(), Counter()
    palette = template["palette"]
    for block in template["blocks"]:
        pos = tuple(map(int, block["pos"]))
        if len(pos) != 3 or pos in positions or any(not 0 <= p < length for p, length in zip(pos, size)):
            raise ValueError(f"Duplicate or out-of-bounds block at {pos}")
        positions.add(pos)
        index = int(block["state"])
        if not 0 <= index < len(palette):
            raise ValueError(f"Invalid palette index at {pos}")
        row = palette[index]
        name = str(row["Name"])
        props = {k: str(v) for k, v in row.get("Properties", {}).items()}
        if name not in defaults:
            missing[name] += 1
        elif fingerprint(name, defaults[name] | props) not in states:
            illegal[f"{name} {props}"] += 1
        counts[name] += 1
    entities = Counter(str(entry["nbt"].get("id", "<empty>")) for entry in template["entities"])
    non_air = sum(n for name, n in counts.items() if name not in AIR)
    return {"size_xyz": size, "non_air": non_air, "air_entries": sum(counts.values()) - non_air,
            "block_entities": sum("nbt" in block for block in template["blocks"]),
            "entities": dict(entities), "missing_blocks": dict(missing), "illegal_states": dict(illegal)}


def convert_landmark(template):
    # Java 1.20.3 renamed grass to short_grass. Banners in the allowed
    # Litematic still have the pre-components data inspected at intake.
    mappings = {"minecraft:short_grass": "minecraft:grass"}
    edits = Counter()
    for block in template["blocks"]:
        name = str(template["palette"][block["state"]]["Name"])
        if name in mappings:
            edits[name] += 1
    if int(template["DataVersion"]) > TARGET_VERSION:
        allowed_tiles = {"minecraft:banner"}
        tiles = [entry["nbt"] for entry in template["blocks"] if "nbt" in entry]
        if (int(template["DataVersion"]) != 3700 or template["entities"] or
                any(str(tile.get("id")) not in allowed_tiles for tile in tiles)):
            raise ValueError("Newer block-entity or entity data requires an explicit migration")
    for row in template["palette"]:
        name = str(row["Name"])
        if name in mappings:
            row["Name"] = nbt.String(mappings[name])
    return dict(edits)


def adapt_station(template):
    if int(template["DataVersion"]) != TARGET_VERSION:
        raise ValueError("Station repair expects a Structure NBT from Java 1.20.1")
    changed = set()
    for index, row in enumerate(template["palette"]):
        props = row.get("Properties", {})
        if row["Name"] == "create:fluid_tank" and props.get("light_level") == "0":
            del props["light_level"]
            changed.add(index)
    entities = template["entities"]
    template["entities"] = nbt.List[nbt.Compound](entry for entry in entities if entry["nbt"])
    return {"removed_fluid_tank_light_level": sum(entry["state"] in changed for entry in template["blocks"]),
            "removed_empty_entity_records": len(entities) - len(template["entities"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("registry", type=Path)
    parser.add_argument("source", type=Path)
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument("--landmark-output", type=Path)
    outputs.add_argument("--station-output", type=Path)
    args = parser.parse_args()
    source = nbt.load(args.source, gzipped=True)
    template = read_litematic(source) if "Regions" in source else source
    wanted = {str(entry["Name"]) for entry in template["palette"]}
    wanted.update({"minecraft:air", "create:schematic_table", "create:belt", "minecraft:grass"})
    defaults, states = load_registry(args.registry, wanted)
    receipt = {"source": args.source.name, "source_sha256": hashlib.sha256(args.source.read_bytes()).hexdigest(),
               "source_data_version": int(template["DataVersion"]),
               "source_title": str(source.get("Metadata", {}).get("Name", "")),
               "metadata_author": str(source.get("Metadata", {}).get("Author", "")),
               "before": inspect(template, defaults, states)}
    output = args.landmark_output or args.station_output
    if args.landmark_output:
        if "Regions" not in source:
            raise ValueError("Landmark conversion expects the reviewed Litematic input")
        receipt["mapped_blocks"] = convert_landmark(template)
    if args.station_output:
        if "Regions" in source:
            raise ValueError("Station repair expects Structure NBT")
        receipt["repair"] = adapt_station(template)
    if output:
        receipt["after"] = inspect(template, defaults, states)
        if receipt["after"]["missing_blocks"] or receipt["after"]["illegal_states"]:
            raise ValueError(json.dumps(receipt, ensure_ascii=False))
        template["DataVersion"] = nbt.Int(TARGET_VERSION)
        binary = io.BytesIO()
        template.write(binary)
        data = gzip.compress(binary.getvalue(), mtime=0)
        with output.open("xb") as stream:
            stream.write(data)
        assert nbt.load(output, gzipped=True) == template
        receipt["output"] = output.name
        receipt["output_sha256"] = hashlib.sha256(data).hexdigest()
    print(json.dumps(receipt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
