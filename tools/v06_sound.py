"""Build original mono spatial cues. Requires numpy and ffmpeg with libvorbis."""
import argparse
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np

ASSETS = Path(__file__).resolve().parents[1] / "client/resourcepacks/WinterTown-Boss-FX/assets/wintertown"
RATE = 44100
# Fundamental, resonator ratios, attack, decay, noise mix. No sampled audio.
CUES = {
    "grove": (392, (1, 1.5, 2, 3.01, 5.13), .004, .54, .025),
    "grotto": (82, (1, 1.014, 2, 3.5, 6), .09, .87, .04),
    "halo": (523, (1, 1.25, 1.5, 2.01, 4.17), .032, .81, .014),
    "cinder": (95, (1, 1.48, 2.03, 3.19, 7), .008, .45, .21),
    "orbit": (246, (1, 1.006, 1.5, 2.25, 4.02), .073, .83, .031),
    "horn": (110, (1, 2, 3, 4, 5, 6), .06, .56, .033),
    "chime": (330, (1, 1.5, 2.007, 2.71, 4.21), .006, .68, .024),
    "hex": (117, (1, 1.026, 1.414, 3.05, 4.8), .03, .73, .06),
    "veil": (156, (1, 1.007, 2, 3.5), .12, .7, .046),
    "surge": (73, (1, 2, 3, 4.12, 8.3), .006, .48, .19),
    "fracture": (710, (1, 1.39, 2.86, 4.02, 6.2), .001, .21, .32),
    "zenith": (294, (1, 1.25, 1.5, 2, 3, 4.09), .013, .86, .035),
}


def design(name):
    freq, ratios, attack, decay, grit = CUES[name]
    t = np.arange(int(RATE * (1.22 if name == "fracture" else 2.42))) / RATE
    rng = np.random.default_rng(sum(name.encode()))
    noise = rng.normal(size=len(t))
    air = np.convolve(noise, np.hanning(25) / 4, mode="same")
    y = grit * (noise + air) * np.exp(-t / (.09 if name == "fracture" else .27))
    for i, ratio in enumerate(ratios):
        s = np.maximum(t - i * min(.052, attack + .003), 0)
        env = -np.expm1(-s / attack) * np.exp(-s * (1 + .12*i) / decay)
        phase = s + (.043 if name in ("surge", "cinder") else .0006) * (-np.expm1(-s/.08))
        y += env * np.sin(2*np.pi*freq*ratio*phase) / (1+i)**.73
    # Reflections and a gentle saturation stage, then normalize active RMS.
    for delay, gain in ((.079, .28), (.187, .19), (.321, .12)):
        n = int(delay * RATE)
        y[n:] += gain * y[:-n]
    y = np.tanh(y*1.45) * np.minimum(1, t/.002) * np.minimum(1, (t[-1]-t)/.21)
    report = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(RATE),
                             "-ac", "1", "-i", "-", "-af", "ebur128=peak=true",
                             "-f", "null", "-"], input=y.astype("<f4").tobytes(),
                            stderr=subprocess.PIPE, check=True).stderr.decode(errors="replace")
    level = float(re.findall(r"I:\s+([-\d.]+) LUFS", report)[-1])
    y *= min(.76 / abs(y).max(), 10**((-21-level)/20))
    return y.astype("<f4").tobytes()


# Duration, body frequency, body decay, material frequency, scatter, impact.
BREAK_CUES = {
    "shield_glass": (.51, 620, .057, 3100, .58, .16),
    "shield_collapse": (.88, 57, .164, 2600, .71, .79),
    "shield_slag": (.60, 148, .097, 973, .36, .53),
    "shield_slag_end": (.49, 113, .112, 691, .19, .43),
    "guard_gust": (.76, 66, .158, 370, .33, .68),
    "guard_staff": (.54, 215, .059, 827, .68, .39),
    "guard_helmet": (.68, 174, .103, 1510, .55, .51),
    "guard_hydra": (.65, 83, .098, 541, .48, .69),
}


def break_design(name):
    duration, frequency, decay, material, scatter, impact = BREAK_CUES[name]
    t = np.arange(round(RATE * duration)) / RATE
    rng = np.random.default_rng(sum(name.encode()))
    noise = rng.normal(size=t.size)
    air = np.convolve(noise, np.hanning(35)/17, mode="same")
    attack = -np.expm1(-t/.006)
    sweep = t + decay*.45*(-np.expm1(-t/(decay*.45)))
    body = (np.sin(2*np.pi*frequency*sweep) + .30*np.sin(2*np.pi*2.07*frequency*sweep))
    y = attack * np.exp(-t/decay) * (impact*body + .75*scatter*air)
    for index, onset in enumerate((.008, .034, .066, .105, .153, .218)):
        age = np.maximum(t-onset, 0)
        envelope = -np.expm1(-age/.004)*np.exp(-age/(decay*.60))
        tone = np.sin(2*np.pi*material*(1+.17*index)*age)
        texture = air if material < 600 else (noise-air)*.32
        y += scatter/(1+index*.36)*envelope*(.72*tone+.45*texture)
    y = np.tanh(1.9*y) * np.minimum(1, (t[-1]-t)/.042)
    # Pad the analysis only. Sub-400-ms hits still need an integrated LUFS value.
    report = subprocess.run(["ffmpeg", "-hide_banner", "-f", "f32le", "-ar", str(RATE),
                             "-ac", "1", "-i", "-", "-af", "apad=pad_dur=0.4,ebur128=peak=true",
                             "-f", "null", "-"], input=y.astype("<f4").tobytes(),
                            stderr=subprocess.PIPE, check=True).stderr.decode(errors="replace")
    level = float(re.findall(r"I:\s+([-\d.]+) LUFS", report)[-1])
    y *= min(.82 / abs(y).max(), 10**((-20.8-level)/20))
    return y.astype("<f4").tobytes()


def build(out):
    # Old OGGs are canonical assets. The new encoder only owns the eight new keys.
    events = json.loads((ASSETS / "sounds.json").read_text("utf8"))
    folder = out / "sounds/fx"
    folder.mkdir(parents=True, exist_ok=True)
    if out.resolve() != ASSETS.resolve():
        for key in events:
            name = key.removeprefix("fx.")
            if name not in BREAK_CUES:
                shutil.copy2(ASSETS / "sounds/fx" / (name + ".ogg"), folder)
    for name in BREAK_CUES:
        ogg = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE),
                              "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "6",
                              "-fflags", "+bitexact", "-f", "ogg", "-"],
                             input=break_design(name), stdout=subprocess.PIPE, check=True).stdout
        (folder / (name + ".ogg")).write_bytes(ogg)
        print(name, len(ogg))
        events["fx." + name] = {"sounds": ["wintertown:fx/" + name]}
    (out / "sounds.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
