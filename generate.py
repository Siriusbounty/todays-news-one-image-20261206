#!/usr/bin/env python3
"""Sunday Globe front-page renderer for 6 December 2026.

Builds a 1024x1024 newspaper front page ("THE SUNDAY GLOBE") from
stories.json and writes entry.png next to this file. Text is set with
DejaVu fonts through PIL; every illustration is a small vector scene
drawn with PIL primitives. Output is deterministic: the same
stories.json always renders the same bytes.

Layout (1024x1024):
  masthead  y  16-180  double rules, nameplate, red date line
  lead      y 190-440  text left, scene right (Reko Diq siege)
  columns   y 464-700  three upright columns (F-16, Fujian, Bolton)
  bottom    y 724-958  Papua wide left, Fort Hood narrow right
  footer    y 972-996  centred source note

Usage: python3 generate.py [--stories PATH] [--out PATH] [--check-only]
"""

import argparse
import hashlib
import io
import json
import math
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
W = H = 1024
EDGE = 34
FAR = W - EDGE
SPAN = FAR - EDGE

PAPER = (250, 246, 236)
CARD = (255, 255, 253)
INK = (26, 26, 30)
FAINT = (105, 102, 94)
GREEN = (16, 74, 50)
RED = (176, 34, 34)
GOLD = (198, 146, 36)
TEAL = (14, 90, 110)
SLATE = (52, 66, 84)
RUST = (178, 74, 28)
SAND = (232, 196, 138)
SKY = (158, 190, 220)
DEEP = (18, 28, 44)

# One fixed seed drives the paper fibre, so reruns are byte-identical.
FIBRE_SEED = 61206

FONTS = Path("/usr/share/fonts/truetype/dejavu")
SERIF = FONTS / "DejaVuSerif-Bold.ttf"
SERIF_REG = FONTS / "DejaVuSerif.ttf"
SANSB = FONTS / "DejaVuSans-Bold.ttf"
SANS = FONTS / "DejaVuSans.ttf"


def face(path, size):
    return ImageFont.truetype(str(path), size)


def shrink_to(draw, text, path, start, width, floor=16):
    """Biggest size from `start` down that fits `text` inside `width`."""
    size = start
    while size > floor:
        f = face(path, size)
        if draw.textlength(text, font=f) <= width:
            return f
        size -= 2
    return face(path, floor)


def reflow(draw, text, f, width):
    """Greedy wrap; every returned line fits `width`."""
    out, cur = [], ""
    for word in text.split():
        trial = word if not cur else cur + " " + word
        if draw.textlength(trial, font=f) <= width:
            cur = trial
        else:
            if cur:
                out.append(cur)
            cur = word
    if cur:
        out.append(cur)
    return out


def starburst(draw, cx, cy, outer, inner, spikes, fill):
    pts = []
    for i in range(spikes * 2):
        r = outer if i % 2 == 0 else inner
        a = -math.pi / 2 + i * math.pi / spikes
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    draw.polygon(pts, fill=fill)


def double_rule(draw, y, x0=EDGE, x1=FAR, heavy=3):
    """Thick rule with a hairline a few pixels below — masthead furniture."""
    draw.line((x0, y, x1, y), fill=INK, width=heavy)
    draw.line((x0, y + heavy + 4, x1, y + heavy + 4), fill=INK, width=1)


def source_line(draw, text, x, y, width):
    """Small grey source credit, shrunk until it fits one line."""
    f = shrink_to(draw, text, SANS, 17, width, floor=13)
    draw.text((x, y), text, font=f, fill=FAINT, anchor="la")
    return f.size


# ------------------------------------------------------------------ scenes
# One small vector scene per story. Geometry is relative to the box, so a
# scene works at any panel size the layout hands it.

def scene_reko(draw, box):
    """Reko Diq open pit: terraced pit walls, headframe, low sun."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(244, 214, 160))
    draw.ellipse((x1 - w * 0.26, y0 + h * 0.06, x1 - w * 0.04, y0 + h * 0.28),
                 fill=(240, 178, 92))
    # Terraced pit: four descending steps into the ground.
    for i, (tx, ty, tw, th) in enumerate((
            (0.00, 0.42, 1.00, 0.14), (0.10, 0.56, 0.80, 0.14),
            (0.20, 0.70, 0.60, 0.14), (0.32, 0.84, 0.36, 0.16))):
        shade = 150 - i * 26
        draw.rectangle((x0 + w * tx, y0 + h * ty, x0 + w * (tx + tw),
                        y0 + h * (ty + th)), fill=(shade, 104, 58))
    # Headframe tower on the rim.
    cx = x0 + w * 0.22
    foot, top = y1 - h * 0.58, y0 + h * 0.10
    draw.line((cx - w * 0.11, foot, cx, top), fill=DEEP, width=5)
    draw.line((cx + w * 0.11, foot, cx, top), fill=DEEP, width=5)
    draw.line((cx - w * 0.11, foot - h * 0.16, cx + w * 0.11, foot - h * 0.16),
              fill=DEEP, width=4)
    draw.ellipse((cx - w * 0.045, top - h * 0.045, cx + w * 0.045,
                  top + h * 0.045), fill=GOLD, outline=DEEP, width=2)
    # Spoil heaps along the rim.
    draw.polygon([(x0 + w * 0.55, y0 + h * 0.42), (x0 + w * 0.68, y0 + h * 0.30),
                  (x0 + w * 0.82, y0 + h * 0.42)], fill=(122, 84, 52))


def scene_f16(draw, box):
    """F-16 banking over the sea: cloud bands, jet nose-left, whitecaps."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=SKY)
    for cx, cy, r in ((0.22, 0.18, 0.09), (0.62, 0.12, 0.07), (0.85, 0.26, 0.08)):
        draw.ellipse((x0 + w * (cx - r), y0 + h * (cy - r * 0.6),
                      x0 + w * (cx + r), y0 + h * (cy + r * 0.6)),
                     fill=(255, 255, 255))
    draw.rectangle((x0, y1 - h * 0.24, x1, y1), fill=TEAL)
    for i in range(3):
        wx = x0 + w * (0.10 + i * 0.30)
        draw.arc((wx, y1 - h * 0.22, wx + w * 0.18, y1 - h * 0.08),
                 180, 360, fill=(255, 255, 255), width=3)
    # Jet, nose to the left, banking down.
    cx, cy = x0 + w * 0.52, y0 + h * 0.48
    jet = [(cx - w * 0.34, cy), (cx - w * 0.05, cy - h * 0.07),
           (cx + w * 0.28, cy + h * 0.03), (cx + w * 0.02, cy + h * 0.07),
           (cx - w * 0.06, cy + h * 0.16), (cx - w * 0.18, cy + h * 0.11),
           (cx - w * 0.24, cy + h * 0.05)]
    draw.polygon(jet, fill=DEEP)
    draw.polygon([(cx - w * 0.02, cy - h * 0.06), (cx - w * 0.14, cy - h * 0.22),
                  (cx - w * 0.18, cy - h * 0.05)], fill=DEEP)
    # Contrail behind the tail.
    draw.line((cx + w * 0.28, cy + h * 0.04, x1 - w * 0.04, cy - h * 0.06),
              fill=(255, 255, 255), width=4)


def scene_fujian(draw, box):
    """Tunnel fire: flame at the mouth, road vanishing into the dark."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(88, 84, 80))
    # Tunnel mouth, right of centre.
    mx0, mx1 = x0 + w * 0.42, x1 - w * 0.06
    draw.pieslice((mx0, y0 + h * 0.14, mx1, y1 - h * 0.04), 180, 360,
                  fill=(10, 10, 14))
    draw.rectangle((mx0, (y0 + y1) / 2, mx1, y1 - h * 0.04), fill=(10, 10, 14))
    draw.polygon([(x0 + w * 0.60, y1 - h * 0.04), (x0 + w * 0.72, y1 - h * 0.04),
                  (x0 + w * 0.68, y0 + h * 0.60), (x0 + w * 0.64, y0 + h * 0.60)],
                 fill=(205, 205, 205))
    # Flame burst left of the mouth.
    fx, fy = x0 + w * 0.24, y0 + h * 0.62
    starburst(draw, fx, fy, min(w, h) * 0.30, min(w, h) * 0.13, 10, (255, 138, 0))
    starburst(draw, fx, fy, min(w, h) * 0.17, min(w, h) * 0.08, 8, RED)
    # Smoke curling up.
    for sx, sy, sr in ((0.18, 0.18, 0.08), (0.38, 0.10, 0.10), (0.62, 0.16, 0.07)):
        draw.ellipse((x0 + w * (sx - sr), y0 + h * (sy - sr),
                      x0 + w * (sx + sr), y0 + h * (sy + sr)),
                     fill=(168, 164, 156))


def scene_bolton(draw, box):
    """Courthouse with a dome: columns, pediment, flag."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=SLATE)
    cx = (x0 + x1) / 2
    base = y1 - h * 0.08
    cream = (242, 236, 220)
    # Dome and drum.
    draw.pieslice((cx - w * 0.16, y0 + h * 0.02, cx + w * 0.16, y0 + h * 0.34),
                  180, 360, fill=GOLD)
    draw.rectangle((cx - w * 0.20, y0 + h * 0.30, cx + w * 0.20, y0 + h * 0.38),
                   fill=cream)
    # Pediment, entablature, four columns.
    draw.polygon([(cx - w * 0.36, y0 + h * 0.52), (cx + w * 0.36, y0 + h * 0.52),
                  (cx, y0 + h * 0.38)], fill=cream)
    draw.rectangle((cx - w * 0.40, y0 + h * 0.52, cx + w * 0.40, y0 + h * 0.58),
                   fill=cream)
    for i in range(4):
        lx = cx - w * 0.30 + i * w * 0.20
        draw.rectangle((lx, y0 + h * 0.60, lx + w * 0.055, base - h * 0.10),
                       fill=cream)
    draw.rectangle((cx - w * 0.42, base - h * 0.10, cx + w * 0.42, base - h * 0.04),
                   fill=GOLD)
    draw.rectangle((cx - w * 0.46, base - h * 0.04, cx + w * 0.46, base),
                   fill=cream)
    # Flag above the dome.
    draw.line((cx, y0 + h * 0.02, cx, y0 - h * 0.02), fill=cream, width=3)
    draw.polygon([(cx, y0 - h * 0.02), (cx + w * 0.09, y0 + h * 0.01),
                  (cx, y0 + h * 0.04)], fill=RED)


def scene_papua(draw, box):
    """Unrest at dusk: rooftops, moon, smoke column, embers."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(64, 62, 92))
    draw.ellipse((x1 - w * 0.24, y0 + h * 0.08, x1 - w * 0.06, y0 + h * 0.26),
                 fill=(240, 232, 200))
    # Rooftops, staggered.
    roofs = ((0.00, 0.62), (0.16, 0.50), (0.34, 0.66), (0.52, 0.46),
             (0.70, 0.60), (0.86, 0.54))
    for i, (rx, rh) in enumerate(roofs):
        bx0, bx1 = x0 + w * rx, x0 + w * (rx + 0.16)
        by0 = y1 - h * rh
        draw.rectangle((bx0, by0, bx1, y1), fill=(20, 22, 34))
        draw.polygon([(bx0 - 3, by0), (bx1 + 3, by0),
                      ((bx0 + bx1) / 2, by0 - h * 0.10)], fill=(30, 32, 46))
        if i % 2 == 0:
            draw.rectangle((bx0 + 6, by0 + 10, bx0 + 12, by0 + 18), fill=GOLD)
    # Smoke column rising from the middle roof.
    for sx, sy, sr in ((0.44, 0.30, 0.09), (0.40, 0.18, 0.12), (0.48, 0.08, 0.10)):
        draw.ellipse((x0 + w * (sx - sr), y0 + h * (sy - sr),
                      x0 + w * (sx + sr), y0 + h * (sy + sr)),
                     fill=(150, 148, 142))
    # Embers over the roofs.
    fx, fy = x0 + w * 0.60, y0 + h * 0.44
    starburst(draw, fx, fy, h * 0.16, h * 0.07, 8, (255, 140, 0))


def scene_forthood(draw, box):
    """Flag at half-mast: pole, striped flag lowered, gold star, base."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    draw.rectangle(box, fill=(226, 222, 210))
    # Distant base buildings.
    draw.rectangle((x0 + w * 0.06, y1 - h * 0.30, x0 + w * 0.30, y1 - h * 0.06),
                   fill=(120, 118, 110))
    draw.rectangle((x0 + w * 0.72, y1 - h * 0.36, x0 + w * 0.96, y1 - h * 0.06),
                   fill=(120, 118, 110))
    # Pole and ball finial.
    px = x0 + w * 0.48
    draw.line((px, y0 + h * 0.10, px, y1 - h * 0.06), fill=DEEP, width=5)
    draw.ellipse((px - 5, y0 + h * 0.04, px + 5, y0 + h * 0.10), fill=GOLD)
    # Flag at half-mast: stripes + blue canton with dots.
    fx0, fy0 = px + 4, y0 + h * 0.34
    fx1, fy1 = px + w * 0.42, y0 + h * 0.62
    for i in range(7):
        band = (255, 255, 255) if i % 2 else RED
        draw.rectangle((fx0, fy0 + (fy1 - fy0) * i / 7,
                        fx1, fy0 + (fy1 - fy0) * (i + 1) / 7), fill=band)
    draw.rectangle((fx0, fy0, fx0 + (fx1 - fx0) * 0.42,
                    fy0 + (fy1 - fy0) * 4 / 7), fill=(28, 48, 96))
    for dx in (0.10, 0.24, 0.34):
        for dy in (0.10, 0.24, 0.38):
            draw.ellipse((fx0 + (fx1 - fx0) * dx - 2, fy0 + (fy1 - fy0) * dy - 2,
                          fx0 + (fx1 - fx0) * dx + 2, fy0 + (fy1 - fy0) * dy + 2),
                         fill=(255, 255, 255))
    # Gold star beneath the flag.
    starburst(draw, px + w * 0.20, y1 - h * 0.22, h * 0.10, h * 0.045, 5, GOLD)


SCENES = {
    "reko": scene_reko,
    "f16": scene_f16,
    "fujian": scene_fujian,
    "bolton": scene_bolton,
    "papua": scene_papua,
    "forthood": scene_forthood,
}

BAND = {"f16": TEAL, "fujian": RUST, "bolton": SLATE}


# ------------------------------------------------------------------ panels

def masthead(draw, paper, date_line):
    double_rule(draw, 16)
    small = face(SANSB, 17)
    draw.text((EDGE, 30), "WORLD EDITION", font=small, fill=INK, anchor="la")
    draw.text((FAR, 30), "ONE DAY — ONE PICTURE", font=small, fill=INK,
              anchor="ra")
    draw.text((W // 2, 30), "VOL. I — No. 1", font=small, fill=INK, anchor="ma")
    f = shrink_to(draw, paper, SERIF, 66, SPAN)
    draw.text((W // 2, 52), paper, font=f, fill=GREEN, anchor="ma")
    f = shrink_to(draw, date_line, SERIF, 32, SPAN - 60)
    draw.text((W // 2, 128), date_line, font=f, fill=RED, anchor="ma")
    double_rule(draw, 168)


def lead(draw, story):
    x0, y0, x1, y1 = EDGE, 190, FAR, 440
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    # Scene on the right, text on the left.
    box = (x0 + SPAN - 360, y0 + 16, x1 - 16, y1 - 16)
    SCENES[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=2)
    tx = x0 + 18
    tw = SPAN - 360 - 36
    draw.text((tx, y0 + 16), story["kicker"], font=face(SANSB, 22),
              fill=RED, anchor="la")
    hf = face(SERIF, 30)
    lines = []
    for size in (38, 36, 34, 32, 30, 28):
        hf = face(SERIF, size)
        lines = reflow(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 50
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 8
    lf = face(SANS, 22)
    y += 8
    for line in reflow(draw, story["label"], lf, tw)[:2]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 29
    source_line(draw, "Source: " + story["source"], tx, y + 4, tw)


def column(draw, story, x0, y0):
    x1, y1 = x0 + 308, y0 + 236
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 10, y0 + 10, x1 - 10, y0 + 88)
    SCENES[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=1)
    draw.rectangle((x0, y0 + 88, x1, y0 + 114), fill=BAND[story["id"]])
    draw.text((x0 + 10, y0 + 101), story["kicker"], font=face(SANSB, 15),
              fill=(255, 255, 255), anchor="lm")
    tx = x0 + 12
    tw = x1 - tx - 12
    hf = face(SERIF, 20)
    lines = []
    for size in (22, 21, 20, 19):
        hf = face(SERIF, size)
        lines = reflow(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 120
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 4
    lf = face(SANS, 16)
    y += 4
    for line in reflow(draw, story["label"], lf, tw)[:2]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 20
    source_line(draw, "Source: " + story["source"], tx, y + 2, tw)


def wide_bottom(draw, story, x0, y0, wdt):
    x1, y1 = x0 + wdt, y0 + 234
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 12, y0 + 12, x0 + 168, y1 - 12)
    SCENES[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=2)
    tx = x0 + 184
    tw = x1 - tx - 14
    draw.text((tx, y0 + 14), story["kicker"], font=face(SANSB, 20),
              fill=GREEN, anchor="la")
    hf = face(SERIF, 27)
    lines = []
    for size in (30, 29, 28, 27, 26, 25):
        hf = face(SERIF, size)
        lines = reflow(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 48
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 7
    lf = face(SANS, 19)
    y += 8
    for line in reflow(draw, story["label"], lf, tw)[:3]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 25
    source_line(draw, "Source: " + story["source"], tx, y + 6, tw)


def side_bottom(draw, story, x0, y0, wdt):
    x1, y1 = x0 + wdt, y0 + 234
    draw.rectangle((x0, y0, x1, y1), fill=CARD, outline=INK, width=2)
    box = (x0 + 10, y0 + 10, x1 - 10, y0 + 84)
    SCENES[story["id"]](draw, box)
    draw.rectangle(box, outline=INK, width=1)
    tx = x0 + 12
    tw = x1 - tx - 12
    draw.text((tx, y0 + 92), story["kicker"], font=face(SANSB, 16),
              fill=RED, anchor="la")
    hf = face(SERIF, 20)
    lines = []
    for size in (21, 20, 19):
        hf = face(SERIF, size)
        lines = reflow(draw, story["headline"], hf, tw)
        if len(lines) <= 2:
            break
    y = y0 + 114
    for line in lines[:2]:
        draw.text((tx, y), line, font=hf, fill=INK, anchor="la")
        y += hf.size + 4
    lf = face(SANS, 16)
    y += 6
    for line in reflow(draw, story["label"], lf, tw)[:2]:
        draw.text((tx, y), line, font=lf, fill=INK, anchor="la")
        y += 20
    source_line(draw, "Source: " + story["source"], tx, y + 2, tw)


def footer(draw):
    draw.line((EDGE, 972, FAR, 972), fill=INK, width=1)
    f = face(SANS, 16)
    draw.text((W // 2, 982),
              "Every story sourced on the page · Sunday, 6 December 2026",
              font=f, fill=FAINT, anchor="ma")


def paper_fibre(img):
    """Newsprint fibre: flecks plus short horizontal fibre strokes.

    A fixed-seed generator scatters 3,200 two-pixel flecks and 120 faint
    one-pixel strokes across the page, then the layer is composited at
    very low alpha. It reads as paper at full size and disappears at
    thumbnail size; the fixed seed keeps reruns byte-identical.
    """
    rng = random.Random(FIBRE_SEED)
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    pen = ImageDraw.Draw(layer)
    for _ in range(3200):
        x = rng.randint(0, W - 2)
        y = rng.randint(0, H - 2)
        tone = rng.choice(((88, 82, 68), (255, 252, 244)))
        pen.rectangle((x, y, x + 1, y + 1), fill=tone + (8,))
    for _ in range(120):
        x = rng.randint(0, W - 12)
        y = rng.randint(0, H - 2)
        ln = rng.randint(4, 11)
        tone = rng.choice(((88, 82, 68), (255, 252, 244)))
        pen.line((x, y, x + ln, y), fill=tone + (6,), width=1)
    return Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")


def render(data):
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    masthead(draw, data["paper"], data["date_line"])
    by_slot = {s["slot"]: s for s in data["stories"]}
    cols = [s for s in data["stories"] if s["slot"] == "col"]
    lead(draw, by_slot["lead"])
    double_rule(draw, 452, heavy=1)
    for story, cx in zip(cols, (EDGE, EDGE + 324, EDGE + 648)):
        column(draw, story, cx, 464)
    double_rule(draw, 712, heavy=1)
    wide_bottom(draw, by_slot["wide"], EDGE, 724, 626)
    side_bottom(draw, by_slot["side"], EDGE + 642, 724, 314)
    footer(draw)
    return paper_fibre(img)


def check(img, png_bytes):
    """Refuse to ship a picture that breaks the competition's gates."""
    bad = []
    if img.size != (W, H):
        bad.append(f"bad size {img.size}, want {(W, H)}")
    if img.mode != "RGB":
        bad.append(f"bad mode {img.mode}, want RGB")
    if len(png_bytes) > 1_048_576:
        bad.append(f"too big: {len(png_bytes)} bytes, limit 1 MiB")
    for item in bad:
        print(f"check: {item}", file=sys.stderr)
    return not bad


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Render the Sunday Globe front page for 6 December 2026.")
    p.add_argument("--stories", default="stories.json",
                   help="story file to read (default: stories.json)")
    p.add_argument("--out", default="entry.png",
                   help="picture to write (default: entry.png)")
    p.add_argument("--check-only", action="store_true",
                   help="render and validate, but do not write the file")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    data = json.loads((HERE / args.stories).read_text(encoding="utf-8"))
    img = render(data)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    png = buf.getvalue()
    if not check(img, png):
        raise SystemExit(1)
    if args.check_only:
        print(f"check-only: {len(png)} bytes, "
              f"sha256 {hashlib.sha256(png).hexdigest()}")
        return
    out = HERE / args.out
    out.write_bytes(png)
    print(f"{out.name}: {len(png)} bytes, "
          f"sha256 {hashlib.sha256(png).hexdigest()}")


if __name__ == "__main__":
    main()
