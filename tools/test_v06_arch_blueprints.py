"""Read-back regression for all ten v0.6 buildings. Standard library only."""

import gzip
import json
import unittest
from collections import deque
from itertools import product

import v06_arch_blueprints as arch

SIDES = tuple((x, 0, z) for x, z in arch.DIR.values())
NEAR = SIDES + ((0, 1, 0), (0, -1, 0))
LIGHT = {"lantern": 15, "soul_lantern": 10, "campfire": 15, "glowstone": 15}
# Goal tiles on working floors, including stairs, upper balconies and the pier tip.
GOALS = [
    [(6, 1, 7)],
    [(7, 1, 14)],
    [(8, 1, 11), (12, 6, 14), (8, 6, 3)],
    [(9, 1, 19)],
    [(4, 1, 6), (12, 1, 16)],
    [(7, 1, 12)],
    [(9, 11, 10), (10, 21, 9), (9, 21, 2), (9, 21, 16), (2, 21, 9), (16, 21, 9)],
    [(10, 1, 19)],
    [(7, 4, 9), (7, 4, 26)],
    [(12, 1, 20)],
]
# Main public areas, in addition to clear machine volumes.
FLOORS = [{0}, {0}, {0, 5}, {0}, {0, 5}, {0}, {0, 10, 20}, {0}, {3}, {0}]


def nearby(pos, steps=NEAR):
    x, y, z = pos
    for dx, dy, dz in steps:
        yield x + dx, y + dy, z + dz


def flood(start, neighbors):
    todo = deque(start)
    seen = set(start)
    while todo:
        for dest in neighbors(todo.popleft()):
            if dest not in seen:
                todo.append(dest)
                seen.add(dest)
    return seen


def lighting(c, size):
    # Conservative static estimate. Treat doors and furniture as opaque.
    light = {pos: LIGHT[b] for pos, b in c.items() if b in LIGHT}
    queue = deque(light)
    while queue:
        pos = queue.popleft()
        value = light[pos] - 1
        for t in nearby(pos):
            if value <= light.get(t, 0) or c.get(t) not in (
                None,
                "glass",
                "glass_pane",
                "chain",
                "iron_bars",
                "wheat",
            ):
                continue
            if all(-1 <= i <= j for i, j in zip(t, size)):
                light[t] = value
                queue.append(t)
    return light


def walk(c, start):
    def clear(x, y, z):
        return c.get((x, y, z)) in (None, "spruce_door")

    def steps(pos):
        x, y, z = pos
        for i, _, k in nearby(pos, SIDES):
            for j in (y, y + 1, y - 1):
                support = c.get((i, j - 1, k), "")
                if not (
                    support
                    in (
                        arch.S,
                        arch.D,
                        arch.O,
                        arch.P,
                        arch.W,
                        arch.L,
                        "cobblestone",
                        "polished_andesite",
                        "amethyst_block",
                        "grass_block",
                        "smooth_stone",
                    )
                    or support.endswith("_stairs")
                ):
                    continue
                if j != y:
                    higher = support if j > y else c.get((x, y - 1, z), "")
                    if not higher.endswith("_stairs"):
                        continue
                if all(clear(i, v, k) for v in range(j, max(j, y) + 2)) and clear(x, max(y, j) + 1, z):
                    yield i, j, k

    return flood([start], steps)


class Architecture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ref = json.loads(arch.REF.read_bytes())
        cls.states = arch.expand(cls.ref)
        cls.plans = list(arch.plans())
        cls.manifest = json.loads((arch.SRC / "manifest.json").read_bytes())

    def test_files(self):
        names = {p.name for p in self.plans}
        self.assertEqual(len(names), 10)
        self.assertEqual(names, set(self.manifest))
        self.assertEqual(names | {"manifest.json"}, {f.name for f in arch.SRC.iterdir()})
        for p in self.plans:
            with self.subTest(plan=p.name):
                data = (arch.SRC / p.name).read_bytes()
                self.assertLess(len(data), 256 * 1024)
                # Exact uncompressed NBT equality also rules out hidden entities, payloads,
                # extra states, duplicate positions and unknown attributes in shipped files.
                raw, obj = arch.structure(p, self.states)
                self.assertEqual(gzip.decompress(data), raw, p.name)
                self.assertEqual(self.manifest[p.name], arch.catalog(p, obj, data))
                self.assertEqual(obj["DataVersion"], 3465)
                self.assertTrue(all(0 < n <= 48 for n in obj["size"]))
                for entry in obj["palette"]:
                    key = entry["Name"]
                    self.assertTrue(key.startswith("minecraft:"))
                    self.assertIn(entry.get("Properties", {}), self.states[key]["states"])

    def test_registry(self):
        path = arch.GATE / "s6/registry.tsv"
        if path.exists():
            self.assertEqual(arch.extract(path), json.loads(arch.REF.read_bytes()))
        self.assertEqual(set(self.states), {k for p in self.plans for k, _ in p.cells.values()})

    def test_roof_transitions(self):
        def blocks(i):
            return {pos: key.split(":")[1] for pos, (key, _) in self.plans[i].cells.items()}

        inn = blocks(2)
        for z in range(4, 16):
            if z != 14:
                self.assertEqual(inn[8, 17, z], "deepslate_tile_slab")
            for x in range(1, 16):
                if x == 8 or (8 <= z <= 10 and (x <= 5 or x >= 11)):
                    continue
                self.assertEqual(inn[x, 17 - abs(8 - x), z], arch.ROOF)
        for x in (2, 14):
            for y in (12, 13):
                self.assertEqual(inn[x, y, 9], arch.G)

        smithy = blocks(5)
        for x in range(1, 15):
            for z in range(1, 13):
                y = 6 if z <= 5 else 7 if z <= 10 else 8
                self.assertIn(smithy[x, y, z], (arch.T, arch.ROOF, arch.STAIRS, arch.W, arch.B))
                if z in (6, 11):
                    self.assertIn(smithy[x, y - 1, z], (arch.W, arch.T))

    def test_observatory_and_fountain(self):
        tower = self.plans[6].cells
        open_tiles = {
            (x, z) for x, y, z in tower if y == 20 and not any((x, k, z) in tower for k in range(21, 40))
        }
        self.assertGreaterEqual(len(open_tiles), 100)
        self.assertGreaterEqual(
            sum(y == 21 and b == "minecraft:spruce_fence" for (_, y, _), (b, _) in tower.items()), 36
        )
        plaza = self.plans[9].cells
        for dx, dz in arch.DIR.values():
            for r, y, base in ((1, 9, 6), (3, 5, 2)):
                x, z = 12 + r * dx, 12 + r * dz
                for j in range(base - 1, y + 1):
                    block, props = plaza[x, j, z]
                    self.assertEqual(block, "minecraft:water")
                    self.assertEqual(props.get("level", "0"), "1" if j == y else "0" if j < base else "8")
        for (x, y, z), (key, _) in plaza.items():
            if y == 1 and key == "minecraft:water":
                for n in nearby((x, y, z), SIDES):
                    self.assertIn(n, plaza, "uncontained fountain edge")

    def test_structures(self):
        for i, p in enumerate(self.plans):
            with self.subTest(plan=p.name):
                self.verify(i, p)

    def verify(self, i, p, *, profile=None):
        c = {pos: key.split(":")[1] for pos, (key, _) in p.cells.items()}
        size = self.manifest[p.name]["尺寸（宽高深）"]
        self.assertTrue(all(all(0 <= v < m for v, m in zip(pos, size)) for pos in c))
        roots = {pos for pos in c if pos[1] == 0}
        self.assertGreaterEqual(len(roots), 12)
        solid = {
            pos
            for pos, b in c.items()
            if b not in ("water", "wheat", "campfire", "lantern", "soul_lantern")
        }
        linked = flood(roots & solid, lambda pos: (n for n in nearby(pos) if n in solid))
        self.assertFalse(solid - linked, sorted(solid - linked)[:6])
        self.assertTrue(
            all(any(n in linked for n in nearby(pos)) or c[pos] == "water" for pos in c.keys() - linked)
        )
        props = {pos: self.states[key]["default"] | vals for pos, (key, vals) in p.cells.items()}
        for pos, b in c.items():
            x, y, z = pos
            val = props[pos]
            below = (x, y - 1, z)
            above = (x, y + 1, z)
            if b.endswith("_door"):
                lower = val["half"] == "lower"
                pair = above if lower else below
                self.assertEqual(c.get(pair), b, pos)
                self.assertEqual(props[pair], val | {"half": "upper" if lower else "lower"})
                if lower:
                    self.assertIn(below, solid)
            if b.endswith("_bed"):
                dx, dz = arch.DIR[val["facing"]]
                sign = 1 if val["part"] == "foot" else -1
                pair = x + dx * sign, y, z + dz * sign
                self.assertEqual(c.get(pair), b, pos)
                self.assertEqual(props[pair], val | {"part": "head" if sign == 1 else "foot"})
                self.assertIn(below, solid)
            if b.endswith("_stairs"):
                self.assertIn(val["facing"], arch.DIR)
                self.assertIn(val["half"], ("top", "bottom"))
                self.assertTrue(any(n in solid for n in nearby(pos)))
            if b in ("chain", "lantern", "soul_lantern"):
                support = above if b == "chain" or val.get("hanging") == "true" else below
                self.assertIn(support, solid, pos)
            if b in ("bell", "anvil", "campfire", "lightning_rod", "grindstone", "oxeye_daisy"):
                self.assertIn(below, solid, pos)
            if b == "wheat":
                self.assertEqual(c.get(below), "farmland")
            if b == "water":
                self.assertTrue(y == 0 or below in c)
        # Stairs are single blocks in Java. Check the complete paired lanes and
        # each riser plus its directional progression through the spiral.
        runs = {
            2: [(x, 1, 9, 5, "south") for x in (12, 13)],
            6: [
                (6, 1, 7, 5, "south"),
                (7, 6, 12, 5, "east"),
                (12, 11, 11, 5, "north"),
                (11, 16, 6, 5, "west"),
            ],
        }
        for a, j, b, count, direction in (profile["runs"] if profile else runs.get(i, [])):
            dx, dz = arch.DIR[direction]
            for n in range(count):
                pos = a + n * dx, j + n, b + n * dz
                self.assertTrue(c[pos].endswith("_stairs"))
                self.assertEqual(props[pos]["facing"], direction)
                self.assertEqual(props[pos]["half"], "bottom")
                self.assertTrue(all((pos[0], pos[1] + h, pos[2]) not in c for h in (1, 2)))
        for x, y, z, u, v, w in p.reserve.values():
            for a, b in product(range(x, u + 1), range(z, w + 1)):
                self.assertIn((a, y - 1, b), solid)
                self.assertTrue(all((a, h, b) not in c for h in range(y, v + 1)))
        x, y, z = p.entry
        self.assertIn((x, y - 1, z), solid)
        self.assertFalse(any((x, j, z) in c for j in (y, y + 1)))
        path = walk(c, p.entry)
        goals = set(profile["goals"] if profile else GOALS[i])
        self.assertTrue(goals <= path, (goals - path, len(path)))
        h = profile["height"] if profile else (5 if i in (3, 7) else 3)
        useful = {t for t in path if t[1] == y and all((t[0], j, t[2]) not in c for j in range(y, y + h))}
        # Only count tiles inside the functional footprint, never adjacent roads.
        bounds = [
            (3, 4, 9, 10),
            (3, 3, 11, 15),
            (3, 5, 13, 14),
            (3, 3, 15, 19),
            (2, 4, 6, 9),
            (3, 3, 12, 14),
            (4, 4, 14, 14),
            (3, 3, 17, 19),
            (3, 6, 9, 11),
            (9, 19, 15, 23),
        ]
        a, b, u, w = profile["bounds"] if profile else bounds[i]
        useful = {t for t in useful if a <= t[0] <= u and b <= t[2] <= w}
        minimum = profile["minimum"] if profile else [18, 26, 65, 180, 14, 52, 40, 130, 20, 16][i]
        self.assertGreaterEqual(len(useful), minimum)
        # At least 3 levels of roofing and a real projection beyond supports.
        roof = {
            (a, j, b)
            for (a, j, b), block in c.items()
            if j >= p.cut
            and (block.endswith("_stairs") or block in (arch.T, arch.G, "cut_copper", arch.W)
                 or (profile and block in profile["roof"]))
        }
        self.assertGreaterEqual(len({t[1] for t in roof}), 3)
        self.assertGreaterEqual(
            sum((a, j - 1, b) not in c and (a, j - 2, b) not in c for a, j, b in roof), 6
        )
        light = lighting(c, size)
        lamps = [pos for pos, b in c.items() if b in LIGHT]
        self.assertGreaterEqual(len(lamps), 4)
        levels = profile["levels"] if profile else FLOORS[i]
        floors = {
            (a, j + 1, b)
            for (a, j, b), block in c.items()
            if j in levels
            and block
            in (
                arch.P,
                arch.O,
                arch.W,
                arch.S,
                arch.D,
                "smooth_stone",
                "polished_andesite",
                "amethyst_block",
                "cobblestone",
                "grass_block",
            )
            and (a, j + 1, b) not in c
            and (a, j + 2, b) not in c
        }
        dark = floors - light.keys()
        for pos, b in c.items():
            if b == "wheat":
                self.assertGreaterEqual(light.get(pos, 0), 9, pos)
        print(
            p.name,
            "walk",
            len(path),
            "useful",
            len(useful),
            "lamps",
            len(lamps),
            "dark",
            len(dark),
            sorted(dark)[:5],
        )
        self.assertFalse(dark, sorted(dark)[:6])


if __name__ == "__main__":
    unittest.main()
