"""Offline consistency checks and client packaging, Python 3.11+."""
import argparse
import json
import re
import tomllib
import zipfile
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
LANG = ROOT / "client/resourcepacks/WinterTown-ZH"
DATA = ROOT / "server/WinterTest/datapacks/wintertown"
SIDES = {"client", "server"}
VALID_FRAMES = {"task", "goal", "challenge"}
ID_RE = re.compile(r"^[a-z0-9_.-]+:[a-z0-9_./-]+$")
MODS_ROW_RE = re.compile(
    r"^\|\[[^\]]+\]\(https://modrinth\.com/mod/([^/]+)/version/([^)]+)\)\|([^|]+)\|([^|]+)\|([^|]+)\|$"
)
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")

# Managed configs living under server/ that are shared with clients via .mrpack overrides
# and `prepare.py client`. Server-only configs (e.g. readyplayerfun-common.toml) are excluded.
SHARED_CONFIGS = (
    "config/lootr-common.toml",
    "config/waystones-common.toml",
    "config/aether-common.toml",
    "config/tectonic.json",
    "config/eclipticseasons-common.toml",
    "config/lithium.properties",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, f"Duplicate JSON key: {key}")
        result[key] = value
    return result


def read_json(file):
    try:
        return json.loads(file.read_text("utf-8"), object_pairs_hook=unique_object)
    except ValueError as exc:
        raise ValueError(f"{file}: {exc}") from exc


def side_label(sides):
    side_set = set(sides)
    if side_set == SIDES:
        return "双端"
    if side_set == {"client"}:
        return "客户端"
    return "服务端"


def validate_lock(lock):
    require(lock["dependencies"] == {"minecraft": "1.20.1", "forge": "47.4.32"},
            "Review the installer and client before changing the game or Forge version")
    mods = lock["mods"]
    require(mods, "Empty mod list")
    for field in ("path", "project", "slug"):
        require(len({m[field].casefold() for m in mods}) == len(mods), f"Duplicate {field}")
    by_side = {side: {m["project"] for m in mods if side in m["sides"]} for side in SIDES}
    for mod in mods:
        name = mod["path"]
        require(re.fullmatch(r"mods/[A-Za-z0-9_+.-]+\.jar", name), name)
        require(re.fullmatch(r"[A-Za-z0-9]+", mod["project"]) and
                re.fullmatch(r"[A-Za-z0-9]+", mod["versionID"]), name)
        expected = ("https://cdn.modrinth.com/data/" + mod["project"] +
                    "/versions/" + mod["versionID"] + "/" + name[5:])
        require(len(mod["downloads"]) == 1 and unquote(mod["downloads"][0]) == expected,
                f"Unexpected download: {name}")
        require(isinstance(mod["fileSize"], int) and mod["fileSize"] > 0, name)
        for algo, length in (("sha1", 40), ("sha512", 128)):
            digest = mod["hashes"][algo]
            require(len(digest) == length and re.fullmatch("[0-9a-f]+", digest), name)
        sides = set(mod["sides"])
        require(sides and sides <= SIDES, name)
        env = {s: "required" if s in sides else "unsupported" for s in SIDES}
        require(mod["env"] == env, f"Side mismatch: {name}")
        for side in sides:
            missing = set(mod["required"]) - by_side[side]
            require(not missing, f"{name} on {side} needs {missing}")
    return by_side


def validate_mods_doc(lock, doc_path=None):
    path = doc_path or (ROOT / "MODS.md")
    rows = {}
    for line in path.read_text("utf-8").splitlines():
        match = MODS_ROW_RE.match(line.strip())
        if match:
            slug, version_id, number, side, zh = match.groups()
            require(slug not in rows, f"Duplicate MODS.md row: {slug}")
            rows[slug] = (version_id, number, side, zh)
    expected = {
        m["slug"]: (m["versionID"], m["number"], side_label(m["sides"]), "有" if m["zh_cn"] else "未检出")
        for m in lock["mods"]
    }
    require(rows == expected, f"MODS.md drift: missing={sorted(set(expected) - set(rows))}, "
                              f"extra={sorted(set(rows) - set(expected))}, "
                              f"mismatched={sorted(k for k in set(expected) & set(rows) if rows[k] != expected[k])}")


def validate_configs():
    rpf_path = ROOT / "server/config/readyplayerfun-common.toml"
    require(rpf_path.is_file() and not rpf_path.is_symlink(), f"Missing config: {rpf_path}")
    seconds = tomllib.loads(rpf_path.read_text("utf-8"))["Server"]["pauseWhileEmptySeconds"]
    require(type(seconds) is int and 1 <= seconds <= 360, "Invalid pause threshold")
    for rel in SHARED_CONFIGS:
        path = ROOT / "server" / rel
        require(path.is_file() and not path.is_symlink(), f"Missing shared config: {rel}")
        if path.suffix == ".toml":
            tomllib.loads(path.read_text("utf-8"))
        elif path.suffix == ".json":
            read_json(path)
        elif path.suffix == ".properties":
            lines = [l.strip() for l in path.read_text("utf-8").splitlines() if l.strip() and not l.strip().startswith("#")]
            require(lines and all("=" in l for l in lines), f"Invalid properties config: {rel}")


def validate_doc_links(doc_files=None):
    if doc_files is None:
        doc_files = sorted(list(ROOT.glob("*.md")) + list((ROOT / "docs").glob("*.md")))
    for md in doc_files:
        text = md.read_text("utf-8")
        for target in MD_LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            clean = target.split("#", 1)[0]
            if not clean:
                continue
            resolved = (md.parent / clean).resolve()
            require(resolved.exists(), f"Broken doc link in {md.name}: {target}")


def validate_content():
    require(read_json(DATA / "pack.mcmeta")["pack"]["pack_format"] == 15, "Datapack format")
    require(read_json(LANG / "pack.mcmeta")["pack"]["pack_format"] == 15, "Resource format")
    for base in (DATA, LANG):
        for path in base.rglob("*"):
            require(not path.is_symlink(), f"Symlink: {path}")
            if path.suffix == ".json":
                obj = read_json(path)
                if base == LANG and path.parent.name == "lang":
                    require(isinstance(obj, dict) and obj, f"Empty lang file: {path}")
                    for key, value in obj.items():
                        require(isinstance(value, str) and value.strip(),
                                f"Empty translation value in {path.name}: {key}")
    validate_configs()
    base = DATA / "data/wintertown/advancements"
    graph = {}
    for path in base.rglob("*.json"):
        node = "wintertown:" + path.relative_to(base).with_suffix("").as_posix()
        obj = read_json(path)
        display = obj.get("display", {})
        icon_item = display.get("icon", {}).get("item", "")
        require(ID_RE.fullmatch(icon_item), f"Invalid advancement icon in {node}: {icon_item}")
        require(display.get("frame") in VALID_FRAMES, f"Invalid frame in {node}")
        require(isinstance(display.get("title"), str) and display["title"].strip(), f"Missing title: {node}")
        require(isinstance(display.get("description"), str) and display["description"].strip(),
                f"Missing description: {node}")
        criteria = obj.get("criteria")
        require(isinstance(criteria, dict) and criteria, f"Missing criteria: {node}")
        for cname, cdata in criteria.items():
            trigger = cdata.get("trigger", "")
            require(ID_RE.fullmatch(trigger), f"Invalid trigger in {node}.{cname}: {trigger}")
            cond = cdata.get("conditions", {})
            if "to" in cond:
                require(ID_RE.fullmatch(cond["to"]), f"Invalid dimension in {node}: {cond['to']}")
            for item_cond in cond.get("items", []):
                for item_id in item_cond.get("items", []):
                    require(ID_RE.fullmatch(item_id), f"Invalid item in {node}: {item_id}")
        graph[node] = obj.get("parent")
    require("wintertown:home" in graph and graph["wintertown:home"] is None, "Missing root")
    for node in graph:
        seen = set()
        while node != "wintertown:home":
            require(node in graph and node not in seen, f"Missing parent or cycle: {node}")
            seen.add(node)
            node = graph[node]
    validate_doc_links()
    validate_mild_seasons_datapack()
    return len(graph)


def validate_mild_seasons_datapack():
    seasons_dir = DATA / "data/eclipticseasons/eclipticseasons/crop/seasons"
    profiles = sorted(seasons_dir.glob("*.json"))
    require(len(profiles) == 15, f"Expected 15 seasonal crop profiles, found {len(profiles)}")
    for path in profiles:
        obj = read_json(path)
        terms = obj.get("solar_terms", {})
        require(len(terms) == 24, f"Expected 24 solar terms in {path.name}")
        max_grow = 0.0
        for term, rates in terms.items():
            grow = rates.get("grow_chance", 0.0)
            fertile = rates.get("fertile_chance", 0.0)
            require(grow >= 1.0 and fertile >= 1.0,
                    f"Out-of-season crop halt detected in {path.name}.{term}: {rates}")
            max_grow = max(max_grow, grow)
        require(max_grow > 1.0, f"Missing in-season growth boost in {path.name}")
    tag_file = DATA / "data/eclipticseasons/tags/blocks/crops/not_killed_by_climate.json"
    tag_obj = read_json(tag_file)
    require(tag_obj.get("values"), "Empty not_killed_by_climate tag")


def build(lock, version, out_dir=None):
    from v06_templates import files as templates
    fields = ("path", "hashes", "env", "downloads", "fileSize")
    files = [{key: m[key] for key in fields} for m in lock["mods"] if "client" in m["sides"]]
    index = {"formatVersion": 1, "game": "minecraft", "versionId": version,
             "name": "WinterTown " + version, "dependencies": lock["dependencies"],
             "files": files}
    content = {"modrinth.index.json": json.dumps(index, indent=2).encode("utf-8")}
    for name, data in templates().items():
        content["overrides/schematics/" + name] = data
    for path in sorted(LANG.rglob("*")):
        if path.is_file() and path.suffix in (".json", ".mcmeta"):
            entry = "overrides/" + path.relative_to(ROOT / "client").as_posix()
            content[entry] = path.read_text("utf-8").encode("utf-8")
    for rel in SHARED_CONFIGS:
        path = ROOT / "server" / rel
        entry = "overrides/" + rel
        content[entry] = path.read_text("utf-8").encode("utf-8")
    target_dir = Path(out_dir) if out_dir is not None else (ROOT / "dist")
    out = target_dir / f"WinterTown-{version}.mrpack"
    out.parent.mkdir(exist_ok=True, parents=True)
    temp = out.with_suffix(".tmp")
    with zipfile.ZipFile(temp, "w") as archive:
        for name, data in content.items():
            archive.writestr(zipfile.ZipInfo(name), data, compress_type=zipfile.ZIP_DEFLATED)
    with zipfile.ZipFile(temp) as archive:
        require(archive.testzip() is None and json.loads(archive.read("modrinth.index.json")) == index,
                "Invalid archive")
        require(set(archive.namelist()) == set(content), "Archive entry mismatch")
    temp.replace(out)
    print(out)
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["check", "build"])
    parser.add_argument("--version", default="0.2.0-dev")
    parser.add_argument("--out-dir", type=Path)
    args = parser.parse_args()
    require(re.fullmatch(r"\d+\.\d+\.\d+(-[a-z0-9.-]+)?", args.version), "Invalid version")
    data = read_json(ROOT / "versions.lock.json")
    sides = validate_lock(data)
    validate_mods_doc(data)
    count = validate_content()
    print(f"OK: {len(sides['client'])} client, {len(sides['server'])} server, {count} advancements")
    if args.command == "build":
        build(data, args.version, args.out_dir)
