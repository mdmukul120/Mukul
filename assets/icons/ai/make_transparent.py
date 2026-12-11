"""Turn the AI icons (white background) into normalized transparent PNGs.

1. key out the near-white background (flood-fill from the frame)
2. keep enclosed white details (letter cores, shine) opaque
3. kill the AI's soft grey drop-shadow residue
4. feather + un-premultiply the fringe so there is no white halo
5. crop to the artwork and re-centre on a 1024² canvas at 84% scale
"""
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

SRC = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(SRC, "transparent")
S512 = os.path.join(SRC, "transparent", "512")
os.makedirs(S512, exist_ok=True)

CANVAS = 1024
FIT = 0.84


def matte(path, thresh=240, chroma=12, feather=1.3):
    im = Image.open(path).convert("RGB")
    a = np.asarray(im).astype(np.float32)
    mn, mx = a.min(axis=2), a.max(axis=2)
    white = (mn >= thresh) & ((mx - mn) <= chroma)

    lab, _ = ndimage.label(white)
    border = set(lab[0, :]) | set(lab[-1, :]) | set(lab[:, 0]) | set(lab[:, -1])
    border.discard(0)
    bg = np.isin(lab, list(border))

    # only clearly non-white pixels count as artwork (drops faint AI shadows)
    solid = (mn < 234) | ((mx - mn) > 20)
    content = ((~bg) & solid).astype(np.uint8)
    lab2, _ = ndimage.label(content)
    sizes = ndimage.sum(content, lab2, range(1, lab2.max() + 1))
    keep = [i + 1 for i, s in enumerate(sizes) if s > 400]
    content = np.isin(lab2, keep).astype(np.uint8)
    content = ndimage.binary_fill_holes(content).astype(np.uint8)
    content = ndimage.binary_closing(content, np.ones((3, 3))).astype(np.uint8)
    # keep only the significant blobs (drops AI smudges/stray streaks)
    lab3, n3 = ndimage.label(content)
    if n3:
        sz = ndimage.sum(content, lab3, range(1, n3 + 1))
        keep3 = [k + 1 for k, v in enumerate(sz) if v >= sz.max() * 0.02]
        content = np.isin(lab3, keep3).astype(np.uint8)

    alpha = (content * 255).astype(np.uint8)
    am = Image.fromarray(alpha, "L").filter(ImageFilter.GaussianBlur(feather))
    core = Image.fromarray(content * 255, "L").filter(ImageFilter.MinFilter(3))
    am = Image.composite(Image.new("L", im.size, 255), am, core)
    al = np.asarray(am).astype(np.float32) / 255.0

    # drop grey drop-shadow residue: desaturated AND mid/mid-bright (a white
    # highlight is much brighter, the artwork itself is saturated)
    residue = (mn > 195) & ((mx - mn) < 22) & (al < 0.92)
    al[residue] *= 0.06
    al = np.clip(al * 1.04, 0, 1)
    al[al < 0.02] = 0

    # un-premultiply (artwork was composited over pure white)
    safe = np.maximum(al[..., None], 1e-3)
    rgb = (a - 255.0 * (1.0 - al[..., None])) / safe
    rgb = np.clip(rgb, 0, 255)
    return Image.fromarray(np.dstack([rgb, al * 255]).astype(np.uint8), "RGBA")


def normalize(img, crop=True):
    if not crop:
        bbox = img.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
        art = img.crop(bbox)
        art = art.resize((round(art.width * CANVAS * FIT / max(art.size)),
                          round(art.height * CANVAS * FIT / max(art.size))), Image.LANCZOS)
        out = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
        out.alpha_composite(art, ((CANVAS - art.width) // 2, (CANVAS - art.height) // 2))
        return out
    bbox = img.getchannel("A").point(lambda v: 255 if v > 12 else 0).getbbox()
    if not bbox:
        return img.resize((CANVAS, CANVAS), Image.LANCZOS)
    art = img.crop(bbox)
    w, h = art.size
    scale = (CANVAS * FIT) / max(w, h)
    art = art.resize((max(1, round(w * scale)), max(1, round(h * scale))),
                     Image.LANCZOS)
    out = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    out.alpha_composite(art, ((CANVAS - art.width) // 2, (CANVAS - art.height) // 2))
    return out


def preview(files, path):
    cell, pad, cols = 300, 24, 5
    rows = (len(files) + cols - 1) // cols
    w = cols * (cell + pad) + pad
    sheet = Image.new("RGBA", (w, rows * (cell + pad) + pad), (12, 32, 18, 255))
    for i, f in enumerate(files):
        im = Image.open(f).convert("RGBA").resize((cell, cell), Image.LANCZOS)
        sheet.alpha_composite(im, (pad + (i % cols) * (cell + pad),
                                   pad + (i // cols) * (cell + pad)))
    sheet.convert("RGB").save(path, "PNG")


def squircle_alpha(img):
    """Fallback for a white-on-white tile: keep the tile, paint its white body
    artificially so the shape reads on any background."""
    x0, y0, x1, y1, rp = WHITE_TILES[6]
    r = int(min(x1 - x0, y1 - y0) * rp)
    body = Image.new("RGBA", img.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(body)
    # vertical ivory -> mint-white gradient
    for yy in range(y0, y1):
        t = (yy - y0) / max(1, (y1 - y0))
        col = (int(252 - 6 * t), int(252 - 2 * t), int(250 - 10 * t), 255)
        bd.line([(x0, yy), (x1, yy)], fill=col)
    tile = Image.new("L", img.size, 0)
    ImageDraw.Draw(tile).rounded_rectangle([x0, y0, x1 - 1, y1 - 1],
                                           radius=r, fill=255)
    body.putalpha(tile)
    # bevel: soft inner shadow at the bottom, highlight on top
    sh = Image.new("RGBA", img.size, (150, 170, 150, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([x0, y0 + 14, x1 - 1, y1 - 1], radius=r,
                         outline=(0, 0, 0, 26), width=10)
    sh = sh.filter(ImageFilter.GaussianBlur(6))
    body = Image.alpha_composite(body, sh)
    # keep only the original artwork (ball, ring, letter) from the matte
    art = img.copy()
    keep = Image.new("L", img.size, 0)
    ImageDraw.Draw(keep).ellipse([232, 250, 800, 830], fill=255)
    keep = keep.filter(ImageFilter.GaussianBlur(2))
    art.putalpha(Image.composite(art.getchannel("A"), Image.new("L", img.size, 0), keep))
    out = Image.alpha_composite(body, art)
    out.putalpha(Image.composite(out.getchannel("A"), Image.new("L", img.size, 0), tile))
    return out


WHITE_TILES = {6: (66, 62, 958, 962, 0.235)}   # i: (x0, y0, x1, y1, radius%)

# paint-out boxes (i: list of (x0, y0, x1, y1)) for stray AI drop-shadow smudges
ERASE = {3: [(0, 0, 700, 150), (640, 0, 1024, 90)], 8: [(0, 940, 720, 1024)]}


if __name__ == "__main__":
    files = []
    for i in range(1, 11):
        name = f"ai_icon_{i:02d}.png"
        im = matte(os.path.join(SRC, name))
        for bx in ERASE.get(i, []):
            im.paste((0, 0, 0, 0), bx)
        if i in WHITE_TILES:
            im = squircle_alpha(im)
            im = normalize(im, crop=False)
        im = normalize(im)
        im.save(os.path.join(OUT, name), "PNG", optimize=True)
        im.resize((512, 512), Image.LANCZOS).save(
            os.path.join(S512, name), "PNG", optimize=True)
        files.append(os.path.join(OUT, name))
        print("wrote", name)
    preview(files, os.path.join(SRC, "preview.png"))
    print("wrote preview.png")
