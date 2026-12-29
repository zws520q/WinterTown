"""Regression on decoded 0.7.5 files, independent of the Forge lab."""
import gzip
import json
import unittest

from pack import require
import test_v06_arch_blueprints as checks
import v06_create_physics as physics
import v075_blueprints as bp
from test_v051 import decode

# Goal squares, usable floor bounds, minimum number of three-high tiles.
PROFILES = {
    "a11": ([(12, 1, 11)], (8, 8, 16, 16), 78),
    "a12": ([(9, 1, 8), (9, 1, 12)], (3, 4, 15, 13), 60),
    "a13": ([(8, 1, 12), (10, 6, 5), (10, 6, 9)], (6, 6, 14, 14), 35),
    "a14": ([(11, 1, 12), (11, 6, 16)], (3, 4, 19, 18), 100),
    "a15": ([(11, 1, 15), (11, 6, 11)], (3, 4, 19, 18), 100),
    "a16": ([(x, 1, 11) for x in range(5, 41, 8)], (2, 8, 40, 14), 220),
    "c13": ([(4, 1, 5), (12, 1, 11)], (3, 4, 21, 15), 80),
    "c14": ([(10, 6, 24), (8, 6, 13)], (1, 1, 18, 25), 200),
    "c15": ([(10, 1, 12), (14, 1, 8)], (3, 4, 17, 14), 65),
    "c16": ([(10, 1, 11)], (3, 3, 17, 13), 100),
}


def machine(i, c, props, path):
    physics.transmission(i, c, props)
    physics.logistics(i, c, props)

    def at(pos, name, **fields):
        require(c.get(pos) == name and fields.items() <= props[pos].items(), f"{name} at {pos}")

    def access(pos):
        require(pos in path, f"Blocked service position {pos}")

    if i in (13, 15):
        end = 19 if i == 13 else 12
        at((4, 3, 7), "chest")
        require((4, 4, 7) not in c, "Input lid")
        at((4, 1, 6), "shaft", axis="z")
        access((4, 1, 5))
        for x in range(4, end+1):
            at((x, 1, 7), "belt")
            if x > 4:
                access((x, 1, 6))
        at((end+1, 2, 7), "barrel")
        access((end+1, 1, 8))
    if i == 13:
        for x in (6, 10, 14, 18):
            at((x, 2, 7), "brass_belt_funnel", shape="pulling", facing="north")
            at((x, 2, 8), "barrel")
            at((x, 2, 9), "comparator", mode="compare", facing="north")
            at((x+1, 2, 9), "redstone_block")
            at((x, 2, 10), "redstone_lamp")
            access((x-1, 1, 9))
            access((x, 1, 11))
    elif i == 14:
        for z in range(27):
            at((4, 6, z), "track", shape="zo", turn="false")
            require(all((x, y, z) not in c for x in range(2, 7) for y in range(7, 13)), "Train clearance")
        at((7, 6, 13), "track_station", assembling="false")
        access((8, 6, 13))
    elif i == 15:
        at((13, 1, 7), "hopper", facing="east", enabled="true")
        at((14, 1, 7), "basin")
        at((14, 3, 7), "mechanical_mixer")
        at((15, 4, 7), "shaft", axis="y")
        require((15, 5, 7) not in c, "Blocked drive")
        for x in (14, 15):
            access((x, 1, 8))
        for x in (6, 14):
            at((x, 1, 13), "stove", lit="true")
            at((x, 2, 13), "cooking_pot")
            access((x, 1, 12))
        for x in (8, 12):
            at((x, 2, 13), "cutting_board")
            access((x, 1, 12))
    elif i == 16:
        for x in (6, 14):
            for z, tool in ((6, "anvil"), (8, "brewing_stand"), (10, "chest")):
                at((x, 2 if z==8 else 1, z), tool)
                access((x+1, 1, z))
        for x in range(7, 14):
            access((x, 1, 2))


class NewSet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = bp.templates()
        cls.states = bp.arch.expand(json.loads(bp.REF.read_bytes()))
        cls.plans = {p.name[3:6]:p for p in bp.plans()}
        cls.data = {}
        for code, p in cls.plans.items():
            obj = decode(gzip.decompress((bp.SOURCE/p.name).read_bytes()))
            palette = obj["palette"]
            rows = {tuple(e["pos"]):palette[e["state"]] for e in obj["blocks"]}
            blocks = {pos:v["Name"].split(":")[1] for pos,v in rows.items()}
            attrs = {pos:v.get("Properties", {}) for pos,v in rows.items()}
            cls.data[code] = blocks, attrs, checks.walk(blocks, p.entry)

    def test_structures(self):
        self.assertEqual(self.plans.keys(), PROFILES.keys())
        judge = checks.Architecture()
        judge.states = self.states
        judge.manifest = {k:{"尺寸（宽高深）":v["size"]} for k,v in self.manifest.items()}
        for code, p in self.plans.items():
            with self.subTest(code=code):
                goals, bounds, minimum = PROFILES[code]
                profile = dict(goals=goals, height=3, bounds=bounds, minimum=minimum,
                               runs=[(x,1,z,h,"south") for x,z,h in p.runs],
                               levels={0,5} if p.runs else {0}, roof={bp.arch.S,bp.arch.D,"snow_block"})
                judge.verify(None, p, profile=profile)
                c, a, path = self.data[code]
                beds = []
                for pos, b in c.items():
                    if b == "spruce_door" and a[pos]["half"] == "lower":
                        self.assertIn(pos, path)
                    if b == "red_bed" and a[pos]["part"] == "foot":
                        self.assertTrue(set(checks.nearby(pos, checks.SIDES)) & path)
                        self.assertNotIn(physics.step(pos,"up"), c)
                        beds.append(pos)
                self.assertEqual(len(beds), {"a13":1,"a15":4,"c16":4}.get(code, 0))

    def test_public_spaces(self):
        c, _, path = self.data["a11"]
        self.assertEqual(c[12,1,12], "bell")
        self.assertTrue(all(c[x,12,7] == "snow_block" for x in range(8,17)))
        for x in range(8,17):
            for z in range(8,17):
                self.assertEqual(c[x,0,z], "stone_bricks")
                if (x,z) != (12,12):
                    self.assertIn((x,1,z), path)
                self.assertNotIn((x,2,z), c)
                self.assertNotIn((x,3,z), c)
        self.assertEqual(list(self.data["a12"][0].values()).count("barrel"),7)
        self.assertEqual(len(self.plans["a16"].reserve),5)
        c, _, path = self.data["a16"]
        self.assertEqual(c[21,16,3], "snow_block")
        self.assertTrue(all((21,1,z) in path for z in range(8)))
        c, _, path = self.data["a13"]
        self.assertEqual(c[9,1,11], "spruce_door")
        self.assertTrue({(9,1,11), (8,1,12), (9,1,10)} <= path)
        bedroom = checks.flood([(8,1,12)], lambda pos: (
            q for q in checks.nearby(pos, checks.SIDES) if q in path and q not in c))
        self.assertNotIn((9,1,10), bedroom)
        self.assertEqual(c[8,1,13], "red_bed")
        self.assertEqual(c[6,1,9], "bookshelf")
        stands = self.plans["a14"].entities
        self.assertEqual(len(stands),2)
        for e in stands:
            self.assertEqual(e["nbt"], {"id":"minecraft:armor_stand"})
            self.assertIn(tuple(e["blockPos"]), self.data["a14"][2])
        c, a, path = self.data["a15"]
        doors = [pos for pos in path if pos[1]==6 and pos[2]>3 and c.get(pos)=="spruce_door"]
        self.assertEqual(len(doors),4)
        for door in doors:
            first = physics.step(door,a[door]["facing"])
            room = checks.flood([first],lambda p:(q for q in checks.nearby(p,checks.SIDES)
                                                 if q in path and q not in c))
            self.assertNotIn((11,6,11),room)
            adjacent = {q for pos in room for q in checks.nearby(pos,checks.SIDES)}
            self.assertEqual(sum(c.get(q)=="red_bed" and a[q]["part"]=="foot" for q in adjacent),1)

    def test_machines(self):
        for i in range(13,17):
            with self.subTest(i=i):
                machine(i,*self.data[f"c{i}"])

    def test_faults(self):
        for i, pos in [(13,(8,1,7)),(13,(6,2,9)),(14,(4,6,9)),(15,(15,3,7)),(16,(6,2,8))]:
            c, a, path = self.data[f"c{i}"]
            bad = c.copy()
            bad.pop(pos)
            with self.assertRaises(ValueError):
                machine(i,bad,a,path)
        c, a, path = self.data["c15"]
        with self.assertRaises(ValueError):
            machine(15,c,a,path-{(14,1,8)})


if __name__ == "__main__":
    unittest.main()
