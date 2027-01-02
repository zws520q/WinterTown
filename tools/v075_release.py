"""Assemble WinterTown 0.7.5 from the verified 0.7.0 release and pinned overlays."""
import argparse
import json
from pathlib import Path
import shutil
import zipfile

import combatfx
from v070_release import (ROOT, archive, copy, copy_tree, fingerprint_tree, inventory,
                          mods_audit, read, require, save, sha, validate_keys)
import v07_quests

NAME = "WinterTown-0.7.5"
PREVIOUS = "WinterTown-0.7.0"
SERVER_SHELL = "start-server.sh"
TOTAL = {"client": 144, "server": 128}
SHARED = Path("config/ftbquests/quests")
FX = Path("resourcepacks/WinterTown-Boss-FX")
MENU = Path("config/fancymenu")
TITLE_BUTTONS = ("singleplayer", "multiplayer", "mods", "options", "quit")
TITLE_BUTTON_TEXTURES = tuple(
    f"v4/{button}_{state}.png" for button in TITLE_BUTTONS for state in ("normal", "hover")
)
TITLE_RUNTIME_ART = ("wintertown_bg.png", "wintertown_logo.png", "left_scrim.png", "snow_overlay.gif",
                     "v4/version.png", *TITLE_BUTTON_TEXTURES)
ART = (*TITLE_RUNTIME_ART, "btn_normal.png", "btn_hover.png")
CLIENT = ROOT / "v07/client"
FRIENDS = ROOT / "v07/friends"
TITLE_LAYOUT = FRIENDS / "0.7.5/wintertown_title-v4.txt"
SHADER_LOCK = "SHADER_ASSETS.lock.json"
SHADER_SETUP = "install-shaders.bat"
SHADER_CONFIG = Path("config/oculus.properties")
SHADER_KEY_PREFIXES = ("key_iris.keybind.", "key_key.buildinggadgets2.")


def shader_bindings():
    lines = (CLIENT / "options.txt").read_text("utf-8").splitlines()
    return dict(line.split(":", 1) for line in lines if line.startswith(SHADER_KEY_PREFIXES))


def stage_shader_settings(source_options, runtime):
    lines = [line.split(":", 1) for line in source_options.read_text("utf-8").splitlines()]
    options = dict(lines)
    require(len(options) == len(lines), "Duplicate source option")
    options.update(shader_bindings())
    (runtime / "options.txt").write_text(
        "".join(f"{name}:{value}\n" for name, value in options.items()), encoding="utf-8", newline="\n"
    )
    copy(CLIENT / SHADER_CONFIG, runtime / SHADER_CONFIG)
    copy_tree(CLIENT / "shaderpacks", runtime / "shaderpacks")


def verify_shader_asset(path, pin):
    require(path.is_file() and path.stat().st_size == pin["size"]
            and sha(path, "sha512") == pin["sha512"], f"Official shader asset mismatch: {path.name}")


def validate_client(root):
    validate_keys(root, shader_bindings())
    for asset in ART:
        actual = root / MENU / "assets" / asset
        require(sha(actual) == sha(ROOT / "v07/client" / MENU / "assets" / asset), f"Title art: {asset}")
    layout = (root / MENU / "customization/wintertown_title.txt").read_text("utf8")
    require(all(f"/assets/{asset}" in layout for asset in TITLE_RUNTIME_ART), "FancyMenu art wiring")
    blueprints = root / "schematics"
    require(len(list(blueprints.glob("*.nbt"))) == 38, "Blueprint count")
    audio = root / FX / "assets/wintertown"
    audio_count = len(read(audio / "sounds.json"))
    require(audio_count == len(list((audio / "sounds/fx").glob("*.ogg"))),
            "CombatFX cue inventory")
    old_cues = read(ROOT / "tools/v070_audio_baseline.json")
    require(all(sha(audio / "sounds/fx" / name) == value for name, value in old_cues.items()),
            "Legacy cue hashes")
    with zipfile.ZipFile(root / "mods" / combatfx.JAR) as jar:
        subs = json.loads(jar.read("assets/wintertown_combatfx/story/cinematic_subtitles.json"))
        inventory = (len(subs.get("dimensions", [])), len(subs["boss_encounters"]),
                     len(subs["moments"]), audio_count)
        require(inventory in {(9, 21, 6, 37), (0, 21, 5, 36)},
                "Cinematic subtitle inventory")
    return True


def mods(source, destination, expected, artifact, external=None):
    lock = read(combatfx.LOCK)
    new = [sha(artifact, "sha512"), artifact.stat().st_size]
    require(new == [lock["sha512"], lock["size"]] and artifact.name == lock["name"] == combatfx.JAR,
            "CombatFX artifact lock")
    pending = {name: value for name, value in expected.items() if not name.startswith("wintertown-combatfx-")}
    require(len(pending) == len(expected)-1, "Expected one previous CombatFX artifact")
    destination.mkdir()
    for name in pending:
        copy(external if external is not None and name == external.name else source / name, destination / name)
    copy(artifact, destination / artifact.name)
    pending[artifact.name] = new
    require(inventory(destination) == pending, f"SHA-512 lock mismatch: {destination.name}")
    return pending


def build_side(previous, stage, side, locks, artifact, external):
    for name in ("config", "defaultconfigs"):
        copy_tree(previous / name, stage / name)
    base, other, overlay, report = v07_quests.load()
    v07_quests.check_stage(stage / SHARED, base, other)
    v07_quests.install(stage)
    v07_quests.check_stage(stage / SHARED, base | overlay, other)
    require((report["chapters"], report["quests"]) == (23, 1122), "Quest count")
    require(len(list((stage/SHARED/"reward_tables").glob("*.snbt"))) == 4, "Reward tiers")
    pins = mods(previous / "mods", stage / "mods", locks, artifact, external if side == "client" else None)
    require(len(pins) == TOTAL[side] - (side == "client"), "Base mod count")
    return pins


def client_data(source, runtime):
    packs = source / "resourcepacks"
    skip = {path.relative_to(packs).as_posix() for path in (source/FX).rglob("*") if path.is_file()}
    copy_tree(packs, runtime / "resourcepacks", skip=skip)
    copy_tree(ROOT / "client" / FX, runtime / FX)
    copy_tree(source / "schematics", runtime / "schematics")
    before = {path.name: sha(path,"sha512") for path in (source/"schematics").glob("*.nbt")}
    require(len(before) == 28, "Legacy blueprint count")
    for path in sorted((ROOT/"client/schematics").glob("*.nbt")):
        if path.name not in before:
            copy(path, runtime/"schematics"/path.name)
    require(all(sha(runtime/"schematics"/name, "sha512")==digest for name,digest in before.items()),
            "Legacy blueprint SHA-512")
    for name in ART:
        copy(ROOT/"v07/client"/MENU/"assets"/name, runtime/MENU/"assets"/name)
    layout = MENU/"customization/wintertown_title.txt"
    shutil.copyfile(TITLE_LAYOUT, runtime/layout)
    stage_shader_settings(source/"options.txt", runtime)
    copy_tree(source/"PCL", runtime/"PCL")
    profile = read(source/f"{PREVIOUS}.json")
    require(profile["id"] == PREVIOUS and profile["javaVersion"]["majorVersion"] == 17,
            "Previous launcher metadata")
    profile["id"] = NAME
    save(runtime/f"{NAME}.json", profile)
    return before


def readme(previous, target):
    text = previous.read_text("utf8").replace(PREVIOUS, NAME).replace("0.7.0", "0.7.5")
    target.write_text(text,encoding="utf8",newline="\n")


def assemble(lab, old, artifact, versions, shader_assets=None):
    shader_assets = shader_assets or lab / "evidence/official"
    shader_lock = read(FRIENDS / SHADER_LOCK)
    for pin in shader_lock["files"]:
        verify_shader_asset(shader_assets / pin["filename"], pin)
    stage = lab/"staging"
    stage.mkdir(exist_ok=False)
    receipt = read(old/"pack-audit.json")
    external = receipt["external"]
    fancy = old.parents[1]/"evidence/official"/external["filename"]
    server = stage/"server"
    server.mkdir()
    runtime = stage/NAME
    runtime.mkdir()
    client = old/"friends"/PREVIOUS
    locked = {"server":build_side(old/"server",server,"server",receipt["locked"]["server"],artifact,None),
              "client":build_side(client,runtime,"client",receipt["locked"]["client"],artifact,fancy)}
    old_blueprints = client_data(client,runtime)
    shader_paths = set()
    for pin in shader_lock["files"]:
        filename = pin["filename"]
        target = Path(pin["directory"]) / filename
        copy(shader_assets / filename, runtime / target)
        shader_paths.add(target.as_posix())
        if pin["directory"] == "mods":
            locked["client"][filename] = [pin["sha512"], pin["size"]]
    require(inventory(runtime/"mods") == locked["client"] and len(locked["client"]) == TOTAL["client"],
            "Client mod lock with Oculus")
    vanilla = versions/PREVIOUS/f"{PREVIOUS}.jar"
    require(sha(vanilla,"sha1") == read(runtime/f"{NAME}.json")["downloads"]["client"]["sha1"],
            "Approved vanilla launcher library")
    copy(vanilla,runtime/f"{NAME}.jar")
    validate_client(runtime)
    mod_ids = {side:mods_audit(root) for side,root in (("client",runtime),("server",server))}
    for name in ("fancymenu","dynamic_fps","konkrete","melody","oculus"):
        require(name in mod_ids["client"] and name not in mod_ids["server"], f"Client-only: {name}")
    save(server/"SERVER_MODS.lock.json",{"mods":locked["server"]})
    copy(ROOT/"v07/server/start-server.bat", server/"start-server.bat")
    stage_server_launcher(ROOT/"v07/server"/SERVER_SHELL, server/SERVER_SHELL)
    readme(ROOT/"v07/server/README_SERVER.md", server/"README_SERVER.md")
    portable=stage/"friends"
    portable.mkdir()
    copy_tree(runtime,portable/NAME,skip=shader_paths | {f"mods/{external['filename']}",f"{NAME}.jar"})
    save(portable/"CLIENT_MODS.lock.json",{"mods":locked["client"],"external":external,
                                          "shaderAssets":SHADER_LOCK})
    copy(FRIENDS/"0.7.5/README_CLIENT.md",portable/"README_CLIENT.md")
    for relative in (SHADER_LOCK, SHADER_SETUP):
        copy(FRIENDS / relative, portable / relative)
    readme(FRIENDS/"install-fancymenu.bat",portable/"install-fancymenu.bat")
    save(stage/"pack-audit.json",{"locked":locked,"mods":mod_ids,"external":external,"oldBlueprints":old_blueprints})


def stage_server_launcher(source, target):
    target.write_bytes(source.read_bytes().replace(b"\r\n", b"\n").replace(b"\r", b"\n"))
    target.chmod(0o755)


def archive_server(source, target):
    receipt = archive(source, target, unix_executables={SERVER_SHELL})
    with zipfile.ZipFile(target) as package:
        require(b"\r" not in package.read(SERVER_SHELL), "Server shell launcher must use LF in the ZIP")
    return receipt


def zip_packs(lab):
    stage = lab/"staging"
    friends = stage/"friends"
    client_lock = read(friends/"CLIENT_MODS.lock.json")
    external = [client_lock["external"] | {"directory": "mods"},
                *read(friends/SHADER_LOCK)["files"]]
    skips = {f"{NAME}/{pin['directory']}/{pin['filename']}{suffix}"
             for pin in external for suffix in ("", ".download")}
    result = {
        "server": archive_server(stage/"server", stage/f"{NAME}-server.zip"),
        "client": archive(friends, stage/f"{NAME}-client-pcl2.zip", client=True, skip=skips),
    }
    save(stage/"zip-audit.json", result)


def install(lab, versions):
    stage=lab/"staging"/NAME
    evidence=lab/"evidence"
    destination=versions/NAME
    require(not destination.exists() and not destination.is_symlink(), "PCL2 version name already exists")
    require(versions.resolve() == versions and stage.resolve() == stage and versions.drive == stage.drive,
            "Use a same-volume stage")
    pins=read(stage.parent/"pack-audit.json")["locked"]["client"]
    for pin in read(FRIENDS / SHADER_LOCK)["files"]:
        verify_shader_asset(stage / pin["directory"] / pin["filename"], pin)
    expected={p.relative_to(stage).as_posix():sha(p) for p in stage.rglob("*") if p.is_file()}
    require(inventory(stage/"mods")==pins and validate_client(stage),"Staged client changed")
    before=read(evidence/"protected-before.json")
    require(before["instances"] == 22,"Unexpected old instance count")
    save(evidence/"staged-sha256.json",expected)
    stage.rename(destination)
    installed={p.relative_to(destination).as_posix():sha(p) for p in destination.rglob("*") if p.is_file()}
    save(evidence/"installed-sha256.json",installed)
    after=fingerprint_tree(versions,NAME,True)
    save(evidence/"protected-after.json",after)
    changed={key:sorted(name for name in before[key].keys() | after[key].keys()
                        if before[key].get(name)!=after[key].get(name)) for key in ("files","directories")}
    result={"newFiles":len(installed),"newSha256Match":installed==expected,
            "newSha512Match":inventory(destination/"mods")==pins,
            "protectedInstances":before["instances"],"protectedDirectories":len(before["directories"]),
            "protectedFiles":len(before["files"]),"protectedSaveTrees":len(before["saves"]),
            "protectedSaveFiles":before["saveFiles"],"changed":changed}
    save(evidence/"installation.json",result)
    require(not any(changed.values()) and result["newSha256Match"] and result["newSha512Match"],
            "PCL2 installation parity")
    print(json.dumps(result))


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode",choices=("assemble","zip","install"))
    parser.add_argument("--lab",required=True,type=Path)
    parser.add_argument("--old",type=Path)
    parser.add_argument("--artifact",type=Path)
    parser.add_argument("--versions",type=Path)
    parser.add_argument("--shader-assets",type=Path,help="Directory of official files named in SHADER_ASSETS.lock.json")
    args=parser.parse_args()
    if args.mode=="assemble":
        assemble(args.lab,args.old,args.artifact,args.versions,args.shader_assets)
    elif args.mode=="zip":
        zip_packs(args.lab)
    else:
        install(args.lab,args.versions)
