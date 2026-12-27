"""Build original mono spatial cues. Requires numpy and ffmpeg with libvorbis."""
import argparse
import json
import re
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


def build(out):
    events = json.loads((ASSETS / "sounds.json").read_text("utf8"))
    folder = out / "sounds/fx"
    folder.mkdir(parents=True, exist_ok=True)
    for name in CUES:
        path = folder / (name + ".ogg")
        for q in (5, 8, 10, 3):
            ogg = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE),
                                  "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", str(q),
                                  "-fflags", "+bitexact", "-f", "ogg", "-"],
                                 input=design(name), stdout=subprocess.PIPE, check=True).stdout
            if 10240 <= len(ogg) <= 35000:
                break
        else:
            raise ValueError((name, len(ogg)))
        path.write_bytes(ogg)
        print(name, len(ogg))
        events["fx." + name] = {"sounds": ["wintertown:fx/" + name]}
    (out / "sounds.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out", type=Path)
    build(parser.parse_args().out)
