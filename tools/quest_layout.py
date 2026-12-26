"""Audit straight dependencies in WinterTown's JSON-compatible FTB chapters."""
import argparse
import json
import math
from fractions import Fraction
from itertools import combinations
from pathlib import Path

CHAPTERS = Path(__file__).resolve().parents[1] / "alpha/config/ftbquests/quests/chapters"


def orient(a, b, p):
    return (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])


def distance2(a, b):
    return (b[0] - a[0]) ** 2 + (b[1] - a[1]) ** 2


def geometry(chapter):
    """Use integer predicates on the common decimal grid, including cutoffs."""
    nodes = [*chapter["quests"], *chapter.get("quest_links", [])]
    coords = {n["id"]: (Fraction(str(n["x"])), Fraction(str(n["y"]))) for n in nodes}
    if len(coords) != len(nodes):
        raise ValueError("Duplicate node ID")
    scale = math.lcm(100, *(v.denominator for xy in coords.values() for v in xy))
    points = {k: (int(x * scale), int(y * scale)) for k, (x, y) in coords.items()}
    # Only dependencies with both endpoints displayed have a local segment.
    links = {n["linked_quest"]: n["id"] for n in chapter.get("quest_links", [])}
    edges = []
    for n in nodes:
        for dep in n.get("dependencies", []):
            src = dep if dep in points else links.get(dep)
            if src is not None:
                edges.append((src, n["id"]))
    return points, edges, scale


def coverage(chapter, points, scale):
    """Check node centres against the chapter's axis-aligned background."""
    frames = chapter.get("images", [])
    if any(f.get("rotation", 0) for f in frames):
        raise ValueError("Expected axis-aligned chapter backgrounds")
    outside = [k for k, (x, y) in points.items() if not any(
        abs(x / scale - f["x"]) <= f["width"] / 2 and
        abs(y / scale - f["y"]) <= f["height"] / 2 for f in frames)]
    return dict(total=len(points), covered=len(points) - len(outside), outside=outside)


def audit(chapter):
    """Report offending pairs by ID. Shared rays count if their interiors overlap."""
    points, edges, scale = geometry(chapter)
    crossings, overlaps, passes, long = [], [], [], []
    longest = 0
    for e, f in combinations(edges, 2):
        a, b = map(points.get, e)
        c, d = map(points.get, f)
        u, v = orient(a, b, c), orient(a, b, d)
        if u * v < 0 and orient(c, d, a) * orient(c, d, b) < 0:
            crossings.append((e, f))
        elif u == v == 0 and max(min(a, b), min(c, d)) < min(max(a, b), max(c, d)):
            # Lexicographic order is monotone along any line, even a vertical one.
            overlaps.append((e, f))

    for e in edges:
        a, b = map(points.get, e)
        dx, dy = b[0] - a[0], b[1] - a[1]
        length2 = distance2(a, b)
        longest = max(longest, length2)
        if dx and dy and length2 > (360 * scale // 100) ** 2:
            long.append(dict(edge=e, length=math.sqrt(length2) / scale))
        for k, p in points.items():
            dot = dx * (p[0] - a[0]) + dy * (p[1] - a[1])
            if 0 < dot < length2 and orient(a, b, p) ** 2 < (72 * scale // 100) ** 2 * length2:
                passes.append((e, k))

    close = [(i, j) for i, j in combinations(points, 2)
             if distance2(points[i], points[j]) < (115 * scale // 100) ** 2]
    return dict(edges=len(edges), strict_crossings=len(crossings),
                collinear_overlaps=len(overlaps), node_pass_throughs=len(passes),
                node_overlaps=len(close), max_edge_len=math.sqrt(longest) / scale,
                long_diagonals=long, bg_coverage=coverage(chapter, points, scale),
                details=dict(crossings=crossings, collinear=overlaps, passes=passes, close=close))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", type=Path, nargs="*", help="default: all chapters")
    parser.add_argument("--json", action="store_true", help="include segment and node IDs")
    args = parser.parse_args()
    reports = {p.stem: audit(json.loads(p.read_bytes()))
               for p in args.files or sorted(CHAPTERS.glob("*.snbt"))}
    if args.json:
        print(json.dumps(reports, indent=2))
        return
    print("book edges cross collinear pass close max_len long covered")
    for name, r in reports.items():
        bg = r["bg_coverage"]
        print(f"{name:4} {r['edges']:5} {r['strict_crossings']:5} {r['collinear_overlaps']:9}"
              f" {r['node_pass_throughs']:4} {r['node_overlaps']:5} {r['max_edge_len']:7.3f}"
              f" {len(r['long_diagonals']):4} {bg['covered']}/{bg['total']}")


if __name__ == "__main__":
    main()
