"""Run portable pack checks, or add Forge lab verification with --lab."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def checks(out, lab):
    for suite in ("pack", "v04", "v05", "v051", "v06", "quest_layout", "v06_create_blueprints",
                  "v06_arch_blueprints", "v075_blueprints", "v06_vfx", "residents", "friend_pack",
                  "order_releases", "resident_orders", "visitors", "v07_quests", "v075_release"):
        name = "test_" + suite
        args = ["-v"]
        if suite == "v06_vfx" and not lab:
            # Vanilla Brigadier, installed mod classes and level.dat require the isolated lab.
            name += "_portable"
            args += ["Vfx.test_" + test for test in ("compiler_and_hooks", "sky_dispatch",
                     "commands_and_call_graph", "budgets", "lifetimes_and_phases", "audio_and_legacy_hashes",
                     "shield_dispatch", "shield_transitions", "shield_budgets", "shield_audio", "combat_audio")]
        yield name, [f"tools/test_{suite}.py", *args]
    for name in ("pack", "v05", "v051", "v06"):
        yield name, [f"tools/{name}.py", "check"]
    yield "v051_schematics", ["tools/v051_schematics.py", "check", "--v06" if lab else "--offline",
                              "--report", str(out / "schematics.json")]
    yield "v06_create_blueprints", ["tools/v06_create_blueprints.py", "check", *(["--live"] if lab else [])]
    yield "art", ["docs/wintertown/quest-art/verify.py"]
    yield "test_combatfx", ["tools/test_combatfx.py", "-v"]
    yield "build", ["tools/pack.py", "build", "--out-dir", str(out / "dist")]
    if lab:
        yield "v06_gate", ["tools/v06_gate.py", "--report", str(out / "gate.json")]


def run(out, lab):
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, TEMP=str(out), TMP=str(out), TMPDIR=str(out), PYTHONIOENCODING="utf-8")
    results = {}
    for name, args in checks(out, lab):
        cmd = [sys.executable, "-B", *args]
        log = out / (name + ".log")
        with log.open("wb") as stream:
            code = subprocess.run(cmd, cwd=ROOT, env=env, stdout=stream, stderr=subprocess.STDOUT).returncode
        text = log.read_text("utf8", errors="replace")
        count = int(code == 0)
        if name.startswith("test_"):
            match = re.search(r"^Ran (\d+) tests? ", text, re.M)
            count = int(match[1]) if match and re.search(r"^OK\s*$", text, re.M) else 0
        elif name == "art":
            count = len(re.findall(r"^(?:U\+E00[1-4]|fx\.\w+|[a-z]\d\d) ", text, re.M))
        elif name == "v051_schematics":
            count = sum(int(n) for n in re.findall(r"\.nbt (\d+) / \1 ", text))
        ok = code == 0 and count >= {"art": 39, "v051_schematics": 120}.get(name, 1)
        results[name] = dict(command=cmd, exit=code, passed=count if ok else 0, log=str(log), ok=ok)
        print(name, "exit", code, "passed", results[name]["passed"], flush=True)
        if not ok:
            print("\n".join(text.splitlines()[-8:]), file=sys.stderr)
    (out / "tests.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf8")
    return all(row["ok"] for row in results.values())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--lab", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    sys.exit(0 if run(args.out.resolve(), args.lab) else 1)
