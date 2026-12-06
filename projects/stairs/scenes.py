"""Thirteen steps: first-person descent of a basement staircase, counted word by word with the narrator. The 14th step should not exist.
frame(c, t) draws one frame and returns the post-fx dict. Everything is anchored on words.json."""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "engine"))
from horror import *            # noqa
import horror

WD = Words(os.path.join(HERE, "words.json")); at = WD.at
WORDS = WD.w
CHUNKS = chunks_of(WORDS)
TOTAL = 34.6

# ---- anchors
CNT = WD.after("count with me", 13)                      # onset of One ... Thirteen
T_KEPT, T_F = at("kept", 0), at("fourteen")
T_NO, T_POURED, T_FLOOR = at("fourteenth"), at("poured"), at("floor")
T_TONIGHT, T_STILL = at("tonight"), at("still")
T_BELOW, T_COUNTING, T_FIFTEEN = at("below"), at("counting"), at("fifteen")
T_BLACK = TOTAL - 0.45
T_F0 = T_F - 0.08                                        # the floor gives way / the foot drops

# ---- geometry (world units ~ metres; z runs down the stairs, y up)
F, CX, CY = 900.0, 540.0, 150.0
RUN, RISE, EYE, HW, HEIGHT = 0.26, 0.22, 1.45, 0.75, 2.45
FLOOR_I = 12                                             # tread 12 is the basement floor (c = 13 stands on it)
FLOOR_LEN = 7.0
NEAR = 0.26


def cam_c(t):
    """camera position in steps: c = k means standing on tread k-1"""
    c = 0.0 + 0.03 * math.sin(t * 1.1)
    for k, tk in enumerate(CNT):
        if t >= tk - 0.20: c = k + e_io(prog(t, tk - 0.20, tk + 0.12))
    if T_KEPT <= t < T_F0: c = 13.0 + 0.42 * e_io(prog(t, T_KEPT, T_F0 - 0.02))     # leaning out over the edge
    if t >= T_F0: c = 13.42 + 0.58 * e_back(prog(t, T_F0, T_F0 + 0.16), 1.2) if t < T_TONIGHT - 0.3 else 14.0
    if t >= T_TONIGHT - 0.3: c = lerp(14.0, 13.0, e_io(prog(t, T_TONIGHT - 0.3, T_TONIGHT + 0.12)))
    return c


def ground_top(i): return -RISE * (i + 1)


def proj(x, y, z, zc, ye, sxo=0.0):
    zz = max(z - zc, NEAR)
    return (CX + sxo + F * x / zz, CY + F * (ye - y) / zz)


def lum(d, bulb=0.0, base=0.10):
    return cl(base * 0.6 + 0.95 * math.exp(-d / 3.4) + bulb, 0.0, 1.3)


def col(rgb, L, tint=(1.0, 0.97, 0.92)):
    return tuple(cl(v * L * tn, 0, 255) for v, tn in zip(rgb, tint))


def flicker(t):
    """bulb in the basement: stutters when the foot goes through"""
    for a, b in ((T_F0 - 0.5, T_F0 + 0.35), (T_TONIGHT + 0.6, T_TONIGHT + 0.9), (T_FIFTEEN - 0.35, T_FIFTEEN + 0.25)):
        if a <= t < b:
            fr = int(t * FPS); return 1.0 if ((fr * 7 + 3) % 5) in (0, 1) else 0.08
    return 0.93 + 0.07 * math.sin(t * 29.0) * math.sin(t * 2.7)


def floor_len(t):
    return FLOOR_LEN if t < T_F0 else lerp(FLOOR_LEN, RUN, e_io(prog(t, T_F0, T_F0 + 0.14)))


def draw_stairs(c, t, zc, ye, sxo, fl):
    N = FLOOR_I + 1 + (int(e_out(prog(t, T_F0, T_F0 + 1.4)) * 30) if t >= T_F0 else 0)
    flen = floor_len(t)
    z_end = FLOOR_I * RUN + flen
    bulbz = FLOOR_I * RUN + 3.2
    # background: dark room, faint cold glow at the end of the room while the floor exists
    c.drawRect(skia.Rect(0, 0, W, H), paint((4, 5, 8)))
    # ---- walls + ceiling (stepped bottoms follow the treads, ceiling follows the slope)
    zs = [k * RUN for k in range(0, N + 1)]
    far = (FLOOR_I + N + 2) * RUN if t >= T_F0 else z_end
    for side in (-1, 1):
        x = side * HW
        for k in range(N - 1, -1, -1):
            za, zb = k * RUN, (k + 1) * RUN
            if zb - zc < NEAR * 0.5: continue
            lo = ground_top(k) if k <= FLOOR_I else ground_top(k)
            hi_a, hi_b = -RISE * za / RUN + HEIGHT, -RISE * zb / RUN + HEIGHT
            d = (za + zb) / 2 - zc
            L = lum(d, 0.0, 0.07) * fl
            a1 = proj(x, lo, za, zc, ye, sxo); a2 = proj(x, lo, zb, zc, ye, sxo); a3 = proj(x, hi_b, zb, zc, ye, sxo); a4 = proj(x, hi_a, za, zc, ye, sxo)
            quad(c, [a1, a2, a3, a4], col((84, 80, 74), L * (0.8 if side < 0 else 1.0)))
            # picture rail line
            if k % 2 == 0:
                r1 = proj(x, lo + 1.15, za, zc, ye, sxo); r2 = proj(x, lo + 1.15, zb, zc, ye, sxo)
                c.drawLine(r1[0], r1[1], r2[0], r2[1], paint(col((120, 110, 96), L * 1.1), 1.0, stroke=max(1.5, 7 * F / max(za - zc, 0.4) / 900)))
    # ceiling
    for k in range(N - 1, -1, -1):
        za, zb = k * RUN, (k + 1) * RUN
        if zb - zc < NEAR * 0.5: continue
        hi_a, hi_b = -RISE * za / RUN + HEIGHT, -RISE * zb / RUN + HEIGHT
        d = (za + zb) / 2 - zc
        quad(c, [proj(-HW, hi_a, za, zc, ye, sxo), proj(HW, hi_a, za, zc, ye, sxo), proj(HW, hi_b, zb, zc, ye, sxo), proj(-HW, hi_b, zb, zc, ye, sxo)],
             col((60, 58, 56), lum(d, 0.0, 0.05) * fl))
    # ---- the basement floor (tread FLOOR_I, long) + back wall + bulb, only while it exists
    if t < T_F0 + 0.25:
        k = FLOOR_I; y = ground_top(k); za = k * RUN
        zb = za + flen
        for j in range(int(flen / 0.5) + 1):
            z0 = za + j * 0.5; z1 = min(z0 + 0.5, zb)
            if z1 <= z0 or z1 - zc < NEAR: continue
            d = (z0 + z1) / 2 - zc; bl = 0.85 * math.exp(-((z0 + z1) / 2 - bulbz) ** 2 / 5.0) * fl
            quad(c, [proj(-HW, y, z0, zc, ye, sxo), proj(HW, y, z0, zc, ye, sxo), proj(HW, y, z1, zc, ye, sxo), proj(-HW, y, z1, zc, ye, sxo)],
                 col((92, 92, 90), lum(d, bl, 0.05) * (0.9 if j % 2 else 1.0)))
        # basement walls beyond the stairwell
        for side in (-1, 1):
            for j in range(int(flen / 0.5) + 1):
                z0 = za + j * 0.5; z1 = min(z0 + 0.5, zb)
                if z1 <= z0 or z1 - zc < NEAR: continue
                bl = 0.7 * math.exp(-((z0 + z1) / 2 - bulbz) ** 2 / 5.0) * fl
                quad(c, [proj(side * HW, y, z0, zc, ye, sxo), proj(side * HW, y, z1, zc, ye, sxo), proj(side * HW, y + HEIGHT, z1, zc, ye, sxo), proj(side * HW, y + HEIGHT, z0, zc, ye, sxo)],
                     col((78, 80, 78), lum((z0 + z1) / 2 - zc, bl, 0.05)))
        if zb - zc > NEAR:
            quad(c, [proj(-HW, y, zb, zc, ye, sxo), proj(HW, y, zb, zc, ye, sxo), proj(HW, y + HEIGHT, zb, zc, ye, sxo), proj(-HW, y + HEIGHT, zb, zc, ye, sxo)],
                 col((70, 72, 72), lum(zb - zc, 0.55 * fl, 0.05)))
        for (xa, za_, xb, zb_) in ((-0.5, 1.0, -0.2, 1.9), (0.45, 2.6, 0.1, 3.7), (-0.3, 4.4, 0.35, 5.2)):            # floor cracks
            p1 = proj(xa, y, za + za_, zc, ye, sxo); p2 = proj(xb, y, za + zb_, zc, ye, sxo)
            if za + za_ - zc > NEAR: c.drawLine(p1[0], p1[1], p2[0], p2[1], paint((10, 10, 12), 0.8, stroke=3))
        dz = za + 2.4
        if dz - zc > NEAR:
            dp = proj(0.0, y, dz, zc, ye, sxo); rw = 0.17 * F / (dz - zc)
            c.drawOval(skia.Rect(dp[0] - rw, dp[1] - rw * 0.3, dp[0] + rw, dp[1] + rw * 0.3), paint((6, 6, 8), 0.95))
        if zb - zc > NEAR:                                                                                    # a dark doorway in the back wall
            quad(c, [proj(-0.28, y, zb - 0.01, zc, ye, sxo), proj(0.28, y, zb - 0.01, zc, ye, sxo), proj(0.28, y + 1.9, zb - 0.01, zc, ye, sxo), proj(-0.28, y + 1.9, zb - 0.01, zc, ye, sxo)], (3, 3, 5), 0.96)
        bx, by = proj(0.0, y + 2.25, bulbz, zc, ye, sxo)
        if bulbz - zc > NEAR and fl > 0.02:
            glow(c, bx, by, 360 * F / max(bulbz - zc, 0.5) / 160, (255, 226, 160), 0.55 * fl)
            c.drawCircle(bx, by, 7 * F / max(bulbz - zc, 0.5) / 160 + 3, paint((255, 245, 215), min(1.0, fl)))
    # ---- treads, far to near
    for i in range(N - 1, -1, -1):
        if i == FLOOR_I and t < T_F0 + 0.25: continue
        z0 = i * RUN; z1 = z0 + RUN
        if i >= FLOOR_I + 1:
            ap = T_F0 + 0.04 + (i - FLOOR_I - 1) * 0.045
            if t < ap: continue
        if z1 - zc < NEAR: continue
        y = ground_top(i); d = (z0 + z1) / 2 - zc
        L = lum(d, 0.0, 0.06) * fl * (1.0 if i % 2 else 0.9)
        base = (120, 88, 60) if i % 2 else (108, 78, 54)
        pa, pb, pc, pd = proj(-HW, y, max(z0, zc + NEAR), zc, ye, sxo), proj(HW, y, max(z0, zc + NEAR), zc, ye, sxo), proj(HW, y, z1, zc, ye, sxo), proj(-HW, y, z1, zc, ye, sxo)
        quad(c, [pa, pb, pc, pd], col(base, L))
        zs0 = max(z1 - 0.42 * RUN, zc + NEAR)                                      # shadow under the nosing of the tread above
        if zs0 < z1: quad(c, [proj(-HW, y, zs0, zc, ye, sxo), proj(HW, y, zs0, zc, ye, sxo), pc, pd], (0, 0, 0), 0.45)
        # nosing highlight on the near edge of the NEXT tread's riser = the far edge of this one
        c.drawLine(pd[0], pd[1], pc[0], pc[1], paint(col((190, 170, 140), L * 1.2), 1.0, stroke=max(2.0, 0.05 * F / max(z1 - zc, 0.4))))
        # painted step number, lit while it is being counted
        lab = i + 1
        if lab <= 13 or i >= FLOOR_I + 1:
            if lab <= 13: a_on = prog(t, CNT[lab - 1] - 0.9, CNT[lab - 1] - 0.5) * (1 - prog(t, CNT[lab - 1] + 0.2, CNT[lab - 1] + 0.5))
            else: a_on = 0.0
            red = 0.0
            if lab == 14: red = prog(t, T_F, T_F + 0.06)
            if lab >= 14 and t > T_TONIGHT and lab <= 14: red = max(red, 0.55)
            if (a_on > 0.01 or red > 0.01 or (lab <= 13 and t < CNT[-1] + 0.6)) and d > 0.35:
                cxm, cym = proj(0.0, y, z0 + 0.72 * RUN, zc, ye, sxo)
                sz = 0.30 * F / d * 1.5; k_ = clamp_size(sz)
                rr, gg, bb = (255, 70, 70) if red > 0.01 else (240, 236, 220)
                al = max(0.16 + 0.8 * a_on if lab <= 13 else 0.0, red * 0.95) * min(1.0, (d - 0.35) / 0.4)
                c.save(); c.translate(cxm, cym); c.scale(1.0, 0.42)
                text(c, str(lab), 0, 0, k_, (rr, gg, bb), al, stroke=0, shadow=False, blur_glow=(10 if (a_on > 0.3 or red > 0.3) else 0))
                c.restore()
    # ---- handrail on the right (a faint line along the wall)
    prev = None
    for k in range(0, N + 1):
        z = k * RUN
        if z - zc < NEAR: continue
        p = proj(HW - 0.06, -RISE * (z / RUN) + 0.95, z, zc, ye, sxo)
        if prev is not None: c.drawLine(prev[0], prev[1], p[0], p[1], paint(col((130, 118, 96), lum(z - zc, 0, 0.1) * fl), 1.0, stroke=max(1.5, 0.045 * F / max(z - zc, 0.4))))
        prev = p


def clamp_size(s): return max(16.0, min(260.0, s))


# ---- the thing that counts back
def fig_index(t):
    if t < T_BELOW: return None
    u = t - T_BELOW
    if t >= T_BLACK - 0.5: return lerp(14.0, 13.75, e_in(prog(t, T_BLACK - 0.5, T_BLACK - 0.04)))            # it lunges on the black cut
    return max(15.0, 30.0 - u / 0.265) if t < T_FIFTEEN + 0.02 else (15.0 if t < T_FIFTEEN + 0.42 else 14.0)


def draw_figure(c, i, zc, ye, sxo, t, fl):
    z = (i + 0.5) * RUN; y = ground_top(int(i)); d = z - zc
    if d < 0.3: return
    s = F / d
    fx, fy = proj(0.0, y, z, zc, ye, sxo)
    al = min(1.0, prog(t, T_BELOW, T_BELOW + 1.2) * 0.55 + prog(t, T_COUNTING, T_FIFTEEN) * 0.5) * (1.0 if t < T_BLACK else 0.0)
    if al <= 0.01: return
    sway = 0.04 * math.sin(t * 2.3 + i)
    head_y = fy - 2.12 * s; sh_y = fy - 1.78 * s
    c.save(); c.translate(fx + sway * s, 0)
    body = skia.Path(); body.moveTo(-0.17 * s, sh_y); body.lineTo(0.17 * s, sh_y); body.lineTo(0.12 * s, fy - 0.9 * s); body.lineTo(0.11 * s, fy); body.lineTo(-0.11 * s, fy); body.lineTo(-0.12 * s, fy - 0.9 * s); body.close()
    c.drawPath(body, paint(col((120, 118, 112), 0.5 * fl + 0.16), al))
    for sg in (-1, 1):                                                       # arms hanging past the knees
        a = skia.Path(); a.moveTo(sg * 0.17 * s, sh_y + 0.04 * s); a.lineTo(sg * 0.30 * s, fy - 0.72 * s); a.lineTo(sg * 0.27 * s, fy - 0.20 * s)
        c.drawPath(a, paint(col((120, 118, 112), 0.5 * fl + 0.16), al, stroke=max(2.0, 0.07 * s)))
    c.drawOval(skia.Rect(-0.095 * s, head_y, 0.095 * s, head_y + 0.27 * s), paint(col((196, 192, 178), 0.65 * fl + 0.2), al))
    if al > 0.3:
        for sg in (-1, 1): c.drawCircle(sg * 0.032 * s, head_y + 0.12 * s, max(1.2, 0.012 * s), paint((255, 60, 50), al))
    c.restore()
    if d < 6: glow(c, fx, head_y + 0.12 * s, 0.35 * s, (255, 60, 50), 0.18 * al)


def frame(c, t):
    fx = {"bloom": 1.0}
    zc_c = cam_c(t); zc = (zc_c - 0.5) * RUN
    kick = sum(decay(t, tk + 0.06, 13.0) for tk in CNT) + 2.2 * decay(t, T_F, 8.0) + 1.0 * decay(t, T_FIFTEEN, 9.0)
    bob = 0.065 * sum(decay(t, tk + 0.10, 11.0) for tk in CNT) + 0.20 * decay(t, T_F, 9.0)
    ye = EYE - RISE * zc_c - bob + 0.010 * math.sin(t * 0.9)
    sxo = 5.0 * math.sin(t * 0.7) + 9.0 * kick * math.sin(t * 83) * 0.3
    fl = flicker(t)
    c.save()
    c.translate(W / 2, H / 2); c.rotate(0.35 * math.sin(t * 0.6) + 1.6 * decay(t, T_F, 6.0) * math.sin(t * 40) * 0.3); c.translate(-W / 2, -H / 2)
    draw_stairs(c, t, zc, ye, sxo, fl)
    fi = fig_index(t)
    if fi is not None: draw_figure(c, fi, zc, ye, sxo, t, fl)
    c.restore()
    # ---- overlays: counter, slams
    for k, tk in enumerate(CNT):
        nxt = CNT[k + 1] if k + 1 < len(CNT) else tk + 1.3
        slam(c, t, tk - 0.02, nxt - 0.08 if k < 12 else T_KEPT - 0.9, str(k + 1), W / 2, 330, 360, (255, 255, 255), 16)
    slam(c, t, 0.05, T_BELOW - 0.0 if False else 4.1, "13 STEPS", W / 2, 300, 200, (255, 255, 255), 16)
    slam(c, t, at("count"), CNT[0] - 0.05, "COUNT\nWITH ME", W / 2, 460, 170, (255, 70, 70), 16, glowb=18)
    slam(c, t, T_F, T_NO - 0.15, "14", W / 2, 330, 420, (255, 50, 50), 18, glowb=34)
    slam(c, t, T_NO, T_POURED - 0.1, "NO 14TH\nSTEP", W / 2, 360, 170, (255, 255, 255), 16)
    slam(c, t, T_POURED, T_TONIGHT - 0.12, "CONCRETE.", W / 2, 360, 150, (255, 206, 80), 14)
    slam(c, t, T_TONIGHT - 0.02, T_BELOW - 0.1, "TONIGHT", W / 2, 260, 160, (255, 255, 255), 14)
    slam(c, t, at("thirteen", 2) - 0.02, T_BELOW - 0.1, "13", W / 2, 480, 300, (255, 255, 255), 16)
    slam(c, t, T_FIFTEEN, T_BLACK, "15", W / 2, 1000, 460, (255, 40, 40), 18, glowb=40)
    quiet = ((CNT[0] - 0.05, T_KEPT - 0.9), (T_F - 0.02, T_F + 1.0), (T_FIFTEEN - 0.05, TOTAL))
    captions(c, t, CHUNKS, y=1540, quiet=quiet)
    # ---- post fx
    fx["ab"] = 4.0 * kick + (22 * decay(t, T_F, 7) + 16 * decay(t, T_FIFTEEN, 7))
    fx["flash"] = 0.55 * decay(t, T_F, 14) + 0.40 * decay(t, T_FIFTEEN, 12)
    fx["fade"] = 1.0 - prog(t, T_BLACK, T_BLACK + 0.05) if t >= T_BLACK else 1.0
    if t < 0.3: fx["fade"] = min(1.0, t / 0.2)
    return fx


SHEET = [0.3, CNT[0] + 0.5, CNT[5] + 0.5, CNT[12] + 0.5, T_KEPT + 0.9, T_F + 0.08, T_NO + 0.5, T_TONIGHT + 0.8, T_BELOW + 1.0, T_COUNTING + 0.4, T_FIFTEEN + 0.15, T_FIFTEEN + 0.55]
