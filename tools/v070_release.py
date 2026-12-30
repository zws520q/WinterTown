"""Assemble and audit the isolated WinterTown 0.7.0 release."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import stat
import tomllib
import zipfile

import combatfx
import v07_alpha

ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "v07"
NAME = "WinterTown-0.7.0"
BASE_NAME = NAME + "-alpha"
TOTAL = {"client": 143, "server": 128}
SKIP = {combatfx.JAR, "wintertown-combatfx-1.20.1-0.2.0.jar"}
BASE_DIRS = {"config", "defaultconfigs", "resourcepacks", "schematics"}
CLIENT_EXTRA = ("README_CLIENT.md", "install-fancymenu.bat")
SERVER_EXTRA = ("README_SERVER.md", "start-server.bat", "start-server.sh")
PRIVATE = {"saves", "logs", "crash-reports", "screenshots", "playerdata", ".minecraft", "pcl2",
           "world", "journeymap", "xaeroworldmap", "natives", "libraries",
           "accounts.json", "launcher_accounts.json", "launcher_profiles.json", "servers.dat",
           "usercache.json", "optionsof.txt", "optionsshaders.txt", "ops.json", "whitelist.json",
           "banned-ips.json", "banned-players.json", "eula.txt", "server.properties", "session.lock"}
TEXT = {".json", ".json5", ".snbt", ".toml", ".txt", ".mcfunction", ".md", ".ini", ".properties", ".bat", ".sh"}
ABSOLUTE = re.compile(r"(?i)(?<![a-z0-9])(?:[a-z]:[\\/](?!/)|file:/+|/(?:Users|home|mnt/[a-z])/[a-z0-9_.-]+/)")
PRIVATE_FIELD = re.compile(r'(?i)"(?:access_token|accessToken|refresh_token|refreshToken|username|selectedAccount)"\s*:\s*"(?!\$\{)[^"]+"')
OPTIONS = {
    "key_keybinds.combatroll.roll": "key.keyboard.r",
    "key_key.rehooked.fire_hook_key": "key.keyboard.c",
    "key_key.ftbquests.quests": "key.keyboard.k",
    "key_key.puffish_skills.open": "key.keyboard.o",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes())


def sha(path, kind="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, kind).hexdigest()


def save(path, value):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


def inventory(directory):
    return {path.name: [sha(path, "sha512"), path.stat().st_size]
            for path in sorted(directory.glob("*.jar"))}


def copy(source, target):
    require(source.is_file() and not source.is_symlink() and not source.is_junction(), f"Unsafe source: {source.name}")
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def copy_tree(source, target, skip=()):
    for path in sorted(source.rglob("*")):
        require(not path.is_symlink() and not path.is_junction(), "Staging input has a link")
        if path.is_file() and path.relative_to(source).as_posix() not in skip:
            copy(path, target/path.relative_to(source))


def validate_keys(root, changes=None):
    path = root/"options.txt"
    raw = path.read_bytes()
    require(not raw.startswith((b"\xef\xbb\xbf", b"\xff\xfe", b"\xfe\xff")), "Options encoding")
    entries = [tuple(line.split(":", 1)) for line in raw.decode("utf-8").splitlines()]
    require(len(entries) == len(dict(entries)), "Duplicate option")
    options = dict(entries)
    changes = changes or {}
    for key, value in (OPTIONS | changes).items():
        require(options.get(key) == value, f"Keybinding {key}")
    assigned = Counter(value for key,value in entries if key.startswith("key_") and value != "key.keyboard.unknown")
    added = sum(key.startswith("key_iris.") and value != "key.keyboard.unknown" for key, value in changes.items())
    require(sum(assigned.values()) == 143 + added and assigned["key.keyboard.m"] == 0, "D1 binding coverage")
    repeats = {key: count for key,count in assigned.items() if count > 1}
    expected = {"key.mouse.left", "key.mouse.right", "key.keyboard.w", "key.keyboard.a",
                "key.keyboard.left.shift", "key.keyboard.left.control", "key.mouse.middle", "key.keyboard.down",
                "key.keyboard.up", "key.mouse.left:SHIFT", "key.mouse.left:CONTROL"}
    pairs = sum(count*(count - 1)//2 for count in repeats.values())
    require(repeats.keys() == expected and pairs == 32, f"Unexpected D1 key conflicts: {list(repeats)}")
    hotkeys = read(root/"config/forgematica.json")["Hotkeys"]
    require(tuple(hotkeys[k]["keys"] for k in ("openGuiMainMenu", "openGuiSettings", "toggleAllRendering"))
            == ("M", "M,0", "M,MINUS"), "D3 projection hotkeys")
    return {"assigned": sum(assigned.values()), "sameValueGroups": repeats, "sameValuePairs": pairs}


def validate_client(root, count):
    audio = root/"resourcepacks/WinterTown-Boss-FX/assets/wintertown"
    original = read(ROOT/"tools/v070_audio_baseline.json")
    require(len(read(audio/"sounds.json")) == 35, "CombatFX event count")
    require(len(list((audio/"sounds/fx").glob("*.ogg"))) == 35, "CombatFX OGG count")
    require(all(sha(audio/"sounds/fx"/name) == pinned for name,pinned in original.items()), "Original OGG changed")
    require(len(list((root/"schematics").glob("*.nbt"))) == 28, "Blueprint count")
    layout = (root/"config/fancymenu/customization/wintertown_title.txt").read_text(encoding="utf-8")
    require(layout.count("element_type = vanilla_button") == 10 and layout.count("is_hidden = true") == 3,
            "WinterTown title layout")
    require("menu_background" in layout and "title_screen" in layout, "FancyMenu title anchor")
    require(len(list((root/"mods").glob("*.jar"))) == count, "Unexpected client JAR count")
    return validate_keys(root)


def validate_shared(root):
    paxi = root/"config/paxi"
    require(read(paxi/"datapack_load_order.json")["loadOrder"] == v07_alpha.ORDER, "Paxi order")
    require(len(list((root/"config/ftbquests/quests/chapters").glob("*.snbt"))) == 21, "Quest chapters")
    require(len(list((root/"config/ftbquests/quests/reward_tables").glob("*.snbt"))) == 4, "Reward tiers")
    scaling = tomllib.loads((root/"defaultconfigs/wintertown_combatfx-server.toml").read_text("utf-8"))
    require(scaling["scaleVerifiedTargets"] and scaling["dodgeEnabled"] and scaling["protection"] == "OFF",
            "CombatFX production config")
    roll = read(root/"config/combatroll/server.json5")
    require(roll["roll_duration"] == 6 and roll["invulnerable_ticks_upon_roll"] == 0
            and roll["roll_cooldown"] == 1.2 and roll["exhaust_on_roll"] == 0, "Combat Roll production settings")


def properties_paths(artifact, side, alpha, destination, official, additions):
    old = alpha/f"{side}-payload"
    pins = read(alpha/f"{side}-sha512.json")
    v07_alpha.verify(old, side, pins)
    destination.mkdir()
    for directory in BASE_DIRS:
        if not (old/directory).is_dir():
            continue
        if directory == "config":
            for sub in (old/directory).iterdir():
                if sub.name.casefold() == "lootbeams":
                    continue
                (copy_tree if sub.is_dir() else copy)(sub, destination/directory/sub.name)
        elif directory == "schematics":
            for source in sorted((old/directory).rglob("*.nbt")):
                target = destination/directory/source.name
                require(not target.exists(), f"Blueprint name collision: {source.name}")
                copy(source, target)
        else:
            copy_tree(old/directory, destination/directory)
    for filename, pin in pins.items():
        if filename not in SKIP:
            copy(old/"mods"/filename, destination/"mods"/filename)
    info = read(combatfx.LOCK)
    require(artifact.name == combatfx.JAR and [sha(artifact, "sha512"), artifact.stat().st_size]
            == [info["sha512"], info["size"]], "CombatFX artifact changed")
    copy(artifact, destination/"mods"/artifact.name)
    expected = {name: pin for name,pin in pins.items() if name not in SKIP}
    require(len(pins)-len(expected) == 1, "Expected one alpha CombatFX jar")
    expected[artifact.name] = [info["sha512"], info["size"]]
    copy_tree(RELEASE/"common", destination)
    key_report = None
    if side == "client":
        for info in additions:
            filename = info["filename"]
            require(filename == Path(filename).name and filename not in expected, "Duplicate client addition")
            expected[filename] = [info["sha512"], info["fileSize"]]
            require([sha(official/filename,"sha512"),(official/filename).stat().st_size] == expected[filename],
                    f"Client addition changed: {filename}")
            copy(official/filename, destination/"mods"/filename)
        copy_tree(RELEASE/"client", destination)
        copy_tree(ROOT/"client/resourcepacks/WinterTown-Boss-FX",destination/"resourcepacks/WinterTown-Boss-FX")
        aether = destination/"config/aether-common.toml"
        text = aether.read_text("utf-8")
        for option in ("Add Temporary Freezing automatically","Add Ruined Portals automatically"):
            text,n = re.subn(r'(?m)^([ \t]*"'+option+r'"\s*=\s*)false[ \t]*$', r"\g<1>true", text)
            require(n == 1, f"Expected alpha client default for {option}")
        aether.write_text(text, "utf-8", newline="\n")
        key_report = validate_client(destination, TOTAL[side])
    validate_shared(destination)
    actual = inventory(destination/"mods")
    require(actual == expected and len(actual) == TOTAL[side], f"{side} SHA-512 lock mismatch")
    return actual, key_report


def metadata_from_profile(old, staged):
    source = old/f"{BASE_NAME}.json"
    raw = read(source)
    fields = {"arguments","assetIndex","assets","complianceLevel","downloads","id","javaVersion","libraries",
              "logging","mainClass","minimumLauncherVersion","releaseTime","time","type","clientVersion"}
    require(raw.keys() == fields and raw["id"] == BASE_NAME, "Unknown fields in PCL2 profile")
    require(raw["javaVersion"]["majorVersion"] == 17 and raw["clientVersion"] == "1.20.1", "Java/Minecraft profile")
    args = raw["arguments"]["game"]
    require(args[args.index("--fml.forgeVersion")+1] == "47.4.32", "Forge profile pin")
    raw["id"] = NAME
    save(staged/f"{NAME}.json", raw)
    code = old/f"{BASE_NAME}.jar"
    require(sha(code, "sha1") == raw["downloads"]["client"]["sha1"], "Local vanilla JAR SHA-1")
    copy(code, staged/f"{NAME}.jar")
    pcl = staged/"PCL"
    pcl.mkdir()
    content = ("VersionArgumentIndie:1\r\nVersionArgumentIndieV2:True\r\n"
               "VersionArgumentJavaRange:[17,18)\r\nVersionRamType:1\r\nVersionRamCustom:23\r\n"
               "VersionAdvanceJvm:-XX:+UseG1GC -XX:MaxGCPauseMillis=100\r\n")
    (pcl/"Setup.ini").write_bytes(content.encode("ascii"))


def zip_config_audit(name, data):
    path = Path(name)
    require(not path.is_absolute() and ".." not in path.parts, f"Invalid archive path: {name}")
    sensitive = set(part.casefold() for part in path.parts) & PRIVATE
    if path.parts[1:] == ("resourcepacks", "WinterTown-ZH", "assets", "xaeroworldmap", "lang", "zh_cn.json"):
        sensitive.discard("xaeroworldmap")
    require(not sensitive, f"Private archive path: {name}")
    require(path.suffix.lower() not in {".log", ".dat", ".mca", ".pem", ".key", ".dmp"}, f"Runtime file: {name}")
    if path.suffix.lower() in TEXT:
        text = data.decode("utf-8-sig")
        require(not ABSOLUTE.search(text) and not PRIVATE_FIELD.search(text), f"Private path or field in {name}")


def mods_audit(root):
    seen = []
    for jar in sorted((root/"mods").glob("*.jar")):
        require(not v07_alpha.EXCLUDED.search(jar.name), f"Excluded JAR: {jar.name}")
        with zipfile.ZipFile(jar) as archive:
            for meta in ("META-INF/mods.toml", "META-INF/jarjar/metadata.json"):
                if meta in archive.namelist():
                    data = archive.read(meta).decode("utf-8", errors="replace")
                    if meta.endswith(".toml"):
                        first = re.split(r"\[\[dependencies\.", data)[0]
                        own = re.findall(r'(?m)^\s*modId\s*=\s*"([^"]+)', first)
                        require(all(not v07_alpha.EXCLUDED.search(i) for i in own), f"Excluded mod in {jar.name}")
                        seen.extend(own)
                    else:
                        for value in json.loads(data).get("jars", ()):
                            nested = value["path"]
                            require(not v07_alpha.EXCLUDED.search(nested), f"Excluded embedded mod in {jar.name}")
                            with zipfile.ZipFile(io.BytesIO(archive.read(nested))) as embedded:
                                if "META-INF/mods.toml" in embedded.namelist():
                                    inner = embedded.read("META-INF/mods.toml").decode("utf-8", errors="replace")
                                    inner = re.split(r"\[\[dependencies\.", inner)[0]
                                    ids = re.findall(r'(?m)^\s*modId\s*=\s*"([^"]+)', inner)
                                    require(all(not v07_alpha.EXCLUDED.search(i) for i in ids), f"Excluded nested mod in {jar.name}")
    return sorted(seen)


def archive(source, target, client=False, skip=(), *, unix_executables=()):
    paths = {}
    for file in sorted(source.rglob("*")):
        require(not file.is_symlink() and not file.is_junction(), "Unsafe pack link")
        if file.is_file():
            relative = file.relative_to(source).as_posix()
            if relative in skip:
                continue
            zip_config_audit(relative, file.read_bytes() if file.suffix.lower() in TEXT else b"")
            paths[relative] = sha(file)
    with zipfile.ZipFile(target, "x", allowZip64=True) as zip_file:
        for relative in sorted(paths):
            path = source/relative
            compression = (zipfile.ZIP_STORED if path.suffix.lower() in {".jar", ".zip", ".png", ".ogg"}
                           else zipfile.ZIP_DEFLATED)
            if relative in unix_executables:
                entry = zipfile.ZipInfo.from_file(path, relative)
                entry.create_system = 3
                entry.external_attr = (stat.S_IFREG | 0o755) << 16
                zip_file.writestr(entry, path.read_bytes(), compress_type=compression)
            else:
                zip_file.write(path, relative, compression)
    with zipfile.ZipFile(target) as reader:
        files = reader.namelist()
        require(len(set(name.casefold() for name in files)) == len(files) and set(files) == paths.keys(), "Archive manifest")
        require(reader.testzip() is None, "Archive CRC")
        for name in files:
            with reader.open(name) as entry:
                require(hashlib.file_digest(entry, "sha256").hexdigest() == paths[name], f"Archive content SHA-256: {name}")
        if client:
            require(sum(name.endswith(".jar") for name in files) == 142, "Portable pack JAR count")
    return {"bytes": target.stat().st_size, "sha256": sha(target), "crc": "ok", "files": paths}


def assemble(lab, alpha, artifact, versions, output):
    require(not output.exists() and not output.is_symlink(), "Use a new release staging path")
    output.mkdir()
    additions = read(RELEASE/"client-additions.lock.json")["mods"]
    [external] = [entry for entry in additions if not entry["embed"]]
    official = lab/"evidence/official"
    runtime = output/NAME
    distribution = output/"friends"
    distribution.mkdir()
    server = output/"server"
    client_pins, keys = properties_paths(artifact,"client",alpha,runtime,official,additions)
    server_pins,_ = properties_paths(artifact,"server",alpha,server,official,additions)
    client_ids, server_ids = mods_audit(runtime), mods_audit(server)
    for id in ("fancymenu", "konkrete", "melody", "dynamic_fps"):
        require(client_ids.count(id) == 1 and id not in server_ids, f"{id} side")
    require(all(not re.search(r"(?i)canary|memoryleakfix|embeddium\+\+|oculus", name) for name in server_pins),
            "Unexpected server optimization mods")
    for filename in CLIENT_EXTRA:
        copy(RELEASE/"friends"/filename, distribution/filename)
    for filename in SERVER_EXTRA:
        copy(RELEASE/"server"/filename, server/filename)
    (server/"start-server.sh").chmod(0o755)
    save(distribution/"CLIENT_MODS.lock.json", {"mods":client_pins,"external":external})
    save(server/"SERVER_MODS.lock.json", {"mods":server_pins})
    metadata_from_profile(versions/BASE_NAME, runtime)
    copy_tree(runtime, distribution/NAME, skip={f"mods/{external['filename']}", f"{NAME}.jar"})
    receipt = {"client": archive(distribution,output/f"{NAME}-client-pcl2.zip", client=True),
               "server": archive(server,output/f"{NAME}-server.zip"),
               "locked": {"client": client_pins, "server": server_pins}, "clientKeyCheck":keys,
               "external":external, "clientModIds":client_ids, "serverModIds":server_ids}
    save(output/"pack-audit.json", receipt)
    return runtime


def fingerprint_tree(versions, name, must_exist):
    root = versions.parent
    selected = versions/name
    require(selected.exists() == must_exist and not selected.is_symlink(), "Wrong installation target state")
    files, directories, saves = {}, {}, set()

    def entry(path):
        info = path.lstat()
        require(not info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT, f"Protected reparse point {path.name}")
        relative = path.relative_to(root).as_posix()
        attributes = [info.st_mtime_ns,info.st_birthtime_ns,info.st_file_attributes,
                      info.st_mode,info.st_ino,info.st_dev,info.st_nlink]
        if stat.S_ISDIR(info.st_mode):
            directories[relative] = attributes
            if path.parent.name.casefold() == "saves":
                saves.add(relative)
            for child in sorted(path.iterdir()):
                entry(child)
        else:
            require(stat.S_ISREG(info.st_mode), f"Unsupported protected file type: {path.name}")
            digest = sha(path)
            again = path.lstat()
            require(info.st_mtime_ns == again.st_mtime_ns and info.st_size == again.st_size
                    and info.st_ino == again.st_ino, "Protected file changed while reading")
            files[relative] = [*attributes, info.st_size, digest]

    instances = sorted(path for path in versions.iterdir() if path.name.casefold() != name.casefold())
    for path in instances:
        entry(path)
    if (root/"saves").exists():
        entry(root/"saves")
    return {"files":files,"directories":directories,"instances":sum(path.is_dir() for path in instances),
            "saves":sorted(saves),"saveFiles":sum("saves" in f.casefold().split("/") for f in files)}


def install(stage, versions, evidence):
    destination = versions/NAME
    require(not destination.exists() and not destination.is_symlink(), "PCL2 version name already exists")
    require(versions.resolve() == versions and stage.resolve() == stage and versions.drive == stage.drive,
            "Use a same-volume, non-aliased stage and version directory")
    expected = {p.relative_to(stage).as_posix():sha(p) for p in sorted(stage.rglob("*")) if p.is_file()}
    pack = read(stage.parent/"pack-audit.json")
    require(inventory(stage/"mods") == pack["locked"]["client"], "Staged client changed")
    validate_client(stage, TOTAL["client"])
    evidence.mkdir()
    before = fingerprint_tree(versions, NAME, False)
    save(evidence/"protected-before.json",before)
    stage.rename(destination)
    installed = {p.relative_to(destination).as_posix():sha(p) for p in sorted(destination.rglob("*")) if p.is_file()}
    after = fingerprint_tree(versions, NAME, True)
    save(evidence/"protected-after.json",after)
    save(evidence/"staged-sha256.json",expected)
    save(evidence/"installed-sha256.json",installed)
    delta = {kind:sorted(key for key in before[kind].keys() | after[kind].keys()
                         if before[kind].get(key) != after[kind].get(key))
             for kind in ("files","directories")}
    report = {"newFiles":len(installed), "newSha256Match":installed==expected, "protectedFiles":len(before["files"]),
              "protectedDirectories":len(before["directories"]), "protectedInstances":before["instances"],
              "protectedSaveTrees":len(before["saves"]), "protectedSaveFiles":before["saveFiles"],
              "changed":delta, "newSha512Match":inventory(destination/"mods")==pack["locked"]["client"]}
    save(evidence/"installation.json",report)
    require(not any(delta.values()) and report["newSha256Match"] and report["newSha512Match"],"Installation verification failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    build = modes.add_parser("assemble")
    for arg in ("lab","alpha","artifact","versions","output"):
        build.add_argument("--"+arg, type=Path,required=True)
    publish = modes.add_parser("install")
    for arg in ("stage","versions","evidence"):
        publish.add_argument("--"+arg, type=Path,required=True)
    args = vars(parser.parse_args())
    action = args.pop("mode")
    if action == "assemble":
        print(assemble(**args))
    else:
        install(**args)
