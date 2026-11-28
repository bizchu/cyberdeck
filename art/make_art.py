"""Original art for the Cyber Deck (170x320, portrait).

Style: clean bold curves, one smooth outline around each piece, bright kawaii
colors and patterns (gingham, polka dots, lace, bows, strawberries).
Each piece is drawn 4x bigger as a filled silhouette; an even outline is traced
around the whole silhouette, then everything is smoothly shrunk to screen size.

Run:  <python with Pillow> art/make_art.py
Writes a 3x preview sheet to art/preview.png and firmware data to
src/apps/dressup_art.h and src/apps/home_art.h.
Layer order: hair-back, body, bottom, top, shoes, hair-front, head, bling.
"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, S = 170, 320, 4
HERE = Path(__file__).parent
OUT = HERE / "out"
OUT.mkdir(exist_ok=True)
FONT = str(HERE / "fonts" / "Chewy-Regular.ttf")   # label font (Google Fonts, Apache 2.0)
SWASH = str(HERE / "fonts" / "SansitaSwashed[wght].ttf")  # swirly title font (Google Fonts, OFL)

LINE = (84, 46, 38)            # dark brown ink
SKIN = (255, 228, 204)
BLUSH = (255, 170, 176)
WHITE = (255, 255, 255)
PINK = (240, 92, 150)
HOTPINK = (212, 40, 110)
RED = (232, 60, 84)
LEAF = (110, 200, 110)

APP_LABELS = ["dress up", "wi-fi"]  # home menu pills (same order as src/apps/registry.cpp)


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
    """Fill a shape with a pattern clipped to the shape."""
    tmp = Image.new("RGBA", im.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tmp, "RGBA")
    td.polygon(catmull(pts), fill=base)
    draw_fn(td)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).polygon(catmull(pts), fill=255)
    im.paste(tmp, (0, 0), mask)


def polka(c, r=1.5, step=7):
    return lambda td: [dot(td, x + (step / 2 if (y // step) % 2 else 0), y, r, c)
                       for y in range(60, 300, step) for x in range(20, 150, step)]


def gingham(c, step=4):
    def f(td):
        col = c + (110,)
        for x in range(20, 150, step * 2):
            td.rectangle((x * S, 60 * S, (x + step) * S, 300 * S), fill=col)
        for y in range(60, 300, step * 2):
            td.rectangle((20 * S, y * S, 150 * S, (y + step) * S), fill=col)
    return f


def finish(im, lw=1.4, sq=False):
    """Trace one even outline around the whole silhouette, then shrink."""
    if sq:
        im = squeeze(im)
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


def star(d, cx, cy, r, c, lw=0.9, line=True):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.5
        a = -math.pi / 2 + k * math.pi / 5
        pts.append(((cx + rr * math.cos(a)) * S, (cy + rr * math.sin(a)) * S))
    d.polygon(pts, fill=c)
    if line:
        d.line(pts + pts[:2], fill=LINE, width=round(lw * S), joint="curve")


def flower(d, cx, cy, r, c, mid, line=True):
    for k in range(5):
        a = -math.pi / 2 + k * 2 * math.pi / 5
        pts = ell(cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a), r * 0.5, r * 0.5, 10)
        part(d, pts, c, 0.7) if line else fill(d, pts, c)
    c2 = ell(cx, cy, r * 0.32, r * 0.32, 10)
    part(d, c2, mid, 0.7) if line else fill(d, c2, mid)


def bow(d, cx, cy, s, c, dots=None, lw=0.9):
    for side in (-1, 1):
        part(d, [(cx, cy), (cx + side * 6 * s, cy - 4.5 * s), (cx + side * 7.5 * s, cy),
                 (cx + side * 6 * s, cy + 4.5 * s)], c, lw)
        if dots:
            dot(d, cx + side * 4.5 * s, cy - 1.2 * s, 0.9 * s, dots)
            dot(d, cx + side * 5.5 * s, cy + 2 * s, 0.7 * s, dots)
    part(d, ell(cx, cy, 1.8 * s, 1.8 * s, 8), c, lw)


def strawberry(d, cx, cy, s, lw=0.8):
    part(d, [(cx, cy + 4.5 * s), (cx - 3.6 * s, cy), (cx - 3 * s, cy - 2.6 * s), (cx, cy - 3 * s),
             (cx + 3 * s, cy - 2.6 * s), (cx + 3.6 * s, cy)], RED, lw)
    for ox, oy in ((-1.5, -0.5), (1.5, -0.5), (0, 1.5), (-1, 2.8), (1, 2.8)):
        dot(d, cx + ox * s, cy + oy * s, 0.35 * s, (255, 236, 150))
    part(d, [(cx - 3 * s, cy - 2.8 * s), (cx, cy - 1.6 * s), (cx + 3 * s, cy - 2.8 * s), (cx, cy - 4 * s)], LEAF, lw)


def lace_row(d, x0, x1, y, r=2.2, c=WHITE):
    x = x0
    while x <= x1:
        part(d, ell(x, y, r, r * 0.9, 10), c, 0.6)
        x += r * 1.7


# ---------------------------------------------------------------- body + face
L_ARM, L_HAND = ((73, 156), (61, 198)), (59, 204)
R_ARM, R_HAND = ((97, 156), (109, 198)), (111, 204)
L_LEG, R_LEG = ((80, 196), (78, 282)), ((90, 196), (92, 282))


SQ = 0.8   # body + clothes are drawn wide, then squeezed to 80% width = slim figure

HEAD = [(85, 82), (101, 84), (112, 94), (116, 110), (114, 125), (106, 137), (95, 145), (85, 148.5), (75, 145),
        (64, 137), (56, 125), (54, 110), (58, 94), (69, 84)]


def squeeze(im):
    nw = round(im.width * SQ)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im.resize((nw, im.height), Image.LANCZOS), ((im.width - nw) // 2, 0))
    return out


def body():
    im, d = canvas()
    for a, b in (L_ARM, R_ARM):
        fill(d, capsule(a, b, 5.6), SKIN)
    fill(d, ell(L_HAND[0] + 1, L_HAND[1] - 1, 4.4, 4.2), SKIN)
    fill(d, ell(R_HAND[0] - 1, R_HAND[1] - 1, 4.4, 4.2), SKIN)
    for a, b in (L_LEG, R_LEG):
        fill(d, capsule(a, b, 7.6), SKIN)
    fill(d, ell(77, 285, 5.4, 3.2), SKIN)
    fill(d, ell(93, 285, 5.4, 3.2), SKIN)
    fill(d, [(74, 151), (96, 151), (100, 160), (95, 180), (93, 186), (98, 200), (72, 200), (77, 186), (75, 180), (70, 160)], SKIN)
    d.rectangle((81 * S, 138 * S, 89 * S, 153 * S), fill=SKIN)
    part(d, [(75, 162), (95, 162), (96, 188), (74, 188)], WHITE)
    part(d, [(72, 190), (98, 190), (99, 204), (86, 206), (84, 206), (71, 204)], (255, 226, 238))
    b_img = finish(squeeze(im))
    h_img = head_layer()
    b_img.alpha_composite(h_img)
    return b_img


def head_layer():
    im, d = canvas()
    fill(d, HEAD, SKIN)
    face(d)
    return finish(im)


def face(d):
    for cx, o in ((73, -1), (97, 1)):      # o = direction of the outer corner
        fill(d, [(cx - 6 * o, 120.5), (cx - 2.5 * o, 116.2), (cx + 3 * o, 115.8), (cx + 6.5 * o, 119),
                 (cx + 4.5 * o, 125.5), (cx, 127.4), (cx - 4.5 * o, 125.8)], WHITE)
        d.ellipse(((cx - 4.3) * S, 115.4 * S, (cx + 4.3) * S, 128 * S), fill=(156, 96, 66))
        d.chord(((cx - 4.3) * S, 115.4 * S, (cx + 4.3) * S, 128 * S), 180, 360, fill=(98, 56, 40))
        d.ellipse(((cx - 2.1) * S, 118.6 * S, (cx + 2.1) * S, 125.4 * S), fill=(56, 28, 22))
        stroke(d, [(cx - 2.4, 126), (cx, 126.8), (cx + 2.4, 126)], (226, 176, 132), 0.8)
        dot(d, cx - 1.7, 119.2, 1.7, WHITE)
        dot(d, cx + 2.1, 124.6, 0.8, WHITE)
        stroke(d, [(cx - 6.4 * o, 120.2), (cx - 2.2 * o, 115.9), (cx + 3 * o, 115.3), (cx + 7 * o, 118)], LINE, 1.6)
        stroke(d, [(cx + 6.2 * o, 117.4), (cx + 9 * o, 115)], LINE, 1.0)
        stroke(d, [(cx + 2 * o, 127.8), (cx + 5.4 * o, 125.8)], (150, 92, 80), 0.7)
        stroke(d, [(cx - 4 * o, 108.5), (cx + 1 * o, 107.4), (cx + 5 * o, 108.4)], (150, 96, 80), 0.8)
    d.ellipse((62.5 * S, 129 * S, 70.5 * S, 133 * S), fill=(255, 184, 188))
    d.ellipse((99.5 * S, 129 * S, 107.5 * S, 133 * S), fill=(255, 184, 188))
    stroke(d, [(85.8, 130.6), (85.1, 132.8)], (214, 146, 124), 0.8)
    stroke(d, [(82.4, 137.2), (85, 138.6), (87.6, 137.2)], (176, 72, 72), 0.9)


# ---------------------------------------------------------------- hair
BANGS = [(50, 150), (47, 120), (53, 98), (68, 84), (88, 79), (108, 84), (121, 98), (125, 120), (122, 150),
         (116, 146), (117, 120), (113, 104), (106, 100), (98, 98), (90, 101), (82, 98), (74, 101), (66, 99),
         (59, 106), (57, 124), (56, 148)]
HAIRS = [("honey waves", (255, 214, 110), (255, 242, 196), (226, 166, 60)),
         ("choco curls", (156, 96, 66), (210, 156, 118), (108, 60, 42)),
         ("lilac buns", (184, 150, 246), (232, 218, 255), (136, 104, 206)),
         ("black braids", (58, 44, 52), (126, 108, 126), (26, 20, 26)),
         ("pink tails", (255, 140, 186), (255, 214, 232), (222, 86, 140)),
         ("curly bob", (88, 56, 46), (160, 116, 96), (54, 32, 26))]


def curls(d, cx, cy, rx, ry, r, c, n=14):
    for k in range(n):
        a = 2 * math.pi * k / n
        fill(d, ell(cx + rx * math.cos(a), cy + ry * math.sin(a), r, r, 10), c)
    fill(d, ell(cx, cy, rx, ry, 16), c)


def hair(i):
    _, c, hi, dk = HAIRS[i]
    bi, db = canvas()
    fi, df = canvas()
    if i == 0:
        fill(db, [(50, 104), (120, 104), (130, 150), (126, 184), (132, 214), (118, 224), (108, 212),
                  (97, 222), (85, 210), (73, 222), (62, 212), (52, 224), (38, 214), (44, 184), (40, 150)], c)
        for x in (52, 118):
            stroke(db, [(x, 160), (x + (4 if x < 85 else -4), 186), (x, 206)], dk, 1.0)
        stroke(db, [(46, 150), (44, 172)], hi, 2.0)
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
                stroke(df, [(bx - 2, 149 + k * 10), (bx + 2, 153 + k * 10)], hi, 0.8)
            part(df, ell(bx, 224, 3.6, 3, 10), (255, 120, 170), 1.0)
            part(df, [(bx - 3, 228), (bx + 3, 228), (bx + 4, 238), (bx, 236), (bx - 4, 238)], c, 1.0)
    if i == 4:
        for side in (1, -1):
            pts = [(56, 100), (44, 108), (36, 130), (44, 146), (34, 162), (42, 180), (34, 196), (46, 208), (52, 196),
                   (48, 180), (56, 166), (50, 150), (58, 132), (60, 112)]
            fill(db, pts if side == 1 else mirror(pts), c)
            x = 42 if side == 1 else 128
            for y in (136, 168):
                stroke(db, [(x, y), (x + 4 * side, y + 6), (x, y + 12)], dk, 0.9)
    if i == 5:
        curls(db, 85, 126, 40, 34, 7, c, 18)
    if i == 5:
        for k in range(9):
            x = 54 + k * 8
            fill(df, ell(x, 96 - 6 * math.sin(k / 8 * math.pi), 7, 7, 10), c)
        fill(df, [(50, 140), (48, 110), (60, 90), (85, 80), (110, 90), (122, 110), (120, 140), (114, 128), (116, 104),
                  (85, 100), (56, 104), (56, 128)], c)
        stroke(df, [(62, 96), (70, 90), (80, 88)], hi, 1.8)
    else:
        fill(df, BANGS, c)
        for p in ([(82, 97), (80, 89), (82, 83)], [(98, 97), (98, 89), (96, 83)], [(112, 101), (112, 94), (108, 87)],
                  [(66, 98), (64, 93), (67, 88)]):
            stroke(df, p, dk, 1.0)
        stroke(df, [(57, 112), (62, 100), (70, 93)], hi, 2.0)
        stroke(df, [(100, 86), (106, 89)], hi, 1.6)
    if i == 2:
        for bx in (57, 113):
            stroke(df, [(bx - 9, 99), (bx, 104), (bx + 9, 99)], dk, 1.0)
            part(df, ell(bx, 103.5, 4, 2.6, 10), (255, 130, 180), 0.9)
            stroke(df, [(bx - 5, 86), (bx - 1, 83)], hi, 1.6)
    if i == 4:
        for bx in (56, 114):
            bow(df, bx, 102, 0.75, (120, 200, 250), WHITE)
    return finish(bi), finish(fi)


# ---------------------------------------------------------------- tops
TORSO = [(72, 151), (98, 151), (101, 162), (99, 182), (100, 195), (85, 197), (70, 195), (71, 182), (69, 162)]
CAMI = [(73, 158), (97, 158), (101, 170), (99, 195), (85, 197), (71, 195), (69, 170)]


def sleeve_pts(arm, frac, w):
    a, b = arm
    return capsule(a, (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac), w)


def sleeve_end(arm, frac):
    a, b = arm
    return (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac)


def puff_sleeves(d, c, trim=None, frac=0.38, w=14):
    for arm in (L_ARM, R_ARM):
        fill(d, sleeve_pts(arm, frac, w), c)
        if trim:
            x, y = sleeve_end(arm, frac)
            stroke(d, [(x - 5, y - 1), (x, y + 1.5), (x + 5, y - 1)], trim, 1.6)


TOPS = ["candy tank", "bear tee", "strawberry top", "sailor blouse", "gingham cami", "fluffy hoodie"]


def top(i):  # drawn wide, squeezed in finish(sq=True)
    im, d = canvas()
    if i == 0:
        c = (150, 206, 250)
        for x0, x1 in ((77, 78), (93, 92)):
            stroke(d, [(x0, 160), (x1, 151)], c, 2.2)
        pattern(im, CAMI, c, polka((255, 255, 255, 170), 1.1, 6))
        lace_row(d, 72, 98, 158, 2.0, (255, 182, 214))
        stroke(d, [(85, 180), (85, 192)], (255, 236, 150), 1.4)
        part(d, heart_pts(85, 177, 1.5), (255, 110, 170), 0.9)
        dot(d, 83, 174, 0.8, WHITE)
    if i == 1:
        c = (255, 246, 210)
        puff_sleeves(d, c, (255, 206, 90))
        fill(d, TORSO, c)
        stroke(d, [(79, 151), (85, 155), (91, 151)], (255, 206, 90), 1.6)
        for ex in (80, 90):
            part(d, ell(ex, 169, 2.6, 2.6, 10), (226, 176, 126), 0.8)
        part(d, ell(85, 175, 6.5, 5.5, 14), (236, 196, 150), 0.9)
        dot(d, 82.5, 174.5, 0.8, LINE); dot(d, 87.5, 174.5, 0.8, LINE)
        part(d, ell(85, 177.5, 2.2, 1.5, 10), (255, 236, 220), 0.6)
        dot(d, 85, 177, 0.6, LINE)
        bow(d, 85, 183, 0.5, (255, 120, 170))
        for x, y in ((75, 186), (95, 165)):
            part(d, heart_pts(x, y, 0.7), (255, 150, 190), 0.6)
    if i == 2:
        c = (255, 182, 208)
        puff_sleeves(d, c, WHITE)
        pattern(im, TORSO, c, lambda td: [strawberry(td, x + (4 if (y // 9) % 2 else 0), y, 0.42, 0.4)
                                          for y in range(158, 200, 9) for x in range(66, 106, 8)])
        part(d, ell(79.5, 154, 6, 3.6, 12), WHITE, 0.9)
        part(d, ell(90.5, 154, 6, 3.6, 12), WHITE, 0.9)
        bow(d, 85, 156, 0.6, RED)
    if i == 3:
        puff_sleeves(d, WHITE, (60, 80, 150), 0.42, 12)
        fill(d, TORSO, WHITE)
        part(d, [(71, 151), (99, 151), (98, 158), (85, 172), (72, 158)], (60, 80, 150), 0.9)
        stroke(d, [(73, 155), (85, 168), (97, 155)], WHITE, 0.9)
        bow(d, 85, 170, 0.65, RED)
        stroke(d, [(72, 190), (98, 190)], (60, 80, 150), 1.2)
    if i == 4:
        c = (176, 214, 255)
        for x0, x1 in ((77, 78), (93, 92)):
            stroke(d, [(x0, 160), (x1, 151)], WHITE, 2.0)
        pattern(im, CAMI, c, gingham((90, 140, 220), 3))
        lace_row(d, 72, 98, 158, 1.9)
        lace_row(d, 71, 99, 196, 2.0)
        bow(d, 85, 162, 0.6, (255, 120, 170), WHITE)
    if i == 5:
        c, trim = (255, 182, 214), (255, 248, 236)
        part(d, ell(85, 151, 15, 6), (240, 140, 180))
        for arm, hand in ((L_ARM, L_HAND), (R_ARM, R_HAND)):
            fill(d, capsule(arm[0], (hand[0] + (arm[0][0] - hand[0]) * 0.18, hand[1] - 6), 11), c)
        fill(d, TORSO, c)
        for y in range(154, 197, 4):
            part(d, ell(85, y, 2.6, 2.4, 10), trim, 0.6)
        for hx, hy in ((63, 193), (107, 193)):
            part(d, ell(hx, hy, 6, 3, 12), trim, 0.6)
        star(d, 94, 166, 3.4, (255, 220, 90), 0.7)
        part(d, [(73, 180), (81, 180), (81, 188), (73, 188)], (240, 140, 180), 0.7)
    return finish(im, sq=True)


# ---------------------------------------------------------------- bottoms
BOTTOMS = ["polka skirt", "gingham skirt", "tutu", "dot capris", "tartan mini", "patch shorts"]


def bottom(i):
    im, d = canvas()
    skirt = [(71, 191), (99, 191), (106, 219), (85, 221), (64, 219)]
    if i == 0:
        pattern(im, skirt, (255, 140, 186), polka(WHITE, 1.4, 6))
        lace_row(d, 64, 106, 221, 2.1)
    if i == 1:
        pattern(im, skirt, (255, 236, 150), gingham((240, 170, 60), 3))
        bow(d, 97, 195, 0.55, (255, 120, 170))
        stroke(d, [(71, 193), (99, 193)], (240, 170, 60), 1.2)
    if i == 2:
        fill(d, [(71, 191), (99, 191), (108, 210), (62, 210)], (206, 180, 252))
        for k, x in enumerate(range(62, 110, 6)):
            part(d, ell(x, 211, 3.6, 3.4, 10), (222, 204, 255), 0.7)
            part(d, ell(x + 3, 216.5, 3.6, 3.4, 10), (240, 228, 255), 0.7)
        for x, y in ((76, 198), (92, 201), (84, 206), (70, 205), (98, 207)):
            star(d, x, y, 1.6, WHITE, line=False)
    if i == 3:
        legs = [(70, 191), (100, 191), (101, 204), (97, 258), (87, 258), (85, 210), (83, 258), (73, 258), (69, 204)]
        pattern(im, legs, (110, 196, 244), polka((255, 120, 170), 1.8, 8))
        for bx in (78, 92):
            bow(d, bx, 254, 0.7, (255, 120, 170))
    if i == 4:
        def tartan(td):
            for x in range(20, 150, 7):
                td.rectangle((x * S, 60 * S, (x + 2.5) * S, 300 * S), fill=(170, 30, 60, 150))
                td.rectangle(((x + 4) * S, 60 * S, (x + 4.6) * S, 300 * S), fill=(255, 220, 90, 200))
            for y in range(150, 260, 7):
                td.rectangle((20 * S, y * S, 150 * S, (y + 2.5) * S), fill=(170, 30, 60, 150))
                td.rectangle((20 * S, (y + 4) * S, 150 * S, (y + 4.6) * S), fill=(255, 220, 90, 200))
        pattern(im, [(71, 191), (99, 191), (105, 216), (65, 216)], (236, 90, 120), tartan)
        for x in (75, 80, 85, 90, 95):
            stroke(d, [(x, 197), (x + (x - 85) * 0.35, 215)], (150, 30, 60), 0.7)
    if i == 5:
        fill(d, [(70, 191), (100, 191), (102, 214), (87, 215), (85, 203), (83, 215), (68, 214)], (126, 162, 214))
        stroke(d, [(70, 210), (83, 211)], (226, 236, 250), 1.6)
        stroke(d, [(87, 211), (100, 210)], (226, 236, 250), 1.6)
        part(d, heart_pts(76, 200, 0.9), (255, 120, 170), 0.6)
        star(d, 94, 203, 2.6, (255, 220, 90), 0.6)
        stroke(d, [(70, 194), (100, 194)], (90, 124, 180), 0.8)
    return finish(im, sq=True)


# ---------------------------------------------------------------- shoes
SHOES = ["flower sandals", "strawberry mary janes", "pastel sneakers", "fluffy boots", "cowgirl boots"]


def shoes(i):
    im, d = canvas()
    for x in (77, 93):
        if i == 0:
            part(d, [(x - 8, 285), (x + 8, 285), (x + 8, 294), (x - 8, 294)], WHITE)
            stroke(d, [(x - 8, 290), (x + 8, 290)], (255, 182, 214), 1.0)
            stroke(d, [(x - 6, 284), (x, 279), (x + 6, 284)], (255, 120, 170), 2.0)
            flower(d, x, 281, 4, (255, 150, 190), (255, 214, 90))
        if i == 1:
            part(d, [(x - 5, 262), (x + 5, 262), (x + 5, 282), (x - 5, 282)], WHITE, 0.8)
            lace_row(d, x - 5, x + 5, 262, 1.8)
            fill(d, [(x - 8, 293), (x - 7, 283), (x + 6, 282), (x + 10, 288), (x + 9, 293)], RED)
            stroke(d, [(x - 6, 284), (x + 6, 283)], (160, 30, 50), 1.4)
            strawberry(d, x + 3, 288, 0.5, 0.5)
        if i == 2:
            fill(d, [(x - 8, 292), (x - 7, 281), (x - 1, 276), (x + 6, 279), (x + 10, 285), (x + 10, 293)],
                 (206, 186, 252))
            stroke(d, [(x - 8, 291), (x + 10, 291)], WHITE, 2.0)
            part(d, ell(x + 6, 287, 3.4, 2.8, 10), WHITE, 0.7)
            stroke(d, [(x - 4, 279), (x + 1, 283)], (255, 120, 170), 1.2)
            stroke(d, [(x - 2, 278), (x + 3, 281)], (255, 120, 170), 1.2)
            star(d, x - 3, 287, 1.8, (255, 220, 90), 0.5)
        if i == 3:
            fill(d, [(x - 7, 254), (x + 7, 254), (x + 7, 280), (x + 10, 286), (x + 10, 294), (x - 8, 294), (x - 8, 280)],
                 (255, 186, 214))
            for xx in range(x - 7, x + 8, 3):
                part(d, ell(xx, 255, 2.6, 2.4, 10), (255, 248, 236), 0.6)
            part(d, ell(x + 6, 262, 2.4, 2.4, 10), WHITE, 0.6)
            stroke(d, [(x - 8, 291), (x + 10, 291)], (240, 130, 170), 1.2)
        if i == 4:
            fill(d, [(x - 6, 244), (x + 6, 244), (x + 6, 278), (x + 10, 285), (x + 10, 294), (x - 7, 294), (x - 7, 278)],
                 (186, 116, 70))
            stroke(d, [(x - 6, 250), (x, 254), (x + 6, 250)], (236, 180, 120), 1.2)
            stroke(d, [(x - 3, 266), (x, 271), (x + 3, 266)], (120, 70, 40), 1.0)
            star(d, x, 259, 2.6, (255, 220, 90), 0.6)
            stroke(d, [(x - 7, 290), (x + 10, 290)], (120, 70, 40), 1.0)
    return finish(im, sq=True)


# ---------------------------------------------------------------- head accessories
HEADS = ["none", "polka bow", "strawberry clips", "beret", "heart shades", "flower crown", "round glasses"]


def head(i):
    im, d = canvas()
    if i == 1:
        for side in (-1, 1):
            pts = [(112, 90), (112 + side * 15, 80), (112 + side * 16, 101)]
            pattern(im, pts, (255, 96, 150), polka(WHITE, 1.1, 5))
            part(d, pts, None, 0.9)
        part(d, ell(112, 90, 4.2, 4.2), (255, 150, 190))
        part(d, [(110, 94), (104, 110), (109, 108)], (255, 96, 150), 0.9)
        part(d, [(114, 94), (120, 110), (115, 108)], (255, 96, 150), 0.9)
    if i == 2:
        strawberry(d, 57, 106, 1.25)
        strawberry(d, 63, 94, 1.05)
    if i == 3:
        fill(d, [(56, 96), (62, 84), (80, 78), (102, 78), (118, 86), (120, 94), (104, 96), (84, 97)], (232, 76, 100))
        part(d, ell(88, 77, 2.4, 2.4, 8), (232, 76, 100), 0.8)
        stroke(d, [(64, 92), (86, 94), (114, 91)], (180, 40, 70), 0.8)
        part(d, heart_pts(108, 89, 0.9), WHITE, 0.6)
    if i == 4:
        for cx in (73, 97):
            part(d, heart_pts(cx, 121, 2.8), (255, 96, 150), 1.3)
            dot(d, cx - 4, 117, 1.4, (255, 214, 232))
        stroke(d, [(81, 118), (85, 116.5), (89, 118)], lw=1.2)
    if i == 5:
        cols = [(255, 150, 190), (255, 230, 110), WHITE, (190, 170, 255), (255, 150, 190), (255, 230, 110), WHITE]
        for k, col in enumerate(cols):
            a = math.pi + (k + 0.5) / len(cols) * math.pi
            x, y = 85 + 36 * math.cos(a), 112 + 32 * math.sin(a)
            fill(d, ell(x + 3, y + 2, 3, 2, 8), LEAF)
            flower(d, x, y, 5, col, (255, 200, 80))
    if i == 6:
        for cx in (73, 97):
            d.ellipse(((cx - 8.5) * S, 112.5 * S, (cx + 8.5) * S, 129.5 * S), outline=LINE, width=round(1.4 * S))
            d.ellipse(((cx - 7.5) * S, 113.5 * S, (cx + 7.5) * S, 128.5 * S), outline=(240, 120, 170), width=S)
        stroke(d, [(81.5, 119), (85, 117), (88.5, 119)], lw=1.3)
    return finish(im) if i else None


# ---------------------------------------------------------------- bling (jewelry + bags)
BLINGS = ["none", "bow necklace", "candy beads", "heart choker", "strawberry bag", "star tote", "heart purse"]


def bling(i):
    im, d = canvas()
    if i == 1:
        for k in range(13):
            t = k / 12
            x = 75 + 20 * t
            y = 151 + 15 * math.sin(t * math.pi)
            dot(d, x, y, 1.15, (40, 30, 40))
        bow(d, 85, 168, 0.55, (40, 30, 40))
    if i == 2:
        cols = [(255, 120, 170), (120, 200, 250), (255, 220, 90), (150, 220, 150), (200, 170, 255)]
        for k in range(11):
            t = k / 10
            part(d, ell(75 + 20 * t, 151 + 13 * math.sin(t * math.pi), 1.6, 1.6, 8), cols[k % 5], 0.5)
        part(d, heart_pts(85, 168, 0.9), (255, 120, 170), 0.6)
    if i == 3:
        part(d, [(80, 149.5), (90, 149.5), (90, 152.5), (80, 152.5)], (255, 96, 150), 0.7)
        part(d, heart_pts(85, 155, 0.7), RED, 0.6)
        for ex in (51, 119):
            stroke(d, [(ex, 136), (ex, 140)], (255, 200, 80), 0.8)
            part(d, heart_pts(ex, 142, 0.7), (255, 96, 150), 0.6)
    if i == 4:
        stroke(d, [(111, 199), (118, 210)], lw=1.2)
        strawberry(d, 119, 219, 1.9)
    if i == 5:
        stroke(d, [(53, 206), (57, 196), (63, 206)], lw=1.4)
        pattern(im, [(46, 206), (68, 206), (70, 230), (44, 230)], (255, 226, 120), gingham((240, 170, 60), 3))
        part(d, [(46, 206), (68, 206), (70, 230), (44, 230)], None, 1.0)
        star(d, 57, 218, 6, (100, 170, 240))
    if i == 6:
        stroke(d, [(111, 199), (118, 210)], lw=1.2)
        fill(d, heart_pts(119, 218, 2.4), RED)
        star(d, 119, 216, 3.2, (255, 214, 90))
    return finish(im, sq=True) if i else None


# ---------------------------------------------------------------- screens + UI
def font(sz):
    return ImageFont.truetype(FONT, round(sz * S))


def title(d, x, y, text, sz, fillc=WHITE, strokec=HOTPINK, sw=1.4):
    d.text((x * S, y * S), text, font=font(sz), anchor="mm", fill=fillc, stroke_width=round(sw * S),
           stroke_fill=strokec)


def swash_title(d, x, y, text, sz):
    """Swirly logo-style lettering: magenta letters, white inline, pink outer outline."""
    f = ImageFont.truetype(SWASH, round(sz * S))
    f.set_variation_by_name("ExtraBold")
    for sw, col in ((2.4, (176, 20, 96)), (1.5, WHITE)):
        d.text((x * S, y * S), text, font=f, anchor="mm", fill=col, stroke_width=round(sw * S), stroke_fill=col)
    d.text((x * S, y * S), text, font=f, anchor="mm", fill=(236, 50, 140))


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
    for x, y in ((12, 120), (158, 150), (12, 240), (158, 260)):
        star(d, x, y, 4, (255, 240, 160), 0.7)
    part(d, ell(85, 293, 52, 11), (255, 200, 90), 1.3)
    fill(d, ell(85, 291, 44, 7), (255, 226, 146))
    return down(im)


def swirl(d, x, y, s, c, flip=1):
    pts = [(x + flip * s * math.cos(t) * (1 - t / 12), y + s * math.sin(t) * (1 - t / 12)) for t in
           [k * 0.5 for k in range(14)]]
    stroke(d, pts, c, 1.0)


def bg_reveal():
    im = Image.new("RGBA", (W * S, H * S), (150, 214, 245, 255))
    d = ImageDraw.Draw(im)
    for x, y, r in [(10, 90, 26), (160, 150, 30), (24, 250, 22), (150, 300, 24), (90, 20, 18), (60, 175, 14),
                    (130, 70, 12)]:
        flower(d, x, y, r, (196, 234, 252), (176, 224, 250), line=False)
    for x, y, r in [(22, 86, 6), (150, 96, 5), (30, 206, 5), (146, 214, 6)]:
        star(d, x, y, r, (255, 240, 160))
    part(d, ell(85, 293, 52, 11), (255, 200, 90), 1.3)
    fill(d, ell(85, 291, 44, 7), (255, 226, 146))
    swirl(d, 22, 46, 6, WHITE, 1)
    swirl(d, 148, 46, 6, WHITE, -1)
    star(d, 140, 30, 4.5, (255, 240, 160), 0.8)
    star(d, 30, 62, 3, WHITE, 0.6)
    title(d, 85, 46, "so cute!", 30, sw=1.8)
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


CATS = ["hair", "top", "bottom", "shoes", "head", "bling"]


def ui_header(cat):
    im, d = canvas()
    d.rectangle((0, 0, W * S, 17 * S), fill=PINK)
    star(d, 40, 8.5, 3.2, (255, 240, 160), 0.6)
    star(d, 130, 8.5, 3.2, (255, 240, 160), 0.6)
    swash_title(d, 85, 9, "dress up!", 15)
    title(d, 85, 26, f"< {cat} >", 13, (150, 40, 90), WHITE, 1.0)
    for k in range(len(CATS)):
        dot(d, 65 + k * 8, 35, 2, PINK if k == CATS.index(cat) else WHITE)
    return down(im)


def ui_box():
    im = Image.new("RGBA", (37 * S, 37 * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, 37 * S - 1, 37 * S - 1), radius=6 * S, fill=WHITE,
                                         outline=(244, 192, 209), width=S)
    return im.resize((37, 37), Image.LANCZOS)


def ui_arrow(right):
    im = Image.new("RGBA", (6 * S, 12 * S), (0, 0, 0, 0))
    pts = [(0, 0), (6 * S, 6 * S), (0, 12 * S)] if right else [(6 * S, 0), (0, 6 * S), (6 * S, 12 * S)]
    ImageDraw.Draw(im).polygon(pts, fill=HOTPINK)
    return im.resize((6, 12), Image.LANCZOS)


def ui_footer():
    im, d = canvas()
    d.rectangle((0, 305 * S, W * S, H * S), fill=PINK)
    d.text((85 * S, 312.5 * S), "L: type   R: next   hold R: save", font=font(10), anchor="mm", fill=WHITE)
    return down(im)


def sel_frame():
    im = Image.new("RGBA", (38 * S, 38 * S), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((S, S, 37 * S - 1, 37 * S - 1), radius=6 * S, outline=PINK, width=3 * S)
    return im.resize((38, 38), Image.LANCZOS)


def saved_pill():
    im, d = canvas()
    d.rounded_rectangle((35 * S, 68 * S, 135 * S, 87 * S), radius=9 * S, fill=WHITE, outline=HOTPINK, width=S)
    d.text((85 * S, 77.5 * S), "outfit saved!", font=font(13), anchor="mm", fill=HOTPINK)
    return down(im)


def none_thumb():
    im = Image.new("RGBA", (30 * S, 30 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6 * S, 6 * S, 24 * S, 24 * S), outline=(244, 170, 200), width=2 * S)
    d.line((10 * S, 20 * S, 20 * S, 10 * S), fill=(244, 170, 200), width=2 * S)
    return im.resize((30, 30), Image.LANCZOS)


def thumb(img, size=30):
    c = img.crop(img.getbbox())
    s = min(size / c.width, size / c.height)
    c = c.resize((max(1, round(c.width * s)), max(1, round(c.height * s))), Image.LANCZOS)
    t = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    t.alpha_composite(c, ((size - c.width) // 2, (size - c.height) // 2))
    return t


# ---------------------------------------------------------------- home menu
STRIPES = [(190, 224, 250), (206, 232, 252), (255, 244, 190), (255, 250, 222), (255, 236, 186),
           (255, 226, 204), (255, 244, 190), (255, 250, 222)]
MAGENTA, MAG_DARK = (232, 48, 140), (176, 20, 100)


def swash(d, x, y, text, sz, fillc=MAGENTA, inline=WHITE, outer=MAG_DARK):
    f = ImageFont.truetype(SWASH, round(sz * S))
    f.set_variation_by_name("ExtraBold")
    d.text((x * S, y * S), text, font=f, anchor="mm", fill=outer, stroke_width=round(sz * 0.16 * S), stroke_fill=outer)
    d.text((x * S, y * S), text, font=f, anchor="mm", fill=inline, stroke_width=round(sz * 0.09 * S), stroke_fill=inline)
    d.text((x * S, y * S), text, font=f, anchor="mm", fill=fillc)


def pink_star(d, x, y, r):
    star(d, x, y, r, (236, 96, 150), 0, line=False)


def home_bg():
    im = Image.new("RGBA", (W * S, H * S), (255, 250, 222, 255))
    d = ImageDraw.Draw(im)
    y, k = 0, 0
    while y < H:
        h = 18 if k % 2 == 0 else 12
        d.rectangle((0, y * S, W * S, (y + h) * S), fill=STRIPES[k % len(STRIPES)])
        y += h
        k += 1
    swash(d, 85, 30, "my cyber", 30)
    swash(d, 88, 66, "deck", 36)
    for x, yy in ((50, 21), (54, 26), (44, 27)):              # little white stars on the letters
        star(d, x, yy, 1.9, WHITE, 0, line=False)
    star(d, 70, 57, 2.4, WHITE, 0, line=False)
    star(d, 75, 63, 1.6, WHITE, 0, line=False)
    for x, yy, r in ((14, 18, 6), (156, 14, 5), (150, 52, 7), (20, 66, 4.5), (160, 86, 3.5), (8, 44, 3)):
        pink_star(d, x, yy, r)
    for x, yy, r in ((22, 292, 5), (148, 282, 6), (86, 296, 3.5), (12, 240, 3), (160, 230, 4)):
        pink_star(d, x, yy, r)
    d.text((85 * S, 312 * S), "L: move   R: open   hold L: home", font=font(10), anchor="mm", fill=MAG_DARK)
    return down(im)


def home_pill(label, on):
    im, d = canvas()
    d.rounded_rectangle((12 * S, 2 * S, 158 * S, 38 * S), radius=18 * S, fill=MAGENTA if on else WHITE,
                        outline=MAG_DARK, width=round(1.4 * S))
    d.rounded_rectangle((15 * S, 5 * S, 155 * S, 35 * S), radius=15 * S, outline=WHITE if on else (255, 182, 214),
                        width=round(1.0 * S))
    if on:
        swash(d, 85, 19.5, label, 19, WHITE, MAGENTA, MAG_DARK)
        star(d, 28, 20, 4.5, WHITE, 0, line=False)
        star(d, 142, 20, 4.5, WHITE, 0, line=False)
    else:
        swash(d, 85, 19.5, label, 19)
    return im.crop((0, 0, W * S, 40 * S)).resize((W, 40), Image.LANCZOS)


# ---------------------------------------------------------------- build
def main():
    base = body()
    hb, hf = zip(*[hair(i) for i in range(len(HAIRS))])
    tops = [top(i) for i in range(len(TOPS))]
    bots = [bottom(i) for i in range(len(BOTTOMS))]
    shs = [shoes(i) for i in range(len(SHOES))]
    hds = [head(i) for i in range(len(HEADS))]
    bls = [bling(i) for i in range(len(BLINGS))]

    def girl(h, t, b, s, hd=0, bl=0):
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for L in (hb[h], base, bots[b], tops[t], shs[s], hf[h], hds[hd], bls[bl]):
            if L is not None:
                g.alpha_composite(L)
        return g

    def hair_thumb(i):
        im, d = canvas()
        fill(d, HEAD, SKIN)
        g = finish(im)
        g.alpha_composite(hb[i]); g.alpha_composite(hf[i])
        return thumb(g.crop((28, 66, 142, 245)))

    def acc_thumb(img, crop):
        if img is None:
            return none_thumb()
        return thumb(img.crop(crop) if crop else img)

    thumbs = [[hair_thumb(i) for i in range(len(HAIRS))], [thumb(x) for x in tops], [thumb(x) for x in bots],
              [thumb(x) for x in shs], [acc_thumb(x, None) for x in hds], [acc_thumb(x, None) for x in bls]]

    bgd, bgr, foot, frame, box = bg_dress(), bg_reveal(), ui_footer(), sel_frame(), ui_box()
    arrL, arrR = ui_arrow(False), ui_arrow(True)

    def dress_screen(outfit, cat, sel):
        s = bgd.copy(); s.alpha_composite(girl(*outfit)); s.alpha_composite(ui_header(CATS[cat]))
        off = max(0, min(sel - 3, len(thumbs[cat]) - 4))
        for k in range(4):
            x = 6 + k * 40
            s.alpha_composite(box, (x, 39)); s.alpha_composite(thumbs[cat][off + k], (x + 4, 43))
            if off + k == sel:
                s.alpha_composite(frame, (x, 39))
        if off > 0:
            s.alpha_composite(arrL, (0, 52))
        if off + 4 < len(thumbs[cat]):
            s.alpha_composite(arrR, (164, 52))
        s.alpha_composite(foot)
        return s

    panels = [("tops", dress_screen((0, 0, 0, 0, 1, 1), 1, 0)),
              ("hair", dress_screen((4, 2, 2, 1, 0, 4), 0, 4)),
              ("head", dress_screen((1, 3, 4, 4, 3, 1), 4, 3))]
    p = bgd.copy(); p.alpha_composite(girl(3, 4, 1, 0, 2, 5)); p.alpha_composite(curtain(0.7))
    panels.append(("curtain closing", p))
    p = bgr.copy(); p.alpha_composite(girl(3, 4, 1, 0, 2, 5)); p.alpha_composite(curtain(0.1))
    p.alpha_composite(saved_pill()); panels.append(("ta-da reveal", p))
    for k, o in enumerate([(5, 1, 3, 2, 6, 2), (2, 5, 0, 3, 5, 6), (0, 0, 5, 4, 4, 3)]):
        p = bgr.copy(); p.alpha_composite(girl(*o)); p.alpha_composite(curtain(0)); panels.append((f"outfit {k + 1}", p))
    hb_img = home_bg()
    for k, lab in enumerate(APP_LABELS):
        hb_img.alpha_composite(home_pill(lab, k == 0), (0, 104 + k * 50))
    panels.append(("home menu", hb_img))

    sc3, gap = 3, 20
    cols = 5
    rows = (len(panels) + cols - 1) // cols
    sheet = Image.new("RGBA", (cols * (W * sc3 + gap) + gap, rows * (H * sc3 + 60) + gap), (255, 246, 250, 255))
    sd = ImageDraw.Draw(sheet)
    for k, (name, pnl) in enumerate(panels):
        x = gap + (k % cols) * (W * sc3 + gap)
        y = gap + (k // cols) * (H * sc3 + 60)
        sheet.alpha_composite(pnl.resize((W * sc3, H * sc3), Image.LANCZOS), (x, y))
        sd.text((x + W * sc3 // 2, y + H * sc3 + 26), name, font=ImageFont.truetype(FONT, 30), anchor="mm",
                fill=(150, 40, 90))
    sheet.convert("RGB").save(HERE / "preview.png")

    # ---- firmware export
    sp = [("BG_DRESS", bgd, "full"), ("BG_REVEAL", bgr, "full"), ("BODY", base, "trim")]
    groups = {"HAIR_BACK": hb, "HAIR_FRONT": hf, "TOP": tops, "BOTTOM": bots, "SHOES": shs, "HEAD": hds,
              "BLING": bls}
    for name, group in groups.items():
        for i, img in enumerate(group):
            sp.append((f"{name}_{i}", img, "trim"))
    for c, row in enumerate(thumbs):
        for i, t in enumerate(row):
            sp.append((f"THUMB_{c}_{i}", t, "box"))
    for c, cat in enumerate(CATS):
        sp.append((f"HEADER_{c}", ui_header(cat), "trim"))
    sp += [("UI_FOOTER", foot, "trim"), ("UI_BOX", box, "box"), ("SEL_FRAME", frame, "box"),
           ("ARROW_L", arrL, "box"), ("ARROW_R", arrR, "box"), ("DRAPE", curtain(1), "trim"),
           ("VALANCE", curtain(0), "trim"), ("SAVED_PILL", saved_pill(), "trim")]
    extra = [f"static const uint8_t ITEM_COUNT[{len(CATS)}] = {{" + ", ".join(str(len(r)) for r in thumbs) + "};"]
    for name, group in groups.items():
        extra.append(f"static const Sprite *const {name}S[] = {{" +
                     ", ".join(f"&{name}_{i}" for i in range(len(group))) + "};")
    for c, row in enumerate(thumbs):
        extra.append(f"static const Sprite *const THUMBS_{c}[] = {{" +
                     ", ".join(f"&THUMB_{c}_{i}" for i in range(len(row))) + "};")
    extra.append(f"static const Sprite *const *const THUMBS[] = {{" +
                 ", ".join(f"THUMBS_{c}" for c in range(len(CATS))) + "};")
    extra.append(f"static const Sprite *const HEADERS[] = {{" +
                 ", ".join(f"&HEADER_{c}" for c in range(len(CATS))) + "};")
    export_header(sp, extra, HERE.parent / "src" / "apps" / "dressup_art.h")

    hp = [("HOME_BG", home_bg(), "full")]
    for k, lab in enumerate(APP_LABELS):
        hp += [(f"PILL_ON_{k}", home_pill(lab, True), "box"), (f"PILL_OFF_{k}", home_pill(lab, False), "box")]
    hx = [f"static const int HOME_PILL_COUNT = {len(APP_LABELS)};",
          "static const Sprite *const PILL_ON[] = {" + ", ".join(f"&PILL_ON_{k}" for k in range(len(APP_LABELS))) + "};",
          "static const Sprite *const PILL_OFF[] = {" + ", ".join(f"&PILL_OFF_{k}" for k in range(len(APP_LABELS))) + "};"]
    export_header(hp, hx, HERE.parent / "src" / "apps" / "home_art.h")
    import json
    meta = {"sprites": DEMO, "counts": [len(r) for r in thumbs], "cats": CATS, "apps": APP_LABELS}
    (HERE / "demo" / "sprites.js").write_text("window.ART = " + json.dumps(meta) + ";\n")


def to565(r, g, b):
    return ((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3)


def export_header(sprites, extra, path):
    """mode: full = opaque whole image, trim = cropped to content (keeps position), box = whole image at 0,0."""
    out = ["// Generated by art/make_art.py - do not edit by hand.", "#pragma once", '#include "../sprite.h"', ""]
    for name, img, mode in sprites:
        if img is None or img.getbbox() is None:
            out.append(f"static const Sprite {name} = {{0, 0, 0, 0, nullptr, nullptr}};")
            continue
        box = img.getbbox() if mode == "trim" else (0, 0, img.width, img.height)
        c = img.crop(box)
        data = list(c.get_flattened_data())
        px = [to565(r, g, b) for r, g, b, a in data]
        rows = [",".join(f"0x{v:04X}" for v in px[i:i + 24]) for i in range(0, len(px), 24)]
        out.append(f"static const uint16_t {name}_PX[] = {{\n" + ",\n".join(rows) + "};")
        alpha = "nullptr"
        if mode != "full":
            al = [a for *_, a in data]
            rows = [",".join(str(v) for v in al[i:i + 40]) for i in range(0, len(al), 40)]
            out.append(f"static const uint8_t {name}_A[] = {{\n" + ",\n".join(rows) + "};")
            alpha = f"{name}_A"
        x, y = (box[0], box[1]) if mode == "trim" else (0, 0)
        out.append(f"static const Sprite {name} = {{{x}, {y}, {c.width}, {c.height}, {name}_PX, {alpha}}};")
    path.write_text("\n".join(out + [""] + extra) + "\n")
    demo = HERE / "demo" / "assets"
    demo.mkdir(parents=True, exist_ok=True)
    for name, img, mode in sprites:
        if img is None or img.getbbox() is None:
            DEMO[name] = None
            continue
        box = img.getbbox() if mode == "trim" else (0, 0, img.width, img.height)
        img.crop(box).save(demo / f"{name}.png")
        DEMO[name] = [box[0], box[1]] if mode == "trim" else [0, 0]


DEMO = {}


if __name__ == "__main__":
    main()
