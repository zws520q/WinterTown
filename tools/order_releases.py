"""Validate the pinned order-supply dependencies: lock records and release JARs."""
import re
import tomllib
import zipfile
from pathlib import Path

from pack import ROOT, read_json, require
from prepare import verify as verify_file

LOCK = ROOT / "residents/orders.lock.json"
DEPENDENCIES = {"minecraft": "1.20.1", "forge": "47.4.32"}
# Pin the releases separately from the editable list of URLs and manifest fields.
RELEASES = {
    "contactquests": ("2.4.0-1.20.1", "7hdCiqtB", "daf45cdea1107475c4aa5cd2e2afceaefeb6ac7c"),
    "oelib": ("0.3.2", "9486539", "554864d1e39d131ec3412199f8c9fa3222f791f7"),
    "ftbquests": ("2001.4.22", "8078538", "70f3bd771ab3b5921ce1ff5f14166fab694ca1aa"),
    "ftblibrary": ("2001.2.13", "8226927", "a5427d5ff07eb044144ed0b54308370d88bce17e"),
}
PLACEHOLDER = re.compile(r"\$\{[^}]*\}")


def check(lock=None):
    lock = read_json(LOCK) if lock is None else lock
    require(lock.get("dependencies") == DEPENDENCIES, "Orders dependencies changed")
    mods = lock.get("mods", [])
    require([mod.get("id") for mod in mods] == list(RELEASES),
            "Expected ContactQuests, OELib, FTB Quests and FTB Library")
    for mod in mods:
        require((mod.get("number"), mod.get("release"), mod.get("sha1")) == RELEASES[mod["id"]]
                and mod.get("sides") == ["client", "server"]
                and re.fullmatch(r"[\w.+-]+\.jar", mod.get("filename", ""))
                and mod["number"] in mod["filename"]
                and mod.get("source", "").endswith("/" + mod["release"])
                and mod.get("download", "").endswith("/" + mod["filename"])
                and re.fullmatch(r"[a-f0-9]{128}", mod.get("sha512", ""))
                and mod["sha512"] != "0" * 128 and mod.get("fileSize", 0) > 0
                and mod.get("license") and mod.get("requires"), f"Invalid lock for {mod['id']}")
    cq, oe, quests, library = mods
    require(cq["loader"] == "kotlinforforge" and cq["requires"]["oelib"] == "[0.3.2,)"
            and cq["requires"]["ftbquests"] == "[2001.4.22,2002)"
            and cq["requires"]["ftblibrary"] == "[2001.2.13,2002)"
            and set(oe["requires"]) == {"minecraft", "forge"}
            and set(quests["optional"]) == {"itemfilters"}
            and library["optional"]["ftbquests"] == "[2001.4.8,)", "Review order dependencies")
    return mods


def _metadata(archive, jar, mod):
    require("META-INF/mods.toml" in archive.NameToInfo,
            f"Missing mods.toml: {jar.name}")
    raw = archive.read("META-INF/mods.toml")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"Invalid mods.toml encoding: {jar.name}: {exc}") from exc
    require(not PLACEHOLDER.search(text), f"Unresolved mods.toml placeholder: {jar.name}")
    info = tomllib.loads(text)
    require(info.get("modLoader") == mod["loader"], f"Unexpected loader: {jar.name}")
    entries = info.get("mods", [])
    require(isinstance(entries, list) and all(isinstance(entry, dict) for entry in entries)
            and [(entry.get("modId"), entry.get("version")) for entry in entries]
            == [(mod["id"], mod["number"])], f"Unexpected mod metadata: {jar.name}")
    require(info.get("license") == mod["license"], f"Unexpected license: {jar.name}")
    dependencies = info.get("dependencies", {})
    require(isinstance(dependencies, dict), f"Invalid dependencies: {jar.name}")
    rows = dependencies.get(mod["id"], [])
    require(isinstance(rows, list), f"Invalid dependencies: {jar.name}")
    mandatory, optional = {}, {}
    for dep in rows:
        require(isinstance(dep, dict) and isinstance(dep.get("modId"), str)
                and dep["modId"] and isinstance(dep.get("versionRange", ""), str),
                f"Invalid dependency metadata: {jar.name}")
        target = mandatory if dep.get("mandatory") else optional
        require(dep["modId"] not in target, f"Duplicate dependency: {jar.name}")
        target[dep["modId"]] = dep.get("versionRange", "")
    require(mandatory == mod["requires"], f"Mandatory dependencies changed: {jar.name}")
    require(optional == mod.get("optional", {}), f"Optional dependencies changed: {jar.name}")


def verify(cache, mods):
    """Verify local JARs against their locked hashes and mods.toml metadata."""
    cache, mods = Path(cache), list(mods)
    require(cache.is_dir() and mods, "Missing order JARs or cache")
    report = {}
    for mod in mods:
        require(re.fullmatch(r"[\w.+-]+\.jar", mod["filename"]),
                f"Invalid filename: {mod['filename']}")
        jar = cache / mod["filename"]
        require(jar.is_file(), f"Missing JAR: {jar}")
        for algorithm in ("sha512", "sha1"):
            verify_file(jar, algorithm, mod[algorithm], mod["fileSize"])
        try:
            with zipfile.ZipFile(jar) as archive:
                _metadata(archive, jar, mod)
        except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
            raise ValueError(f"Invalid JAR: {jar.name}: {exc}") from exc
        report[mod["filename"]] = {
            "id": mod["id"], "number": mod["number"], "license": mod["license"],
        }
    return report
