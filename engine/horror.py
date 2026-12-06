"""Shared helpers for the dark-horror shorts (Skia + numpy, free): easing, paint/text/glow helpers, film post (bloom, aberration, grain, vignette)."""
import math, random
import numpy as np
import skia
import cv2

W, H, FPS = 1080, 1920, 30


# ------------------------------------------------------------------ small helpers
def cl(x, a=0.0, b=1.0): return a if x < a else b if x > b else x
def lerp(a, b, k): return a + (b - a) * k
def prog(t, a, b): return cl((t - a) / (b - a)) if b != a else (1.0 if t >= a else 0.0)
def smooth(x): x = cl(x); return x * x * (3 - 2 * x)
def e_out(x): return 1 - (1 - cl(x)) ** 3
def e_io(x): x = cl(x); return x * x * x * (x * (x * 6 - 15) + 10)
def e_back(x, s=1.7):
    x = cl(x); c3 = s + 1
    return 1 + c3 * (x - 1) ** 3 + s * (x - 1) ** 2
def decay(t, t0, k=8.0): return math.exp(-k * (t - t0)) if t >= t0 else 0.0
def mixc(a, b, k): return tuple(lerp(x, y, k) for x, y in zip(a, b))


def ci(r, g, b, a=1.0):
    return skia.ColorSetARGB(int(255 * cl(a)), int(cl(r, 0, 255)), int(cl(g, 0, 255)), int(cl(b, 0, 255)))


def paint(rgb=(0, 0, 0), a=1.0, stroke=None, blur=0.0, blend=None, shader=None, round_=True):
    p = skia.Paint(AntiAlias=True)
    if shader is not None: p.setShader(shader)
    else: p.setColor(ci(*rgb, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style); p.setStrokeWidth(stroke)
        if round_: p.setStrokeCap(skia.Paint.kRound_Cap); p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur: p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if blend is not None: p.setBlendMode(blend)
    return p


_PATH = skia.Path()
def quad(c, pts, rgb, a=1.0, **kw):
    _PATH.reset(); _PATH.moveTo(*pts[0])
    for q in pts[1:]: _PATH.lineTo(*q)
    _PATH.close(); c.drawPath(_PATH, paint(rgb, a, **kw))


def glow(c, x, y, r, rgb, a=0.5, blend=skia.BlendMode.kPlus):
    if r < 1 or a <= 0.003: return
    sh = skia.GradientShader.MakeRadial((x, y), r, [ci(*rgb, a), ci(*rgb, a * 0.35), ci(*rgb, 0)], [0, 0.35, 1])
    c.drawCircle(x, y, r, paint(shader=sh, blend=blend))


def vgrad(c, x0, y0, x1, y1, top, bot, a_top=1.0, a_bot=1.0):
    sh = skia.GradientShader.MakeLinear([(0, y0), (0, y1)], [ci(*top, a_top), ci(*bot, a_bot)])
    c.drawRect(skia.Rect(x0, y0, x1, y1), paint(shader=sh))


_fonts = {}
def font(path, size):
    key = (path, int(size))
    if key not in _fonts:
        f = skia.Font(skia.Typeface.MakeFromFile(path), int(size)); f.setSubpixel(True); _fonts[key] = f
    return _fonts[key]

ANTON = "/usr/share/fonts/truetype/google-fonts/ofl/anton/Anton-Regular.ttf"
POP = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"


def text(c, s, x, y, size, rgb=(255, 255, 255), a=1.0, stroke=0, scale=1.0, rot=0.0, fnt=ANTON, shadow=True, lead=1.02, blur_glow=0):
    """centred multi-line text, (x,y) = block centre"""
    if a <= 0.004 or scale <= 0.001: return
    f = font(fnt, size); lines = s.split("\n")
    c.save(); c.translate(x, y); c.rotate(rot); c.scale(scale, scale)
    tot = (len(lines) - 1) * size * lead
    for i, ln in enumerate(lines):
        w = f.measureText(ln); yy = -tot / 2 + i * size * lead + size * 0.36
        if blur_glow: c.drawString(ln, -w / 2, yy, f, paint(rgb, a * 0.7, blur=blur_glow))
        if shadow: c.drawString(ln, -w / 2 + 4, yy + 10, f, paint((0, 0, 0), 0.45 * a))
        if stroke: c.drawString(ln, -w / 2, yy, f, paint((0, 0, 0), a, stroke=stroke))
        c.drawString(ln, -w / 2, yy, f, paint(rgb, a))
    c.restore()


# ------------------------------------------------------------------ post (numpy): bloom, aberration, grade, grain, vignette
_rs = np.random.RandomState(5)
_GRAIN = [(_rs.standard_normal((H, W, 1)) * 7.0).astype(np.float32) for _ in range(6)]
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_VIG = (1.0 - 0.62 * np.clip((((_xx - W / 2) / (W * 0.62)) ** 2 + ((_yy - H / 2) / (H * 0.62)) ** 2), 0, 1) ** 1.25)[..., None].astype(np.float32)


def post(img_bgra, fx, frame):
    a = img_bgra[..., :3].astype(np.float32)                      # BGR 0..255
    if fx.get("whip", 0) > 1:
        k = int(fx["whip"]) | 1
        a = cv2.blur(a, (k, 1))
    if fx.get("vblur", 0) > 1:
        k = int(fx["vblur"]) | 1
        a = cv2.blur(a, (1, k))
    # bloom
    small = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    hl = np.clip(small - 120.0, 0, None) * 1.25
    b1 = cv2.GaussianBlur(hl, (0, 0), 7); b2 = cv2.GaussianBlur(hl, (0, 0), 22)
    bl = cv2.resize(b1 * 0.55 + b2 * 0.65, (W, H), interpolation=cv2.INTER_LINEAR) * fx.get("bloom", 1.0)
    a += bl
    ab = int(round(fx.get("ab", 0)))
    if ab >= 1:
        a[..., 0] = np.roll(a[..., 0], ab, axis=1); a[..., 2] = np.roll(a[..., 2], -ab, axis=1)
    a *= _VIG
    # grade: cold shadows, slightly crushed
    a[..., 0] += 5.0; a[..., 1] += 2.0
    a = (a - 128) * 1.06 + 128 - 6
    if fx.get("flash", 0) > 0.003: a += 255.0 * fx["flash"]
    fd = fx.get("fade", 1.0)
    if fd < 1: a *= fd
    g = _GRAIN[frame % 6]
    sx = (frame * 37) % 97; sy = (frame * 53) % 89
    g = np.roll(np.roll(g, sx, axis=1), sy, axis=0)
    a += g * (0.6 + 0.4 * (1 - np.clip(a.mean(axis=2, keepdims=True) / 200, 0, 1)))
    return np.clip(a, 0, 255).astype(np.uint8)


# ------------------------------------------------------------------ word anchors, slams and captions (shared by the horror shorts)
import re, json, os


class Words:
    """words.json -> at("word", n, end, off) absolute seconds; seq(start_phrase, count) -> the next `count` words after a phrase"""
    def __init__(self, path):
        self.w = json.load(open(path))
    @staticmethod
    def _n(x): return re.sub(r"[^a-z0-9']", "", x.lower())
    def at(self, word, n=0, end=False, off=0.0):
        k = 0
        for w, s, e in self.w:
            if self._n(w) == self._n(word):
                if k == n: return (e if end else s) + off
                k += 1
        raise KeyError((word, n))
    def after(self, phrase, count):
        toks = [self._n(x) for x in phrase.split()]
        for i in range(len(self.w) - len(toks) + 1):
            if [self._n(x[0]) for x in self.w[i:i + len(toks)]] == toks:
                return [x[1] for x in self.w[i + len(toks): i + len(toks) + count]]
        raise KeyError(phrase)


def slam(c, t, t0, t1, s, x, y, size, rgb=(255, 255, 255), stroke=14, rot=0.0, glowb=0):
    if not (t0 <= t < t1): return
    u = t - t0
    sc = 1.0 + 1.1 * (1 - e_out(prog(u, 0, 0.16)))
    a = min(1.0, u / 0.05) * (1 - prog(t, t1 - 0.14, t1))
    dx = 7 * math.sin(u * 90) * decay(u, 0, 9); dy = 6 * math.cos(u * 77) * decay(u, 0, 9)
    text(c, s, x + dx, y + dy, size, rgb, a, stroke=stroke, scale=sc, rot=rot, blur_glow=glowb)


def chunks_of(words, maxc=13):
    out, cur, n = [], [], 0
    for w, s, e in words:
        cur.append((w, s, e)); n += len(w) + 1
        if n >= maxc or w[-1] in ".?!" or (w[-1] == "," and n >= 8): out.append(cur); cur = []; n = 0
    if cur: out.append(cur)
    return out


def captions(c, t, chunks, y=1510, size=78, quiet=()):
    if any(a <= t < b for a, b in quiet): return
    for i, ch in enumerate(chunks):
        t0 = ch[0][1]; t1 = chunks[i + 1][0][1] if i + 1 < len(chunks) else ch[-1][2] + 0.4
        t1 = min(t1, ch[-1][2] + 0.5)
        if i + 1 < len(chunks) and chunks[i + 1][0][1] - ch[-1][2] < 0.5: t1 = chunks[i + 1][0][1] - 0.02
        if not (t0 - 0.02 <= t < t1): continue
        f = font(POP, size); txt = [w[0].upper() for w in ch]
        sp = f.measureText(" ") + 8; ws = [f.measureText(x) for x in txt]; tot = sum(ws) + sp * (len(ws) - 1)
        k = e_back(prog(t, t0 - 0.02, t0 + 0.14), 1.4)
        c.save(); c.translate(W / 2, y); c.scale(0.86 + 0.14 * k, 0.86 + 0.14 * k)
        xx = -tot / 2
        for j, (w, wd) in enumerate(zip(ch, ws)):
            nxt = ch[j + 1][1] if j + 1 < len(ch) else t1
            act = w[1] - 0.02 <= t < nxt
            col = (255, 206, 80) if act else (255, 255, 255)
            sc = 1.0 + (0.09 * math.sin(math.pi * prog(t, w[1], w[1] + 0.16)) if act else 0)
            c.save(); c.translate(xx + wd / 2, 0); c.scale(sc, sc)
            c.drawString(txt[j], -wd / 2 + 3, size * 0.36 + 8, f, paint((0, 0, 0), 0.5))
            c.drawString(txt[j], -wd / 2, size * 0.36, f, paint((0, 0, 0), 1.0, stroke=13))
            c.drawString(txt[j], -wd / 2, size * 0.36, f, paint(col))
            c.restore(); xx += wd + sp
        c.restore()


def e_in(x): x = cl(x); return x * x * x
