"""SHADOWS: animated horror short. Custom project (frame, TOTAL, CUES, MUSIC, VOICE_FX), all drawn in code.

Story: a family photo with one shadow too many. The extra shadow stands one generation closer in every photo
(9 steps in 1951, 6 in 1976, 3 in 1999) and in the newest photo it is holding the newborn's hand.
Shots: A 1999 photo + counting -> B the old photo box -> C 1951 / 1976 photos on the table -> D four-photo grid
       -> E phone camera (live view, one shadow) -> F the photo (the second shadow develops, takes her hand) -> G her face.
"""
import math, random
import numpy as np
import skia
import eng, kit, sfx
from eng import (W, H, paint, C, rgb, mix_hex, cl, lerp, prog, e_out, e_io, e_back, line, circ, oval, poly, pulse, decay)
from kit import STATE, _norm

TOTAL = STATE["total"]
FULL = skia.Rect(0, 0, W, H)
RED = "#e0262b"
GF = "/usr/share/fonts/truetype/google-fonts/"
ANTON = skia.Typeface.MakeFromFile(GF + "ofl/anton/Anton-Regular.ttf")
LORA = skia.Typeface.MakeFromFile(GF + "Lora-Italic-Variable.ttf")
POP = skia.Typeface.MakeFromFile(GF + "Poppins-Bold.ttf")
_fc = {}


def fnt(tf, sz):
    k = (id(tf), int(round(sz)))
    if k not in _fc:
        f = skia.Font(tf, int(round(sz))); f.setSubpixel(True); _fc[k] = f
    return _fc[k]


def N(tok, approx, end=False):
    best = None
    for w in STATE["words"]:
        if _norm(w[0]) == _norm(tok) and (best is None or abs(w[1] - approx) < abs(best[1] - approx)): best = w
    if best is None: raise KeyError(tok)
    return best[2] if end else best[1]


# ------------------------------------------------------------------ story clock (anchored to the spoken words)
T_ME = N("me", 0.7)
T_THREE = N("three", 2.64); T_PEOPLE = N("people", 2.9); T_COUNT = N("count", 3.7); T_SHAD = N("shadows", 4.1); T_FOUR = N("four", 5.5)
T_GM = N("grandmother", 7.4); T_WENT = N("went", 9.8); T_BOXW = N("box", 11.5)
T_1951 = N("1951", 12.8); T_BABY = N("baby", 14.9); T_EXTRA = N("extra", 15.9); T_FAR = N("far", 16.7)
T_1976 = N("1976", 18.4); T_MOTHER = N("mother", 20.2); T_CLOSER = N("closer", 20.9)
T_GRANDMA = N("grandma", 22.4); T_GEN = N("generation", 24.2); T_STEP = N("step", 25.8); T_WALK = N("walking", 27.1); T_75 = N("75", 28.2); T_YEARS = N("years", 29.1)
T_DAUGH = N("daughter", 30.8); T_MORN = N("morning", 33.0); T_PHOTO = N("photo", 34.5); T_JUST = N("just", 35.3); T_BLANK = N("blanket", 36.3)
T_TWO = N("two", 37.8); T_SHAD2 = N("shadows", 38.0); T_SECOND = N("second", 39.2); T_HOLD = N("holding", 40.2); T_HAND = N("hand", 40.8)
T_SMILE = N("smiling", 42.7); T_AIR = N("air", 44.35)

CUT_B = 7.0
CUT_C = T_1951 - 0.25
CUT_C2 = T_1976 - 0.25
CUT_D = T_GRANDMA - 0.22
CUT_E = T_DAUGH - 0.3
CUT_G = T_SMILE - 0.4
CONTACT = T_HAND + 0.05

# ------------------------------------------------------------------ small helpers
def hsh(i, seed=0):
    x = math.sin(i * 12.9898 + seed * 78.233) * 43758.5453
    return x - math.floor(x)


def radial(cx, cy, r, col, a0, a1=0.0, mid=None):
    R, G, B = rgb(col)
    cols = [skia.ColorSetARGB(int(255 * cl(a0)), R, G, B)]; pos = [0.0]
    if mid: cols.append(skia.ColorSetARGB(int(255 * cl(mid[1])), R, G, B)); pos.append(mid[0])
    cols.append(skia.ColorSetARGB(int(255 * cl(a1)), R, G, B)); pos.append(1.0)
    return skia.GradientShader.MakeRadial((cx, cy), r, cols, pos)


def glow(c, cx, cy, r, col, a, add=True, sy=1.0, mid=None):
    if a <= 0.003: return
    p = skia.Paint(); p.setAntiAlias(True); p.setShader(radial(0, 0, r, col, a, 0.0, mid))
    if add: p.setBlendMode(skia.BlendMode.kPlus)
    c.save(); c.translate(cx, cy); c.scale(1.0, sy); c.drawCircle(0, 0, r, p); c.restore()


def vgrad(c, x0, y0, x1, y1, top, bot, a0=1.0, a1=1.0):
    R0, G0, B0 = rgb(top); R1, G1, B1 = rgb(bot)
    p = skia.Paint()
    p.setShader(skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [skia.ColorSetARGB(int(255 * a0), R0, G0, B0), skia.ColorSetARGB(int(255 * a1), R1, G1, B1)], [0, 1]))
    c.drawRect(skia.Rect(x0, y0, x1, y1), p)


def rect(c, x0, y0, x1, y1, col, a=1.0):
    c.drawRect(skia.Rect(x0, y0, x1, y1), paint(col, a))


def rrect_(c, x0, y0, x1, y1, r, col, a=1.0, stroke=None):
    c.drawRoundRect(skia.Rect(x0, y0, x1, y1), r, r, paint(col, a, stroke))


def spaced(c, s, cx, y, font, pa, track=0.0):
    ws = [font.measureText(ch) for ch in s]; tot = sum(ws) + track * (len(s) - 1); x = cx - tot / 2
    for ch, w in zip(s, ws):
        c.drawString(ch, x, y, font, pa); x += w + track


def ctext(c, s, x, y, font, col, a=1.0, stroke=None, sc=1.0):
    w = font.measureText(s)
    c.save(); c.translate(x, y); c.scale(sc, sc)
    if stroke: c.drawString(s, -w / 2, 0, font, paint(stroke[0], a, stroke[1]))
    c.drawString(s, -w / 2, 0, font, paint(col, a)); c.restore()


def blur_paint(col, a, sigma):
    p = paint(col, a); p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, sigma)); return p


def keyed(keys, T):
    if T <= keys[0][0]: return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if T < b[0]:
            k = e_io(prog(T, a[0], b[0])); return tuple(lerp(x, y, k) for x, y in zip(a[1:], b[1:]))
    return keys[-1][1:]


# ------------------------------------------------------------------ colour grading per photo era
ERA = [2026]


def _hx(r, g_, b):
    return "#%02x%02x%02x" % (int(cl(r, 0, 255)), int(cl(g_, 0, 255)), int(cl(b, 0, 255)))


def g(h):
    r, gg, b = rgb(h); e = ERA[0]; L = 0.3 * r + 0.59 * gg + 0.11 * b
    if e == 1951:
        v = 120 + (L - 128) * 1.18
        return _hx(v + 8, v + 4, v - 8)
    if e == 1976:
        s = 0.70; r2, g2, b2 = L + (r - L) * s, L + (gg - L) * s, L + (b - L) * s
        return _hx(r2 * 0.88 + 40, g2 * 0.86 + 22, b2 * 0.78 + 6)
    if e == 1999:
        s = 1.08; r2, g2, b2 = L + (r - L) * s, L + (gg - L) * s, L + (b - L) * s
        return _hx(r2 * 1.03 + 4, g2 * 1.0, b2 * 0.94)
    return h


# ------------------------------------------------------------------ the people (local coords: feet at 0,0; y negative = up)
SHADOW = "#0c1007"
PAL = {}


def pal():
    dark = ERA[0] == 1951
    PAL.update(skin=g("#f0c3a0"), pants=g("#2b3558"), shirt=g("#2f4f86" if dark else "#4a79b8"), hair=g("#3a2a1c"), shoe=g("#2a2220"), dress=g("#6e4a12" if dark else "#d9a43a"),
              mhair=g("#7c4b27"), onesie=g("#f8f0df"), bonnet=g("#fff3cf"), cheek=g("#f2a79a"))


def K(mono):
    return (lambda n: mono) if mono else (lambda n: PAL[n])


def fig_dad(c, mono=None):
    k = K(mono)
    line(c, -20, -6, -18, -215, 38, k("pants")); line(c, 22, -6, 20, -215, 38, k("pants"))
    if not mono: oval(c, -27, -3, 28, 11, fill=k("shoe"), line=None); oval(c, 31, -3, 28, 11, fill=k("shoe"), line=None)
    line(c, 0, -228, 0, -332, 96, k("shirt"))
    line(c, -45, -320, -60, -225, 26, k("shirt")); circ(c, -62, -212, 13, fill=k("skin"), line=None)
    line(c, 45, -322, 94, -368, 26, k("shirt")); line(c, 94, -368, 100, -438, 24, k("shirt")); circ(c, 101, -452, 14, fill=k("skin"), line=None)
    line(c, 0, -340, 0, -360, 26, k("skin"))
    oval(c, 0, -392, 36, 43, fill=k("skin"), line=None); oval(c, 0, -413, 38, 27, fill=k("hair"), line=None)
    if not mono:
        circ(c, -13, -392, 3.6, fill="#2a1d14", line=None); circ(c, 13, -392, 3.6, fill="#2a1d14", line=None)
        c.drawArc(skia.Rect(-14, -392, 14, -370), 20, 140, False, paint("#8a4a3a", 1.0, 3))


def fig_mom(c, mono=None):
    k = K(mono)
    line(c, 26, -26, -52, -14, 28, k("skin")); line(c, 8, -150, 26, -26, 38, k("dress"))      # shin on the ground, thigh
    line(c, -4, -150, -4, -262, 86, k("dress"))
    line(c, 32, -246, 120, -158, 22, k("dress")); circ(c, 126, -152, 12, fill=k("skin"), line=None)   # reaching for the baby
    line(c, -38, -246, -42, -162, 22, k("dress")); circ(c, -42, -152, 12, fill=k("skin"), line=None)
    line(c, -4, -268, -4, -286, 24, k("skin"))
    oval(c, -4, -318, 34, 41, fill=k("skin"), line=None)
    oval(c, -8, -334, 40, 34, fill=k("mhair"), line=None); line(c, -40, -330, -52, -250, 22, k("mhair"))
    if not mono:
        circ(c, -16, -316, 3.4, fill="#2a1d14", line=None); circ(c, 8, -316, 3.4, fill="#2a1d14", line=None)
        c.drawArc(skia.Rect(-14, -318, 8, -298), 20, 140, False, paint("#8a4a3a", 1.0, 3))


def fig_baby(c, mono=None, raise_=0.0, look=0.0):
    k = K(mono)
    line(c, -24, -34, -54, -10, 30, k("onesie")); line(c, 24, -34, 54, -10, 30, k("onesie"))
    if not mono: circ(c, -58, -8, 11, fill=k("skin"), line=None); circ(c, 58, -8, 11, fill=k("skin"), line=None)
    line(c, 0, -40, 0, -94, 80, k("onesie"))
    line(c, -34, -88, -52, -50, 22, k("onesie")); circ(c, -53, -44, 11, fill=k("skin"), line=None)
    r = e_io(cl(raise_)); sh = (32, -90)
    hand = (lerp(52, 98, r), lerp(-46, -178, r)); elb = (lerp(52, 78, r), lerp(-66, -110, r))
    line(c, sh[0], sh[1], elb[0], elb[1], 22, k("onesie")); line(c, elb[0], elb[1], hand[0], hand[1], 20, k("onesie"))
    circ(c, hand[0], hand[1], 12 + 3 * r, fill=k("skin"), line=None)
    if r > 0.5 and not mono:                                                       # tiny fingers curled round nothing
        for j in range(3): circ(c, hand[0] + 5 + j * 5, hand[1] - 11 - j * 2, 4.2, fill=k("skin"), line=None)
    oval(c, 0, -130, 40, 38, fill=k("skin"), line=None)
    if not mono:
        oval(c, 0, -146, 44, 30, fill=k("bonnet"), line=None)
        for j in range(-2, 3): circ(c, j * 18, -122 + abs(j) * 2, 7, fill=k("bonnet"), line=None)
        ex = 14 * look; ey = -9 * look
        circ(c, -13 + ex, -128 + ey, 3.6, fill="#2a1d14", line=None); circ(c, 13 + ex, -128 + ey, 3.6, fill="#2a1d14", line=None)
        oval(c, -24, -118, 8, 5, fill=k("cheek"), line=None, alpha=0.7); oval(c, 24, -118, 8, 5, fill=k("cheek"), line=None, alpha=0.7)
        c.drawArc(skia.Rect(-9 + ex * 0.5, -128, 9 + ex * 0.5, -111), 25, 130, False, paint("#9a5a4a", 1.0, 3))


EXTRA_H = 608


def fig_extra(c, mono=SHADOW, arm_left=True):
    """the extra: taller than any of us, coat-hanger shoulders, arms down to the knees. Only ever drawn as a shadow."""
    line(c, -17, 0, -11, -300, 40, mono); line(c, 17, 0, 11, -300, 40, mono)
    line(c, 0, -290, 0, -462, 60, mono)
    line(c, -60, -462, 60, -462, 30, mono)
    line(c, 0, -462, 0, -530, 20, mono)
    c.save(); c.translate(0, -562); c.rotate(7); oval(c, 0, 0, 33, 46, fill=mono, line=None); c.restore()
    line(c, 60, -462, 66, -300, 21, mono); line(c, 66, -300, 68, -178, 17, mono)
    for da in (-7, 0, 7): line(c, 68, -178, 68 + da, -130, 7, mono)
    if arm_left:
        line(c, -60, -462, -66, -300, 21, mono); line(c, -66, -300, -68, -178, 17, mono)
        for da in (-7, 0, 7): line(c, -68, -178, -68 + da, -130, 7, mono)


LS, SY = 0.40, 0.32           # sun low on the left: shadows fall to the right and toward the camera


def sp(fx, fy, s, u, v):
    """photo-space position of the shadow of the point (u, v) of a figure standing at (fx, fy) with scale s"""
    return fx + s * (u - LS * v), fy + s * (-SY * v)


def shadow_of(c, fn, fx, fy, s, **kw):
    c.save(); c.translate(fx, fy); c.scale(s, s); c.concat(skia.Matrix.MakeAll(1, -LS, 0, 0, -SY, 0, 0, 0, 1)); fn(c, SHADOW, **kw); c.restore()


def reach_arm(c, ex, ey, es, target, k):
    """the extra's left arm, drawn directly in shadow space: reaches from its shoulder to `target` (baby's hand shadow)"""
    S = sp(ex, ey, es, -60, -462); R = sp(ex, ey, es, -68, -178)
    kk = e_io(cl(k)); Hp = (lerp(R[0], target[0], kk), lerp(R[1], target[1], kk))
    mx, my = (S[0] + Hp[0]) / 2, (S[1] + Hp[1]) / 2
    E = (mx - 4 * (1 - kk), my + 16 * es * (1 - 0.5 * kk))
    for a, b in ((S, E), (E, Hp)):
        c.drawLine(a[0], a[1], b[0], b[1], paint(SHADOW, 1.0, 17 * es + 2))
    ang = math.atan2(Hp[1] - E[1], Hp[0] - E[0])
    for da in (-0.5, 0.0, 0.5):
        c.drawLine(Hp[0], Hp[1], Hp[0] + math.cos(ang + da) * (26 * es + 6), Hp[1] + math.sin(ang + da) * (26 * es + 6), paint(SHADOW, 1.0, 5 + 2 * es))
    return Hp


# era layout: the extra's feet position and scale (perspective: further away = higher up and smaller)
CAST = {1951: dict(dad=(66, 835, 0.95), mom=(290, 885, 1.04), baby=(512, 905, 1.08), extra=(700, 548, 0.42)),
        1976: dict(dad=(66, 835, 0.95), mom=(290, 885, 1.04), baby=(512, 905, 1.08), extra=(672, 664, 0.6)),
        1999: dict(dad=(66, 835, 0.95), mom=(290, 885, 1.04), baby=(512, 905, 1.08), extra=(650, 764, 0.8)),
        2026: dict(baby=(440, 905, 1.08), extra=(592, 846, 1.0))}
STEPS = {1951: 9, 1976: 6, 1999: 3}
HEADS = dict(dad=435, mom=362, baby=170, extra=EXTRA_H)


def tip(era, who):
    fx, fy, s = CAST[era][who]; return sp(fx, fy, s, 0, -HEADS[who])


def centre(era, who):
    fx, fy, s = CAST[era][who]; a = sp(fx, fy, s, 0, 0); b = tip(era, who); return (a[0] + b[0]) / 2, (a[1] + b[1]) / 2


def head_pos(era, who):
    fx, fy, s = CAST[era][who]; return fx, fy - s * (HEADS[who] - 20)


# ------------------------------------------------------------------ the photograph (900 x 1100 local), cached per era
PW, PH = 900, 1100
_base = {}
Z = 1.5


def scenery(c):
    vgrad(c, 0, 0, PW, 400, g("#5ea6e8"), g("#fde6bb"))
    glow(c, 40, 110, 460, g("#fff3cc"), 0.55)
    rng = random.Random(3)
    for i in range(7):                                                                   # soft clouds
        x = rng.random() * 900; y = 60 + rng.random() * 170
        for j in range(4): oval(c, x + j * 46, y + (j % 2) * 10, 70 - j * 8, 22, fill=g("#ffffff"), line=None, alpha=0.30)
    p = skia.Path(); p.moveTo(0, 392); p.cubicTo(150, 318, 300, 340, 430, 372); p.cubicTo(560, 340, 760, 310, 900, 372); p.lineTo(900, 400); p.lineTo(0, 400); p.close()
    c.drawPath(p, paint(g("#86a284")))
    for i in range(34):                                                                  # tree line
        x = -20 + i * 28 + rng.random() * 12; r = 26 + rng.random() * 26
        circ(c, x, 384 - r * 0.55, r, fill=g("#3b6a3a" if i % 2 else "#33603a"), line=None)
    for tx, ty, tr in ((70, 392, 100), (835, 396, 88)):                                  # two framing trees
        line(c, tx, ty, tx, ty - 130, 22, g("#4a3524"))
        for j in range(6): circ(c, tx + math.cos(j * 1.3) * tr * 0.55, ty - 150 - math.sin(j * 1.7) * tr * 0.5, tr * 0.62, fill=g("#2f5f35" if j % 2 else "#397040"), line=None)
    vgrad(c, 0, 380, PW, PH, g("#a4c76a"), g("#437b28"))
    for i in range(5): rect(c, 0, 380 + i * 150, PW, 380 + i * 150 + 75, g("#ffffff"), 0.04)    # mowing stripes
    r2 = random.Random(8)
    for i in range(900):
        y = 395 + (r2.random() ** 0.8) * 705; x = r2.random() * 900; sc = 0.35 + (y - 380) / 720 * 1.1
        a = r2.random() * 0.6 - 0.3
        col = g("#c6e08a") if r2.random() < 0.5 else g("#2f5f1d")
        c.drawLine(x, y, x + math.sin(a) * 14 * sc, y - math.cos(a) * 16 * sc, paint(col, 0.55, 1.6 * sc))
    # blanket (perspective quad, gingham)
    tl, tr_, br, bl = (250, 790), (700, 790), (815, 985), (145, 985)
    path = skia.Path(); path.moveTo(*tl); path.lineTo(*tr_); path.lineTo(*br); path.lineTo(*bl); path.close()
    c.drawPath(path, paint(g("#000000"), 0.25, 14)); c.drawPath(path, paint(g("#fbf3e4")))
    c.save(); c.clipPath(path, skia.ClipOp.kIntersect, True)
    n = 11
    for i in range(0, n, 2):
        a0, a1 = i / n, (i + 1) / n
        poly(c, [(lerp(tl[0], tr_[0], a0), 790), (lerp(tl[0], tr_[0], a1), 790), (lerp(bl[0], br[0], a1), 985), (lerp(bl[0], br[0], a0), 985)], fill=g("#d2453b"), line_c=None, alpha=0.55)
    ys = [790 + 195 * ((j / 7.0) ** 1.35) for j in range(8)]
    for j in range(0, 7, 2): rect(c, 100, ys[j], 860, ys[j + 1], g("#d2453b"), 0.55)
    c.restore()


def people_layer(c, era, baby_raise=0.0, look=0.0, with_parents=True):
    cast = CAST[era]
    for who, fn in (("dad", fig_dad), ("mom", fig_mom)):
        if with_parents and who in cast:
            fx, fy, s = cast[who]; c.save(); c.translate(fx, fy); c.scale(s, s); fn(c); c.restore()
    fx, fy, s = cast["baby"]; c.save(); c.translate(fx, fy); c.scale(s, s); fig_baby(c, None, baby_raise, look); c.restore()


def shadow_layer(c, era, with_parents=True, extra_a=1.0, reach=0.0, baby_raise=0.0):
    cast = CAST[era]
    c.saveLayerAlpha(None, 168)
    for who, fn in (("dad", fig_dad), ("mom", fig_mom)):
        if with_parents and who in cast: shadow_of(c, fn, *cast[who])
    fx, fy, s = cast["baby"]
    c.save(); c.translate(fx, fy); c.scale(s, s); c.concat(skia.Matrix.MakeAll(1, -LS, 0, 0, -SY, 0, 0, 0, 1)); fig_baby(c, SHADOW, baby_raise); c.restore()
    c.restore()
    if extra_a > 0.003:
        ex, ey, es = cast["extra"]
        c.saveLayerAlpha(None, int(168 * cl(extra_a)))
        shadow_of(c, fig_extra, ex, ey, es, arm_left=reach <= 0.001)
        if reach > 0.001: reach_arm(c, ex, ey, es, baby_hand_shadow(era, baby_raise), reach)
        c.restore()


def baby_hand_shadow(era, raise_):
    fx, fy, s = CAST[era]["baby"]; r = e_io(cl(raise_))
    return sp(fx, fy, s, lerp(52, 98, r) + 3, lerp(-46, -178, r) - 2)


def base_img(era):
    if era in _base: return _base[era]
    ERA[0] = era; pal()
    surf = skia.Surface(int(PW * Z), int(PH * Z)); c = surf.getCanvas(); c.scale(Z, Z)
    scenery(c)
    if era != 2026:
        shadow_layer(c, era); people_layer(c, era)
    # lens vignette + age
    p = skia.Paint(); p.setShader(radial(PW / 2, PH * 0.52, 780, "#000000", 0.0, 0.62, mid=(0.55, 0.0))); c.drawRect(skia.Rect(0, 0, PW, PH), p)
    if era == 1951:
        rr = random.Random(5)
        for i in range(26):
            x = rr.random() * PW; y = rr.random() * PH; ln = 30 + rr.random() * 140
            c.drawLine(x, y, x + (rr.random() - 0.5) * 10, y + ln, paint("#ffffff", 0.12 + rr.random() * 0.2, 1.0 + rr.random()))
        c.drawLine(40, 0, 230, PH, paint("#ffffff", 0.16, 3)); c.drawLine(44, 0, 234, PH, paint("#000000", 0.12, 2))
        for i in range(60): circ(c, rr.random() * PW, rr.random() * PH, 1 + rr.random() * 3, fill="#ffffff", line=None, alpha=0.2)
    if era == 1976:
        rect(c, 0, 0, PW, PH, "#ffb060", 0.07)
        for i in range(18): c.drawLine(rr_x(i), 0, rr_x(i) + 12, PH, paint("#fff0d0", 0.04, 2))
    if era == 1999:
        f = fnt(POP, 42); ctext(c, "'99  7  14", 790, 1062, f, "#ff8a1e", 0.9)
    im = surf.makeImageSnapshot(); _base[era] = im; return im


def rr_x(i): return 30 + i * 52 + 17 * math.sin(i * 3.1)


_noise = {}


def noise(amp):
    if amp not in _noise:
        rs = np.random.RandomState(11); n = (rs.rand(550, 450) * 255).astype(np.uint8)
        arr = np.stack([n, n, n, np.full(n.shape, amp, np.uint8)], -1)
        _noise[amp] = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    return _noise[amp]


GRAIN = {1951: 30, 1976: 22, 1999: 12, 2026: 0}
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)


def photo_content(c, era, T, extra_a=1.0, baby_raise=0.0, reach=0.0, look=0.0, live=False, sway_=0.0):
    """draws the 900x1100 photograph at the current origin (caller sets transform + clip)"""
    c.drawImageRect(base_img(era), skia.Rect(0, 0, PW * Z, PH * Z), skia.Rect(0, 0, PW, PH), SAMP, None)
    if era == 2026:
        ERA[0] = 2026; pal()
        if sway_:
            fx, fy, s = CAST[2026]["baby"]; c.save(); c.translate(fx, fy); c.rotate(sway_); c.translate(-fx, -fy)
        shadow_layer(c, 2026, with_parents=False, extra_a=0.0 if live else extra_a, reach=reach, baby_raise=baby_raise)
        people_layer(c, 2026, baby_raise, look, with_parents=False)
        if sway_: c.restore()
        # lens vignette is part of the base
    ga = GRAIN[era]
    if ga:
        rs = int(T * 24) % 9
        m = skia.Matrix(); m.setScale(2.0, 2.0); m.postTranslate((rs * 131) % 450, (rs * 77) % 550)
        p = skia.Paint(); p.setShader(noise(ga).makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, SAMP, m))
        c.drawRect(skia.Rect(0, 0, PW, PH), p)


def draw_photo(c, era, T, cx, cy, sc, rot=0.0, border=True, ann=None, label=None, **kw):
    c.save(); c.translate(cx, cy); c.rotate(rot); c.scale(sc, sc)
    if border:
        ERA[0] = era
        paper = {1951: "#e8e3d3", 1976: "#f1e5c9", 1999: "#f7f6f2", 2026: "#ffffff"}[era]
        rr = skia.Rect(-480, -600, 480, 600)
        sp_ = paint("#000000", 0.55); sp_.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 20))
        c.drawRect(skia.Rect(-470, -570, 502, 640), sp_)
        c.drawRect(rr, paint(paper))
        if era == 1951:
            for i in range(24): rect(c, -480 + i * 40, -600, -480 + i * 40 + 20, -592, "#b9b4a2", 0.5); rect(c, -480 + i * 40, 592, -480 + i * 40 + 20, 600, "#b9b4a2", 0.5)
        if label: ctext(c, label, 0, 575, fnt(LORA, 46), "#2b2a28", 0.82)
    c.translate(-PW / 2, -570)
    c.save(); c.clipRect(skia.Rect(0, 0, PW, PH), skia.ClipOp.kIntersect, True)
    photo_content(c, era, T, **kw)
    if ann: ann(c, T)
    c.restore(); c.restore()


def focus(px, py, sx, sy, sc):
    """cx, cy so that photo-local point (px, py) lands at screen (sx, sy) when drawn with scale sc and no rotation"""
    return sx - sc * (px - PW / 2), sy - sc * (py - 570)


def clamp_cam(cx, cy, sc):
    """keep the paper edge from showing the table when zoomed in"""
    if sc * 960 > W + 8: cx = min(max(cx, W - sc * 480 + 4), sc * 480 - 4)
    cy = min(cy, sc * 600 - 4)
    return cx, cy


# ------------------------------------------------------------------ annotations (photo-local space)
def num_tag(c, T, t0, x, y, n, col="#ffffff", fg="#111111", r=36, sc=1.0):
    if T < t0: return
    k = max(e_back(prog(T, t0, t0 + 0.22)), 0.01) * sc
    c.save(); c.translate(x, y); c.scale(k, k)
    c.drawCircle(0, 4, r + 3, paint("#000000", 0.35)); c.drawCircle(0, 0, r, paint(col)); c.drawCircle(0, 0, r, paint("#000000", 0.9, 5))
    ctext(c, str(n), 0, 17, fnt(ANTON, 54), fg); c.restore()


def red_ring(c, T, t0, x, y, rx, ry, a=1.0, lw=9):
    if T < t0: return
    k = e_out(prog(T, t0, t0 + 0.28)); pu = 0.65 + 0.35 * math.sin((T - t0) * 7)
    c.save(); c.translate(x, y); c.scale(0.55 + 0.45 * k, 0.55 + 0.45 * k)
    glow(c, 0, 0, max(rx, ry) * 1.35, RED, 0.34 * a * pu)
    p = paint(RED, a * k, lw); c.drawOval(skia.Rect(-rx, -ry, rx, ry), p); c.restore()


def chip(c, T, t0, x, y, txt, big=1.0):
    if T < t0: return
    k = max(e_back(prog(T, t0, t0 + 0.25)), 0.01) * big
    f = fnt(ANTON, 76); w = f.measureText(txt) + 52
    c.save(); c.translate(x, y); c.scale(k, k)
    rrect_(c, -w / 2 + 4, -46 + 8, w / 2 + 4, 46 + 8, 20, "#000000", 0.35)
    rrect_(c, -w / 2, -46, w / 2, 46, 20, "#ffffff"); rrect_(c, -w / 2, -46, w / 2, 46, 20, "#000000", 0.9, 6)
    ctext(c, txt, 0, 26, f, RED); c.restore()


def name_tag(c, T, t0, t1, x, y, txt, big=1.0):
    if T < t0 or T > t1: return
    k = max(e_back(prog(T, t0, t0 + 0.22)), 0.01) * big * (1 - prog(T, t1 - 0.15, t1))
    f = fnt(ANTON, 64); w = f.measureText(txt) + 44
    c.save(); c.translate(x, y); c.scale(k, k)
    pth = skia.Path(); pth.moveTo(-14, 36); pth.lineTo(0, 64); pth.lineTo(14, 36); pth.close()
    rrect_(c, -w / 2 + 3, -38 + 6, w / 2 + 3, 38 + 6, 16, "#000000", 0.35)
    rrect_(c, -w / 2, -38, w / 2, 38, 16, "#ffffff"); c.drawPath(pth, paint("#ffffff"))
    ctext(c, txt, 0, 22, f, "#111111"); c.restore()


def dashed(c, T, t0, t1, a, b, col=RED, lw=8):
    k = e_io(prog(T, t0, t1))
    if k <= 0: return
    p = paint(col, 0.95, lw); p.setPathEffect(skia.DashPathEffect.Make([22, 16], -T * 40))
    c.drawLine(a[0], a[1], lerp(a[0], b[0], k), lerp(a[1], b[1], k), p)


# ------------------------------------------------------------------ backgrounds
def table(c, T, lamp=1.0):
    vgrad(c, 0, 0, W, H, "#1d130d", "#0b0705")
    for i in range(34):
        y = 20 + i * 58 + 7 * math.sin(i * 2.3); rect(c, 0, y, W, y + 2.5, "#2e1e14", 0.55 + 0.25 * math.sin(i))
    for i in range(14): c.drawLine(0, 40 + i * 140, W, 55 + i * 140 + 30 * math.sin(i), paint("#000000", 0.18, 5))
    glow(c, 540, 830, 980, "#ffbe6a", 0.40 * lamp * (0.96 + 0.04 * math.sin(T * 9.0) * math.sin(T * 2.7)), add=False)
    p = skia.Paint(); p.setShader(radial(540, 880, 1250, "#000000", 0.0, 0.88, mid=(0.45, 0.0))); c.drawRect(FULL, p)


def dust(c, T, a=0.5):
    for i in range(46):
        x = (hsh(i, 1) * 1200 - 60 + 9 * math.sin(T * 0.4 + i)) % 1140; y = (hsh(i, 2) * 2100 - T * (10 + 12 * hsh(i, 3))) % 2000 - 40
        r = 1.6 + 2.8 * hsh(i, 4); c.drawCircle(x, y, r, paint("#ffe2b0", a * (0.25 + 0.55 * hsh(i, 5))))


def vignette(c, a=0.55):
    p = skia.Paint(); p.setShader(radial(W / 2, H * 0.46, 1250, "#000000", 0.0, a, mid=(0.5, 0.0))); c.drawRect(FULL, p)


# ------------------------------------------------------------------ SHOT A: 1999 photo + counting
def ann_A(era):
    def f(c, T):
        for i, who in enumerate(("dad", "mom", "baby")):
            x, y = head_pos(era, who); num_tag(c, T, (T_THREE - 0.05, T_THREE + 0.28, T_PEOPLE + 0.0)[i], x, y - 64, i + 1, sc=1.15)
        for i, who in enumerate(("dad", "mom", "baby")):
            x, y = tip(era, who); num_tag(c, T, (T_COUNT + 0.45, T_COUNT + 0.78, T_COUNT + 1.1)[i], x + 4, y + 52, i + 1, col=RED, fg="#ffffff", sc=1.1)
        bx_, by_ = head_pos(era, "baby"); name_tag(c, T, T_ME - 0.05, T_THREE - 0.1, bx_, by_ - 96, "ME", 1.15)
        ex, ey = centre(era, "extra"); tx, ty = tip(era, "extra")
        num_tag(c, T, T_FOUR, tx - 10, ty + 56, 4, col=RED, fg="#ffffff", sc=1.5)
        red_ring(c, T, T_FOUR + 0.05, ex, ey, 172, 112)
    return f


def hook_title(c, T):
    a = cl(1 - (T - (T_FOUR - 0.25)) / 0.5) if T > T_FOUR - 0.25 else cl(T / 0.35)
    if a <= 0: return
    jit = 5 if hsh(int(T * 18), 1) > 0.88 else 0
    f = fnt(ANTON, 104)
    for (s, y) in (("COUNT THE SHADOWS", 150),):
        spaced(c, s, 540 + 6 + jit, y + 5, f, paint(RED, 0.9 * a), 3)
        spaced(c, s, 540, y, f, paint("#f4f4f6", a), 3)


def shot_A(c, T):
    table(c, T, 0.9)
    era = 1999
    sc0 = 0.90 + 0.004 * T
    cx, cy = focus(450, 560, 540, 780, sc0)
    kz = e_out(prog(T, T_FOUR - 0.05, T_FOUR + 0.65))
    ex, ey = centre(era, "extra")
    sc1 = 1.45 + 0.02 * (T - T_FOUR)
    cx1, cy1 = focus(ex - 20, ey - 10, 540, 640, sc1)
    sc = lerp(sc0, sc1, kz); cx = lerp(cx, cx1, kz); cy = lerp(cy, cy1, kz)
    draw_photo(c, era, T, cx, cy, sc, rot=-0.01, ann=ann_A(era), label="me, '99")
    dust(c, T, 0.35); vignette(c, 0.45)
    hook_title(c, T)


# ------------------------------------------------------------------ SHOT B: the old photo box
def shot_B(c, T):
    table(c, T, 1.0)
    cx, cy = 540, 840
    # box body
    rrect_(c, cx - 400, cy - 280, cx + 400, cy + 280, 22, "#000000", 0.45)
    rrect_(c, cx - 386, cy - 268, cx + 386, cy + 268, 18, "#7b5a3a")
    rrect_(c, cx - 360, cy - 244, cx + 360, cy + 244, 12, "#1a110b")
    # photos in the box (fanned stack seen from above)
    for i in range(9):
        a = (hsh(i, 6) - 0.5) * 0.35; px = cx - 150 + hsh(i, 7) * 300; py = cy - 90 + hsh(i, 8) * 180
        c.save(); c.translate(px, py); c.rotate(math.degrees(a))
        rect(c, -105, -128, 105, 128, "#e9e2cf" if i % 2 else "#f2eee2")
        rect(c, -88, -108, 88, 88, ["#6f7e5a", "#8a6f55", "#566a7c", "#a08a6c"][i % 4], 0.8); c.restore()
    # the top photo (1951) rises out of the box and flies to the camera
    kk = e_io(prog(T, T_BOXW - 0.95, CUT_C - 0.02))
    if kk > 0:
        sc = lerp(0.24, 1.0, kk); px = lerp(cx, 540, kk); py = lerp(cy - 20, 700, kk)
        draw_photo(c, 1951, T, px, py, sc, rot=lerp(-0.12, -0.02, kk), label="Gran, 1951")
    # lid slides off
    ke = e_io(prog(T, T_WENT - 0.25, T_WENT + 0.95))
    if ke < 1:
        c.save(); c.translate(cx + 980 * ke, cy + 90 * ke); c.rotate(14 * ke)
        rrect_(c, -420, -300, 420, 300, 24, "#000000", 0.4); rrect_(c, -414, -294, 414, 294, 22, "#a98258"); rrect_(c, -390, -270, 390, 270, 14, "#b79266")
        rrect_(c, -390, -270, 390, 270, 14, "#6b4c2e", 0.6, 4)
        ctext(c, "PHOTOS", 0, 28, fnt(ANTON, 118), "#4a3320", 0.55); c.restore()
    vignette(c, 0.4); dust(c, T, 0.55)


# ------------------------------------------------------------------ SHOT C: 1951 and 1976 on the table
def ann_steps(era, t_ring, t_dash, t_chip, label, name=None, t_name=0.0):
    def f(c, T):
        if name:
            bx_, by_ = head_pos(era, "baby"); name_tag(c, T, t_name, t_name + 1.9, bx_, by_ - 96, name, 1.15)
        ex, ey = centre(era, "extra"); bx, by, bs = CAST[era]["baby"]; fx, fy, es = CAST[era]["extra"]
        red_ring(c, T, t_ring, ex, ey, 40 + 190 * es, 28 + 120 * es, lw=7 + 5 * es)
        dashed(c, T, t_dash, t_dash + 0.7, (bx + 50, by + 6), (fx, fy + 4))
        chip(c, T, t_chip, (bx + fx) / 2 + 30, (by + fy) / 2 - 30, label, 1.1)
    return f


def shot_C(c, T):
    table(c, T, 0.95)
    # 1951 photo (already on the table when this shot begins)
    e1 = 1951
    t_in1 = e_out(prog(T, CUT_C - 0.05, CUT_C + 0.01))
    ex1, ey1 = centre(e1, "extra"); bx, by, bs = CAST[e1]["baby"]; fx, fy, es = CAST[e1]["extra"]
    zA = e_io(prog(T, T_EXTRA - 0.35, T_FAR - 0.1)); zB = e_io(prog(T, T_FAR + 0.5, CUT_C2 - 0.2))
    sc = lerp(1.0, 1.55, zA); sc = lerp(sc, 1.05, zB)
    pa = focus((ex1 + bx) / 2 + 40, (ey1 + by - 120) / 2 + 30, 540, 700, sc); pb = focus(450, 570, 540, 700, sc)
    cxy = (lerp(pb[0], pa[0], zA * (1 - zB)), lerp(pb[1], pa[1], zA * (1 - zB)))
    cxy = clamp_cam(cxy[0], cxy[1], sc)
    draw_photo(c, e1, T, cxy[0], cxy[1], sc, rot=-0.02, ann=ann_steps(e1, T_FAR - 0.25, T_FAR - 0.05, T_FAR + 0.45, "9 STEPS", "GRAN", T_BABY - 0.15), label="Gran, 1951")
    # 1976 slides in on top
    if T >= CUT_C2 - 0.05:
        k = e_out(prog(T, CUT_C2 - 0.05, CUT_C2 + 0.42))
        e2 = 1976; ex2, ey2 = centre(e2, "extra")
        sc2 = 1.0 + 0.10 * e_io(prog(T, T_MOTHER, CUT_D)) + 0.04 * (T - CUT_C2) / 4
        cx2, cy2 = focus(560, 700, 540, 700, sc2)
        cx2 = lerp(cx2 + 1300, cx2, k); cy2 = lerp(cy2 + 160, cy2, k)
        draw_photo(c, e2, T, cx2, cy2, sc2, rot=lerp(0.16, 0.012, k), ann=ann_steps(e2, T_CLOSER - 0.1, T_CLOSER, T_CLOSER + 0.3, "6 STEPS", "MUM", T_MOTHER - 0.15), label="Mum, 1976")
    vignette(c, 0.35); dust(c, T, 0.4)


# ------------------------------------------------------------------ SHOT D: four photos, one step per generation
SLOT = {1951: (310, 560), 1976: (770, 560), 1999: (310, 1100), 2026: (770, 1100)}
TS = 400.0 / 960.0


def ann_grid(era):
    def f(c, T):
        ex, ey = centre(era, "extra"); fx, fy, es = CAST[era]["extra"]
        red_ring(c, T, T_GEN - 0.2, ex, ey, 40 + 190 * es, 28 + 120 * es, lw=14)
    return f


def shot_D(c, T):
    vgrad(c, 0, 0, W, H, "#0b0d14", "#030407"); vignette(c, 0.6)
    ta = prog(T, CUT_D, CUT_D + 0.25)
    ft = fnt(ANTON, 96)
    a = e_out(prog(T, T_GEN - 0.5, T_GEN - 0.1))
    spaced(c, "ONE STEP PER GENERATION", 540 + 5, 205 + 4, fnt(ANTON, 88), paint(RED, 0.85 * a), 3)
    spaced(c, "ONE STEP PER GENERATION", 540, 205, fnt(ANTON, 88), paint("#f2f2f6", a), 3)
    times = {1951: T_GRANDMA - 0.05, 1976: T_GEN - 0.1, 1999: T_STEP - 0.25}
    for era in (1951, 1976, 1999):
        t0 = times[era]
        if T < t0: continue
        k = max(e_back(prog(T, t0, t0 + 0.32), 1.5), 0.01); x, y = SLOT[era]
        draw_photo(c, era, T, x, y, TS * k, rot=(0.03 if era == 1976 else -0.025) * k, ann=ann_grid(era), label={1951: "1951", 1976: "1976", 1999: "1999"}[era])
        chip(c, T, t0 + 0.55, x - 70, y + 250, f"{STEPS[era]} STEPS", 0.72)
    # fourth slot: the next one
    x, y = SLOT[2026]
    t4 = T_WALK - 0.2
    if T >= t4:
        k = e_out(prog(T, t4, t4 + 0.3))
        c.save(); c.translate(x, y); c.scale(k, k)
        rrect_(c, -200, -250, 200, 250, 10, "#000000", 0.55); p = paint("#d8d8e0", 0.7, 5); p.setPathEffect(skia.DashPathEffect.Make([18, 12], -T * 30)); c.drawRoundRect(skia.Rect(-200, -250, 200, 250), 10, 10, p)
        yr = int(lerp(1951, 2026, e_io(prog(T, T_WALK, T_YEARS + 0.1)))); done = T >= T_YEARS + 0.1
        jit = 5 * math.sin(T * 70) if done and T < T_YEARS + 0.6 else 0
        ctext(c, str(yr), jit, -110, fnt(ANTON, 130), "#f4f4f6" if not done else RED)
        pu = 0.6 + 0.4 * math.sin(T * 6) if done else 0.0
        if done:
            glow(c, 0, 60, 230, RED, 0.28 * pu)
            ctext(c, "?", 0, 130, fnt(ANTON, 230), RED, 0.95, stroke=("#000000", 6))
        c.restore()
    # arrow of steps while the narrator says "walking toward us"
    if T_WALK <= T < T_YEARS + 1.0:
        pass


# ------------------------------------------------------------------ SHOT E/F: the phone
def phone_chrome_status(c, T, a=1.0):
    ctext(c, "9:41", 120, 76, fnt(POP, 40), "#ffffff", a)
    for i in range(4): rect(c, 880 + i * 14, 70 - (i + 1) * 7, 890 + i * 14, 70, "#ffffff", a)
    rrect_(c, 960, 50, 1030, 76, 8, "#ffffff", a, 3); rrect_(c, 964, 54, 1022, 72, 5, "#ffffff", a)


def shutter_button(c, T, pressed):
    c.drawCircle(540, 1745, 84, paint("#ffffff", 1.0, 7)); c.drawCircle(540, 1745, 68 - (8 if pressed else 0), paint("#ffffff"))


def shot_E(c, T):
    """phone camera, live view: she's alone on the blanket, one shadow. Then the shutter."""
    c.drawRect(FULL, paint("#000000"))
    hx = 2.2 * math.sin(T * 1.7) + 1.1 * math.sin(T * 4.1); hy = 1.8 * math.sin(T * 1.3 + 2)
    sc = 1.2; cx, cy = 540 + hx, 790 + hy
    live = T < T_PHOTO + 0.02
    c.save(); c.translate(cx, cy); c.scale(sc, sc); c.translate(-450, -550)
    c.save(); c.clipRect(skia.Rect(0, 0, PW, PH), skia.ClipOp.kIntersect, True)
    sw = 1.4 * math.sin(T * 1.1) + 0.8 * math.sin(T * 2.9)
    photo_content(c, 2026, T, live=True, sway_=sw, look=0.0)
    c.restore(); c.restore()
    # focus square on the baby
    bx, by, bs = CAST[2026]["baby"]
    fxs, fys = 540 + sc * (bx - 450) + hx, 790 + sc * (by - 130 - 550) + hy
    t0 = T_DAUGH + 0.9
    if T > t0 and live:
        k = e_out(prog(T, t0, t0 + 0.35)); s = lerp(1.7, 1.0, k); sz = 130 * s
        a = 1.0 if T < T_PHOTO - 0.1 else cl(1 - (T - (T_PHOTO - 0.1)) * 8)
        c.drawRect(skia.Rect(fxs - sz, fys - sz, fxs + sz, fys + sz), paint("#ffd234", a * (0.75 + 0.25 * math.sin(T * 8)), 5))
        c.drawLine(fxs, fys - sz, fxs, fys - sz + 16, paint("#ffd234", a, 5)); c.drawLine(fxs, fys + sz, fxs, fys + sz - 16, paint("#ffd234", a, 5))
    # chrome
    vgrad(c, 0, 0, W, 190, "#000000", "#000000", 0.55, 0.0)
    phone_chrome_status(c, T)
    c.drawCircle(540, 148, 8, paint("#ffd234"))
    rrect_(c, 480, 1330, 600, 1384, 27, "#000000", 0.5); ctext(c, "1×", 540, 1370, fnt(POP, 34), "#ffd234")
    rect(c, 0, 1450, W, H, "#000000")
    for i, (s_, col) in enumerate((("VIDEO", "#bbbbbb"), ("PHOTO", "#ffd234"), ("PORTRAIT", "#bbbbbb"))):
        ctext(c, s_, 250 + i * 290, 1625, fnt(POP, 30), col)
    pressed = T_PHOTO - 0.02 < T < T_PHOTO + 0.16
    shutter_button(c, T, pressed)
    rrect_(c, 120, 1690, 220, 1790, 18, "#222222"); rrect_(c, 120, 1690, 220, 1790, 18, "#555555", 1.0, 3)
    if T >= T_PHOTO + 0.08:
        c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect(120, 1690, 220, 1790), 18, 18), skia.ClipOp.kIntersect, True)
        c.translate(170, 1740); c.scale(0.113, 0.113); c.translate(-450, -700); photo_content(c, 2026, T, live=True); c.restore()
    c.drawCircle(910, 1740, 46, paint("#222222")); c.drawArc(skia.Rect(890, 1720, 930, 1760), 30, 250, False, paint("#cccccc", 1.0, 5))
    # shutter flash
    dt = T - T_PHOTO
    if -0.02 <= dt < 0.14: c.drawRect(FULL, paint("#ffffff", 0.95 * (1 - max(dt, 0) / 0.14)))
    if 0.14 <= dt < 0.26: c.drawRect(FULL, paint("#000000", 0.8 * (1 - (dt - 0.14) / 0.12)))


def ann_F(c, T):
    era = 2026
    bc = centre(era, "baby"); ec = centre(era, "extra")
    num_tag(c, T, T_SHAD2 - 0.05, bc[0] + 6, bc[1] - 52, 1, col=RED, fg="#ffffff", sc=1.25)
    red_ring(c, T, T_SHAD2 + 0.55, ec[0], ec[1], 215, 135, a=0.9 * (1 - 0.55 * prog(T, T_HOLD, T_HAND)))
    num_tag(c, T, T_SHAD2 + 0.5, ec[0] - 10, ec[1] - 140, 2, col=RED, fg="#ffffff", sc=1.4)
    hs = baby_hand_shadow(era, prog(T, T_SECOND + 0.15, T_SECOND + 1.0))
    if T > CONTACT - 0.1:
        pu = pulse(T, CONTACT, 0.7)
        glow(c, hs[0], hs[1], 150 + 90 * pu, RED, 0.5 * pu + 0.12)
        red_ring(c, T, CONTACT, hs[0] - 6, hs[1], 70, 46, lw=8)


def shot_F(c, T):
    """the captured photo in the gallery; the second shadow develops; it reaches for her hand"""
    c.drawRect(FULL, paint("#050507"))
    k_in = e_io(prog(T, T_SHAD2 - 0.6, T_SHAD2 + 0.3)); k2 = e_io(prog(T, T_HOLD, CONTACT + 0.3))
    ctr = (lerp(lerp(450, 590, k_in), 586, k2), lerp(lerp(550, 810, k_in), 840, k2))
    sc = lerp(lerp(1.2, 1.8, k_in), 1.95, k2)
    hx = 1.6 * math.sin(T * 1.9) * k_in; hy = 1.2 * math.sin(T * 1.4 + 1) * k_in
    c.save(); c.translate(540 + hx, 790 + hy); c.scale(sc, sc); c.translate(-ctr[0], -ctr[1])
    c.save(); c.clipRect(skia.Rect(0, 0, PW, PH), skia.ClipOp.kIntersect, True)
    ea = e_out(prog(T, T_TWO - 0.1, T_SHAD2 + 0.75))
    raise_ = e_io(prog(T, T_SECOND + 0.15, T_SECOND + 1.0)); reach = prog(T, T_HOLD - 0.05, CONTACT + 0.02)
    look = e_io(prog(T, T_SECOND + 0.1, T_SECOND + 0.8))
    photo_content(c, 2026, T, extra_a=ea, baby_raise=raise_, reach=reach, look=look)
    ann_F(c, T)
    c.restore(); c.restore()
    # gallery chrome fades while we push in
    ch = 1 - prog(T, T_SHAD2 - 0.5, T_SHAD2 - 0.1)
    if ch > 0:
        vgrad(c, 0, 0, W, 220, "#000000", "#000000", 0.7 * ch, 0.0)
        phone_chrome_status(c, T, ch)
        ctext(c, "Today", 540, 150, fnt(POP, 38), "#ffffff", ch); ctext(c, "9:43 AM", 540, 190, fnt(POP, 26), "#bbbbbb", ch)
        c.drawLine(88, 150, 60, 150, paint("#ffffff", ch, 5)); c.drawLine(60, 150, 76, 134, paint("#ffffff", ch, 5)); c.drawLine(60, 150, 76, 166, paint("#ffffff", ch, 5))
        rect(c, 0, 1640, W, H, "#000000", ch * 0.9)
        for i, x in enumerate((170, 400, 680, 910)): c.drawCircle(x, 1760, 26, paint("#ffffff", ch * 0.8, 4))
    # a dark wash creeps in with the contact
    vignette(c, 0.30 + 0.35 * prog(T, T_HOLD, CONTACT))


# ------------------------------------------------------------------ SHOT G: her face
def shot_G(c, T):
    t = T - CUT_G
    vgrad(c, 0, 0, W, H, "#8bb85a", "#2b4a1c")
    for i in range(16):                                                                   # soft lawn bokeh
        x = hsh(i, 3) * 1200 - 60 + 14 * math.sin(T * 0.5 + i); y = 120 + hsh(i, 4) * 1500
        glow(c, x, y, 70 + 70 * hsh(i, 5), "#f4ffcf", 0.16, add=False)
    zoom = 1.0 + 0.045 * t
    c.save(); c.translate(540, 780); c.scale(zoom, zoom); c.translate(-540, -780)
    # bonnet + head
    oval(c, 540, 690, 362, 390, fill="#f6dfa0", line=None)                                 # bonnet back
    oval(c, 540, 810, 292, 300, fill="#f4c7a6", line=None)                                 # face
    glow(c, 470, 720, 330, "#fff1dc", 0.25, add=False)
    for i in range(17):                                                                     # frilled bonnet edge round the face
        ang = math.radians(184 + i * (172 / 16.0)); fx_, fy_ = 540 + 300 * math.cos(ang), 810 + 312 * math.sin(ang)
        circ(c, fx_, fy_, 40, fill="#fff7e0", line="#e6cf94", lw=4)
    c.drawLine(262, 905, 410, 1095, paint("#f2a3b6", 1.0, 16)); c.drawLine(818, 905, 670, 1095, paint("#f2a3b6", 1.0, 16))
    oval(c, 496, 1118, 54, 34, fill="#f2a3b6", line=None); oval(c, 584, 1118, 54, 34, fill="#f2a3b6", line=None); circ(c, 540, 1118, 22, fill="#e58aa0", line=None)
    look = e_io(prog(T, CUT_G + 0.1, CUT_G + 0.9))
    for sgn in (-1, 1):
        ex, ey = 540 + sgn * 112, 790
        oval(c, ex, ey, 54, 62, fill="#201713", line=None)
        circ(c, ex - 14 + 9 * look, ey - 22 - 8 * look, 15, fill="#ffffff", line=None, alpha=0.95); circ(c, ex + 17, ey + 20, 7, fill="#ffffff", line=None, alpha=0.7)
        oval(c, ex + sgn * 6, ey - 76, 46, 9, fill="#c9a57a", line=None, alpha=0.55)
        oval(c, ex + sgn * 18, ey + 120, 62, 40, fill="#f08e86", line=None, alpha=0.45)
    oval(c, 540, 888, 15, 10, fill="#e4a58a", line=None)
    c.drawArc(skia.Rect(440, 880, 640, 1010), 18, 144, False, paint("#8f4c3d", 1.0, 11))      # the smile
    # tiny hand raised, fingers curled round nothing
    hx = lerp(0, 8, math.sin(T * 1.3)) + 0
    c.save(); c.translate(860 + hx, 1180); c.rotate(-18)
    line(c, 40, 260, -10, 80, 70, "#f8efe0"); oval(c, -12, 40, 52, 46, fill="#f4c7a6", line=None)
    for j in range(4): circ(c, -42 + j * 24, 6 - abs(j - 1.5) * 4, 17, fill="#f4c7a6", line=None)
    c.restore()
    c.restore()
    # the shadow arrives
    ks = e_io(prog(T, T_AIR - 0.55, T_AIR + 0.55))
    if ks > 0:
        x = lerp(1500, -700, ks)
        p = skia.Paint(); p.setShader(skia.GradientShader.MakeLinear([(x - 900, 0), (x + 900, 0)], [skia.ColorSetARGB(0, 0, 0, 0), skia.ColorSetARGB(220, 4, 6, 3), skia.ColorSetARGB(220, 4, 6, 3), skia.ColorSetARGB(0, 0, 0, 0)], [0, 0.34, 0.66, 1]))
        c.save(); c.translate(540, 960); c.rotate(14); c.translate(-540, -960); c.drawRect(skia.Rect(-900, -900, 2100, 2800), p); c.restore()
    vignette(c, 0.45)


# ------------------------------------------------------------------ overlays + captions
_CH = None


def caps(c, T):
    global _CH
    if _CH is None: _CH = STATE["chunks"]
    t = eng.CAPT if eng.CAPT is not None else T
    vgrad(c, 0, 1290, W, H, "#000000", "#000000", 0.0, 0.7)
    f = eng.font(84)
    for i, ch in enumerate(_CH):
        t0 = ch[0][1]; t1 = _CH[i + 1][0][1] if i + 1 < len(_CH) else ch[-1][2] + 0.3
        t1 = min(t1, ch[-1][2] + 0.45)
        if not (t0 - 0.02 <= t < t1 - 0.02): continue
        texts = [w[0].upper() for w in ch]; sp_ = f.measureText(" ") + 10; ws = [f.measureText(x) for x in texts]
        tot = sum(ws) + sp_ * (len(ws) - 1); kin = max(e_back(prog(t, t0 - 0.02, t0 + 0.16), 1.2), 0.0)
        c.save(); c.translate(W / 2, 1450); c.scale(0.92 + 0.08 * kin, 0.92 + 0.08 * kin)
        xx = -tot / 2
        for j, (w, wd) in enumerate(zip(ch, ws)):
            nxt = ch[j + 1][1] if j + 1 < len(ch) else t1
            active = w[1] - 0.02 <= t < nxt
            sc = 1.0 + (0.09 * math.sin(math.pi * prog(t, w[1], w[1] + 0.16)) if active else 0)
            c.save(); c.translate(xx + wd / 2, 0); c.scale(sc, sc)
            c.drawString(texts[j], -wd / 2, 84 * 0.36, f, paint("#000000", 1.0, 13))
            c.drawString(texts[j], -wd / 2, 84 * 0.36, f, paint("#ff3b3b" if active else "#f4f4fb"))
            c.restore(); xx += wd + sp_
        c.restore()


def overlays(c, T):
    for tc in (CUT_B, CUT_D, CUT_E, CUT_G):
        dt = T - tc
        if 0.0 <= dt < 0.08: c.drawRect(FULL, paint("#000000", 1.0 - dt / 0.08))
    if T < 0.25: c.drawRect(FULL, paint("#000000", 1.0 - T / 0.25))
    if T >= TOTAL - 0.02: c.drawRect(FULL, paint("#000000", 1.0))
    elif T > TOTAL - 0.9: c.drawRect(FULL, paint("#000000", prog(T, TOTAL - 0.9, TOTAL - 0.1)))
    caps(c, T)


def frame(c, T):
    T = max(0.0, min(T, TOTAL - 0.001))
    c.drawRect(FULL, paint("#000000"))
    if T < CUT_B: shot_A(c, T)
    elif T < CUT_C: shot_B(c, T)
    elif T < CUT_D: shot_C(c, T)
    elif T < CUT_E: shot_D(c, T)
    elif T < T_PHOTO + 0.28: shot_E(c, T)
    elif T < CUT_G: shot_F(c, T)
    else: shot_G(c, T)
    overlays(c, T)


# ------------------------------------------------------------------ sound design
def _shutter():
    n = int(sfx.SR * 0.16); t = np.arange(n) / sfx.SR; rs = np.random.RandomState(3)
    s = np.zeros(n, np.float32)
    for off, a in ((0.0, 1.0), (0.07, 0.7)):
        i0 = int(off * sfx.SR); m = n - i0; s[i0:] += (rs.standard_normal(m) * np.exp(-np.arange(m) / (sfx.SR * 0.012)) * a).astype(np.float32)
    return (s * 0.55 + np.sin(2 * np.pi * 1900 * t) * np.exp(-t / 0.01) * 0.3).astype(np.float32)


sfx.LIB["shutter"] = _shutter; sfx.GAIN["shutter"] = 0.7

CUES = [("riser_s", T_COUNT + 0.2), ("tap", T_THREE - 0.05), ("tap", T_THREE + 0.28), ("tap", T_PEOPLE),
        ("tap", T_COUNT + 0.45), ("tap", T_COUNT + 0.78), ("tap", T_COUNT + 1.1),
        ("thud_lo", T_FOUR), ("sting", T_FOUR + 0.02),
        ("whoosh", CUT_B - 0.1), ("creak", T_WENT - 0.2), ("thud", T_WENT + 0.9), ("whoosh", T_BOXW - 0.5),
        ("thud", CUT_C), ("tap", T_FAR - 0.05), ("thud_lo", T_FAR + 0.45), ("whoosh", CUT_C2 - 0.05), ("thud", CUT_C2 + 0.3), ("tap", T_CLOSER), ("thud_lo", T_CLOSER + 0.3),
        ("tap", T_GRANDMA), ("thud", T_GRANDMA + 0.0), ("thud", T_GEN - 0.1), ("thud", T_STEP - 0.25), ("riser", T_WALK - 0.3),
        ("thud_lo", T_YEARS + 0.1), ("sting", T_YEARS + 0.12),
        ("beep", T_DAUGH + 0.9), ("shutter", T_PHOTO), ("click", T_PHOTO + 0.4),
        ("riser", T_TWO - 0.5), ("thud_lo", T_SHAD2 + 0.5), ("tap", T_SHAD2 - 0.05), ("tap", T_SHAD2 + 0.5),
        ("thud_lo", CONTACT), ("sting", CONTACT + 0.02), ("thud_lo", CONTACT + 0.04), ("riser_s", T_SMILE - 0.2)]
_t = T_TWO + 0.2
while _t < CONTACT:
    _bpm = lerp(70, 112, prog(_t, T_TWO, CONTACT)); CUES.append(("heart", _t)); _t += 60.0 / _bpm
for i in range(5): CUES.append(("tap", CUT_G + 0.3 + i * 0.55))


def MUSIC(mix, total, add):
    sfx.music_horror(mix, total, add, stop=T_AIR - 0.05, stop_fade=0.7, start=T_FOUR + 0.7)


def VOICE_FX(v):
    return sfx.reverb(v, wet=0.18, rt=1.1)


RENDER = dict(nsub=3, shutter=0.5, crf=21)

MASTER = dict(pre="acompressor=threshold=0.25:ratio=2:attack=20:release=250:makeup=1", I=-16.0, TP=-1.5)
