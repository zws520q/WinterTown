"""Build and stage the optional dual-sided WinterTown CombatFX JAR."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "combatfx"
LOCK = SOURCE / "artifact.lock.json"
JAR = "wintertown-combatfx-1.20.1-0.5.0.jar"
CLIENT = "client-1.20.1-20230612.114412-srg.jar"
REQUIRED = {
    "server-1.20.1-20230612.114412-srg.jar",
    "forge-1.20.1-47.4.32-universal.jar", "forge-1.20.1-47.4.32-server.jar", "mixin-0.8.5.jar",
}
APIS = ("hardcorerevival-forge-1.20.1-20.1.19.jar", "balm-forge-1.20.1-7.3.44.jar",
        "combatroll-forge-1.3.3+1.20.1.jar", "rehooked-1.8.3-1.20.1.jar",
        "twilightforest-1.20.1-4.3.2508-universal.jar", "L_Enders_Cataclysm-3.31.jar", "lionfishapi-3.0.jar",
        "ftb-quests-forge-2001.4.22.jar", "ftb-library-forge-2001.2.13.jar", "jei-1.20.1-forge-15.56.0.205.jar")
MANIFEST = b"Manifest-Version: 1.0\r\nMixinConfigs: wintertown_combatfx.mixins.json\r\n\r\n"


def digest(path, algorithm="sha512"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def build(jdk, libraries, client, mods, out):
    java = jdk / "bin" / ("java.exe" if os.name == "nt" else "java")
    javac = java.with_name("javac" + java.suffix)
    version = subprocess.check_output([javac, "-version"], text=True).strip()
    if not (version == "javac 17" or version.startswith("javac 17.")):
        raise ValueError(f"JDK 17 required, got {version}")
    if client.name != CLIENT or not client.is_file():
        raise ValueError(f"Expected {CLIENT}")
    libs = sorted(libraries.rglob("*.jar"))
    missing = REQUIRED.difference(path.name for path in libs)
    if missing:
        raise ValueError(f"Missing pinned Forge libraries: {sorted(missing)}")
    apis = [mods / name for name in APIS]
    if not all(path.is_file() for path in apis):
        raise ValueError("Missing pinned compile-time mod APIs")
    out.mkdir(parents=True, exist_ok=False)
    classes = out / "classes"
    tests = out / "tests"
    classes.mkdir()
    tests.mkdir()
    argfile = out / "classpath.args"
    forge_server = next(path for path in libs if path.name == "forge-1.20.1-47.4.32-server.jar")
    cp = os.pathsep.join(path.resolve().as_posix() for path in (forge_server, client, *libs, *apis))
    argfile.write_text(f'-classpath "{cp}"\n', encoding="utf8")
    sources = sorted((SOURCE / "src").rglob("*.java"))
    compile_cmd = [str(javac), "-J-Duser.language=en", "-encoding", "UTF-8", "-g:none", "--release", "17", "-proc:none",
                   "@" + str(argfile), "-d", str(classes), *map(str, sources)]
    subprocess.run(compile_cmd, check=True)
    test_sources = sorted((SOURCE / "test").rglob("*.java"))
    test_cmd = [str(javac), "-J-Duser.language=en", "-encoding", "UTF-8", "--release", "17", "-cp", str(classes),
                "-d", str(tests), *map(str, test_sources)]
    subprocess.run(test_cmd, check=True)
    run_tests = [str(java), "-ea", "-cp", os.pathsep.join(map(str, (classes, tests))),
                 "town.winter.combatfx.CombatFxTest"]
    subprocess.run(run_tests, check=True)
    run_scaling_tests = [*run_tests[:-1], "town.winter.combatfx.server.scaling.BossScalingTest"]
    subprocess.run(run_scaling_tests, check=True)
    run_dodge_tests = [*run_tests[:-1], "town.winter.combatfx.DodgeStateTest"]
    subprocess.run(run_dodge_tests, check=True)
    run_cue_tests = [*run_tests[:-1], "town.winter.combatfx.CueStateTest"]
    subprocess.run(run_cue_tests, check=True)
    run_hud_tests = [*run_tests[:-1], "town.winter.combatfx.client.HudLayoutTest"]
    subprocess.run(run_hud_tests, check=True)
    run_quest_recipe_tests = [*run_tests[:-1], "town.winter.combatfx.client.jei.QuestRecipePolicyTest"]
    subprocess.run(run_quest_recipe_tests, check=True)
    entries = {"META-INF/MANIFEST.MF": MANIFEST}
    for folder in (classes, SOURCE / "resources"):
        for path in folder.rglob("*"):
            if path.is_file():
                data = path.read_bytes()
                if path.suffix in {".json", ".toml", ".mcmeta"}:
                    data = data.replace(b"\r\n", b"\n")
                entries[path.relative_to(folder).as_posix()] = data
    product = out / JAR
    with zipfile.ZipFile(product, "x") as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    commands = [compile_cmd, test_cmd, run_tests, run_scaling_tests, run_dodge_tests, run_cue_tests,
                run_hud_tests, run_quest_recipe_tests]
    receipt = {"version": version, "commands": commands, "exitCodes": [0] * len(commands),
               "name": JAR, "sha512": digest(product)}
    (out / "build.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    print(f"{JAR} {receipt['sha512']}")
    return product


def install(jar, stage):
    jar = jar.resolve()
    stage = stage.resolve()
    if any(part.casefold() == ".minecraft" for part in stage.parts):
        raise ValueError("Use an isolated pack staging directory")
    lock = json.loads(LOCK.read_text(encoding="utf8"))
    if jar.name != JAR or lock["name"] != JAR or digest(jar) != lock["sha512"]:
        raise ValueError("CombatFX artifact checksum mismatch")
    mods = stage / "mods"
    if not mods.is_dir():
        raise ValueError(f"Expected an assembled pack with a mods directory: {stage}")
    target = mods / JAR
    previous = sorted(path.name for path in mods.glob("wintertown-combatfx-*.jar") if path.name != JAR)
    if previous:
        raise ValueError(f"CombatFX version already staged: {', '.join(previous)}. Use a clean stage.")
    if target.exists():
        if digest(target) != lock["sha512"]:
            raise ValueError(f"An existing CombatFX JAR differs: {target}")
    else:
        with jar.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        if digest(target) != lock["sha512"]:
            raise ValueError("The staged CombatFX artifact checksum differs")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    compile_args = sub.add_parser("build")
    for name in ("jdk", "libraries", "client", "mods", "out"):
        compile_args.add_argument("--" + name, required=True, type=Path)
    install_args = sub.add_parser("install")
    install_args.add_argument("--jar", required=True, type=Path)
    install_args.add_argument("--stage", required=True, type=Path)
    args = vars(parser.parse_args())
    command = args.pop("command")
    if command == "build":
        build(**args)
    else:
        print(install(**args))
