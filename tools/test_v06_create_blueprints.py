"""Round-trip, physics mutation and safe package staging tests."""
import copy
import gzip
from pathlib import Path
import tempfile
import unittest

from pack import read_json
from test_v051 import decode
from v06_create_blueprints import REF, SRC, stage, templates
from v06_create_physics import audit


class Create(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.states = read_json(REF)["blocks"]
        cls.paths = sorted(SRC.glob("*.nbt"))
        cls.objects = [decode(gzip.decompress(p.read_bytes())) for p in cls.paths]

    def test_all_structures(self):
        rows = templates()
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(r["合法状态数"] for r in rows.values()), 251)
        for i, obj in enumerate(self.objects, 1):
            with self.subTest(i=i):
                self.assertEqual(audit(i, obj, self.states), {11: 64, 12: 96}.get(i))

    def reject(self, i, change, pattern=None):
        obj = copy.deepcopy(self.objects[i-1])
        change(obj)
        with self.assertRaisesRegex(ValueError, pattern or ".+"):
            audit(i, obj, self.states)

    def alter(self, i, pos, pattern=None, **changes):
        def mutate(obj):
            block = next(b for b in obj["blocks"] if tuple(b["pos"]) == pos)
            palette = obj["palette"]
            entry = copy.deepcopy(palette[block["state"]])
            if "key" in changes:
                key = changes.pop("key")
                entry = {"Name": key, "Properties": self.states[key]["default"].copy()}
            entry["Properties"].update(changes)
            if sum(b["state"] == block["state"] for b in obj["blocks"]) > 1:
                block["state"] = len(palette)
                palette.append(entry)
            else:
                palette[block["state"]] = entry
        self.reject(i, mutate, pattern)

    def test_registry(self):
        self.alter(1, (3, 4, 3), "Unregistered", axis="bad")
        self.alter(1, (3, 4, 3), "Unregistered", missing="true")
        self.reject(2, lambda o: o["palette"][0].update(Name="create:fake"), "Unregistered")

    def test_bounds_entities_count(self):
        self.reject(3, lambda o: o.update(size=[1, 2, 3]), "bounds")
        self.reject(4, lambda o: o["entities"].append({}), "header")
        self.reject(6, lambda o: o["blocks"].append(o["blocks"][0]), "record")
        self.reject(2, lambda o: o["blocks"].pop(0), "count")

    def test_floating(self):
        def suspend(obj):
            obj["blocks"][0]["pos"] = [0, 9, 0]
            obj["size"][1] = 10
        self.reject(2, suspend, "Floating")

    def test_gear_overlap(self):
        self.alter(7, (2, 3, 4), "Overlapping", key="create:large_cogwheel", axis="z")

    def test_disconnected_or_conflicting_gears(self):
        self.alter(1, (4, 6, 4), "Disconnected", axis="z")
        # A second pair of gears behind the chain demands opposite speeds on equal-speed shafts.
        def bypass(obj):
            gear = next(b for b in obj["blocks"] if b["pos"] == [2, 3, 4])
            for x in (1, 2):
                obj["blocks"].append(dict(pos=[x, 3, 6], state=gear["state"]))
        self.reject(7, bypass, "Rotation conflict")

    def test_belt_funnel(self):
        self.alter(3, (8, 2, 4), "Belt funnel", shape="pushing")
        self.alter(6, (9, 2, 4), "Funnel target", facing="east")
        self.alter(5, (21, 2, 7), "Funnel target", powered="true")

    def test_fan_and_seed_branch(self):
        self.alter(4, (15, 2, 3), "Fan path", facing="north")
        self.alter(4, (11, 5, 6), "Seed outlet", extracting="false")
        self.alter(4, (11, 5, 4), "Comparator cutoff", facing="north")

    def test_forest(self):
        self.alter(5, (14, 5, 7), "Interface gap", facing="east")
        self.alter(5, (21, 2, 8), facing="east")
        self.alter(5, (11, 4, 8), facing="up")

    def test_alloy(self):
        self.alter(6, (11, 2, 4), "Basin spout", facing="west")
        self.alter(6, (10, 2, 4), facing="west")

    def test_heavy(self):
        self.alter(7, (8, 2, 3), "Crafter route", pointing="up")
        self.alter(7, (1, 3, 5), "Chain coupling", part="end")

    def test_burner_access(self):
        obj = self.objects[7]
        cells = {tuple(b["pos"]): b["state"] for b in obj["blocks"]}
        names = {p: obj["palette"][idx]["Name"] for p, idx in cells.items()}
        self.assertEqual(names[3, 1, 2], "create:blaze_burner")
        for z in (0, 1):
            self.assertNotIn((3, 1, z), names)
        for p in ((2, 1, 1), (2, 2, 1), (2, 3, 1), (3, 3, 1)):
            self.assertEqual(names[p], "create:andesite_casing")
        self.assertEqual(names[3, 4, 1], "create:cogwheel")
        self.assertEqual(names[3, 2, 2], "create:basin")
        self.assertEqual(names[3, 4, 2], "create:mechanical_mixer")

        def block_port(z):
            return lambda obj: obj["blocks"].append({"pos": [3, 1, z], "state": cells[2, 1, 1]})

        self.reject(8, block_port(1), "No horizontal burner access")
        self.reject(8, block_port(0), "Blocked north fuel port")

        def close_hatch(obj):
            floor = next(b for b in obj["blocks"] if b["pos"] == [9, 0, 6])
            obj["blocks"].append({"pos": [10, 0, 6], "state": floor["state"]})

        self.reject(12, close_hatch, "Closed burner hatch")

    def test_assembly(self):
        self.alter(8, (17, 3, 6), "Assembly head", facing="up")
        self.alter(8, (9, 3, 6), "Disconnected", axis_along_first="false")

    def test_stock_links(self):
        for i, p in ((9, (2, 3, 2)), (9, (7, 1, 2)), (10, (4, 1, 4))):
            self.alter(i, p, "Stock link", facing="west")
        self.alter(10, (5, 2, 6), "Vault envelope", axis="z")

    def test_boiler(self):
        self.alter(11, (9, 1, 5), "Burner", blaze="none")
        self.alter(12, (9, 5, 5), "Tank layer", top="false")
        self.alter(12, (10, 4, 4), "Engine piston", facing="south")
        self.alter(12, (12, 4, 2), "Disconnected|Output bus", key="create:shaft", axis="x")

    def test_pumps(self):
        self.alter(11, (7, 2, 6), "pump path", facing="west")
        self.alter(12, (10, 2, 10), "Pipe ports", down="false")
        self.alter(12, (10, 1, 10), "Renewable pool", level="1")

    def test_package_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            stage(root)
            stage(root)
            self.assertEqual(len(list((root/"schematics").glob("*.nbt"))), 12)
            for path in self.paths:
                self.assertEqual((root/"schematics"/path.name).read_bytes(), path.read_bytes())

    def test_collision_preflight(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            dest = root/"schematics"
            dest.mkdir()
            protected = dest/self.paths[-1].name
            protected.write_bytes(b"existing")
            with self.assertRaisesRegex(ValueError, "Collision"):
                stage(root)
            self.assertEqual(list(dest.iterdir()), [protected])
            self.assertEqual(protected.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
