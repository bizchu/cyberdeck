"""Original art for the Cyber Deck dress-up game (170x320, portrait).

Style: clean bold curves, one smooth outline around each piece, flat colors.
Each piece is drawn 4x bigger as a filled silhouette; an even outline is traced
around the whole silhouette, then everything is smoothly shrunk to screen size.

Run:  <python with Pillow> art/make_art.py
Writes layers to art/out/, a 3x preview sheet to art/preview.png and
firmware data to src/apps/dressup_art.h.
Layer order on screen: hair-back, body, bottom, top, shoes, hair-front, extra.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 170, 320, 4
HERE = Path(__file__).parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"

LINE = (84, 46, 38)            # dark brown ink
SKIN = (255, 228, 204)
BLUSH = (255, 170, 176)
WHITE = (255, 255, 255)
PINK = (240, 92, 150)


# ---------------------------------------------------------------- drawing kit
def canvas():
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def down(im):
    return im.resize((W, H), Image.LANCZOS)


def catmull(P, closed=True, n=12):
    out, m = [], len(P)
    for i in range(m if closed else m - 1):
        p0 = P[(i - 1) % m] if closed else P[max(i - 1, 0)]
        p1, p2 = P[i], P[(i + 1) % m]
        p3 = P[(i + 2) % m] if closed else P[min(i + 2, m - 1)]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t
                                    + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    if not closed:
        out.append(P[-1])
    return [(x * S, y * S) for x, y in out]


def ell(cx, cy, rx, ry, n=14):
    return [(cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n)) for k in range(n)]


def capsule(a, b, w):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    ux, uy = dx / L, dy / L
    nx, ny = -uy * w / 2, ux * w / 2
    return [(a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny), (b[0] + ux * w / 2, b[1] + uy * w / 2),
            (b[0] - nx, b[1] - ny), (a[0] - nx, a[1] - ny), (a[0] - ux * w / 2, a[1] - uy * w / 2)]


def mirror(pts):
    return [(170 - x, y) for x, y in pts]


def fill(d, pts, c):
    d.polygon(catmull(pts), fill=c)


def part(d, pts, c, lw=1.0):
    """Filled shape with its own clean outline (for details inside a piece)."""
    p = catmull(pts)
    if c:
        d.polygon(p, fill=c)
    d.line(p + p[:3], fill=LINE, width=round(lw * S), joint="curve")


def stroke(d, pts, c=LINE, lw=1.0):
    p = catmull(pts, closed=False) if len(pts) > 2 else [(x * S, y * S) for x, y in pts]
    w = round(lw * S)
    d.line(p, fill=c, width=w, joint="curve")
    for x, y in (p[0], p[-1]):
        d.ellipse((x - w / 2, y - w / 2, x + w / 2, y + w / 2), fill=c)


def dot(d, cx, cy, r, c):
    d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S), fill=c)


def pattern(im, pts, base, draw_fn):
    """Fill a shape with a pattern (dots, plaid...) clipped to the shape."""
    tmp, td = canvas()
    td.polygon(catmull(pts), fill=base)
    draw_fn(td)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(catmull(pts), fill=255)
    im.paste(tmp, (0, 0), mask)


def finish(im, lw=1.4):
    """Trace one even outline around the whole silhouette, then shrink."""
    a = im.split()[3].point(lambda v: 255 if v > 0 else 0)
    k = round(lw * S) * 2 + 1
    ring = a.filter(ImageFilter.MaxFilter(k))
    out = Image.new("RGBA", im.size, LINE + (0,))
    out.putalpha(ring)
    out.alpha_composite(im)
    return down(out)


def heart_pts(cx, cy, s):
    return [(cx, cy + 4 * s), (cx - 4.6 * s, cy - 0.4 * s), (cx - 3.2 * s, cy - 3.6 * s), (cx, cy - 1.9 * s),
            (cx + 3.2 * s, cy - 3.6 * s), (cx + 4.6 * s, cy - 0.4 * s)]


def star_pts(cx, cy, r):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.5
        a = -math.pi / 2 + k * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    return pts


def star(d, cx, cy, r, c, lw=0.9):  # stars keep sharp points
    pts = [(x * S, y * S) for x, y in star_pts(cx, cy, r)]
    d.polygon(pts, fill=c)
    d.line(pts + pts[:2], fill=LINE, width=round(lw * S), joint="curve")


def flower(d, cx, cy, r, c, mid, line=True):
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        pts = ell(cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a), r * 0.5, r * 0.5, 10)
        part(d, pts, c, 0.8) if line else fill(d, pts, c)
    part(d, ell(cx, cy, r * 0.32, r * 0.32, 10), mid, 0.8) if line else fill(d, ell(cx, cy, r * 0.32, r * 0.32, 10), mid)


# ---------------------------------------------------------------- body + face
L_ARM, L_HAND = ((73, 156), (61, 198)), (59, 204)
R_ARM, R_HAND = ((97, 156), (109, 198)), (111, 204)
L_LEG, R_LEG = ((80, 196), (78, 282)), ((90, 196), (92, 282))


def body():
    im, d = canvas()
    for a, b in (L_ARM, R_ARM):
        fill(d, capsule(a, b, 6.5), SKIN)
    fill(d, ell(*L_HAND, 5.5, 6), SKIN)
    fill(d, ell(*R_HAND, 5.5, 6), SKIN)
    for a, b in (L_LEG, R_LEG):
        fill(d, capsule(a, b, 8.5), SKIN)
    fill(d, ell(77, 285, 6, 4), SKIN)
    fill(d, ell(93, 285, 6, 4), SKIN)
    fill(d, [(74, 150), (96, 150), (99, 162), (97, 182), (99, 200), (71, 200), (73, 182), (71, 162)], SKIN)
    d.rectangle((81 * S, 140 * S, 89 * S, 152 * S), fill=SKIN)
    fill(d, ell(85, 116, 33, 30, 16), SKIN)
    # simple base outfit
    part(d, [(74, 162), (96, 162), (98, 190), (72, 190)], WHITE)
    part(d, [(71, 190), (99, 190), (100, 204), (86, 206), (84, 206), (70, 204)], (255, 226, 238))
    stroke(d, [(71, 141), (85, 147), (99, 141)], lw=1.1)     # chin over neck
    face(d)
    return finish(im)


def face(d):
    for cx, side in ((73, -1), (97, 1)):
        d.ellipse(((cx - 5) * S, 114 * S, (cx + 5) * S, 128 * S), fill=(58, 32, 28))
        dot(d, cx - 1.6, 117.6, 2.0, WHITE)
        dot(d, cx + 2, 124.5, 0.9, WHITE)
        stroke(d, [(cx - 6.5, 116.5), (cx, 112.4), (cx + 6.5, 116.5)], lw=1.3)
        ox = cx + 6 * side
        stroke(d, [(ox, 115), (ox + 3.5 * side, 112)], lw=1.1)
        stroke(d, [(ox - 1.5 * side, 113.2), (ox + 1.2 * side, 109.4)], lw=1.1)
    d.ellipse((61 * S, 129 * S, 70 * S, 134 * S), fill=BLUSH)
    d.ellipse((100 * S, 129 * S, 109 * S, 134 * S), fill=BLUSH)
    stroke(d, [(81.5, 136), (85, 139), (88.5, 136)], lw=1.1)


# ---------------------------------------------------------------- hair
BANGS = [(50, 150), (47, 120), (53, 98), (68, 84), (88, 79), (108, 84), (121, 98), (125, 120), (122, 150),
         (116, 146), (117, 122), (112, 102), (104, 106), (96, 97), (87, 106), (78, 97), (70, 106), (62, 102),
         (57, 124), (56, 148)]
HAIRS = [("honey waves", (255, 214, 110), (255, 240, 190), (230, 172, 70)),
         ("choco curls", (156, 96, 66), (206, 150, 112), (110, 62, 44)),
         ("lilac buns", (184, 150, 246), (230, 216, 255), (140, 110, 210)),
         ("black braids", (58, 44, 52), (120, 104, 120), (30, 22, 28))]


def hair(i):
    _, c, hi, dk = HAIRS[i]
    bi, db = canvas()
    fi, df = canvas()
    if i == 0:
        fill(db, [(50, 104), (120, 104), (130, 150), (126, 184), (132, 214), (118, 224), (108, 212),
                  (97, 222), (85, 210), (73, 222), (62, 212), (52, 224), (38, 214), (44, 184), (40, 150)], c)
        for x in (52, 118):
            stroke(db, [(x, 160), (x + (4 if x < 85 else -4), 186), (x, 206)], dk, 1.0)
    if i == 1:
        side = [(52, 104), (42, 130), (48, 146), (38, 162), (46, 180), (36, 196), (46, 214), (42, 230), (58, 232),
                (64, 214)]
        fill(db, side + [(85, 200)] + list(reversed(mirror(side))), c)
        for y in (150, 178, 206):
            stroke(db, [(46, y), (52, y + 6), (48, y + 12)], dk, 1.0)
            stroke(db, [(124, y), (118, y + 6), (122, y + 12)], dk, 1.0)
    if i == 2:
        fill(db, [(56, 120), (114, 120), (118, 150), (52, 150)], c)
        for bx in (57, 113):
            fill(df, ell(bx, 92, 12, 12), c)
    if i == 3:
        for bx in (54, 116):
            for k in range(7):
                part(df, ell(bx + (1 if k % 2 else -1), 152 + k * 10, 5.5, 6.2, 12), c, 1.1)
            part(df, ell(bx, 224, 3.6, 3, 10), (255, 120, 170), 1.0)
            part(df, [(bx - 3, 228), (bx + 3, 228), (bx + 4, 238), (bx, 236), (bx - 4, 238)], c, 1.0)
    fill(df, BANGS, c)
    for p in ([(78, 97), (77, 89), (80, 82)], [(96, 97), (97, 89), (95, 82)], [(112, 102), (112, 94), (108, 87)],
              [(62, 102), (62, 95), (66, 89)]):
        stroke(df, p, dk, 1.0)
    stroke(df, [(57, 112), (62, 100), (70, 93)], hi, 2.0)
    if i == 2:
        for bx in (57, 113):
            stroke(df, [(bx - 9, 99), (bx, 104), (bx + 9, 99)], dk, 1.0)
            part(df, ell(bx, 103.5, 4, 2.6, 10), (255, 130, 180), 0.9)
    return finish(bi), finish(fi)


# ---------------------------------------------------------------- tops
TORSO = [(72, 151), (98, 151), (101, 162), (99, 182), (100, 195), (85, 197), (70, 195), (71, 182), (69, 162)]


def sleeve_pts(arm, frac, w):
    a, b = arm
    return capsule(a, (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac), w)


TOPS = ["halter crop", "polka tee", "plaid shirt", "pink hoodie"]


def top(i):
    im, d = canvas()
    if i == 0:
        c = (255, 222, 90)
        stroke(d, [(76, 162), (80, 151)], c, 1.6)
        stroke(d, [(94, 162), (90, 151)], c, 1.6)
        fill(d, [(71, 160), (99, 160), (101, 179), (85, 181), (69, 179)], c)
        for x in range(72, 100, 6):
            dot(d, x, 160.5, 1.3, WHITE)
        star(d, 85, 170, 4, (110, 190, 240))
    if i == 1:
        dots = lambda td: [dot(td, x + (5 if (y // 10) % 2 else 0), y, 1.6, col)
                           for y in range(150, 200, 10) for x, col in zip(range(60, 112, 10),
                           [(255, 150, 190), (130, 200, 250), (255, 214, 90), (180, 150, 240), (140, 220, 160), (255, 150, 190)])]
        for arm in (L_ARM, R_ARM):
            pattern(im, sleeve_pts(arm, 0.42, 11), WHITE, dots)
        pattern(im, TORSO, WHITE, dots)
        for arm in (L_ARM, R_ARM):
            stroke(d, [sleeve_pts(arm, 0.42, 11)[1], sleeve_pts(arm, 0.42, 11)[3]], lw=0.9)
        stroke(d, [(80, 151), (85, 155), (90, 151)], lw=0.9)
    if i == 2:
        def plaid(td):
            for x in range(60, 112, 6):
                td.line((x * S, 140 * S, x * S, 210 * S), fill=(214, 120, 60), width=S)
            for y in range(150, 200, 6):
                td.line((50 * S, y * S, 120 * S, y * S), fill=(255, 236, 200), width=S)
        for arm in (L_ARM, R_ARM):
            pattern(im, sleeve_pts(arm, 0.45, 11), (244, 170, 96), plaid)
        pattern(im, TORSO, (244, 170, 96), plaid)
        part(d, [(76, 150), (85, 152), (80, 160)], WHITE, 0.9)
        part(d, [(94, 150), (85, 152), (90, 160)], WHITE, 0.9)
        stroke(d, [(85, 153), (85, 196)], lw=0.9)
        part(d, [(75, 166), (82, 166), (82, 172), (75, 172)], None, 0.8)
    if i == 3:
        c, dk = (255, 150, 190), (226, 104, 150)
        part(d, ell(85, 151, 15, 6), dk)
        for arm, hand in ((L_ARM, L_HAND), (R_ARM, R_HAND)):
            fill(d, capsule(arm[0], (hand[0] + (arm[0][0] - hand[0]) * 0.18, hand[1] - 6), 10), c)
        fill(d, TORSO, c)
        part(d, [(75, 182), (95, 182), (97, 192), (73, 192)], dk, 0.9)
        stroke(d, [(81, 153), (80, 165)], WHITE, 1.0)
        stroke(d, [(89, 153), (90, 165)], WHITE, 1.0)
    return finish(im)


# ---------------------------------------------------------------- bottoms
BOTTOMS = ["dot capris", "denim mini", "frill skirt", "jean shorts"]


def bottom(i):
    im, d = canvas()
    if i == 0:
        legs = [(70, 191), (100, 191), (101, 204), (97, 258), (87, 258), (85, 210), (83, 258), (73, 258), (69, 204)]
        pattern(im, legs, (110, 196, 244),
                lambda td: [dot(td, x + (4 if (y // 9) % 2 else 0), y, 1.8, (255, 120, 170))
                            for y in range(194, 260, 9) for x in range(66, 106, 8)])
        for bx in (78, 92):
            part(d, [(bx, 254), (bx - 6, 250), (bx - 6, 259)], (255, 120, 170), 0.9)
            part(d, [(bx, 254), (bx + 6, 250), (bx + 6, 259)], (255, 120, 170), 0.9)
    if i == 1:
        fill(d, [(71, 191), (99, 191), (104, 222), (85, 224), (66, 222)], (128, 168, 222))
        stroke(d, [(85, 196), (85, 222)], (90, 124, 180), 0.9)
        stroke(d, [(72, 196), (98, 196)], (90, 124, 180), 0.9)
        part(d, [(88, 201), (95, 201), (95, 207), (88, 207)], None, 0.8)
    if i == 2:
        fill(d, [(71, 191), (99, 191), (104, 214), (66, 214)], (196, 170, 250))
        for x in range(64, 108, 7):
            part(d, ell(x, 216, 4.2, 3.6, 12), (255, 214, 236), 0.9)
    if i == 3:
        fill(d, [(70, 191), (100, 191), (102, 214), (87, 215), (85, 203), (83, 215), (68, 214)], (126, 162, 214))
        stroke(d, [(70, 210), (83, 211)], (226, 236, 250), 1.3)
        stroke(d, [(87, 211), (100, 210)], (226, 236, 250), 1.3)
        part(d, heart_pts(85, 194.5, 0.9), (255, 120, 170), 0.8)
    return finish(im)


# ---------------------------------------------------------------- shoes
SHOES = ["platform sandals", "brown boots", "blue sneakers", "red mary janes"]


def shoes(i):
    im, d = canvas()
    for x in (77, 93):
        if i == 0:
            part(d, [(x - 8, 285), (x + 8, 285), (x + 8, 294), (x - 8, 294)], WHITE)
            stroke(d, [(x - 6, 284), (x, 279), (x + 6, 284)], (255, 120, 170), 2.0)
            flower(d, x, 281, 4, (255, 150, 190), (255, 214, 90))
        if i == 1:
            fill(d, [(x - 6, 244), (x + 6, 244), (x + 6, 278), (x + 10, 285), (x + 10, 294), (x - 7, 294), (x - 7, 278)],
                 (176, 110, 66))
            stroke(d, [(x - 6, 250), (x, 254), (x + 6, 250)], (230, 170, 110), 1.2)
            stroke(d, [(x - 3, 262), (x, 268), (x + 3, 262)], (120, 70, 40), 1.0)
            stroke(d, [(x - 7, 290), (x + 10, 290)], (120, 70, 40), 1.0)
        if i == 2:
            fill(d, [(x - 8, 292), (x - 7, 281), (x - 1, 276), (x + 6, 279), (x + 10, 285), (x + 10, 293)],
                 (110, 190, 240))
            stroke(d, [(x - 8, 291), (x + 10, 291)], WHITE, 2.0)
            part(d, ell(x + 6, 287, 3.4, 2.8, 10), WHITE, 0.8)
            stroke(d, [(x - 3, 280), (x + 2, 282)], WHITE, 1.0)
        if i == 3:
            part(d, [(x - 5, 262), (x + 5, 262), (x + 5, 282), (x - 5, 282)], WHITE)
            fill(d, [(x - 8, 293), (x - 7, 283), (x + 6, 282), (x + 10, 288), (x + 9, 293)], (220, 50, 70))
            stroke(d, [(x - 6, 284), (x + 6, 283)], (160, 30, 50), 1.4)
            dot(d, x + 4, 287, 0.9, WHITE)
    return finish(im)


# ---------------------------------------------------------------- extras
EXTRAS = ["none", "star tote", "heart purse", "big bow", "star clips"]


def extra(i):
    im, d = canvas()
    if i == 1:
        stroke(d, [(53, 206), (57, 196), (63, 206)], lw=1.4)
        fill(d, [(46, 206), (68, 206), (70, 230), (44, 230)], (255, 226, 120))
        star(d, 57, 218, 6, (100, 170, 240))
    if i == 2:
        stroke(d, [(111, 199), (118, 210)], lw=1.2)
        fill(d, heart_pts(119, 218, 2.4), (230, 50, 60))
        star(d, 119, 216, 3.2, (255, 214, 90))
    if i == 3:
        c = (255, 96, 150)
        fill(d, [(112, 90), (97, 80), (96, 101)], c)
        fill(d, [(112, 90), (127, 80), (128, 101)], c)
        part(d, ell(112, 90, 4.2, 4.2), (255, 150, 190))
        stroke(d, [(100, 86), (104, 90), (100, 95)], (220, 60, 120), 0.9)
        stroke(d, [(124, 86), (120, 90), (124, 95)], (220, 60, 120), 0.9)
    if i == 4:
        star(d, 56, 112, 5, (120, 220, 150))
        star(d, 60, 100, 4, (255, 150, 190))
    return finish(im)


# ---------------------------------------------------------------- screens
def bg_dress():
    im = Image.new("RGBA", (W * S, H * S), (255, 214, 230, 255))
    d = ImageDraw.Draw(im)
    for x in range(-10, 190, 34):
        for y in range(70, 340, 34):
            dot(d, x + (17 if (y // 34) % 2 else 0), y, 8, (255, 228, 238))
    for x0, x1 in ((0, 24), (146, 170)):
        d.rectangle((x0 * S, 0, x1 * S, H * S), fill=(255, 150, 186))
        for x in range(x0 + 5, x1, 7):
            stroke(d, [(x, 80), (x + 1, 200), (x, 320)], (232, 104, 146), 1.2)
    part(d, ell(85, 190, 56, 108, 20), (255, 248, 236), 1.4)
    part(d, ell(85, 190, 50, 102, 20), (196, 234, 252), 1.0)
    stroke(d, [(52, 150), (60, 124), (72, 104)], WHITE, 3)
    stroke(d, [(55, 176), (60, 162)], WHITE, 2)
    part(d, ell(85, 293, 52, 11), (255, 200, 90), 1.3)
    fill(d, ell(85, 291, 44, 7), (255, 226, 146))
    return down(im)


def bg_reveal():
    im = Image.new("RGBA", (W * S, H * S), (150, 214, 245, 255))
    d = ImageDraw.Draw(im)
    for x, y, r in [(10, 90, 26), (160, 150, 30), (24, 250, 22), (150, 300, 24), (90, 20, 18), (60, 175, 14),
                    (130, 70, 12)]:
        flower(d, x, y, r, (196, 234, 252), (176, 224, 250), line=False)
    for x, y, r in [(22, 76, 6), (150, 88, 5), (30, 206, 5), (146, 214, 6)]:
        star(d, x, y, r, (255, 240, 160))
    part(d, ell(85, 293, 52, 11), (255, 200, 90), 1.3)
    fill(d, ell(85, 291, 44, 7), (255, 226, 146))
    f = ImageFont.truetype(FONT, 25 * S)
    d.text((85 * S, 46 * S), "so cute!", font=f, anchor="mm", fill=WHITE, stroke_width=round(1.6 * S),
           stroke_fill=(212, 40, 110))
    return down(im)


def curtain(frac):
    im, d = canvas()
    w = 85 * frac
    for x0, x1 in ((0, w), (170 - w, 170)):
        if x1 - x0 < 1:
            continue
        d.rectangle((x0 * S, 20 * S, x1 * S, H * S), fill=(240, 104, 150))
        x = x0 + 4
        while x < x1:
            stroke(d, [(x, 22), (x + 1.5, 140), (x, 320)], (206, 64, 112), 1.6)
            stroke(d, [(x + 4, 22), (x + 5, 160), (x + 4, 320)], (255, 164, 198), 1.2)
            x += 10
    d.rectangle((0, 0, W * S, 14 * S), fill=(255, 196, 70))
    d.line((0, 14 * S, W * S, 14 * S), fill=LINE, width=S)
    for k in range(9):
        part(d, ell(10 + k * 18.75, 7, 3.6, 3.6, 10), (200, 238, 255), 0.9)
    for x in range(0, 170, 14):
        part(d, [(x, 14), (x + 14, 14), (x + 12, 20), (x + 7, 23), (x + 2, 20)], (255, 128, 176), 0.9)
    return down(im)


CATS = ["hair", "top", "bottom", "shoes", "extra"]


def ui_top(cat, thumbs):
    im, d = canvas()
    d.rectangle((0, 0, W * S, 16 * S), fill=PINK)
    f = ImageFont.truetype(FONT, 11 * S)
    d.text((85 * S, 8 * S), "dress up!", font=f, anchor="mm", fill=WHITE)
    d.text((85 * S, 24 * S), f"< {cat} >", font=f, anchor="mm", fill=(150, 40, 90))
    for k in range(5):
        dot(d, 69 + k * 8, 33, 2, PINK if k == CATS.index(cat) else WHITE)
    for k in range(4):
        x = 6 + k * 40
        d.rounded_rectangle((x * S, 39 * S, (x + 37) * S, 76 * S), radius=6 * S, fill=WHITE,
                            outline=(244, 192, 209), width=S)
    im = down(im)
    for k, th in enumerate(thumbs):
        im.alpha_composite(th, (6 + k * 40 + 4, 43))
    return im


def ui_footer():
    im, d = canvas()
    d.rectangle((0, 305 * S, W * S, H * S), fill=PINK)
    d.text((85 * S, 312.5 * S), "L: type   R: next   hold R: save", font=ImageFont.truetype(FONT, 9 * S),
           anchor="mm", fill=WHITE)
    return down(im)


def sel_frame():
    im = Image.new("RGBA", (38 * S, 38 * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((S, S, 37 * S - 1, 37 * S - 1), radius=6 * S, outline=PINK, width=3 * S)
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    full.alpha_composite(im.resize((38, 38), Image.LANCZOS))
    return full


def saved_pill():
    im, d = canvas()
    d.rounded_rectangle((35 * S, 66 * S, 135 * S, 85 * S), radius=9 * S, fill=WHITE, outline=(212, 40, 110), width=S)
    d.text((85 * S, 75.5 * S), "outfit saved!", font=ImageFont.truetype(FONT, 10 * S), anchor="mm",
           fill=(212, 40, 110))
    return down(im)


def thumb(img, size=30):
    c = img.crop(img.getbbox())
    s = min(size / c.width, size / c.height)
    c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS)
    t = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    t.alpha_composite(c, ((size - c.width) // 2, (size - c.height) // 2))
    return t


# ---------------------------------------------------------------- build
def main():
    base = body()
    hb, hf = zip(*[hair(i) for i in range(4)])
    tops = [top(i) for i in range(4)]
    bots = [bottom(i) for i in range(4)]
    shs = [shoes(i) for i in range(4)]
    exs = [None] + [extra(i) for i in range(1, 5)]

    def girl(h, t, b, s, e):
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for L in (hb[h], base, bots[b], tops[t], shs[s], hf[h], exs[e]):
            if L is not None:
                g.alpha_composite(L)
        return g

    def hair_thumb(i):
        im, d = canvas()
        fill(d, ell(85, 116, 33, 30, 16), SKIN)
        g = finish(im)
        g.alpha_composite(hb[i]); g.alpha_composite(hf[i])
        return thumb(g.crop((30, 70, 140, 245)))

    thumbs = {"hair": [hair_thumb(i) for i in range(4)], "top": [thumb(x) for x in tops],
              "bottom": [thumb(x) for x in bots], "shoes": [thumb(x) for x in shs],
              "extra": [thumb(x) for x in exs[1:]]}

    bgd, bgr, foot, frame = bg_dress(), bg_reveal(), ui_footer(), sel_frame()

    def dress_screen(outfit, cat, sel):
        s = bgd.copy(); s.alpha_composite(girl(*outfit)); s.alpha_composite(ui_top(cat, thumbs[cat]))
        s.alpha_composite(frame, (6 + sel * 40, 39)); s.alpha_composite(foot)
        return s

    panels = [("dress-up screen", dress_screen((0, 0, 0, 0, 1), "top", 0)),
              ("pick hair", dress_screen((1, 1, 2, 0, 2), "hair", 1))]
    p = bgd.copy(); p.alpha_composite(girl(3, 2, 1, 1, 0)); p.alpha_composite(curtain(0.7))
    panels.append(("curtain closing", p))
    p = bgr.copy(); p.alpha_composite(girl(3, 2, 1, 1, 0)); p.alpha_composite(curtain(0.1))
    p.alpha_composite(saved_pill()); panels.append(("ta-da reveal", p))
    for k, o in enumerate([(2, 3, 3, 2, 3), (1, 1, 2, 3, 4)]):
        p = bgr.copy(); p.alpha_composite(girl(*o)); p.alpha_composite(curtain(0)); panels.append((f"outfit {k + 3}", p))
    for name, pnl in panels:
        pnl.save(OUT / f"mock-{name.replace(' ', '-')}.png")

    sc3, gap = 3, 24
    sheet = Image.new("RGBA", (len(panels) * (W * sc3 + gap) + gap, H * sc3 + 70), (255, 246, 250, 255))
    sd = ImageDraw.Draw(sheet)
    for k, (name, pnl) in enumerate(panels):
        x = gap + k * (W * sc3 + gap)
        sheet.alpha_composite(pnl.resize((W * sc3, H * sc3), Image.LANCZOS), (x, gap))
        sd.text((x + W * sc3 // 2, H * sc3 + gap + 24), name, font=ImageFont.truetype(FONT, 26), anchor="mm",
                fill=(150, 40, 90))
    sheet.convert("RGB").save(HERE / "preview.png")

    # ---- firmware export
    sprites = [("BG_DRESS", bgd, False), ("BG_REVEAL", bgr, False), ("BODY", base, True)]
    for name, group in (("HAIR_BACK", hb), ("HAIR_FRONT", hf), ("TOP", tops), ("BOTTOM", bots),
                        ("SHOES", shs), ("EXTRA", exs[1:])):
        for i, img in enumerate(group):
            sprites.append((f"{name}_{i}", img, True))
    for k, cat in enumerate(CATS):
        sprites.append((f"UI_TOP_{k}", ui_top(cat, thumbs[cat]), True))
    sprites += [("UI_FOOTER", foot, True), ("SEL_FRAME", frame, True), ("DRAPE", curtain(1), True),
                ("VALANCE", curtain(0), True), ("SAVED_PILL", saved_pill(), True)]
    export_header(sprites, HERE.parent / "src" / "apps" / "dressup_art.h")


def to565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def export_header(sprites, path):
    out = ["// Generated by art/make_art.py - do not edit by hand.", "#pragma once", "#include <stdint.h>", "",
           "// px = RGB565 colors, a = opacity 0..255 (nullptr = fully opaque)",
           "struct Sprite { int16_t x, y, w, h; const uint16_t *px; const uint8_t *a; };", ""]
    for name, img, keyed in sprites:
        box = img.getbbox() if keyed else (0, 0, img.width, img.height)
        if not box:  # empty layer (e.g. a hairstyle with no back part)
            out.append(f"static const Sprite {name} = {{0, 0, 0, 0, nullptr, nullptr}};")
            continue
        c = img.crop(box)
        data = list(c.get_flattened_data())
        px = [to565(r, g, b) for r, g, b, a in data]
        rows = [",".join(f"0x{v:04X}" for v in px[i:i + 24]) for i in range(0, len(px), 24)]
        out.append(f"static const uint16_t {name}_PX[] = {{\n" + ",\n".join(rows) + "};")
        alpha = "nullptr"
        if keyed:
            al = [a for *_, a in data]
            rows = [",".join(str(v) for v in al[i:i + 40]) for i in range(0, len(al), 40)]
            out.append(f"static const uint8_t {name}_A[] = {{\n" + ",\n".join(rows) + "};")
            alpha = f"{name}_A"
        out.append(f"static const Sprite {name} = {{{box[0]}, {box[1]}, {c.width}, {c.height}, {name}_PX, {alpha}}};")
    for grp, n in (("HAIR_BACK", 4), ("HAIR_FRONT", 4), ("TOP", 4), ("BOTTOM", 4), ("SHOES", 4),
                   ("EXTRA", 4), ("UI_TOP", 5)):
        out.append(f"static const Sprite *const {grp}S[] = {{" + ", ".join(f"&{grp}_{i}" for i in range(n)) + "};")
    path.write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
