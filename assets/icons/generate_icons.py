"""
CricPlay — 10 Android app icon generator.

Builds 10 transparent-background PNG app icons (1024 × 1024) using only the
colours of the official CricPlay logo: green (#55C749 / #8ED25B / #2FA937),
red (#C12D2B / #E83B3B) and white.

Usage:
    python3 assets/icons/generate_icons.py

Output:
    assets/icons/cricplay_icon_01.png ... cricplay_icon_10.png   (1024 px)
    assets/icons/512/cricplay_icon_01.png ...                    (512 px)
    assets/icons/preview.png                                     (contact sheet)
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
S = 1024                 # final icon size
SS = 4                   # supersample factor
W = S * SS

# ---------------------------------------------------------------- palette ----
DARK_RED = (0x7A, 0x0B, 0x11)
RED = (0xC1, 0x2D, 0x2B)
RED_HI = (0xE8, 0x3B, 0x3B)
RED_LO = (0x7E, 0x0D, 0x14)
GREEN_DARK = (0x2F, 0xA9, 0x37)
GREEN = (0x55, 0xC7, 0x49)
GREEN_LT = (0x8E, 0xD2, 0x5B)
LIME = (0x9C, 0xDD, 0x6E)
DEEP = (0x1F, 0x7F, 0x2A)
WHITE = (0xFF, 0xFF, 0xFF)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# ---------------------------------------------------------------- helpers ----
class Canvas:
    def __init__(self):
        self.img = Image.new("RGBA", (W, W), (0, 0, 0, 0))

    def add(self, layer):
        self.img = Image.alpha_composite(self.img, layer)

    def save(self, name):
        out = self.img.resize((S, S), Image.LANCZOS)
        os.makedirs(os.path.join(OUT_DIR, "512"), exist_ok=True)
        out.save(os.path.join(OUT_DIR, "512", name), "PNG", optimize=True)
        out.resize((512, 512), Image.LANCZOS).save(
            os.path.join(OUT_DIR, "512", name), "PNG", optimize=True)
        out.save(os.path.join(OUT_DIR, name), "PNG", optimize=True)
        return os.path.join(OUT_DIR, name)


def _interp(stops, t):
    t = max(0.0, min(1.0, t))
    for i in range(len(stops) - 1):
        p0, c0 = stops[i]
        p1, c1 = stops[i + 1]
        if p0 <= t <= p1:
            f = 0 if p1 == p0 else (t - p0) / (p1 - p0)
            return tuple(int(round(c0[k] + (c1[k] - c0[k]) * f)) for k in range(4))
    return stops[-1][1]


def mask_of(fn):
    m = Image.new("L", (W, W), 0)
    fn(ImageDraw.Draw(m))
    return m


def gradient(mask, stops, mode="diag"):
    """Gradient (RGB from stops) clipped to `mask`."""
    n = 640
    px = Image.new("RGBA", (n, n))
    p = px.load()
    for y in range(n):
        for x in range(n):
            t = (x + y) / (2 * (n - 1)) if mode == "diag" else (
                y / (n - 1) if mode == "v" else x / (n - 1))
            p[x, y] = _interp(stops, t)
    g = px.resize((W, W), Image.BICUBIC)
    a = g.getchannel("A").point(lambda v: 255 if v > 0 else 0)
    a = Image.composite(mask, Image.new("L", (W, W), 0), a)
    g.putalpha(a)
    return g


def flat(color, mask, blur=0):
    lyr = Image.new("RGBA", (W, W), color[:3] + (0,))
    lyr.putalpha(mask)
    if blur:
        lyr = lyr.filter(ImageFilter.GaussianBlur(blur * SS))
        lyr = clip(lyr, mask)
    return lyr


def clip_mask(m, mask):
    """Clip an L-mode mask by another mask -> L mask."""
    m = m.convert("L")
    return Image.composite(m, Image.new("L", (W, W), 0), mask)


def clip(layer, mask):
    """Clip an RGBA layer's alpha by a mask."""
    layer.putalpha(clip_mask(layer.getchannel("A"), mask))
    return layer


def drop_shadow(mask, offset=(0, 20), blur=28, opacity=95, color=(12, 30, 15)):
    softened = mask.filter(ImageFilter.GaussianBlur(blur * SS))
    sh = Image.new("RGBA", (W, W), color + (0,))
    sh.putalpha(softened.point(lambda v: int(v * opacity / 255)))
    out = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    out.alpha_composite(sh, (int(offset[0] * SS), int(offset[1] * SS)))
    return out


def glow(mask, color, blur=50, opacity=120):
    g = mask.filter(ImageFilter.GaussianBlur(blur * SS))
    lyr = Image.new("RGBA", (W, W), color + (0,))
    lyr.putalpha(g.point(lambda v: int(v * opacity / 255)))
    return lyr


def disc(cx, cy, r):
    return mask_of(lambda d: d.ellipse(
        [(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS], fill=255))


def squircle(pad=52, radius=260):
    return mask_of(lambda d: d.rounded_rectangle(
        [pad * SS, pad * SS, (S - pad) * SS, (S - pad) * SS],
        radius=radius * SS, fill=255))


def inner_highlight(mask, opacity=110, inset=10, blur=18):
    """Soft white light along the top edge of a shape."""
    er = mask.filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(blur * SS))
    halo = Image.eval(er, lambda v: max(0, v - 120) * 2)
    outp = Image.new("RGBA", (W, W), WHITE + (0,))
    outp.putalpha(halo.point(lambda v: min(255, int(v * opacity / 255))))
    # keep only the top half
    top = mask_of(lambda d: d.rectangle([0, 0, W, 470 * SS], fill=255))
    return clip(outp, top)


def text(txt, size, pos, color=WHITE, stroke=0, stroke_fill=None,
         font_path=FONT_BOLD, shadow=None):
    lyr = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(lyr)
    f = ImageFont.truetype(font_path, size * SS)
    d.text((pos[0] * SS, pos[1] * SS), txt, font=f, fill=color, anchor="mm",
           stroke_width=stroke * SS, stroke_fill=stroke_fill)
    return lyr


# ------------------------------------------------------------------- ball ----
def ball(c, cx, cy, r, seam=True, seam_color=WHITE, glow_color=None,
         gloss=True, stitches=5):
    """The CricPlay red cricket ball."""
    m = disc(cx, cy, r)
    if glow_color:
        c.add(glow(m, glow_color, blur=38, opacity=120))
    c.add(drop_shadow(m, (0, 14), 22, 85))
    c.add(gradient(m, [(0.0, RED_HI + (255,)), (0.38, RED + (255,)),
                       (0.75, RED_LO + (255,)), (1.0, DARK_RED + (255,))]))

    if gloss:
        gm = Image.new("L", (W, W), 0)
        gd = ImageDraw.Draw(gm)
        gd.ellipse([(cx - r * 0.70) * SS, (cy - r * 0.90) * SS,
                    (cx + r * 0.36) * SS, (cy - r * 0.06) * SS], fill=78)
        gm = gm.filter(ImageFilter.GaussianBlur(16 * SS))
        gm = clip_mask(gm, m)
        c.add(flat(WHITE, gm))

    if seam:
        lo, hi = (cx - r * 0.60, cy + r * 0.56), (cx + r * 0.60, cy - r * 0.56)
        groove = mask_of(lambda d: d.line([(lo[0] * SS, lo[1] * SS), (hi[0] * SS, hi[1] * SS)],
                                          fill=255, width=int(r * 0.26 * SS)))
        groove = clip_mask(groove.filter(ImageFilter.GaussianBlur(3 * SS)), m)
        c.add(flat(DARK_RED, groove.point(lambda v: int(v * 0.38))))

        st = Image.new("L", (W, W), 0)
        sd = ImageDraw.Draw(st)
        if stitches:
            ang = math.degrees(math.atan2(lo[1] - hi[1], lo[0] - hi[0]))
            length = math.hypot(hi[0] - lo[0], hi[1] - lo[1])
            mid = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
            for i in range(stitches):
                t = (i + 0.5) / stitches - 0.5
                x = mid[0] + math.cos(math.radians(ang)) * length * t * 0.92
                y = mid[1] + math.sin(math.radians(ang)) * length * t * 0.92
                pl = ang + 90
                dx = math.cos(math.radians(pl)) * r * 0.15
                dy = math.sin(math.radians(pl)) * r * 0.15
                sd.line([((x - dx) * SS, (y - dy) * SS), ((x + dx) * SS, (y + dy) * SS)],
                        fill=255, width=max(2, int(r * 0.030 * SS)))
        else:
            sd.line([(lo[0] * SS, lo[1] * SS), (hi[0] * SS, hi[1] * SS)],
                    fill=255, width=max(2, int(r * 0.05 * SS)))
        st = clip_mask(st.filter(ImageFilter.GaussianBlur(1 * SS)), m)
        c.add(flat(seam_color, st))

    # rim light
    rim = mask_of(lambda d: d.ellipse([(cx - r) * SS, (cy - r) * SS,
                                       (cx + r) * SS, (cy + r) * SS],
                                      outline=255, width=int(4 * SS)))
    rim = rim.filter(ImageFilter.GaussianBlur(1.5 * SS))
    lyr = flat(WHITE, rim)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.22)))
    c.add(lyr)


def ribbon_mask(cx, cy, r, thick, start, end):
    """Annulus sector with rounded end caps -> L mask (a clean 'swoosh')."""
    box = [(cx - r) * SS, (cy - r) * SS, (cx + r) * SS, (cy + r) * SS]
    m = mask_of(lambda d: d.arc(box, start=start, end=end, fill=255,
                                width=int(thick * SS)))
    rm = r - thick / 2
    caps = Image.new("L", (W, W), 0)
    cd = ImageDraw.Draw(caps)
    for a in (start, end):
        x = cx + rm * math.cos(math.radians(a))
        y = cy + rm * math.sin(math.radians(a))
        cd.ellipse([(x - thick / 2) * SS, (y - thick / 2) * SS,
                    (x + thick / 2) * SS, (y + thick / 2) * SS], fill=255)
    return Image.composite(m, caps, caps.point(lambda v: 255))


def ribbon(cx, cy, r, thick, start, end, alpha=255):
    m = ribbon_mask(cx, cy, r, thick, start, end)
    return gradient(m, [(0.0, GREEN_LT + (alpha,)), (0.5, GREEN + (alpha,)),
                        (1.0, GREEN_DARK + (alpha,))])


# ----------------------------------------------------------------- icon 1 ----
def icon_01():
    """Flat mark: red ball with a bold white C and dashed seam."""
    c = Canvas()
    ball(c, 512, 512, 396)
    c.add(text("C", 520, (500, 500)))
    return c.save("cricplay_icon_01.png")


# ----------------------------------------------------------------- icon 2 ----
def icon_02():
    """Green gradient squircle with logo swoosh + red ball + C."""
    c = Canvas()
    sq = squircle(52, 262)
    c.add(drop_shadow(sq, (0, 24), 28, 100))
    c.add(gradient(sq, [(0.0, LIME + (255,)), (0.34, GREEN + (255,)),
                        (0.74, GREEN_DARK + (255,)), (1.0, DEEP + (255,))]))
    wave = mask_of(lambda d: (d.ellipse([-420 * SS, 620 * SS, 720 * SS, 1300 * SS], fill=255),
                              d.ellipse([260 * SS, 720 * SS, 1420 * SS, 1340 * SS], fill=255)))
    lyr = flat(WHITE, wave, 10)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.28)))
    c.add(clip(lyr, sq))
    sweep = mask_of(lambda d: d.ellipse([-420 * SS, -640 * SS, 1300 * SS, 420 * SS], fill=255))
    lyr = flat(WHITE, sweep, 20)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.12)))
    c.add(clip(lyr, sq))
    ball(c, 512, 470, 288)
    c.add(text("C", 392, (512, 460)))
    return c.save("cricplay_icon_02.png")


# ----------------------------------------------------------------- icon 3 ----
def icon_03():
    """Ball + play button ring (streaming)."""
    c = Canvas()
    ball(c, 512, 512, 392, seam=False)
    ring = mask_of(lambda d: d.ellipse([128 * SS, 128 * SS, 896 * SS, 896 * SS],
                                       outline=255, width=int(44 * SS)))
    c.add(flat(WHITE, ring))
    tri = [(586, 372), (586, 652), (812, 512)]
    c.add(flat(WHITE, mask_of(lambda d: d.polygon([(x * SS, y * SS) for x, y in tri],
                                                 fill=255)), 0.6))
    return c.save("cricplay_icon_03.png")


# ----------------------------------------------------------------- icon 4 ----
def icon_04():
    """Wickets + bails + red ball on a green squircle."""
    c = Canvas()
    sq = squircle(52, 262)
    c.add(drop_shadow(sq, (0, 24), 28, 100))
    c.add(gradient(sq, [(0.0, (0x93, 0xD8, 0x60, 255)), (0.42, GREEN + (255,)),
                        (1.0, (0x24, 0x8E, 0x2D, 255))]))
    hl = flat(WHITE, mask_of(lambda d: d.ellipse(
        [-300 * SS, -520 * SS, 1200 * SS, 380 * SS], fill=255)), 18)
    hl.putalpha(hl.getchannel("A").point(lambda v: int(v * 0.16)))
    c.add(clip(hl, sq))

    for x in (352, 512, 672):
        stump = mask_of(lambda d, x=x: d.rounded_rectangle(
            [(x - 34) * SS, 452 * SS, (x + 34) * SS, 848 * SS],
            radius=34 * SS, fill=255))
        c.add(clip(flat(WHITE, stump), sq))
    c.add(clip(flat(WHITE, mask_of(lambda d: (
        d.rounded_rectangle([246 * SS, 372 * SS, 486 * SS, 420 * SS], radius=24 * SS, fill=255),
        d.rounded_rectangle([538 * SS, 372 * SS, 778 * SS, 420 * SS], radius=24 * SS, fill=255)))),
        sq))
    c.add(drop_shadow(disc(806, 268, 118), (0, 10), 16, 90))
    ball(c, 806, 268, 118)
    return c.save("cricplay_icon_04.png")


# ----------------------------------------------------------------- icon 5 ----
def icon_05():
    """Ball wrapped by the green swoosh (logo motion)."""
    c = Canvas()
    c.img = Image.alpha_composite(c.img, ribbon(512, 520, 372, 104, 112, 340))
    c.add(glow(ribbon_mask(512, 520, 372, 104, 112, 340), GREEN, 26, 80))
    ball(c, 500, 524, 300)
    c.add(text("C", 324, (500, 516)))
    return c.save("cricplay_icon_05.png")


# ----------------------------------------------------------------- icon 6 ----
def icon_06():
    """Light / minimal: white squircle, green ring, red ball, C."""
    c = Canvas()
    sq = squircle(52, 268)
    c.add(drop_shadow(sq, (0, 20), 26, 80))
    c.add(gradient(sq, [(0.0, WHITE + (255,)), (1.0, (0xE7, 0xF5, 0xE4, 255))], "v"))
    ring = mask_of(lambda d: d.ellipse([148 * SS, 148 * SS, 876 * SS, 876 * SS],
                                       outline=255, width=int(52 * SS)))
    c.add(clip(gradient(ring, [(0.0, LIME + (255,)), (0.45, GREEN + (255,)),
                               (1.0, GREEN_DARK + (255,))]), sq))
    lyr = flat(WHITE, mask_of(lambda d: d.ellipse(
        [-200 * SS, -420 * SS, 1100 * SS, 320 * SS], fill=255)), 18)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.55)))
    c.add(clip(lyr, sq))
    ball(c, 512, 512, 250)
    c.add(text("C", 328, (510, 504)))
    return c.save("cricplay_icon_06.png")


# ----------------------------------------------------------------- icon 7 ----
def icon_07():
    """Dark glass squircle with neon green rings and a glowing ball."""
    c = Canvas()
    sq = squircle(52, 258)
    c.add(drop_shadow(sq, (0, 24), 30, 120))
    c.add(gradient(sq, [(0.0, (0x24, 0x7A, 0x2E, 255)), (0.5, (0x11, 0x33, 0x1D, 255)),
                        (1.0, (0x07, 0x12, 0x0C, 255))]))
    for r, op, wd, a0, a1 in ((408, 210, 18, 196, 340), (352, 120, 10, 205, 320),
                              (456, 90, 7, 210, 300)):
        arc = ribbon_mask(512, 512, r, wd, a0, a1)
        c.add(clip(glow(arc, GREEN_LT, 24, 150), sq))
        lyr = flat(WHITE, arc, 1)
        lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * op / 255)))
        c.add(clip(lyr, sq))
    ball(c, 512, 512, 262, glow_color=GREEN_LT)
    c.add(text("C", 344, (510, 506)))
    return c.save("cricplay_icon_07.png")


# ----------------------------------------------------------------- icon 8 ----
def icon_08():
    """Green C monogram with the red ball in its opening (fully transparent)."""
    c = Canvas()
    ring = mask_of(lambda d: d.ellipse([188 * SS, 188 * SS, 836 * SS, 836 * SS],
                                       outline=255, width=int(132 * SS)))
    gap = mask_of(lambda d: d.polygon([(500 * SS, 300 * SS), (960 * SS, 300 * SS),
                                       (960 * SS, 720 * SS), (500 * SS, 720 * SS)],
                                      fill=255))
    cmono = Image.composite(Image.new("L", (W, W), 0), ring, gap)
    c.add(drop_shadow(cmono, (0, 16), 24, 95, (10, 48, 16)))
    c.add(gradient(cmono, [(0.0, LIME + (255,)), (0.40, GREEN + (255,)),
                           (1.0, GREEN_DARK + (255,))]))
    hl = mask_of(lambda d: d.arc([220 * SS, 220 * SS, 804 * SS, 804 * SS],
                                 start=110, end=250, fill=255, width=int(24 * SS)))
    lyr = flat(WHITE, clip_mask(hl, cmono), 6)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.45)))
    c.add(lyr)
    ball(c, 690, 512, 126)
    return c.save("cricplay_icon_08.png")


# ----------------------------------------------------------------- icon 9 ----
def icon_09():
    """Speed ball: red ball with green motion trails."""
    c = Canvas()
    bars = [(90, 306, 78, 150), (128, 372, 96, 205), (74, 268, 68, 115)]
    ys = (408, 512, 614)
    for (x0, w, h, a), y in zip(bars, ys):
        tr = mask_of(lambda d, x0=x0, w=w, h=h, y=y: d.rounded_rectangle(
            [x0 * SS, (y - h / 2) * SS, (x0 + w) * SS, (y + h / 2) * SS],
            radius=(h / 2) * SS, fill=255))
        c.add(gradient(tr, [(0.0, GREEN_LT + (a,)), (1.0, GREEN_DARK + (a,))], "h"))
    ball(c, 704, 512, 292)
    c.add(text("C", 366, (704, 504)))
    return c.save("cricplay_icon_09.png")


# ---------------------------------------------------------------- icon 10 ----
def icon_10():
    """Crest badge: green shield, white C monogram, red ball."""
    c = Canvas()
    pts = [(512, 92), (890, 214), (890, 528), (512, 940), (134, 528), (134, 214)]
    shield = mask_of(lambda d: d.polygon([(x * SS, y * SS) for x, y in pts], fill=255))
    shield = shield.filter(ImageFilter.GaussianBlur(8 * SS)).point(
        lambda v: 255 if v > 100 else 0)
    c.add(drop_shadow(shield, (0, 24), 30, 115))
    c.add(gradient(shield, [(0.0, (0x92, 0xD8, 0x5F, 255)), (0.40, GREEN + (255,)),
                            (1.0, (0x1E, 0x7E, 0x29, 255))]))
    border = mask_of(lambda d: d.line(
        [(x * SS, y * SS) for x, y in pts] + [(pts[0][0] * SS, pts[0][1] * SS)],
        fill=255, width=int(20 * SS), joint="curve"))
    lyr = flat(WHITE, clip_mask(border, shield))
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.55)))
    c.add(lyr)
    lyr = flat(WHITE, mask_of(lambda d: d.ellipse(
        [-200 * SS, -420 * SS, 1100 * SS, 340 * SS], fill=255)), 16)
    lyr.putalpha(lyr.getchannel("A").point(lambda v: int(v * 0.18)))
    c.add(clip(lyr, shield))

    ring = mask_of(lambda d: d.ellipse([262 * SS, 268 * SS, 762 * SS, 768 * SS],
                                       outline=255, width=int(96 * SS)))
    gap = mask_of(lambda d: d.polygon([(500 * SS, 330 * SS), (820 * SS, 330 * SS),
                                       (820 * SS, 700 * SS), (500 * SS, 700 * SS)],
                                      fill=255))
    cmono = Image.composite(Image.new("L", (W, W), 0), ring, gap)
    c.add(flat(WHITE, cmono, 1))
    ball(c, 668, 500, 112)
    return c.save("cricplay_icon_10.png")


# ------------------------------------------------------------------ sheet ----
def preview(files):
    cols, cell, pad = 5, 300, 26
    w = cols * (cell + pad) + pad
    rows = math.ceil(len(files) / cols)
    sheet = Image.new("RGBA", (w, rows * (cell + pad) + pad), (10, 26, 14, 255))
    d = ImageDraw.Draw(sheet)
    for y in range(0, sheet.height, 50):
        d.rectangle([0, y, w, y + 25], fill=(15, 34, 19, 255))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA").resize((cell, cell), Image.LANCZOS)
        sheet.alpha_composite(im, (pad + (i % cols) * (cell + pad),
                                   pad + (i // cols) * (cell + pad)))
    p = os.path.join(OUT_DIR, "preview.png")
    sheet.convert("RGB").save(p, "PNG")
    return p


if __name__ == "__main__":
    fns = [icon_01, icon_02, icon_03, icon_04, icon_05,
           icon_06, icon_07, icon_08, icon_09, icon_10]
    files = [fn() for fn in fns]
    for f in files:
        print("wrote", os.path.relpath(f, OUT_DIR))
    print("wrote", os.path.relpath(preview(files), OUT_DIR))
