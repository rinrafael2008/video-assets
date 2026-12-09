"""Two-way: sound design, all synthesized (free). A detuning music-box lullaby over a cold drone (sfx.music_horror), monitor hiss, radio crackle under each voice,
a tape rip and door creak at the closet, a heartbeat that starts when the baby stops breathing, and one hard hit on the black cut."""
import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
import sfx
from sfx import SR, _ma, rng, env_exp
import scenes
from scenes import (T_V1, T_V2, T_V3, T_GRAB, T_STILL, T_OPEN, T_CRACK, T_CLOSER, T_TELL, T_EYES, T_TURN, T_CAM, T_BLACK, T_TAPED, TOTAL, BURSTS)


def crackle(vol=1.0):
    n = int(SR * 0.45); t = np.arange(n) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    nz = nz - _ma(nz, 12)                                                         # high-passed hiss
    gate = (rng.random(n // 220 + 1) > 0.42).astype(np.float32).repeat(220)[:n]
    s = nz * gate * np.exp(-t / 0.22) + np.sin(2 * np.pi * 1200 * t) * 0.05 * np.exp(-t / 0.1)
    return (np.tanh(2.0 * s) * 0.5 * vol).astype(np.float32)


def rip(vol=1.0):
    n = int(SR * 0.5); t = np.arange(n) / SR
    nz = rng.standard_normal(n).astype(np.float32)
    nz = nz - _ma(nz, 6)
    gate = (0.5 + 0.5 * np.sin(2 * np.pi * 95 * t)) ** 2
    return (nz * gate * np.exp(-t / 0.18) * 0.9 * vol).astype(np.float32)


def hit(vol=1.0):
    n = int(SR * 0.22); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(46 + 110 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.14) + rng.standard_normal(n) * np.exp(-t / 0.035) * 0.6
    s *= np.clip((0.22 - t) / 0.02, 0, 1)
    return (np.tanh(2.0 * s) / np.tanh(2.0) * vol).astype(np.float32)


def boom(vol=1.0):
    n = int(SR * 1.4); t = np.arange(n) / SR
    s = np.sin(2 * np.pi * np.cumsum(34 + 80 * np.exp(-t / 0.07)) / SR) * np.exp(-t / 0.45) + rng.standard_normal(n) * np.exp(-t / 0.05) * 0.3
    return (s * vol).astype(np.float32)


SOUNDS = {"crackle": (lambda: crackle(), 0.55), "rip": (lambda: rip(), 0.5), "hit": (lambda: hit(), 0.95), "boom": (lambda: boom(), 0.7),
          "creak_s": (lambda: sfx.creak(1.1, 1.0).astype(np.float32), 0.32)}
GAINS = {"heart": 0.5, "riser": 0.34, "whoosh": 0.12}


def bed(mix, total, add):
    sfx.music_horror(mix, total, add, stop=T_BLACK, stop_fade=0.04, start=1.2)
    N = int(SR * total); t = np.arange(N) / SR
    hiss = rng.standard_normal(N).astype(np.float32); hiss = hiss - _ma(hiss, 8)                         # monitor hiss
    hiss *= (0.010 + 0.030 * np.clip((t - T_CLOSER) / 8.0, 0, 1)).astype(np.float32)
    whine = np.sin(2 * np.pi * (2400 + 500 * np.clip((t - T_TELL) / (T_EYES - T_TELL), 0, 1)) * t) * np.clip((t - T_TELL) / 2.0, 0, 1) * np.clip((T_EYES + 0.05 - t) / 0.05, 0, 1) * 0.008
    cut = np.clip((T_BLACK - t) / 0.03, 0, 1).astype(np.float32)
    add((hiss + whine.astype(np.float32)) * cut, 0.0, 1.0)


def cues():
    c = [("thud_lo", T_GRAB - 0.02), ("whoosh", T_GRAB - 0.25)]
    for a, b in BURSTS: c += [("crackle", a + 0.02), ("pop_lo", a + 0.05)]
    c += [("creak_s", T_OPEN - 0.1), ("rip", T_OPEN + 0.02), ("rip", T_OPEN + 0.18), ("thud_lo", T_OPEN + 0.3)]
    c += [("creak_s", T_CLOSER + 0.2)]
    t = T_STILL + 0.1; period = 1.0                                                                       # the heartbeat starts when the breathing stops
    while t < T_BLACK - 0.2:
        c.append(("heart", t)); period = max(0.4, period - 0.03); t += period
    c += [("riser", T_EYES - 1.7), ("boom", T_EYES - 0.02), ("hit", T_EYES - 0.02)]
    c += [("riser", T_CAM - 1.2), ("boom", T_V3 - 0.02)]
    c += [("riser_s", T_BLACK - 1.4), ("hit", T_BLACK - 0.14), ("boom", T_BLACK - 0.14), ("sting", T_BLACK - 0.12)]
    return c


def VOICE_FX(voice):
    return sfx.reverb(voice, wet=0.14, rt=0.9)
