"""Do not come downstairs: a text-message horror short. Phone chat (messages type out as the narrator reads them), voice badges for the thing downstairs,
then a cut to the bedroom door: the lever turns, two shadows break the light under it. Everything is anchored on words.json.
frame(c, t) draws one frame and returns the post-fx dict."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
from horror import *            # noqa
import horror

WD = Words(os.path.join(HERE, "words.json")); at = WD.at
WORDS = WD.w
CHUNKS = chunks_of(WORDS)
TOTAL = 33.6
INTER = "/usr/share/fonts/opentype/inter/Inter-Medium.otf"
INTERB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
_n = Words._n


def find(phrase, nth=0):
    toks = [_n(x) for x in phrase.split()]; k = 0
    for i in range(len(WORDS) - len(toks) + 1):
        if [_n(w[0]) for w in WORDS[i:i + len(toks)]] == toks:
            if k == nth: return i
            k += 1
    raise KeyError(phrase)


def items_of(phrase, nth=0):
    i = find(phrase, nth); n = len(phrase.split())
    return [(w[0], w[1]) for w in WORDS[i:i + n]]


# ---- anchors
T_S2 = at("midnight") - 0.12                    # chat resets: the earlier text
T_CALLED, T_KIT_END = at("called"), at("kitchen", end=True)
T_HONEY, T_HOME_END = at("honey"), at("home", end=True)
T_BUZZ = at("buzzed")
T_M2 = at("do", 1) - 0.10
T_SWEET, T_AWAKE_END = at("sweetheart"), at("awake", end=True)
T_TYPED, T_WROTE = at("typed"), at("wrote")
T_M3 = at("don't") - 0.10
T_DOOR = at("doorknob") - 0.25
T_KNOB, T_SOFT = at("doorknob") + 0.05, at("softly")
T_WHO, T_TEXTING = at("sweetie"), at("texting")
T_BLACK = at("texting", end=True) + 0.30
T_KNOB2 = T_WHO + 0.2
SHADOW_T = T_SOFT - 0.15

# ---------------------------------------------------------------- chat
BUB_SIZE, BUB_LH, PADX, PADY, MAXW = 50, 68, 36, 28, 740


def wrap(items, size, maxw):
    f = font(INTER, size); sp = f.measureText(" "); lines = [[]]; x = 0.0
    for w, tw in items:
        wd = f.measureText(w)
        if x + wd > maxw and lines[-1]: lines.append([]); x = 0.0
        lines[-1].append((w, tw, x, wd)); x += wd + sp
    return lines


class Msg:
    def __init__(s, side, items, t0, hl=()):
        s.side, s.items, s.t0, s.hl = side, items, t0, set(hl)
        s.lines = wrap(items, BUB_SIZE, MAXW)
        s.w = max(l[-1][2] + l[-1][3] for l in s.lines) + 2 * PADX
        s.h = len(s.lines) * BUB_LH + 2 * PADY - 8

    def draw(s, c, t, y):
        if t < s.t0: return
        k = e_back(prog(t, s.t0, s.t0 + 0.2), 1.6)
        x0 = 100.0 if s.side == "L" else 980.0 - s.w
        px = x0 if s.side == "L" else x0 + s.w
        c.save(); c.translate(px, y + s.h); c.scale(k, k); c.translate(-px, -(y + s.h))
        col = (58, 58, 64) if s.side == "L" else (10, 132, 255)
        c.drawRoundRect(skia.Rect.MakeLTRB(x0, y, x0 + s.w, y + s.h), 44, 44, paint(col, 1.0))
        for li, ln in enumerate(s.lines):
            for (w, tw, lx, wd) in ln:
                a = prog(t, tw - 0.03, tw + 0.07)
                if a <= 0: continue
                red = _n(w) in s.hl and s.side == "L"
                f = font(INTERB if red else INTER, BUB_SIZE)
                c.drawString(w, x0 + PADX + lx, y + PADY + (li + 1) * BUB_LH - 22, f, paint((255, 96, 96) if red else (255, 255, 255), a))
        c.restore()


def stamp_row(c, t, t0, y, s):
    a = prog(t, t0, t0 + 0.2)
    if a > 0: c.drawString(s, 540 - font(INTER, 28).measureText(s) / 2, y, font(INTER, 28), paint((140, 140, 150), a))


def dots(c, t, t0, t1, y):
    if not (t0 <= t < t1): return
    k = e_back(prog(t, t0, t0 + 0.18), 1.6) * (1 - prog(t, t1 - 0.05, t1))
    c.save(); c.translate(100, y + 40); c.scale(k, k); c.translate(-100, -(y + 40))
    c.drawRoundRect(skia.Rect.MakeLTRB(100, y, 290, y + 80), 40, 40, paint((58, 58, 64)))
    for i in range(3):
        ph = (t * 3.2 - i * 0.28) % 1.0; yy = y + 40 - 11 * max(0.0, math.sin(ph * math.pi * 2)) if ph < 0.5 else y + 40
        c.drawCircle(150 + i * 46, yy, 12, paint((190, 190, 200), 0.9))
    c.restore()


def badge(c, t, t0, t1, sub, y=1300, label="MOM?"):
    if not (t0 - 0.05 <= t < t1 + 0.2): return
    a = min(1.0, (t - t0 + 0.05) / 0.12) * (1 - prog(t, t1, t1 + 0.2))
    k = e_back(prog(t, t0 - 0.05, t0 + 0.22), 1.5)
    c.save(); c.translate(540, y); c.scale(0.9 + 0.1 * k, 0.9 + 0.1 * k)
    glow(c, 0, 0, 520, (255, 40, 40), 0.22 * a)
    c.drawRoundRect(skia.Rect.MakeLTRB(-390, -88, 390, 88), 88, 88, paint((92, 14, 20), 0.94 * a))
    c.drawRoundRect(skia.Rect.MakeLTRB(-390, -88, 390, 88), 88, 88, paint((255, 80, 80), 0.9 * a, stroke=5))
    sp = skia.Path(); sp.moveTo(-336, -16); sp.lineTo(-312, -16); sp.lineTo(-284, -42); sp.lineTo(-284, 42); sp.lineTo(-312, 16); sp.lineTo(-336, 16); sp.close()
    c.drawPath(sp, paint((255, 255, 255), a))
    for i, r in enumerate((26, 48)):
        c.drawArc(skia.Rect.MakeLTRB(-284 - r, -r, -284 + r, r), -48, 96, False, paint((255, 255, 255), a * (0.9 - 0.25 * i), stroke=7))
    c.drawString(label, -230, 4, font(INTERB, 60), paint((255, 255, 255), a))
    c.drawString(sub, -228, 46, font(INTER, 30), paint((255, 170, 170), a))
    for i in range(10):
        h = 14 + 62 * abs(math.sin(t * 17 + i * 1.7)) * (0.45 + 0.55 * abs(math.sin(t * 6.3 + i * 0.9)))
        c.drawRoundRect(skia.Rect.MakeLTRB(70 + i * 30, -h / 2, 70 + i * 30 + 16, h / 2), 8, 8, paint((255, 120, 120), a))
    c.restore()


# messages
_i = items_of("do not come downstairs", 0); M1 = Msg("L", [("Do", _i[0][1])] + _i[1:], at("do", 0) - 0.10)
M0 = Msg("L", [(w, T_S2 + 0.12) for w in "Running late. Go to bed, love you.".split()], T_S2 + 0.12)
M2 = Msg("L", items_of("Do not come downstairs I'm still at the office Whatever is in our house sounds like me", 0), T_M2, hl=("office", "me"))
ME = Msg("R", items_of("what do I do", 0), at("what") - 0.10)
M3 = Msg("L", items_of("Don't answer it It can hear you", 0), T_M3, hl=("answer", "hear"))
Y1 = 360
Y_TS0 = 372; Y_M0 = 400; Y_TS2 = Y_M0 + M0.h + 56; Y_M2 = Y_TS2 + 26
Y_ME = Y_M2 + M2.h + 30; Y_M3 = Y_ME + ME.h + 30


def phone(c, t, shake):
    sx, sy = shake
    c.save(); c.translate(sx, sy)
    glow(c, 540, 900, 980, (60, 110, 255), 0.11)
    c.drawRoundRect(skia.Rect.MakeLTRB(40, 90, 1040, 1790), 96, 96, paint((22, 22, 28)))
    c.drawRoundRect(skia.Rect.MakeLTRB(62, 112, 1018, 1768), 76, 76, paint((10, 10, 13)))
    c.save(); c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(62, 112, 1018, 1768), 76, 76), doAntiAlias=True)
    c.drawRect(skia.Rect.MakeLTRB(62, 112, 1018, 330), paint((24, 24, 29)))
    c.drawString("12:03", 130, 178, font(INTERB, 34), paint((235, 235, 240)))
    c.drawRoundRect(skia.Rect.MakeLTRB(900, 150, 962, 178), 8, 8, paint((235, 235, 240), 0.9, stroke=3))
    c.drawRect(skia.Rect.MakeLTRB(906, 156, 924, 172), paint((235, 235, 240)))
    pth = skia.Path(); pth.moveTo(128, 262); pth.lineTo(100, 236); pth.lineTo(128, 210)
    c.drawPath(pth, paint((10, 132, 255), 1.0, stroke=8))
    c.drawCircle(540, 232, 46, paint((92, 92, 100))); c.drawString("M", 540 - font(INTERB, 46).measureText("M") / 2, 248, font(INTERB, 46), paint((235, 235, 240)))
    c.drawString("Mom", 540 - font(INTERB, 30).measureText("Mom") / 2, 310, font(INTERB, 30), paint((235, 235, 240)))
    c.drawRect(skia.Rect.MakeLTRB(62, 330, 1018, 332), paint((40, 40, 46)))
    # input bar
    c.drawRoundRect(skia.Rect.MakeLTRB(110, 1640, 970, 1724), 42, 42, paint((28, 28, 33)))
    c.drawString("iMessage", 150, 1694, font(INTER, 34), paint((98, 98, 108)))
    return c


def phone_end(c): c.restore(); c.restore()


def scene_chat(c, t):
    if t < T_S2:
        stamp_row(c, t, 0.2, 360, "Today 11:58 PM")
        M1.draw(c, t, 400)
        badge(c, t, T_CALLED, T_KIT_END, "from the kitchen", 1250)
    else:
        stamp_row(c, t, T_S2 + 0.1, Y_TS0 + 0, "Today 11:41 PM")
        M0.draw(c, t, Y_M0)
        stamp_row(c, t, T_M2, Y_TS2, "Today 12:03 AM")
        badge(c, t, T_HONEY - 0.05, T_HOME_END + 0.1, "at the front door", 1290)
        dots(c, t, T_BUZZ + 0.15, T_M2 + 0.05, Y_TS2 + 6)
        M2.draw(c, t, Y_M2)
        ME.draw(c, t, Y_ME)
        dots(c, t, T_WROTE, T_M3 + 0.05, Y_M3)
        M3.draw(c, t, Y_M3)
        badge(c, t, T_SWEET - 0.05, T_AWAKE_END + 0.1, "from the kitchen", 1380)


# ---------------------------------------------------------------- the door
def flick(t):
    if T_WHO + 1.0 <= t < T_WHO + 1.55: return 1.0 if (int(t * FPS) % 4) in (0, 1) else 0.15
    return 1.0


def door(c, t):
    c.drawRect(skia.Rect(0, 0, W, H), paint((5, 5, 8)))
    vgrad(c, 0, 0, W, 1500, (13, 12, 16), (8, 8, 10))
    DX0, DX1, DY0, DY1 = 230, 850, 250, 1500
    fl = flick(t)
    c.drawRect(skia.Rect.MakeLTRB(DX0 - 26, DY0 - 26, DX1 + 26, DY1), paint((30, 27, 26)))
    c.drawRect(skia.Rect.MakeLTRB(DX0, DY0, DX1, DY1), paint((24, 20, 18)))
    for (a, b, cc, d) in ((DX0 + 55, DY0 + 60, DX1 - 55, DY0 + 480), (DX0 + 55, DY0 + 560, DX1 - 55, DY0 + 1020), (DX0 + 55, DY0 + 1090, DX1 - 55, DY1 - 40)):
        c.drawRect(skia.Rect.MakeLTRB(a, b, cc, d), paint((16, 13, 12)))
        c.drawRect(skia.Rect.MakeLTRB(a, b, cc, d), paint((40, 35, 32), 1.0, stroke=4))
    glow(c, 540, 1500, 700, (255, 214, 150), 0.10 * fl)                             # light leaking round the door
    for xx in (DX0 - 1, DX1 + 1): c.drawRect(skia.Rect.MakeLTRB(xx - 2, DY0, xx + 2, DY1), paint((255, 220, 160), 0.16 * fl))
    # floor + light spill
    vgrad(c, 0, DY1, W, H, (9, 8, 9), (4, 4, 5))
    pth = skia.Path(); pth.moveTo(DX0, DY1); pth.lineTo(DX1, DY1); pth.lineTo(DX1 + 150, 1860); pth.lineTo(DX0 - 150, 1860); pth.close()
    sh = skia.GradientShader.MakeLinear([(0, DY1), (0, 1860)], [ci(255, 224, 170, 0.42 * fl), ci(255, 224, 170, 0.0)])
    c.drawPath(pth, paint(shader=sh))
    c.drawRect(skia.Rect.MakeLTRB(DX0 - 6, DY1 - 1, DX1 + 6, DY1 + 13), paint((255, 238, 200), 0.95 * fl))
    glow(c, 540, DY1 + 6, 560, (255, 214, 150), 0.30 * fl)
    # two shadows break the strip
    a = prog(t, SHADOW_T, SHADOW_T + 0.5)
    if a > 0:
        for k, base in enumerate((452, 590)):
            x = base + 5 * math.sin(t * (0.9 + 0.2 * k) + k) + (10 * math.sin(t * 40) * decay(t, T_WHO, 6.0))
            c.drawRoundRect(skia.Rect.MakeLTRB(x - 36, DY1 - 3, x + 36, DY1 + 16), 6, 6, paint((3, 3, 5), 0.98 * a))
            sh2 = skia.GradientShader.MakeLinear([(0, DY1), (0, 1700)], [ci(2, 2, 3, 0.85 * a), ci(2, 2, 3, 0.0)])
            c.save(); c.translate(x, 0); c.drawOval(skia.Rect.MakeLTRB(-30, DY1 + 6, 30, 1700), paint(shader=sh2)); c.restore()
    # the lever
    kx, ky = 760, 900
    ang = 0.0
    if t >= T_KNOB: ang = 31 * smooth(prog(t, T_KNOB, T_KNOB + 0.16)) * (1 - smooth(prog(t, T_KNOB + 0.85, T_KNOB + 1.3)))
    if T_KNOB + 0.2 < t < T_KNOB + 0.85: ang += 2.2 * math.sin(t * 70)
    if t >= T_KNOB2: ang = max(ang, 38 * smooth(prog(t, T_KNOB2, T_KNOB2 + 1.1)))
    c.save(); c.translate(kx, ky)
    c.drawCircle(0, 0, 50, paint((70, 58, 36), 0.95)); c.drawCircle(0, 0, 50, paint((130, 108, 64), 0.8, stroke=4))
    c.rotate(ang)
    c.drawRoundRect(skia.Rect.MakeLTRB(-150, -15, 22, 15), 15, 15, paint((140, 116, 66)))
    c.drawLine(-140, -7, 8, -7, paint((220, 190, 120), 0.85, stroke=3))
    c.restore()
    # the phone glow from the bed (dies on the last word)
    ph = (1.0 - prog(t, T_TEXTING - 0.1, T_TEXTING + 0.12)) * (0.8 + 0.2 * math.sin(t * 9))
    glow(c, 540, 1960, 820, (70, 110, 255), 0.30 * ph)


def frame(c, t):
    fx = {"bloom": 1.0}
    c.save()
    c.translate(W / 2, H / 2)
    if t < T_DOOR:
        z = 1.0 + 0.035 * prog(t, 0, T_DOOR) + 0.02 * decay(t, T_S2, 6.0)
        c.scale(z, z); c.rotate(0.25 * math.sin(t * 0.7))
    else:
        z = 1.0 + 0.07 * prog(t, T_DOOR, T_BLACK) + 0.05 * decay(t, T_KNOB, 5.0)
        c.scale(z, z); c.rotate(0.35 * math.sin(t * 0.8))
    c.translate(-W / 2, -H / 2)
    if t < T_DOOR:
        c.drawRect(skia.Rect(0, 0, W, H), paint((3, 4, 8)))
        buzz_ = decay(t, T_BUZZ, 5.0) if t >= T_BUZZ else 0.0
        shake = (16 * math.sin(t * 130) * buzz_ + 3.0 * math.sin(t * 1.7), 14 * math.cos(t * 111) * buzz_ + 3.0 * math.sin(t * 1.3))
        phone(c, t, shake); scene_chat(c, t); phone_end(c)
    else:
        door(c, t)
    c.restore()
    # ---- slams
    slam(c, t, 0.04, at("do", 0) + 0.12, "DO NOT COME\nDOWNSTAIRS", W / 2, 840, 150, (255, 60, 60), 16, glowb=22)
    slam(c, t, T_WHO + 0.9, T_BLACK, "WHO ARE YOU\nTEXTING?", W / 2, 600, 150, (255, 60, 60), 16, glowb=26)
    captions(c, t, CHUNKS, y=1560)
    # ---- post fx
    kick = decay(t, T_BUZZ, 9.0) + decay(t, T_M2, 10.0) + decay(t, T_M3, 10.0) + decay(t, T_KNOB, 9.0) + decay(t, T_S2, 8.0)
    fx["ab"] = 3.0 * kick + 14 * decay(t, T_WHO + 0.9, 7.0)
    fx["flash"] = 0.30 * decay(t, T_M2, 14.0) + 0.45 * decay(t, T_WHO + 0.9, 12.0)
    fx["fade"] = 1.0 - prog(t, T_BLACK, T_BLACK + 0.05) if t >= T_BLACK else 1.0
    if t < 0.3: fx["fade"] = min(1.0, t / 0.2)
    return fx


SHEET = [0.3, 1.7, 4.3, T_S2 + 0.6, T_HONEY + 0.6, T_BUZZ + 0.7, T_M2 + 3.2, T_SWEET + 1.0, T_M3 + 2.0, T_DOOR + 0.5, T_SOFT + 1.2, T_WHO + 1.6]
