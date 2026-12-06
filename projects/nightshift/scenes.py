"""Night shift rules: a typed rules sheet (one rule is torn off), then the store's four-camera monitor. Everything is anchored on words.json.
frame(c, t) draws one frame and returns the post-fx dict."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
from horror import *            # noqa
import horror

WD = Words(os.path.join(HERE, "words.json")); at = WD.at
WORDS = WD.w
CHUNKS = chunks_of(WORDS)
TOTAL = 36.5
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Bold.ttf"
MONOI = "/usr/share/fonts/truetype/liberation/LiberationMono-BoldItalic.ttf"

# ---- anchors
_n = Words._n
IDX = {w[0]: i for i, w in enumerate(WORDS) if w[0] in ("One.", "Two.", "Three.", "Four.")}
I_FIFTH = next(i for i, w in enumerate(WORDS) if _n(w[0]) == "the" and i + 1 < len(WORDS) and _n(WORDS[i + 1][0]) == "fifth")
RULES = [WORDS[IDX["One."] + 1: IDX["Two."]], WORDS[IDX["Two."] + 1: IDX["Three."]], WORDS[IDX["Three."] + 1: IDX["Four."]], WORDS[IDX["Four."] + 1: I_FIFTH]]
RULE_T0 = [WORDS[IDX[k]][1] for k in ("One.", "Two.", "Three.", "Four.")]
T_RULES = at("rules")
T_FIFTH, T_TORN = at("fifth"), at("torn")
T_B = at("last") - 0.12                                   # cut to the four-camera monitor
T_BELL = at("rang", 0)
T_NOBODY, T_SAID = at("nobody", 1), at("said")
T_LIGHTS, T_MON = at("lights"), at("monitor", 1)
T_MAN, T_STAND, T_BEHIND, T_ME = at("man", 1), at("standing"), at("behind"), at("me", 1)
T_GOOD = at("good", 2)                                    # the whisper
T_BLACK = T_GOOD + 1.32
T_RULE5 = T_BLACK + 0.38

# ---------------------------------------------------------------- the sheet
PX0, PX1, PY0 = 140, 940, 250
TX0, TW, SIZE = 262, 640, 50


def layout(words, x0, y0, width, size):
    f = font(MONO, size); sp = f.measureText(" "); out = []; x = x0; y = y0; lh = size * 1.26
    for (w, s, e) in words:
        wd = f.measureText(w)
        if x + wd > x0 + width and x > x0: x = x0; y += lh
        out.append((w, s, x, y, wd)); x += wd + sp
    return out, y + lh


LAY, Y = [], 500
for r in RULES:
    L, Y2 = layout(r, TX0, Y, TW, SIZE); LAY.append((L, Y)); Y = Y2 + 38
Y_END = Y
RED_WORDS = {"nobody", "monitor", "four", "seventeen", "light"}
_rs = random.Random(4)
JAG = [(PX0 + k * 20, 0.0) for k in range(int((PX1 - PX0) / 20) + 1)]
JAG = [(x, _rs.uniform(0, 26)) for x, _ in JAG]
PY1 = 1432


def paper_path(y_bottom_extra=0.0):
    p = skia.Path(); p.moveTo(PX0, PY0); p.lineTo(PX1, PY0); p.lineTo(PX1, PY1)
    for x, j in reversed(JAG): p.lineTo(x, PY1 + j + y_bottom_extra)
    p.lineTo(PX0, PY1); p.close(); return p


def fluor(t):
    for a, b in ((T_RULES - 0.4, T_RULES - 0.1), (T_FIFTH - 0.25, T_TORN + 0.15), (T_NOBODY - 0.2, T_NOBODY + 0.2)):
        pass
    fr = int(t * FPS)
    k = 0.93 + 0.07 * math.sin(t * 33.0) * math.sin(t * 2.9)
    if T_FIFTH - 0.1 <= t < T_TORN + 0.2: k *= 1.0 if ((fr * 7 + 3) % 5) in (0, 1, 2) else 0.35
    return k


def s_sheet(c, t):
    fl = fluor(t)
    c.drawRect(skia.Rect(0, 0, W, H), paint((9, 8, 8)))
    vgrad(c, 0, 0, W, H, (24, 20, 16), (10, 9, 8))
    push = 1.0 + 0.045 * e_io(prog(t, 0, T_B)); sx = 6 * math.sin(t * 0.7); sy = 5 * math.sin(t * 0.9 + 1)
    c.save(); c.translate(W / 2 + sx, 900 + sy); c.scale(push, push); c.rotate(-1.2 + 0.4 * math.sin(t * 0.5)); c.translate(-W / 2, -900)
    # board + clip
    rrect_(c, 70, 190, 1010, 1520 - 100, 22, (62, 40, 26), fl)
    rrect_(c, 480, 150, 600, 290, 14, (150, 150, 152), fl)
    c.drawRect(skia.Rect(470, 214, 610, 232), paint((90, 90, 92), 1.0))
    # paper + shadow
    c.save(); c.translate(10, 14); c.drawPath(paper_path(), paint((0, 0, 0), 0.5, blur=14)); c.restore()
    c.drawPath(paper_path(), paint(tuple(v * fl for v in (226, 212, 176)), 1.0))
    c.drawRect(skia.Rect(PX0 + 96, PY0 + 6, PX0 + 100, PY1 - 12), paint((190, 70, 70), 0.55 * fl))          # margin line
    f = font(MONO, 84)
    tw = f.measureText("RULES"); a = prog(t, 0.2, 0.5)
    c.drawString("RULES", W / 2 - tw / 2 + 20, 392, f, paint((30, 26, 24), a))
    c.drawRect(skia.Rect(W / 2 - tw / 2 + 20, 410, W / 2 + tw / 2 + 20, 418), paint((30, 26, 24), a))
    fs = font(MONO, 30); sub = "READ BEFORE YOUR FIRST SHIFT"; sw_ = fs.measureText(sub)
    c.drawString(sub, W / 2 - sw_ / 2 + 20, 452, fs, paint((90, 70, 60), prog(t, 0.6, 1.0)))
    f2 = font(MONO, SIZE)
    for ri, (L, y0) in enumerate(LAY):
        tb = RULE_T0[ri]
        k = e_back(prog(t, tb - 0.05, tb + 0.2), 2.2)
        if t >= tb - 0.05:
            circ_(c, 198, y0 - 16, 30 * max(k, 0.01), (150, 30, 30))
            fb = font(MONO, 40); lab = str(ri + 1); wdl = fb.measureText(lab)
            c.save(); c.translate(198, y0 - 16); c.scale(max(k, 0.01), max(k, 0.01)); c.drawString(lab, -wdl / 2, 13, fb, paint((250, 236, 220), 1.0)); c.restore()
        for (w, s, x, y, wd) in L:
            if t < s - 0.02: continue
            al = prog(t, s - 0.02, s + 0.10)
            red = _n(w) in RED_WORDS
            col = (150, 24, 24) if red else (34, 30, 28)
            off = 2.5 * (1 - al)
            c.drawString(w, x, y + off, f2, paint(tuple(v * (0.5 + 0.5 * fl) for v in col), al))
            if red and t >= s + 0.05:
                ul = e_out(prog(t, s + 0.05, s + 0.28)); c.drawLine(x, y + 12, x + wd * ul, y + 13 + 2 * math.sin(x), paint((150, 24, 24), 0.9, stroke=4))
    # the fifth rule: a stub of ink on the torn edge
    if t >= T_FIFTH:
        a5 = prog(t, T_FIFTH, T_FIFTH + 0.25)
        circ_(c, 198, Y_END + 30, 30, (150, 30, 30), a5)
        fb = font(MONO, 40); wdl = fb.measureText("5"); c.drawString("5", 198 - wdl / 2, Y_END + 44, fb, paint((250, 236, 220), a5))
        c.drawString("______", TX0, Y_END + 30, f2, paint((34, 30, 28), a5 * 0.7))
        sc_ = prog(t, T_TORN - 0.05, T_TORN + 0.12)
        if sc_ > 0:                                                  # the rip: everything below is gone
            tear = skia.Path(); tear.moveTo(PX0 - 40, Y_END + 58)
            xx = PX0 - 40
            while xx < PX1 + 40:
                xx += 24; tear.lineTo(xx, Y_END + 58 + 12 * math.sin(xx * 0.31) + 9 * math.sin(xx * 0.9))
            tear.lineTo(PX1 + 40, 1700); tear.lineTo(PX0 - 40, 1700); tear.close()
            c.save(); c.clipPath(paper_path(), skia.ClipOp.kIntersect, True); c.clipPath(tear, skia.ClipOp.kIntersect, True)
            c.drawRect(skia.Rect(0, 0, W, H), paint(tuple(v * fl for v in (62, 40, 26)), 1.0)); c.restore()
    c.restore()
    return dict(ab=2.0 + 7 * decay(t, T_TORN, 8))


def rrect_(c, x0, y0, x1, y1, r, rgb, fl=1.0, a=1.0):
    c.drawRoundRect(skia.Rect(x0, y0, x1, y1), r, r, paint(tuple(v * fl for v in rgb), a))


def circ_(c, x, y, r, rgb, a=1.0): c.drawCircle(x, y, r, paint(rgb, a))


# ---------------------------------------------------------------- the monitor
PW_, PH_, GAP = 510, 540, 20
PAN = {"door": (25, 330), "aisle": (25 + PW_ + GAP, 330), "pump": (25, 330 + PH_ + GAP), "counter": (25 + PW_ + GAP, 330 + PH_ + GAP)}


def g(v, a=1.0):
    return (v * 0.78, v, v * 0.74)


def s_cam_door(c, t, w, h, lit):
    c.drawRect(skia.Rect(0, 0, w, h), paint(g(26 * lit + 10)))
    # outside: parking lot, one lamp
    vgrad(c, 40, 60, w - 40, h - 60, g(14), g(46))
    glow(c, w * 0.78, 110, 150, (150, 255, 160), 0.30)
    c.drawLine(w * 0.78, 110, w * 0.78, h - 70, paint(g(30), 1.0, stroke=6))
    # frame + doors
    open_ = 0.0
    u = t - T_BELL
    if 0 <= u < 1.9: open_ = math.sin(math.pi * cl(u / 1.9)) ** 0.7 * 0.55
    fx0, fx1, fy0, fy1 = 70, w - 70, 50, h - 60
    mid = (fx0 + fx1) / 2
    c.drawRect(skia.Rect(fx0 - 14, fy0 - 14, fx1 + 14, fy1 + 14), paint(g(60 * lit + 8), 1.0))
    c.drawRect(skia.Rect(fx0, fy0, fx1, fy1), paint(g(12)))
    for side in (-1, 1):                                                  # two glass leaves; the left one swings in
        x_h = fx0 if side < 0 else fx1; x_f = mid
        sw = (x_f - x_h) * (1 - 0.0)
        if side < 0 and open_ > 0:
            x_f2 = x_h + sw * (1 - 0.65 * open_); top = 36 * open_
            quad(c, [(x_h, fy0), (x_f2, fy0 - top), (x_f2, fy1 + top), (x_h, fy1)], g(70), 0.5)
            c.drawLine(x_f2, fy0 - top, x_f2, fy1 + top, paint(g(150), 1.0, stroke=8))
        else:
            quad(c, [(x_h, fy0), (x_f, fy0), (x_f, fy1), (x_h, fy1)], g(46), 0.35)
            c.drawLine(x_f - side * 4, fy0, x_f - side * 4, fy1, paint(g(140), 1.0, stroke=8))
    # OPEN sign
    c.drawRect(skia.Rect(mid - 60, fy0 + 16, mid + 60, fy0 + 52), paint(g(210 * lit + 30), 1.0)); f = font(POP, 24); c.drawString("OPEN", mid - 36, fy0 + 43, f, paint((0, 0, 0)))
    if 0 <= u < 1.9: glow(c, mid, h * 0.5, 260, (160, 255, 170), 0.25 * math.sin(math.pi * cl(u / 1.9)))


def s_cam_aisle(c, t, w, h, lit):
    vx, vy = w * 0.5, h * 0.42
    c.drawRect(skia.Rect(0, 0, w, h), paint(g(10 + 26 * lit)))
    # shelves converge to the vanishing point
    for side in (-1, 1):
        for k in range(10):
            z0, z1 = 1.0 + k * 0.55, 1.0 + (k + 1) * 0.55
            def P(x, y, z): return (vx + side * x / z, vy + y / z)
            xs = 560
            quad(c, [P(xs, -420, z0), P(xs, 520, z0), P(xs, 520, z1), P(xs, -420, z1)], g((40 + 30 * (k % 2)) * (0.15 + 0.85 * lit) * (1.0 - k * 0.06)))
            for row in range(4):
                yy = -200 + row * 160
                col = [(200, 120, 60), (120, 160, 220), (220, 200, 80), (190, 90, 90)][(k + row) % 4]
                gv = sum(col) / 3 * (0.15 + 0.85 * lit) * 0.5
                quad(c, [P(xs - 4, yy, z0 + 0.06), P(xs - 4, yy + 110, z0 + 0.06), P(xs - 4, yy + 110, z1 - 0.06), P(xs - 4, yy, z1 - 0.06)], g(gv))
    # floor + ceiling tubes
    quad(c, [(0, h), (w, h), (vx + 40, vy + 8), (vx - 40, vy + 8)], g((30 + 25 * lit) * 0.7))
    for k in range(5):
        z = 1.2 + k * 1.1; wid = 220 / z; yy = vy - 460 / z
        c.drawRect(skia.Rect(vx - wid, yy, vx + wid, yy + 14 / z + 3), paint(g(230 * lit + 20), 1.0))
    glow(c, vx, vy - 30, 160, (150, 255, 160), 0.18 * lit)
    # the cold cabinet at the end still glows when the lights are off
    glow(c, vx, vy + 20, 90, (140, 220, 255), 0.22 * (1 - lit))


def man_fig(c, x, base, s, tilt, rgb, face=0.0, a=1.0, rim=False):
    """tall figure standing at (x, base); height ~ 330*s"""
    c.save(); c.translate(x, base); c.scale(s, s)
    body = skia.Path(); body.moveTo(-34, -285); body.lineTo(34, -285); body.lineTo(46, -90); body.lineTo(40, 0); body.lineTo(-40, 0); body.lineTo(-46, -90); body.close()
    if rim: c.drawPath(body, paint((150, 150, 150), 0.55 * a, stroke=9))
    c.drawPath(body, paint(rgb, a))
    for sg in (-1, 1):
        arm = skia.Path(); arm.moveTo(sg * 34, -280); arm.lineTo(sg * 62, -150); arm.lineTo(sg * 56, -40)
        c.drawPath(arm, paint(rgb, a, stroke=16))
    c.save(); c.translate(0, -310); c.rotate(tilt)
    c.drawOval(skia.Rect(-20, -34, 20, 20), paint(rgb, a))
    c.drawRect(skia.Rect(-34, -34, 34, -28), paint(rgb, a)); c.drawRect(skia.Rect(-20, -58, 20, -32), paint(rgb, a))      # hat
    if face > 0.01:
        c.drawOval(skia.Rect(-22, -36, 22, 24), paint((222, 222, 210), a * face))
        for sg in (-1, 1): c.drawOval(skia.Rect(sg * 9 - 5, -16, sg * 9 + 5, 0), paint((4, 4, 4), a * face))
        c.drawLine(-11, 10, 11, 10, paint((4, 4, 4), a * face, stroke=3))
    c.restore(); c.restore()


def s_cam_pump(c, t, w, h, lit):
    c.drawRect(skia.Rect(0, 0, w, h), paint(g(8)))
    flick = 0.92 + 0.08 * math.sin(t * 37) * math.sin(t * 3.3)
    # canopy light + pool on the concrete
    c.drawRect(skia.Rect(0, 0, w, 34), paint(g(235 * flick)))
    glow(c, w * 0.5, 70, 330, (170, 255, 175), 0.55 * flick)
    c.drawOval(skia.Rect(w * 0.12, h - 150, w * 0.88, h - 40), paint(g(60 * flick), 0.8))
    # pump 4
    quad(c, [(70, 190), (190, 190), (190, h - 70), (70, h - 70)], g(70)); quad(c, [(70, 190), (190, 190), (190, 120), (70, 120)], g(95))
    c.drawRect(skia.Rect(84, 200, 176, 250), paint(g(25 + 80 * (0.5 + 0.5 * math.sin(t * 2))), 1.0)); f = font(POP, 58); c.drawString("4", 108, 320, f, paint(g(235)))
    c.drawPath(_hose(), paint(g(20), 1.0, stroke=9))
    # the man: there from the start; gone while the lights are off
    gone = t >= T_MAN + 0.25
    if not gone:
        sway = 1.2 * math.sin(t * 0.8); tl = 2.5 * math.sin(t * 0.6) + (7 if T_BELL <= t < T_BELL + 1.5 else 0)
        if int(t * 30) % 53 == 7 and t > T_MAN - 0.6: tl += 9
        man_fig(c, w * 0.62 + sway, h - 70, 1.05, tl, g(5), 0.0)
        glow(c, w * 0.62 + sway, h - 70 - 335 * 1.05, 18, (255, 70, 60), 0.0)
    else:
        u = t - (T_MAN + 0.25)
        if u < 0.25 and int(t * 30) % 2 == 0: man_fig(c, w * 0.62, h - 70, 1.05, 0, g(5))


def _hose():
    p = skia.Path(); p.moveTo(190, 250); p.cubicTo(260, 250, 250, 420, 210, 440); return p


def s_cam_counter(c, t, w, h, lit):
    lit = 0.9
    c.drawRect(skia.Rect(0, 0, w, h), paint(g(10 + 22 * lit)))
    # wall shelf of cigarette packs
    for r in range(4):
        for k in range(14):
            gv = 40 + 40 * ((k * 5 + r * 3) % 4) / 3
            c.drawRect(skia.Rect(20 + k * 35, 40 + r * 38, 20 + k * 35 + 30, 40 + r * 38 + 32), paint(g(gv * (0.4 + 0.6 * lit))))
    # the dark door at the back
    c.drawRect(skia.Rect(w * 0.76, 190, w * 0.76 + 80, 360), paint(g(3)))
    # man behind the cashier
    k_in = prog(t, T_STAND - 0.25, T_BEHIND + 0.1) * (1.0 if t >= T_STAND - 0.25 else 0.0)
    face = prog(t, T_GOOD - 0.3, T_GOOD + 0.1)
    lean = prog(t, T_GOOD - 0.6, T_GOOD + 0.5)
    if k_in > 0.01:
        x = lerp(w * 0.80, w * 0.56, e_out(k_in)) - 14 * lean; s = lerp(0.52, 0.95, e_out(k_in)) * (1 + 0.05 * lean)
        a = min(1.0, k_in * 1.6)
        man_fig(c, x, 462 + 26 * lean, s, lerp(0, -15, lean), g(4), face * 0.95, a, rim=True)
        if k_in > 0.5: glow(c, x - 9 * s * 0.3, 410 - 310 * s, 26 * s, (255, 60, 50), 0.18 * k_in)
    # cashier (faces the camera) + counter
    br = 2.0 * math.sin(t * 1.6)
    quad(c, [(150, 395 + br), (370, 395 + br), (390, 540), (130, 540)], g(60)); quad(c, [(200, 395 + br), (320, 395 + br), (310, 380 + br), (210, 380 + br)], g(50))
    c.drawOval(skia.Rect(215, 275 + br, 305, 385 + br), paint(g(120)))                                               # head
    c.drawOval(skia.Rect(210, 262 + br, 310, 310 + br), paint(g(28)))                                                # hair
    for sx_ in (240, 280): c.drawOval(skia.Rect(sx_ - 4, 328 + br, sx_ + 4, 338 + br), paint(g(14)))
    c.drawRect(skia.Rect(0, 430, w, h), paint(g(26 * (0.3 + 0.7 * lit) + 6)))                                         # counter
    c.drawRect(skia.Rect(0, 428, w, 438), paint(g(90 * (0.3 + 0.7 * lit))))
    c.drawRect(skia.Rect(60, 380, 150, 430), paint(g(48))); c.drawRect(skia.Rect(70, 388, 140, 408), paint(g(150)))   # register
    if t >= T_STAND - 0.25 and lean > 0:
        glow(c, 260, 330, 150 * lean, (255, 255, 255), 0.0)


CAMS = {"door": ("CAM 1  DOOR", s_cam_door), "aisle": ("CAM 2  AISLE", s_cam_aisle), "pump": ("CAM 3  PUMP 4", s_cam_pump), "counter": ("CAM 4  COUNTER", s_cam_counter)}


def panel(c, t, key, lit):
    x, y = PAN[key]; label, fn = CAMS[key]
    c.save(); c.translate(x, y); c.clipRect(skia.Rect(0, 0, PW_, PH_))
    fn(c, t, PW_, PH_, lit)
    # CCTV look: green tint, scanlines, edge falloff, label, REC dot, timestamp
    c.drawRect(skia.Rect(0, 0, PW_, PH_), paint((120, 255, 150), 1.0, blend=skia.BlendMode.kMultiply))
    for yy in range(0, PH_, 4): c.drawRect(skia.Rect(0, yy, PW_, yy + 1.4), paint((0, 0, 0), 0.22))
    sh = skia.GradientShader.MakeRadial((PW_ / 2, PH_ / 2), PW_ * 0.78, [ci(0, 0, 0, 0), ci(0, 0, 0, 0.55)], [0.45, 1.0])
    c.drawRect(skia.Rect(0, 0, PW_, PH_), paint(shader=sh))
    ts = 3 * 3600 + 17 * 60 + (t - T_BELL)
    stamp = "%02d:%02d:%02d" % (int(ts // 3600), int(ts % 3600 // 60), int(ts % 60))
    f = font(MONO, 24)
    c.drawString(label, 14, 34, f, paint((0, 0, 0), 0.8, stroke=6)); c.drawString(label, 14, 34, f, paint((190, 255, 200)))
    c.drawString(stamp, PW_ - 14 - f.measureText(stamp), PH_ - 14, f, paint((0, 0, 0), 0.8, stroke=6)); c.drawString(stamp, PW_ - 14 - f.measureText(stamp), PH_ - 14, f, paint((190, 255, 200)))
    if int(t * 1.6) % 2 == 0: c.drawCircle(PW_ - 26, 26, 8, paint((255, 50, 50)))
    # signal tears
    fr = int(t * FPS)
    if (fr * 31 + hash(key) % 17) % 97 < 2:
        ty = (fr * 53) % PH_; c.drawRect(skia.Rect(0, ty, PW_, ty + 10), paint((200, 255, 210), 0.25))
    c.restore()
    c.drawRect(skia.Rect(x - 2, y - 2, x + PW_ + 2, y), paint((0, 0, 0)))


def s_monitor(c, t):
    c.drawRect(skia.Rect(0, 0, W, H), paint((4, 6, 5)))
    lit = 1.0 if t < T_LIGHTS else 0.12 + 0.88 * (1.0 if ((int(t * 30) * 7 + 3) % 5) in (0, 1) and t < T_LIGHTS + 0.5 else 0.0)
    zoom = e_io(prog(t, T_BEHIND - 0.1, T_GOOD - 0.1))
    z = lerp(1.0, 2.0, zoom)
    cx_, cy_ = PAN["counter"][0] + PW_ / 2, PAN["counter"][1] + PH_ / 2
    c.save(); c.translate(W / 2, lerp(H / 2, 880, zoom)); c.scale(z, z); c.translate(-lerp(W / 2, cx_, zoom), -lerp(H / 2, cy_, zoom))
    c.save(); c.translate(0, 0)
    for k in ("door", "aisle", "pump", "counter"): panel(c, t, k, lit if k in ("aisle", "door") else (1.0 if t < T_LIGHTS else 0.5))
    c.restore(); c.restore()
    return dict(ab=2.5 + 10 * decay(t, T_B, 9) + 6 * decay(t, T_MAN + 0.25, 10))


# ---------------------------------------------------------------- the end card
def s_end(c, t):
    c.drawRect(skia.Rect(0, 0, W, H), paint((0, 0, 0)))
    txt = "5. DON'T TURN AROUND."
    n = int(len(txt) * e_out(prog(t, T_RULE5, T_RULE5 + 0.9)))
    f = font(MONOI, 72); shown = txt[:n]
    if n:
        w_ = f.measureText(txt); a = 1.0
        glow(c, W / 2, 940, 400, (255, 30, 30), 0.12)
        c.drawString(shown, W / 2 - w_ / 2, 960, f, paint((255, 50, 50), a, blur=10)); c.drawString(shown, W / 2 - w_ / 2, 960, f, paint((255, 70, 60), a))
    return dict(ab=1.5)


def frame(c, t):
    fx = {"bloom": 1.0}
    if t < T_B: fx.update(s_sheet(c, t))
    elif t < T_BLACK: fx.update(s_monitor(c, t))
    else: fx.update(s_end(c, t))
    # ---- overlays
    slam(c, t, 0.05, T_RULES - 0.05, "NIGHT SHIFT", W / 2, 150, 150, (255, 255, 255), 14) if False else None
    slam(c, t, T_B, T_BELL - 0.2, "3:17 AM", W / 2, 205, 200, (255, 60, 60), 16, glowb=22)
    slam(c, t, T_NOBODY, T_SAID - 0.05, "NOBODY.", W / 2, 205, 190, (255, 255, 255), 14)
    slam(c, t, T_SAID, T_LIGHTS - 0.15, "GOOD EVENING.", W / 2, 205, 128, (255, 206, 80), 14)
    slam(c, t, T_MON - 0.0, T_MAN - 0.05, "RULE 2", W / 2, 205, 190, (255, 60, 60), 16, glowb=18)
    slam(c, t, T_MAN, T_BEHIND - 0.1, "PUMP 4: EMPTY", W / 2, 205, 120, (255, 255, 255), 14)
    slam(c, t, T_BEHIND, T_GOOD - 0.08, "BEHIND ME", W / 2, 205, 170, (255, 60, 60), 16, glowb=22)
    slam(c, t, 0.05, 2.4, "NIGHT SHIFT", W / 2, 140, 150, (255, 255, 255), 14)
    quiet = ((RULE_T0[0] - 0.1, T_B - 0.05), (T_GOOD - 0.05, TOTAL))
    captions(c, t, CHUNKS, y=1530, quiet=quiet)
    if t < 0.25: fx["fade"] = min(1.0, t / 0.2)
    fx["flash"] = 0.28 * decay(t, T_B, 14) + 0.5 * decay(t, T_GOOD, 12) + (0.9 if T_BLACK - 0.14 <= t < T_BLACK else 0.0)
    fx["ab"] = fx.get("ab", 0) + 18 * decay(t, T_GOOD, 8)
    return fx


SHEET = [0.4, RULE_T0[1] + 1.2, T_TORN + 0.5, T_B + 0.5, T_BELL + 0.6, T_LIGHTS + 0.6, T_MAN + 0.6, T_STAND + 0.3, T_BEHIND + 0.8, T_GOOD + 0.1, T_GOOD + 0.5, T_RULE5 + 1.0]
