"""Geometric regressions for all shipped quest chapters."""
import json
import unittest

from quest_layout import CHAPTERS, audit


def sample(coords, edges, links=()):
    nodes = [dict(id=str(i), x=x, y=y, dependencies=[])
             for i, (x, y) in enumerate(coords)]
    for src, dst in edges:
        nodes[dst]["dependencies"].append(str(src))
    return audit(dict(quests=nodes, quest_links=list(links),
                      images=[dict(x=0, y=0, width=10, height=8)]))


class GeometryTest(unittest.TestCase):
    def test_strict_intersections(self):
        r = sample([(0, 0), (2, 2), (2, 0), (0, 2)], [(0, 1), (2, 3), (0, 2)])
        self.assertEqual(r["strict_crossings"], 1)
        self.assertEqual(r["node_pass_throughs"], 0)
        self.assertEqual(r["collinear_overlaps"], 0)

    def test_collinear_interiors(self):
        r = sample([(0, 4), (0, 2), (0, 0), (0, -2)], [(0, 1), (0, 2), (2, 3)])
        self.assertEqual(r["collinear_overlaps"], 1)
        self.assertEqual(r["node_pass_throughs"], 1)
        self.assertEqual(r["strict_crossings"], 0)
        r = sample([(0, 0), (2, 2), (1, 1), (3, 3)], [(0, 1), (3, 2)])
        self.assertEqual(r["collinear_overlaps"], 1)

    def test_clearance_and_open_projection(self):
        for p, count in [((2, .72), 0), ((2, -.719), 1), ((0, .1), 0), ((4, 0), 0)]:
            with self.subTest(p=p):
                link = dict(id="L", linked_quest="other", x=p[0], y=p[1])
                r = sample([(0, 0), (4, 0)], [(0, 1)], [link])
                self.assertEqual(r["node_pass_throughs"], count)
        for x, count in [(1.15, 0), (1.149, 1)]:
            link = dict(id="L", linked_quest="other", x=x, y=0)
            self.assertEqual(sample([(0, 0)], [], [link])["node_overlaps"], count)

    def test_diagonals_and_background(self):
        r = sample([(0, 0), (2.16, 2.88), (5, 0), (5.01, 4)], [(0, 1), (0, 2), (0, 3)])
        self.assertEqual([d["edge"] for d in r["long_diagonals"]], [("0", "3")])
        self.assertEqual(r["bg_coverage"], dict(covered=3, total=4, outside=["3"]))
        self.assertGreater(r["max_edge_len"], 6)


class BookTest(unittest.TestCase):
    def test_chapters(self):
        limits = dict(a02=2.13, a03=2, a04=2.83, a05=3.48, b00=3.5, l01=2.92)
        files = {p.stem: p for p in CHAPTERS.glob("*.snbt")}
        self.assertEqual(len(files), 18)
        self.assertTrue(limits.keys() <= files.keys())
        for name, path in files.items():
            with self.subTest(chapter=name):
                chapter = json.loads(path.read_bytes())
                r = audit(chapter)
                [frame] = chapter["images"]
                nodes = chapter["quests"] + chapter.get("quest_links", [])
                for node in nodes:
                    for axis, extent in (("x", "width"), ("y", "height")):
                        gap = frame[extent] / 2 - abs(node[axis] - frame[axis])
                        self.assertGreaterEqual(gap, node.get("size", 1) / 2, node["id"])
                if name == "l01":
                    bottom = frame["y"] + frame["height"] / 2
                    self.assertGreaterEqual(bottom - max(q["y"] for q in nodes), 1.75)
                details = r["details"]
                self.assertEqual(r["strict_crossings"], 0, details["crossings"])
                self.assertEqual(r["node_overlaps"], 0, details["close"])
                self.assertFalse(r["bg_coverage"]["outside"])
                self.assertFalse(r["long_diagonals"])
                if name in limits:
                    self.assertLessEqual(r["max_edge_len"], limits[name])
                # Frozen 0.5.2 a06: 18 -> 21 passes through 20 along 18 -> 20.
                # Never waive another edge pair or subtract it from the audit.
                if name == "a06":
                    root = "1060000000000012"
                    near = "1060000000000014"
                    far = "1060000000000015"
                    self.assertIn(details["collinear"], [[], [((root, near), (root, far))]])
                    self.assertIn(details["passes"], [[], [((root, far), near)]])
                else:
                    self.assertEqual(r["collinear_overlaps"], 0, details["collinear"])
                    self.assertEqual(r["node_pass_throughs"], 0, details["passes"])


if __name__ == "__main__":
    unittest.main()
