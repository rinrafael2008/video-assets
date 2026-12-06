"""Thirteen steps: sound design, all synthesized (free). A bare-bulb basement hum that stutters when the foot goes through, wooden step thumps locked to the count,
a drone that falls a fourth when the floor gives way, a heartbeat that speeds up while something below keeps counting, one hard hit on the black cut."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
import sfx
from sfx import SR, _ma, rng, env_exp
import scenes
from scenes import CNT, T_KEPT, T_F, T_F0, T_NO, T_POURED, T_TONIGHT, T_BELOW, T_COUNTING, T_FIFTEEN, T_BLACK, TOTAL, fig_index


def stepw(vol=1.0):
    n = int(SR * 0.28); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(70 + 90 * np.exp(-t / 0.03)) / SR) * np.exp(-t / 0.09)
    nz = rng.standard_normal(n).astype(np.float32); nz = _ma(nz, 9) * 3.0
    s = s + nz * np.exp(-t / 0.018) * 0.6
    return (np.tanh(1.6 * s) * vol).astype(np.float32)


def boom(vol=1.0):
    n = int(SR * 1.4); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(34 + 80 * np.exp(-t / 0.07)) / SR) * np.exp(-t / 0.45) + rng.standard_normal(n) * np.exp(-t / 0.05) * 0.3
    return (s * vol).astype(np.float32)


def hit(vol=1.0):
    n = int(SR * 0.22); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.14) + rng.standard_normal(n) * np.exp(-t / 0.035) * 0.6
    s *= np.clip((0.22 - t) / 0.02, 0, 1)
    return (np.tanh(2.0 * s) / np.tanh(2.0) * vol).astype(np.float32)


def thump(vol=1.0):
    n = int(SR * 0.5); t = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(60 + 40 * np.exp(-t / 0.05)) / SR) * np.exp(-t / 0.16) * vol).astype(np.float32)


SOUNDS = {"stepw": (lambda: stepw(), 0.62), "boom": (lambda: boom(), 0.75), "hit": (lambda: hit(), 0.95), "thump": (lambda: thump(), 0.55),
          "creak_s": (lambda: sfx.creak(0.42, 1.0).astype(np.float32), 0.26)}
GAINS = {"heart": 0.55, "riser": 0.36, "whoosh": 0.12}


def bed(mix, total, add):
    N = int(SR * total); t = np.arange(N) / SR
    ramp = (0.5 + 0.5 * np.clip(t / T_FIFTEEN, 0, 1)).astype(np.float32)
    f0 = 52.0 - 13.0 * np.clip((t - T_F0) / 1.5, 0, 1)                                    # the drone falls when the floor gives way
    ph = 2 * np.pi * np.cumsum(f0) / SR
    drone = np.sin(ph) + 0.9 * np.sin(ph * 1.014) + 0.45 * np.sin(1.5 * ph + 0.4 * np.sin(2 * np.pi * 0.09 * t))
    room = _ma(rng.standard_normal(N).astype(np.float32), 240) * 5.0
    # bare bulb hum while the basement floor exists; it stutters with the picture
    fl = np.array([scenes.flicker(x) for x in np.arange(0, total, 1 / 200.0)], dtype=np.float32)
    fl = np.interp(t, np.arange(0, total, 1 / 200.0)[: len(fl)], fl).astype(np.float32)
    live = np.clip((T_F0 + 0.25 - t) / 0.05, 0, 1).astype(np.float32)
    saw = 2 * ((t * 100.0) % 1.0) - 1
    hum = (np.sin(2 * np.pi * 100 * t) * 0.6 + saw * 0.25 + np.sin(2 * np.pi * 50 * t) * 0.5) * fl * live
    # a thin tone that only appears once something is counting back
    tone = np.sin(2 * np.pi * 3150 * t) * np.clip((t - T_BELOW) / 3.0, 0, 1) * np.clip((T_BLACK - t) / 0.05, 0, 1) * 0.010
    cut = np.clip((T_BLACK - t) / 0.03, 0, 1).astype(np.float32)
    beds = ((drone * 0.050).astype(np.float32) * ramp + room * 0.25 + hum.astype(np.float32) * 0.020 + tone.astype(np.float32)) * cut
    add(beds.astype(np.float32), 0.0, 1.0)


def cues():
    c = []
    for k, tk in enumerate(CNT):
        c.append(("stepw", tk + 0.09))
        if k % 3 == 1: c.append(("creak_s", tk + 0.12))
    c += [("riser", T_F0 - 1.9), ("boom", T_F - 0.03), ("hit", T_F - 0.03)]
    c += [("thump", T_F0 + 0.05)]
    c += [("pop_lo", T_NO), ("pop_lo", T_POURED)]
    c += [("whoosh", T_TONIGHT - 0.3), ("thud_lo", T_TONIGHT - 0.02)]
    # heartbeat, speeding up while the thing comes down the stairs
    t = T_TONIGHT + 0.5; period = 1.0
    while t < T_BLACK - 0.2:
        c.append(("heart", t)); period = max(0.42, period - 0.028); t += period
    # its footsteps: one per stair
    t = T_BELOW
    while t < T_FIFTEEN + 0.05:
        c.append(("stepw", t)); t += 0.265
    c += [("boom", T_FIFTEEN - 0.03), ("stepw", T_FIFTEEN + 0.40)]
    c += [("riser", T_BLACK - 1.5), ("hit", T_BLACK - 0.14), ("boom", T_BLACK - 0.14)]
    return c


def VOICE_FX(voice):
    return sfx.reverb(voice, wet=0.16, rt=0.9)
