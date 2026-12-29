"""Static checks on decoded, full-state Structure NBT, in the original orientation."""
from collections import defaultdict
from fractions import Fraction
from itertools import product

from pack import require

DIR = dict(east=(1, 0, 0), west=(-1, 0, 0), up=(0, 1, 0), down=(0, -1, 0),
           south=(0, 0, 1), north=(0, 0, -1))
AXIS = dict(zip(DIR, "xxyyzz"))
SMALL = {"cogwheel", "mechanical_mixer", "millstone", "mechanical_crafter", "mechanical_pump"}
GEARS = SMALL | {"large_cogwheel"}
# One external drive per independent load. Moving tools on a glued arm use bearing motion.
INPUTS = {
    1: [(3, 3, 1)],
    2: [(2, 3, 2), (5, 3, 2), (8, 1, 2), (8, 2, 5), (0, 2, 4), (0, 2, 6)],
    3: [(4, 5, 0), (2, 3, 4), (3, 1, 3), (6, 2, 2), (10, 3, 6)],
    4: [(0, 3, 5), (11, 3, 4), (11, 1, 4), (15, 2, 3), (18, 2, 3)],
    5: [(0, 0, 7), (14, 1, 6), (18, 2, 9), (20, 2, 9)],
    6: [(2, 3, 4), (1, 1, 3), (5, 2, 2), (11, 4, 6)],
    7: [(1, 3, 5), (6, 3, 2)],
    8: [(3, 4, 1), (1, 1, 5), (18, 3, 6)],
    9: [(1, 1, 1), (6, 1, 1)],
    10: [(3, 1, 2)],
    11: [(2, 5, 3), (18, 5, 3), (9, 3, 2), (9, 3, 10)],
    12: [(2, 5, 3), (18, 5, 3), (7, 5, 14), (9, 3, 2)],
    13: [(4, 1, 6)],
    14: [],
    15: [(4, 1, 6), (15, 4, 7)],
    16: [],
}


def step(pos, face, n=1):
    return tuple(a + b*n for a, b in zip(pos, DIR[face]))


def rotation(k, a):
    if k in {"shaft", "cogwheel", "large_cogwheel", "large_water_wheel", "clutch",
             "gearbox", "crushing_wheel", "encased_chain_drive"}:
        return a["axis"]
    if k in {"mechanical_mixer", "millstone", "chain_conveyor"}:
        return "y"
    if k in {"deployer", "mechanical_saw"}:
        choices = "xyz".replace(AXIS[a["facing"]], "")
        return choices[int(a["axis_along_first"] == "false")]
    if k in {"mechanical_crafter", "mechanical_pump", "mechanical_bearing", "mechanical_press",
             "water_wheel", "encased_fan", "mechanical_drill"}:
        return AXIS[a["facing"]]
    if k == "belt":
        return "z" if AXIS[a["facing"]] == "x" else "x"


def port(k, a, axis, face):
    if k == "gearbox":
        return axis != AXIS[face]
    if k in {"mechanical_mixer", "mechanical_crafter", "mechanical_pump"}:
        return False
    if k == "millstone":
        return face == "down"
    if k == "belt" and a["part"] == "middle":
        return False
    return axis == AXIS[face] and not (k in {"encased_fan", "mechanical_bearing",
                                              "mechanical_drill"} and a["facing"] == face)


def transmission(i, blocks, props):
    axes = {p: axis for p, k in blocks.items() if (axis := rotation(k, props[p]))
            and not (i == 5 and p in {(11, 2, 7), (11, 4, 8)})}
    graph = defaultdict(dict)

    def edge(p, q, ratio):
        require(graph[p].get(q, ratio) == ratio, f"Conflicting edge {p} {q}")
        graph[p][q] = Fraction(ratio)
        graph[q][p] = 1 / Fraction(ratio)

    for p, axis in axes.items():
        k, a = blocks[p], props[p]
        for face in DIR:
            q = step(p, face)
            if q not in axes:
                continue
            other, b = blocks[q], props[q]
            back = next(d for d in DIR if step(q, d) == p)
            if port(k, a, axis, face) and port(other, b, axes[q], back):
                # Gearboxes here receive from west or north and turn upward, or reverse through.
                reverse = k == "gearbox" and face == "south" or other == "gearbox" and back == "south"
                edge(p, q, -1 if reverse else 1)
            if k == other == "belt" and face == "east":
                edge(p, q, 1)
            if k == other == "encased_chain_drive" and face == "east":
                require(axis == axes[q] == "z" and a["axis_along_first"] == b["axis_along_first"]
                        == "true" and (a["part"], b["part"]) == ("start", "end"), "Chain coupling")
                edge(p, q, 1)
            if k in GEARS and other in GEARS and axis == axes[q] != AXIS[face]:
                require(k in SMALL and other in SMALL, f"Overlapping gears {p} {q}")
                edge(p, q, -1)
        if k != "large_cogwheel":
            continue
        for q, other in axes.items():
            delta = [b-a for a, b in zip(p, q)]
            if sorted(map(abs, delta)) != [0, 1, 1]:
                continue
            da, db = delta["xyz".index(axis)], delta["xyz".index(other)]
            if axis == other and not da and blocks[q] in SMALL:
                edge(p, q, -2)
            if axis != other and da and db and blocks[q] == k:
                edge(p, q, da*db)

    speed, group = {}, {}
    for root in INPUTS[i]:
        require(root in axes and root not in speed, f"Missing or coupled input {root}")
        speed[root] = Fraction(8 if blocks[root] == "water_wheel" else 1)
        todo = [root]
        while todo:
            p = todo.pop()
            group[p] = root
            for q, ratio in graph[p].items():
                expected = speed[p]*ratio
                if q not in speed:
                    speed[q] = expected
                    todo.append(q)
                require(speed[q] == expected, f"Rotation conflict {p} {q}")
    require(speed.keys() == axes.keys(), f"Disconnected drive {axes.keys()-speed.keys()}")
    # Structural islands must reach the floor by face contact or a real gear mesh.
    todo = [p for p in blocks if p[1] == 0]
    reached = set(todo)
    while todo:
        p = todo.pop()
        for q in [*(step(p, d) for d in DIR), *graph[p]]:
            if q in blocks and q not in reached:
                reached.add(q)
                todo.append(q)
    require(reached == blocks.keys(), f"Floating {blocks.keys()-reached}")
    return speed, group


def boiler(level, blocks, props, speed, group):
    def points(k):
        return {p for p in blocks if blocks[p] == k}

    height = 2 if level == 4 else 4
    tanks = points("fluid_tank")
    require(tanks == set(product(range(9, 12), range(2, 2+height), range(5, 8)))
            and len(tanks)//4 >= level, "Tank envelope")
    for p in tanks:
        require(props[p]["bottom"] == str(p[1] == 2).lower() and
                props[p]["top"] == str(p[1] == height+1).lower(), "Tank layer")
    heaters = points("blaze_burner")
    require(len(heaters) == level and all(step(p, "up") in tanks and
            props[p]["blaze"] == "smouldering" for p in heaters), "Burner footprint")
    engines = points("steam_engine")
    require(len(engines) == level, "Engine count")
    shafts = set()
    for p in engines:
        face = props[p]["facing"]
        shaft = step(p, face, 2)
        require(props[p]["face"] == "wall" and step(p, face, -1) in tanks and
                step(p, face) not in blocks and blocks.get(shaft) == "shaft"
                and props[shaft]["axis"] == "x" and AXIS[face] == "z", "Engine piston clearance")
        shafts.add(shaft)
    require(len(shafts) == level and len({group[p] for p in shafts}) == (1 if level == 9 else 2)
            and all(abs(speed[p]) == 1 for p in shafts), "Output bus")
    if level == 9:
        require((10, 0, 6) not in blocks and all(speed[p] == (-1 if p[1] == 4 else 1)
                for p in shafts) and speed[13, 4, 2] == -1, "Alternating engine rows")
    total, used = 0, set()
    for p in points("mechanical_pump"):
        face = props[p]["facing"]
        intake, outlet = step(p, face, -1), step(p, face)
        require({intake, outlet} <= points("fluid_pipe") and not used & {intake, outlet}
                and step(p, face, 2) in tanks, "Independent pump path")
        used.update([intake, outlet])
        for q, dirs in ((intake, {face, "down"}), (outlet, {d for d in DIR if AXIS[d] == AXIS[face]})):
            require({d for d in DIR if props[q][d] == "true"} == dirs, f"Pipe ports {q}")
        source = step(intake, "down")
        pool = {q for q in points("water") if q[1] == 1 and props[q]["level"] == "0"
                and max(abs(a-b) for a, b in zip(source, q)) <= 1}
        require(source in pool and len(pool) == 4 and all(blocks.get(step(q, d)) == "stone"
                for q in pool for d in ("east", "west", "north", "south") if step(q, d) not in pool),
                "Renewable pool")
        wheels = [q for q in points("water_wheel") if group[q] == group[p]]
        require(len(wheels) == 2 and all(speed[w] == 8 for w in wheels), "Water wheel pair")
        for w in wheels:
            fall = step(w, "west" if AXIS[face] == "z" else "north")
            require(step(fall, "up") in points("water") and
                    all(step(fall, "down", n) not in blocks for n in range(5)), "Wheel flow")
        rpm = abs(speed[p])
        require(rpm == 64 and rpm*4 <= len(wheels)*32*8, "Pump ratio or stress")
        total += rpm / 2
    require(used == points("fluid_pipe") and total >= level*10, "Water deficit")
    return int(total)


def logistics(i, blocks, props):
    for p, k in blocks.items():
        a = props[p]
        if k == "blaze_burner":
            # C12's central burner in the 3x3 array has a dedicated floor hatch.
            if i == 12 and p == (10, 1, 6):
                require(step(p, "down") not in blocks, "Closed burner hatch")
            else:
                require(any(step(p, d) not in blocks for d in ("north", "south", "east", "west")),
                        f"No horizontal burner access at {p}")
            if i == 8:
                require(all(step(p, "north", n) not in blocks for n in range(1, p[2]+1)),
                        "Blocked north fuel port")
        if k == "belt":
            left, right = (blocks.get(step(p, d)) == k for d in ("west", "east"))
            require(a["slope"] == "horizontal" and a["facing"] == "east" and
                    (left, right) == {"start": (False, True), "middle": (True, True),
                                      "end": (True, False)}.get(a["part"]), "Belt segments")
            if not left:
                require(blocks.get(step(p, "up")) == "smart_chute", "Metered input")
            if not right:
                require(blocks.get(step(p, "up")) == "brass_belt_funnel", "End stop")
        if k in {"brass_belt_funnel", "brass_funnel"}:
            below, behind = step(p, "down"), step(p, a["facing"], -1)
            require(a["powered"] == "false" and blocks.get(behind) in
                    {"barrel", "oak_full_drawers_1", "hopper"}, f"Funnel target {p}")
            if k == "brass_belt_funnel":
                require(blocks.get(below) == "belt" and (a["facing"], a["shape"]) ==
                        (("west", "retracted") if props[below]["part"] == "end" else
                         ("north", "pulling")), f"Belt funnel {p}")
            else:
                require(blocks.get(below) == "hopper" and a["extracting"] == "true", "Seed outlet")
        if k == "smart_chute":
            require(a["powered"] == "false" and step(p, "up") in blocks and
                    step(p, "down") in blocks, "Chute path")
        if k == "stock_link":
            require(a["face"] == "wall" and a["powered"] == "false" and
                    blocks.get(step(p, a["facing"], -1)) == "packager", "Stock link attachment")
        if k == "packager":
            require(a["linked"] == "true" and blocks.get(step(p, a["facing"], -1))
                    in {"item_vault", "controller"} and blocks.get(step(p, "up")) == "package_frogport"
                    and blocks.get(step(p, "east")) == "stock_link", "Packager interfaces")
        if k in {"mechanical_press", "mechanical_mixer"}:
            require(step(p, "down") not in blocks and blocks.get(step(p, "down", 2)) in
                    ({"basin"} if k == "mechanical_mixer" else {"basin", "depot", "belt"}), "Tool work gap")
        if k == "basin" and a["facing"] != "down":
            require(blocks.get(step(step(p, "down"), a["facing"])) == "barrel", "Basin spout")
        if k == "portable_storage_interface":
            target = step(p, a["facing"], 2)
            require(step(p, a["facing"]) not in blocks and blocks.get(target) == k and
                    step(target, props[target]["facing"], 2) == p, "Interface gap")
    for x, z, catalyst in {3: [(6, 4, "oak_leaves")], 4: [(15, 5, "oak_leaves"), (18, 5, "campfire")],
                            5: [(18, 7, "blaze_burner")], 6: [(5, 4, "oak_leaves")]}.get(i, []):
        face = "north" if i == 5 else "south"
        p = (x, 2, z)
        fan = step(p, face, -2)
        require(blocks.get(fan) == "encased_fan" and props[fan]["facing"] == face and
                blocks.get(step(p, face, -1)) == catalyst and p not in blocks and
                blocks.get(step(p, "down")) == "belt", "Fan path")
    if i == 10:
        require({p for p in blocks if blocks[p] == "item_vault"} ==
                set(product(range(2, 11), range(1, 4), range(5, 8))) and
                all(props[p]["axis"] == "x" and props[p]["large"] == "true"
                    for p in blocks if blocks[p] == "item_vault"), "Vault envelope")


def audit(i, obj, states):
    palette, entries = obj["palette"], obj["blocks"]
    require(obj["DataVersion"] == 3465 and obj["entities"] == [] and entries, "Structure header")
    for row in palette:
        ref = states.get(row["Name"])
        require(ref and row.get("Properties", {}) in ref["states"], f"Unregistered state {row}")
    blocks, props, seen = {}, {}, set()
    for e in entries:
        p, idx = tuple(e["pos"]), e["state"]
        require(len(p) == 3 and min(p) >= 0 and p not in blocks and set(e) == {"pos", "state"}
                and 0 <= idx < len(palette), f"Block record {p}")
        seen.add(idx)
        blocks[p] = palette[idx]["Name"].split(":")[1]
        props[p] = palette[idx].get("Properties", {})
    require(len(seen) == len(palette) and obj["size"] == [max(axis)+1 for axis in zip(*blocks)],
            "Unused palette or wrong bounds")
    speed, group = transmission(i, blocks, props)
    logistics(i, blocks, props)
    if i == 1:
        require(abs(speed[5, 8, 5]) == 4 and speed[3, 3, 1] == speed[3, 3, 2], "Tower gearing")
    if i == 4:
        path = [(11, 5, 3), *((x, 4, 3) for x in range(10, 4, -1)), (5, 4, 4)]
        require(blocks[11, 5, 4] == "comparator" and props[11, 5, 4]["facing"] == "south"
                and blocks[11, 5, 5] == "barrel" and blocks[5, 4, 5] == "clutch"
                and props[10, 4, 3]["east"] == "up" and (10, 5, 3) not in blocks and
                all(blocks[p] == "redstone_wire" and blocks[step(p, "down")] == "stone"
                    for p in path), "Comparator cutoff")
    if i == 7:
        require(group[1, 3, 3] == group[3, 3, 3] and speed[1, 3, 3] == -speed[3, 3, 3]
                and (2, 3, 3) not in blocks and blocks[2, 4, 3] == "hopper"
                and blocks[2, 2, 3] == "chute", "Crusher direction or throat")
        for x, y in product(range(7, 10), range(2, 5)):
            p = (x, y, 3)
            require(blocks[p] == "mechanical_crafter" and props[p]["facing"] == "south"
                    and props[p]["pointing"] == ("down" if y > 2 or x == 8 else
                        ("right" if x == 7 else "left")) and group[p] == (6, 3, 2)
                    and blocks[8, 1, 3] == "barrel", "Crafter route")
    if i == 8:
        for x in range(3, 18):
            require(blocks[x, 3, 6] == "deployer" and props[x, 3, 6]["facing"] == "down"
                    and blocks[x, 1, 6] == "belt" and blocks[x, 4, 6] == "hopper" and
                    group[x, 3, 6] == (18, 3, 6), "Assembly head")
    flow = boiler(4 if i == 11 else 9, blocks, props, speed, group) if i >= 11 else None
    # Also protect the static contracts that aren't kinetic edges (filters, supports,
    # hopper polarity, burner clearances, arm membership, dust, and user input ports).
    from v06_create_layouts import layouts
    expected = layouts()[i-1].cells
    require(expected.keys() == blocks.keys(), "Footprint or block count drift")
    for e in entries:
        p = tuple(e["pos"])
        key, changes = expected[p]
        require(palette[e["state"]]["Name"] == key and props[p] == states[key]["default"] | changes,
                f"Unexpected equipment or state at {p}")
    return flow
