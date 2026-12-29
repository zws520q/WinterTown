"""One validated set of root-level structure files for archives and staged clients."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "client/schematics"


def safe(path):
    if path.is_symlink() or path != path.resolve() or ".minecraft" in str(path).lower() or "saves" in path.parts:
        raise ValueError(f"Unsafe template path: {path}")


def files(root=ROOT):
    result = {}
    names = set()
    for folder, count, field, digest in (
        ("wintertown_create", 12, "sha512", hashlib.sha512),
        ("wintertown_arch", 10, "文件校验值（SHA256）", hashlib.sha256),
        ("", 10, "sha512", hashlib.sha512),
    ):
        source = root / folder
        manifest = source / ("manifest.json" if folder else "v075.json")
        safe(manifest)
        expected = json.loads(manifest.read_text("utf8"))
        actual = {p.name for p in source.iterdir() if p.suffix.casefold() == ".nbt"}
        if len(expected) != count or actual != expected.keys():
            raise ValueError(f"Blueprint set mismatch: {source}")
        for name, row in expected.items():
            if name.casefold() in names:
                raise ValueError(f"Duplicate blueprint: {name}")
            if not re.fullmatch(r"wt_[a-zA-Z0-9_]+\.nbt", name):
                raise ValueError(f"Unsafe blueprint name: {name}")
            path = source / name
            safe(path)
            data = path.read_bytes()
            if not data.startswith(b"\x1f\x8b") or digest(data).hexdigest() != row[field]:
                raise ValueError(f"Blueprint drift: {name}")
            result[name] = data
            names.add(name.casefold())
    return result


def stage(client, root=ROOT):
    target = client / "schematics"
    safe(target)
    payload = files(root)
    managed = {name.casefold() for name in payload}
    if target.exists():
        for path in target.iterdir():
            if path.name.casefold() not in managed:
                continue
            safe(path)
            if path.name not in payload or not path.is_file() or path.read_bytes() != payload[path.name]:
                raise ValueError(f"Blueprint collision: {path}")
    target.mkdir(parents=True, exist_ok=True)
    for name, data in payload.items():
        path = target / name
        if not path.exists():
            with path.open("xb") as out:
                out.write(data)
        if path.read_bytes() != data:
            raise ValueError(f"Blueprint copy failed: {path}")
