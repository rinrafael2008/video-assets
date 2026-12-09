"""Two-way: a night-vision baby-monitor feed. A crib seen from the shelf camera, a slowly turning mobile, a closet taped shut that is not, and a sleeping baby whose eyes open.
The monitor's own UI (sound meter, REC, clock) carries the voice moments. Everything is anchored on words.json.
frame(c, t) draws one frame and returns the post-fx dict."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
from horror import *            # noqa
import horror

WD = Words(os.path.join(HERE, "words.json")); at = WD.at
WORDS = WD.w
CHUNKS = chunks_of(WORDS)
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"

# ---- anchors
T_V1, T_V1E = at("daddy", 0), at("scared", end=True)
T_FOUR = at("four")
T_GRAB = at("grabbed")
T_ASLEEP, T_STILL = at("asleep"), at("still")
T_CLOSET, T_OPEN, T_TAPED = at("closet"), at("open"), at("taped")
T_CRACK, T_CLOSER = at("crackled"), at("closer")
T_V2, T_TELL, T_V2E = at("daddy", 1), at("tell"), at("sleep", end=True)
T_EYES, T_TURN, T_CAM = at("opened"), at("turned"), at("camera")
T_V3, T_V3E = at("daddy", 2), at("daddy", 2, end=True)
T_BLACK = T_V3E + 0.30
TOTAL = T_BLACK + 1.0
VOICES = ((T_V1 - 0.05, T_V1E + 0.1), (T_V2 - 0.05, T_V2E + 0.1), (T_V3 - 0.05, T_V3E + 0.1))
BURSTS = ((T_V1 - 0.08, T_V1 + 0.35), (T_CRACK - 0.05, T_CRACK + 0.45), (T_V2 - 0.08, T_V2 + 0.4), (T_V3 - 0.08, T_V3 + 0.4))


def nv(L, k=1.0): return (L * 0.30 * k, L * k, L * 0.36 * k)


def rect(c, x0, y0, x1, y1, rgb, a=1.0, **kw): c.drawRect(skia.Rect.MakeLTRB(x0, y0, x1, y1), paint(rgb, a, **kw))
def line(c, x0, y0, x1, y1, rgb, w, a=1.0): c.drawLine(x0, y0, x1, y1, paint(rgb, a, stroke=w))


def star(c, x, y, r, rgb, a=1.0):
    p = skia.Path()
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42; an = -math.pi / 2 + i * math.pi / 5
        (p.moveTo if i == 0 else p.lineTo)(x + rr * math.cos(an), y + rr * math.sin(an))
    p.close(); c.drawPath(p, paint(rgb, a))


def shape(c, kind, x, y, r, rgb, a=1.0):
    if kind == 0: star(c, x, y, r, rgb, a)
    elif kind == 1:
        for dx, dy, rr in ((-0.5, 0.15, 0.55), (0.1, -0.15, 0.7), (0.6, 0.18, 0.5)): c.drawCircle(x + dx * r, y + dy * r, rr * r, paint(rgb, a))
    elif kind == 2:
        p = skia.Path(); p.moveTo(x, y - r); p.lineTo(x + r * 0.7, y); p.lineTo(x, y + r); p.lineTo(x - r * 0.7, y); p.close(); c.drawPath(p, paint(rgb, a))
    else: c.drawCircle(x, y, r * 0.8, paint(rgb, a))


# ---------------------------------------------------------------- room
def room(c, t):
    vgrad(c, 0, 0, W, 820, nv(66), nv(44))
    for x in range(0, W, 90): rect(c, x, 0, x + 3, 820, nv(80), 0.10)
    vgrad(c, 0, 820, W, H, nv(40), nv(22))
    for k in range(12): line(c, 0, 820 + k * k * 4.2 + 36, W, 820 + k * k * 4.2 + 36, nv(30), 3, 0.5)
    rect(c, 0, 814, W, 830, nv(20), 0.9)
    c.drawOval(skia.Rect.MakeLTRB(100, 1240, 980, 1780), paint(nv(54), 0.6))            # rug
    glow(c, 540, 1000, 980, nv(255), 0.10)                                               # IR illuminator hot spot


CX0, CX1, SEAM, CY0, CY1 = 740, 1040, 890, 300, 820
TAPE_Y = (520, 690)


def closet(c, t):
    gap = 0.0
    if t >= T_OPEN: gap = 16 * e_out(prog(t, T_OPEN, T_OPEN + 0.7)) + 22 * e_io(prog(t, T_CLOSER, T_CLOSER + 1.6))
    rect(c, CX0 - 14, CY0 - 14, CX1 + 14, CY1, nv(30))
    rect(c, CX0, CY0, SEAM, CY1, nv(74)); rect(c, SEAM, CY0, CX1, CY1, nv(68))
    for (a, b, cc, d) in ((CX0 + 22, CY0 + 26, SEAM - 24, CY0 + 200), (CX0 + 22, CY0 + 226, SEAM - 24, CY1 - 26), (SEAM + 24, CY0 + 26, CX1 - 22, CY0 + 200), (SEAM + 24, CY0 + 226, CX1 - 22, CY1 - 26)):
        rect(c, a, b, cc, d, nv(50)); rect(c, a, b, cc, d, nv(116), 1.0, stroke=4)
    if gap > 0.5:
        rect(c, SEAM - gap / 2, CY0, SEAM + gap / 2, CY1, (1, 4, 2))
        rect(c, SEAM - gap / 2 - 2, CY0, SEAM - gap / 2, CY1, nv(96), 0.5)
    c.drawCircle(SEAM - 26, 580, 11, paint(nv(130))); c.drawCircle(SEAM + 26 + gap / 2, 580, 11, paint(nv(130)))
    for ty, rot in zip(TAPE_Y, (-5, 4)):                                                    # tape across the seam; it tears when the door opens
        c.save(); c.translate(SEAM, ty); c.rotate(rot)
        if t < T_OPEN: rect(c, -66, -16, 66, 16, nv(205), 0.95); rect(c, -66, -16, 66, -11, nv(255), 0.5)
        else:
            fall = e_out(prog(t, T_OPEN, T_OPEN + 0.9))
            rect(c, -66, -16, -gap / 2 - 2, 16, nv(205), 0.95)
            c.save(); c.translate(gap / 2 + 2, 15); c.rotate(62 * fall + 4 * math.sin(t * 3 + ty)); rect(c, 0, -31, 72, 1, nv(205), 0.92); c.restore()
        c.restore()
    if T_TAPED - 0.05 < t < T_TAPED + 1.1:                                                  # "taped shut": the tape pulses
        a = 0.7 * math.sin(math.pi * prog(t, T_TAPED - 0.05, T_TAPED + 1.1))
        for ty in TAPE_Y: c.drawRoundRect(skia.Rect.MakeLTRB(SEAM - 92, ty - 30, SEAM + 92, ty + 30), 10, 10, paint((255, 90, 70), a, stroke=5))
    if gap > 20 and T_TELL - 0.1 <= t < T_EYES + 0.2:                                        # something shining in the gap
        a = min(1.0, (t - (T_TELL - 0.1)) / 0.3) * (1 - prog(t, T_EYES - 0.1, T_EYES + 0.2)) * (0.7 + 0.3 * math.sin(t * 7)) * (0.0 if int(t * 5) % 9 == 0 else 1.0)
        for dx in (-9, 9):
            glow(c, SEAM + dx, 560, 34, nv(255), 0.7 * a); c.drawCircle(SEAM + dx, 560, 5.2, paint(nv(255), a))


# ---------------------------------------------------------------- crib, baby, mobile
FL, FR, NL, NR = (380, 700), (700, 700), (250, 1440), (830, 1440)


def crib_back(c, t):
    p = skia.Path(); p.moveTo(396, 712); p.lineTo(684, 712); p.lineTo(808, 1428); p.lineTo(272, 1428); p.close()
    c.drawPath(p, paint(nv(94)))
    for k in range(9):                                                                       # sheet pattern
        y = 760 + k * 74; xl = 396 + (272 - 396) * (y - 712) / 716 + 18; xr = 684 + (808 - 684) * (y - 712) / 716 - 18
        line(c, xl, y, xr, y, nv(106), 4, 0.45)
    for x in range(FL[0] + 8, FR[0], 34): line(c, x, 624, x, 700, nv(118), 8, 0.9)
    line(c, FL[0], 700, FR[0], 700, nv(150), 20)


def baby(c, t):
    breath = 0.0 if t >= T_STILL else (1 - 0.7 * prog(t, T_ASLEEP, T_STILL))
    sc = 1 + 0.014 * breath * math.sin(t * 2.4)
    hx, hy = 540, 905
    rot = -17.0 * (1 - e_io(prog(t, T_TURN, T_TURN + 0.9)))
    # swaddle
    c.save(); c.translate(540, 1020); c.scale(1.0, sc); c.translate(-540, -1020)
    p = skia.Path(); p.moveTo(420, 1000); p.cubicTo(400, 1180, 410, 1300, 450, 1380); p.lineTo(630, 1380); p.cubicTo(670, 1300, 680, 1180, 660, 1000); p.close()
    c.drawPath(p, paint(nv(120)))
    for (x0, y0, x1, y1) in ((430, 1070, 650, 1150), (440, 1180, 640, 1250), (455, 1290, 625, 1350)): line(c, x0, y0, x1, y1, nv(118), 6, 0.55)
    line(c, 430, 1060, 650, 1130, nv(190), 5, 0.35)
    c.restore()
    # head
    c.save(); c.translate(hx, hy); c.rotate(rot)
    c.drawCircle(0, 0, 96, paint(nv(142)))
    glow(c, -14, -20, 110, nv(255), 0.10)
    for sx in (-1, 1): c.drawCircle(sx * 92, 8, 20, paint(nv(128)))
    for k in range(5): line(c, -26 + k * 13, -92, -20 + k * 11, -70, nv(120), 4, 0.7)
    ex = 34
    open_k = e_out(prog(t, T_EYES, T_EYES + 0.30))
    for sx in (-1, 1):
        if open_k < 0.05: c.drawArc(skia.Rect.MakeLTRB(sx * ex - 20, -8, sx * ex + 20, 14), 10, 160, False, paint(nv(70), 0.95, stroke=5))
        else:
            rx, ry = 8 + 15 * open_k, 3 + 9 * open_k
            look = prog(t, T_TURN + 0.2, T_TURN + 0.9)
            c.save(); c.translate(sx * ex, 2); c.rotate(-sx * 11)
            glow(c, 0, 0, rx * 4.2, nv(255), 0.85 * open_k)
            c.drawOval(skia.Rect.MakeLTRB(-rx, -ry, rx, ry), paint((244, 255, 244)))
            c.drawOval(skia.Rect.MakeLTRB(-2.4 - 1.2 * look + (1 - look) * 5, -ry * 0.95, 2.4 + 1.2 * look + (1 - look) * 5, ry * 0.95), paint((2, 10, 4), 0.9 * (0.25 + 0.75 * look)))
            c.restore()
    c.drawCircle(0, 30, 5, paint(nv(100), 0.9))
    mo = prog(t, T_V3 + 0.05, T_V3 + 0.3)
    if mo > 0: c.drawOval(skia.Rect.MakeLTRB(-11, 52, 11, 52 + 8 + 22 * mo), paint((2, 12, 5), 0.92))
    else: c.drawArc(skia.Rect.MakeLTRB(-12, 46, 12, 62), 20, 140, False, paint(nv(90), 0.9, stroke=4))
    c.restore()


def mobile(c, t):
    line(c, 540, 700, 540, 560, nv(150), 10)
    c.drawOval(skia.Rect.MakeLTRB(340, 528, 740, 592), paint(nv(150), 0.45, stroke=5))
    c.drawCircle(540, 560, 18, paint(nv(180)))
    sp = 0.55 + 0.25 * prog(t, T_CLOSER, T_CLOSER + 3.0)
    items = []
    for k in range(4):
        a = t * sp + k * math.pi / 2; sx = 540 + 200 * math.cos(a); sy = 560 + 32 * math.sin(a)
        items.append((math.sin(a), sx, sy, k))
    for dep, sx, sy, k in sorted(items):
        s = 1.0 + 0.22 * dep
        line(c, sx, sy, sx, sy + 96 * s, nv(150), 3, 0.8)
        shape(c, k, sx, sy + 120 * s, 34 * s, nv(206), 0.95)


def crib_front(c, t):
    for x in range(NL[0] + 12, NR[0], 52): line(c, x, 1440, x, 1362, nv(130), 10, 0.85)
    line(c, NL[0], 1440, NR[0], 1440, nv(160), 34)
    for (a, b) in ((FL, NL), (FR, NR)): line(c, a[0], a[1], b[0], b[1], nv(150), 22)


# ---------------------------------------------------------------- monitor UI
def level(t):
    for a, b in VOICES:
        if a <= t < b: return 0.55 + 0.4 * abs(math.sin(t * 23)) * abs(math.sin(t * 7 + 1))
    for a, b in BURSTS:
        if a <= t < b: return 0.7
    return 0.10 + 0.05 * math.sin(t * 3)


def osd(c, t):
    G = nv(255)
    f = font(MONO, 38)
    rr = random.Random(int(t * FPS))
    for y in range(0, H, 5): rect(c, 0, y, W, y + 2, (0, 0, 0), 0.13)
    yb = (t * 190) % 2300 - 200; rect(c, 0, yb, W, yb + 130, nv(255), 0.035)
    c.drawString("CAM 1  NURSERY", 56, 104, f, paint(G, 0.95))
    if int(t * 1.6) % 2 == 0: c.drawCircle(852, 90, 12, paint((255, 60, 50), 0.95))
    c.drawString("REC", 878, 104, f, paint(G, 0.95))
    c.drawRoundRect(skia.Rect.MakeLTRB(56, 134, 128, 168), 6, 6, paint(G, 0.9, stroke=3)); rect(c, 62, 140, 104, 162, G, 0.9)
    for i in range(4): rect(c, 954 + i * 14, 168 - 8 - i * 8, 962 + i * 14, 168, G, 0.9)
    c.drawString("12:41 AM", 56, 1770, f, paint(G, 0.95)); c.drawString("71F", 880, 1770, f, paint(G, 0.95))
    lv = level(t)
    c.drawString("MIC", 52, 560, font(MONO, 30), paint(G, 0.9))
    for i in range(12):
        on = (i + 0.5) / 12 < lv; hot = i >= 8
        rect(c, 52, 1020 - i * 38 - 28, 92, 1020 - i * 38, (255, 70, 60) if (hot and on) else G, 0.95 if on else 0.14)
    for (a, b) in BURSTS:                                                                       # static tears
        if a <= t < b:
            for _ in range(16):
                y = rr.uniform(0, H); x0 = rr.uniform(-100, W - 200); c.drawRect(skia.Rect.MakeLTRB(x0, y, x0 + rr.uniform(160, 700), y + rr.uniform(2, 7)), paint(nv(255), rr.uniform(0.25, 0.7)))


def frame(c, t):
    fx = {"bloom": 1.0}
    z = 1.0 + 0.20 * e_io(prog(t, 0.0, T_CAM)) + 0.20 * e_in(prog(t, T_CAM, T_BLACK)) + 0.02 * math.sin(t * 0.8) + 0.05 * decay(t, T_GRAB, 6.0)
    px = 70 * e_io(prog(t, T_OPEN - 0.5, T_OPEN + 1.0)) - 90 * e_io(prog(t, T_TURN, T_CAM + 0.4))
    jit = 6.0 * math.sin(t * 61) * decay(t, T_GRAB, 8.0)
    c.save(); c.translate(540 + jit, 940); c.scale(z, z); c.translate(-540 - px, -940)
    room(c, t); closet(c, t)
    c.save(); c.translate(0, 70); crib_back(c, t); baby(c, t); mobile(c, t); crib_front(c, t); c.restore()
    c.restore()
    osd(c, t)
    # ---- slams
    slam(c, t, 0.05, T_V1 - 0.08, "THE BABY\nMONITOR SPOKE", W / 2, 330, 140, (255, 255, 255), 16)
    slam(c, t, T_V1, T_V1E + 0.5, "“DADDY, I'M\nSCARED”", W / 2, 330, 130, (255, 60, 60), 16, glowb=24)
    slam(c, t, T_FOUR - 0.05, at("talk", end=True) + 0.3, "4 MONTHS\nOLD", W / 2, 330, 140, (255, 206, 80), 16)
    slam(c, t, T_TAPED, T_CRACK - 0.25, "TAPED SHUT", W / 2, 330, 140, (255, 255, 255), 16)
    slam(c, t, T_V2 + 0.9, T_V2E + 0.3, "STOP PRETENDING\nTO SLEEP", W / 2, 330, 112, (255, 60, 60), 14, glowb=24)
    slam(c, t, T_V3, T_BLACK, "DADDY?", W / 2, 330, 210, (255, 60, 60), 18, glowb=36)
    captions(c, t, CHUNKS, y=1560)
    # ---- post fx
    burst = max([decay(t, a + 0.08, 9.0) for a, b in BURSTS if t >= a] + [0.0])
    fx["ab"] = 3 + 16 * burst + 18 * decay(t, T_EYES, 8.0) + 14 * decay(t, T_V3, 7.0)
    fx["whip"] = 1 + 22 * burst
    fx["flash"] = 0.22 * decay(t, T_EYES, 14.0) + 0.35 * decay(t, T_V3, 12.0)
    fx["fade"] = 1.0 - prog(t, T_BLACK, T_BLACK + 0.05) if t >= T_BLACK else 1.0
    if t < 0.3: fx["fade"] = min(1.0, t / 0.2)
    return fx


SHEET = [0.3, T_V1 + 0.5, T_FOUR + 0.6, T_STILL + 0.2, T_OPEN + 0.9, T_TAPED + 0.4, T_CRACK + 0.2, T_CLOSER + 1.6, T_V2 + 1.6, T_EYES + 0.6, T_CAM + 0.2, T_V3 + 0.4]
