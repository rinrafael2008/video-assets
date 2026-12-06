"""Night shift rules: sound design, all synthesized (free). A flickering fluorescent hum over the typed sheet, a typewriter tick per word, a paper rip, the door chime, the CCTV room tone,
a clunk when the lights go out, a heartbeat that speeds up toward the whisper, and one hard hit on the black cut."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
import sfx
from sfx import SR, _ma, rng, env_exp
import scenes
from scenes import (WORDS, RULES, RULE_T0, T_RULES, T_FIFTH, T_TORN, T_B, T_BELL, T_LIGHTS, T_MAN, T_STAND, T_BEHIND, T_GOOD, T_BLACK, T_RULE5, TOTAL, at)


def chime(vol=1.0):
    n = int(SR * 1.3); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * 1318 * t) * np.exp(-t / 0.35)
    t2 = np.clip(t - 0.28, 0, None); s += np.sin(2 * np.pi * 988 * t2) * np.exp(-t2 / 0.5) * (t >= 0.28)
    s += 0.25 * np.sin(2 * np.pi * 2636 * t) * np.exp(-t / 0.1)
    return (s * (1 - np.exp(-t / 0.002)) * vol).astype(np.float32)


def rip(vol=1.0):
    n = int(SR * 0.5); t = np.arange(n) / SR
    nz = rng.standard_normal(n).astype(np.float32); nz = nz - _ma(nz, 8)
    am = np.clip(np.sin(2 * np.pi * 31 * t) * 0.6 + 0.6, 0, 1) * np.exp(-t / 0.22) * np.clip(t / 0.01, 0, 1)
    return (nz * am * 1.6 * vol).astype(np.float32)


def key(vol=1.0):
    n = int(SR * 0.05); t = np.arange(n) / SR
    return ((rng.standard_normal(n) * 0.6 + np.sin(2 * np.pi * 1900 * t)) * np.exp(-t / 0.008) * vol).astype(np.float32)


def static(dur=0.25, vol=1.0):
    n = int(SR * dur); t = np.arange(n) / SR
    nz = rng.standard_normal(n).astype(np.float32); nz = nz - _ma(nz, 3)
    return (nz * np.exp(-t / (dur * 0.5)) * 0.9 * vol).astype(np.float32)


def boom(vol=1.0):
    n = int(SR * 1.4); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(34 + 80 * np.exp(-t / 0.07)) / SR) * np.exp(-t / 0.45) + rng.standard_normal(n) * np.exp(-t / 0.05) * 0.3
    return (s * vol).astype(np.float32)


def hit(vol=1.0):
    n = int(SR * 0.22); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.14) + rng.standard_normal(n) * np.exp(-t / 0.035) * 0.6
    s *= np.clip((0.22 - t) / 0.02, 0, 1)
    return (np.tanh(2.0 * s) / np.tanh(2.0) * vol).astype(np.float32)


SOUNDS = {"chime": (lambda: chime(), 0.42), "rip": (lambda: rip(), 0.5), "key": (lambda: key(), 0.22), "static": (lambda: static(), 0.32), "static_s": (lambda: static(0.12), 0.28),
          "boom": (lambda: boom(), 0.75), "hit": (lambda: hit(), 0.95)}
GAINS = {"heart": 0.55, "riser": 0.36, "whoosh": 0.12, "bulb_off": 0.55, "thud_lo": 0.8, "sting": 0.55}


def bed(mix, total, add):
    N = int(SR * total); t = np.arange(N) / SR
    fl = np.array([scenes.fluor(x) for x in np.arange(0, total, 1 / 200.0)], dtype=np.float32)
    fl = np.interp(t, np.arange(0, total, 1 / 200.0)[: len(fl)], fl).astype(np.float32)
    saw = 2 * ((t * 100.0) % 1.0) - 1
    hum = (np.sin(2 * np.pi * 100 * t) * 0.6 + saw * 0.22 + np.sin(2 * np.pi * 50 * t) * 0.5) * fl
    on_sheet = np.clip((T_B - t) / 0.03, 0, 1) * np.clip(t / 0.4, 0, 1)
    room = _ma(rng.standard_normal(N).astype(np.float32), 200) * 5.0
    mon = np.clip((t - T_B) / 0.3, 0, 1) * np.clip((T_BLACK - t) / 0.03, 0, 1)
    ramp = (0.5 + 0.5 * np.clip((t - T_B) / (T_GOOD - T_B), 0, 1)).astype(np.float32)
    f0 = 55.0 - 10.0 * np.clip((t - T_LIGHTS) / 2.0, 0, 1) * (t > T_LIGHTS)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    drone = (np.sin(ph) + 0.9 * np.sin(ph * 1.013) + 0.4 * np.sin(1.5 * ph)).astype(np.float32)
    # CCTV hum: a thin 15.6 kHz-ish whine folded down plus 60 Hz buzz, quiet
    buzz = (np.sin(2 * np.pi * 60 * t) * 0.5 + np.sin(2 * np.pi * 1800 * t) * 0.03).astype(np.float32)
    beds = (hum.astype(np.float32) * 0.020 * on_sheet + room * 0.22 * np.clip(t / 0.4, 0, 1) * np.clip((T_BLACK - t) / 0.03, 0, 1)
            + drone * 0.05 * mon * ramp + buzz * 0.03 * mon)
    add(beds.astype(np.float32), 0.0, 1.0)


def cues():
    c = [("whoosh", 0.05)]
    for k, r in enumerate(RULES):
        c.append(("pop_lo", RULE_T0[k] - 0.03))
        for (w, s_, e_) in r: c.append(("key", s_))
    c += [("chime", at("bell", 0)), ("chime", at("bell", 1))]                      # the word "bell" in rules one and two
    c += [("pop_lo", T_FIFTH), ("rip", T_TORN - 0.04), ("thud_lo", T_TORN)]
    c += [("static", T_B - 0.1), ("whoosh", T_B - 0.2), ("thud_lo", T_B - 0.02)]
    c += [("chime", T_BELL)]
    c += [("bulb_off", T_LIGHTS), ("thud_lo", T_LIGHTS)]
    c += [("static", T_MAN + 0.22), ("hit", T_MAN + 0.25)]
    c += [("riser", T_STAND - 1.2)]
    t = T_LIGHTS + 0.6; period = 1.05
    while t < T_BLACK - 0.2:
        c.append(("heart", t)); period = max(0.44, period - 0.03); t += period
    c += [("boom", T_GOOD - 0.03), ("static_s", T_GOOD)]
    c += [("hit", T_BLACK - 0.14), ("boom", T_BLACK - 0.14)]
    txt = "5. DON'T TURN AROUND."
    for i in range(len(txt)): c.append(("key", T_RULE5 + 0.9 * (i / len(txt)) ** 1.0 * 0.95))
    c += [("sting", T_RULE5 + 1.0)]
    return c


def VOICE_FX(voice):
    return sfx.reverb(voice, wet=0.10, rt=0.7)
