"""Build original mono spatial cues. Requires numpy and ffmpeg with libvorbis."""
import argparse
import hashlib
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

# Duration and fades in seconds, decoded true-peak ceiling in dBTP, subtitle.
COMBAT_CUES = {
    "dodge_jade_a": (.680, .002, .058, -5, "dodge"),
    "dodge_jade_b": (.640, .002, .054, -5, "dodge"),
    "parry_iron_a": (.410, .001, .036, -5, "parry"),
    "parry_iron_b": (.380, .001, .032, -5, "parry"),
    "hit_lacquer_a": (.110, .001, .014, -10, "hit"),
    "hit_lacquer_b": (.124, .001, .016, -10, "hit"),
    "crit_crystal": (.226, .001, .025, -7, "crit"),
    "victory_bell": (2.200, .004, .180, -5, "victory"),
    "peril_heart": (.510, .005, .055, -11, "peril"),
    "peril_charge": (.560, .008, .060, -7, "charge"),
    "story_dimension": (.950, .008, .100, -15, "story_dimension"),
    "story_moment": (.790, .007, .090, -16, "story_moment"),
}


def amplitude(db):
    return 10 ** (db / 20)


def ramp(value):
    return (1 - np.cos(np.pi * np.clip(value, 0, 1))) * .5


def filtered(signal, low, high):
    taps = np.arange(-256, 257)
    cutoff = lambda hz: 2 * hz / RATE * np.sinc(2 * hz / RATE * taps)
    window = np.hanning(taps.size)
    upper = cutoff(high) * window
    lower = cutoff(low) * window
    return np.convolve(signal, upper / upper.sum() - lower / lower.sum(), mode="same")


def combat_design(name):
    duration, attack, release, _, _ = COMBAT_CUES[name]
    t = np.arange(round(RATE * duration)) / RATE
    rng = np.random.default_rng(70301 + list(COMBAT_CUES).index(name))
    y = np.zeros_like(t)

    def sweep(start, length, first, last, db=0):
        age = t - start
        phase = first * age + (last - first) * age**2 / (2 * length)
        gate = ramp(age / min(.006, length/4)) * ramp((length - age) / min(.025, length/2))
        y[:] += amplitude(db) * np.sin(2*np.pi*phase) * gate

    def ring(start, parts, onset=.002):
        age = np.maximum(0, t - start)
        for frequency, db, decay in parts:
            y[:] += (amplitude(db) * np.sin(2*np.pi*frequency*age)
                     * ramp(age/onset) * np.exp(-age/decay))

    def texture(start, length, low, high, db):
        age = t - start
        noise = filtered(rng.normal(size=t.size), low, high)
        gate = ramp(age / min(.004, length/4)) * ramp((length - age) / min(.015, length/2))
        y[:] += amplitude(db) * noise / abs(noise).max() * gate

    second = name.endswith("_b")
    echoes = ()
    if name.startswith("dodge"):
        sweep(0, .048 if second else .054, 128 if second else 132, 58 if second else 62)
        texture(0, .048 if second else .054, 620 if second else 510, 1800 if second else 1600,
                -11 if second else -10)
        ring(.066 if second else .070, ((882, 0, .144), (1317, -10, .099), (2080, -19, .052))
             if second else ((880, 0, .150), (1321, -9, .103), (2240, -18, .058)))
        echoes = ((.023, -18), (.041, -24))
    elif name.startswith("parry"):
        texture(0, .009 if second else .011, 1600 if second else 1800, 3900 if second else 4200, -2)
        sweep(0, .038 if second else .042, 174 if second else 160, 150 if second else 138,
              -9 if second else -8)
        ring(.006 if second else .007, ((721, 0, .085), (1154, -8, .060), (1820, -15, .032))
             if second else ((716, 0, .093), (1147, -7, .066), (1926, -14, .036)))
        echoes = ((.023, -18), (.041, -24))
    elif name.startswith("hit"):
        sweep(0, .042 if second else .038, 238 if second else 222, 156 if second else 154)
        ring(0, ((661 if second else 659, -5, .029 if second else .026),))
        texture(0, .009 if second else .007, 950 if second else 1100, 2250 if second else 2400, -12)
    elif name == "crit_crystal":
        sweep(0, .050, 165, 140)
        ring(.005, ((660, 0, .050), (990, -7, .042), (1580, -15, .024)))
        texture(.005, .008, 1800, 3300, -14)
    elif name == "victory_bell":
        ring(0, ((109, 0, .480), (218, -4, .430), (327, -10, .275), (561, -17, .160)), .004)
        age = np.maximum(0, t - .120)
        string_gate = ramp(age/.260) * ramp((duration-t)/.780) * amplitude(-13) / 3
        for frequency in (217.3, 218.7, 327):
            y += np.sin(2*np.pi*frequency*age) * string_gate
        echoes = ((.047, -15), (.083, -20), (.131, -25))
    elif name == "peril_heart":
        sweep(0, .115, 96, 61)
        sweep(.148, .148, 85, 55, -5)
        ring(0, ((180, -13, .024),))
        ring(.148, ((180, -18, .024),))
    elif name == "story_dimension":
        ring(.018, ((587.3, 0, .165), (880, -9, .135), (1510, -20, .120)), .012)
        ring(.128, ((698.5, -5, .180), (1047, -13, .100)), .018)
        echoes = ((.051, -19), (.093, -24))
    elif name == "story_moment":
        ring(.012, ((659.3, 0, .174), (989, -11, .115), (1290, -20, .078)), .010)
        ring(.099, ((784, -10, .141), (1568, -18, .083)), .014)
        echoes = ((.057, -20), (.109, -27))
    else:
        sweep(0, .275, 174, 235)
        sweep(.032, .275, 348, 471, -10)
        texture(.026, .380, 500, 1400, -15)
        sweep(.365, .135, 214, 247, -13)
    direct = y.copy()
    for delay, db in echoes:
        samples = round(delay*RATE)
        y[samples:] += amplitude(db) * direct[:-samples]
    y = filtered(y, 35, 380 if name == "peril_heart" else 8500)
    return y * ramp(t/attack) * ramp((t[-1]-t)/release)


def combat_ogg(name, master=False):
    command = ["ffmpeg", "-loglevel", "error", "-f", "f32le", "-ar", str(RATE), "-ac", "1",
               "-i", "-", "-c:a", "libvorbis", "-q:a", "5", "-fflags", "+bitexact", "-f", "ogg", "-"]
    y = combat_design(name)
    ceiling = COMBAT_CUES[name][3]
    if master:
        # A soft high shelf preserves each transient. Limit body RMS while retaining the original peak hierarchy.
        y = .20 * y + .80 * filtered(y, 35, 4200)
        active = y[abs(y) >= abs(y).max() * .12]
        body = np.sqrt(np.mean(active**2))
        ceiling = min(ceiling - .9, 20*np.log10(amplitude(-17) * abs(y).max() / body))
    desired = amplitude(ceiling - .4)
    gain = desired / abs(y).max()
    for _ in range(3):
        encoded = subprocess.check_output(command, input=(y*gain).astype("<f4").tobytes())
        pcm = subprocess.check_output(["ffmpeg", "-loglevel", "error", "-xerror", "-i", "pipe:0",
                                       "-ar", str(4*RATE), "-f", "f32le", "pipe:1"], input=encoded)
        peak = abs(np.frombuffer(pcm, "<f4")).max()
        measured = 20*np.log10(peak)
        if ceiling - 1.5 <= measured <= ceiling:
            return encoded, float(measured)
        gain *= desired / peak
    raise ValueError(f"{name}: decoded true peak did not converge")


def build_combat(out, master=False):
    folder = out / "sounds/fx"
    folder.mkdir(parents=True, exist_ok=False)
    events = {}
    receipt = {}
    for name, (_, _, _, _, subtitle) in COMBAT_CUES.items():
        if not master and name.startswith("story_"):
            continue
        ogg, peak = combat_ogg(name, master)
        (folder / (name + ".ogg")).write_bytes(ogg)
        events["fx." + name] = {"subtitle": "subtitles.wintertown." + subtitle,
                                "sounds": ["wintertown:fx/" + name]}
        receipt[name] = {"sha256": hashlib.sha256(ogg).hexdigest(), "truePeakDbtp": round(peak, 3)}
    (out / "sounds.json").write_text(json.dumps(events, indent=2) + "\n", encoding="utf8")
    (out / "encoding.json").write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf8")
    return events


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
    parser.add_argument("--combat03", action="store_true", help="Generate only the ten 0.3 cues into a fresh stage.")
    parser.add_argument("--combat04", action="store_true", help="Master all twelve new cues in a fresh stage.")
    args = parser.parse_args()
    if args.combat04:
        build_combat(args.out, master=True)
    elif args.combat03:
        build_combat(args.out)
    else:
        build(args.out)
