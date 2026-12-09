"""Do not come downstairs: sound design, all synthesized (free). Message pops and typing ticks, a phone vibration, a low room drone that climbs, a heartbeat that speeds up,
a creak and a latch click at the door, and one hard hit on the black cut."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
import sfx
from sfx import SR, _ma, rng, env_exp
import scenes
from scenes import (T_S2, T_CALLED, T_HONEY, T_BUZZ, T_M2, T_SWEET, T_WROTE, T_M3, T_KNOB, T_KNOB2, T_WHO, T_TEXTING, T_BLACK, SHADOW_T, M1, ME, TOTAL, at)


def vibe(vol=1.0):
    n = int(SR * 0.7); t = np.arange(n) / SR
    gate = ((t % 0.22) < 0.15).astype(np.float32) * (t < 0.66)
    s = (np.sin(2 * np.pi * 168 * t) + 0.5 * np.sign(np.sin(2 * np.pi * 168 * t))) * gate * 0.7
    s += np.sin(2 * np.pi * 84 * t) * gate * 0.5
    return (_ma(s.astype(np.float32), 5) * vol).astype(np.float32)


def hit(vol=1.0):
    n = int(SR * 0.22); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.14) + rng.standard_normal(n) * np.exp(-t / 0.035) * 0.6
    s *= np.clip((0.22 - t) / 0.02, 0, 1)
    return (np.tanh(2.0 * s) / np.tanh(2.0) * vol).astype(np.float32)


def boom(vol=1.0):
    n = int(SR * 1.4); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(34 + 80 * np.exp(-t / 0.07)) / SR) * np.exp(-t / 0.45) + rng.standard_normal(n) * np.exp(-t / 0.05) * 0.3
    return (s * vol).astype(np.float32)


def latch(vol=1.0):
    n = int(SR * 0.18); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * 900 * t) * np.exp(-t / 0.012) + np.sin(2 * np.pi * 2300 * t) * np.exp(-t / 0.006) * 0.5 + rng.standard_normal(n) * np.exp(-t / 0.004) * 0.6)
    return (s * vol).astype(np.float32)


SOUNDS = {"vibe": (lambda: vibe(), 0.55), "hit": (lambda: hit(), 0.95), "boom": (lambda: boom(), 0.7), "latch": (lambda: latch(), 0.5),
          "creak_s": (lambda: sfx.creak(0.9, 1.0).astype(np.float32), 0.35)}
GAINS = {"heart": 0.5, "riser": 0.34, "whoosh": 0.12, "tap": 0.22, "pop_hi": 0.4}


def bed(mix, total, add):
    N = int(SR * total); t = np.arange(N) / SR
    ramp = (0.45 + 0.55 * np.clip(t / T_BLACK, 0, 1)).astype(np.float32)
    f0 = 49.0 + 5.0 * np.clip((t - T_KNOB) / 4.0, 0, 1)
    ph = 2 * np.pi * np.cumsum(f0) / SR
    drone = np.sin(ph) + 0.9 * np.sin(ph * 1.012) + 0.4 * np.sin(1.5 * ph + 0.5 * np.sin(2 * np.pi * 0.08 * t))
    room = _ma(rng.standard_normal(N).astype(np.float32), 260) * 5.0
    tone = np.sin(2 * np.pi * 3150 * t) * np.clip((t - T_BUZZ) / 5.0, 0, 1) * 0.009            # a thin whine once the phone buzzes
    cut = np.clip((T_BLACK - t) / 0.03, 0, 1).astype(np.float32)
    add(((drone * 0.05).astype(np.float32) * ramp + room * 0.22 + tone.astype(np.float32)) * cut, 0.0, 1.0)


def cues():
    c = [("pop_hi", M1.t0 + 0.02), ("pop_hi", ME.t0 + 0.02), ("pop_hi", T_M2 + 0.02), ("pop_hi", T_M3 + 0.02), ("pop_lo", T_S2 + 0.12)]
    c += [("thud_lo", T_S2 - 0.03), ("whoosh", T_S2 - 0.3)]
    for tb in (T_CALLED, T_HONEY - 0.05, T_SWEET - 0.05): c += [("boom", tb), ("creak_s", tb + 0.1)]
    c += [("vibe", T_BUZZ)]
    for a, b in ((T_BUZZ + 0.15, T_M2), (T_WROTE, T_M3)):                                   # typing ticks while the dots bounce
        x = a
        while x < b: c.append(("tap", x)); x += 0.32
    c += [("creak", T_KNOB - 0.05), ("latch", T_KNOB + 0.14), ("latch", T_KNOB + 0.55)]
    c += [("creak_s", SHADOW_T), ("thud_lo", SHADOW_T + 0.05)]
    t = T_S2 + 1.0; period = 1.05
    while t < T_BLACK - 0.2:
        c.append(("heart", t)); period = max(0.4, period - 0.022); t += period
    c += [("creak", T_KNOB2 - 0.05), ("riser", T_WHO + 0.9 - 1.0), ("boom", T_WHO + 0.9)]
    c += [("riser", T_BLACK - 1.6), ("hit", T_BLACK - 0.14), ("boom", T_BLACK - 0.14), ("sting", T_BLACK - 0.12)]
    return c


def VOICE_FX(voice):
    return sfx.reverb(voice, wet=0.14, rt=0.9)
