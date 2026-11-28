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

LINE = (80, 40, 34)            # dark brown ink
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
    if base:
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


def finish(im, lw=1.35, sq=False):
    """Flat colors with one bold, even outline around the whole silhouette."""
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
BLUSH_BY_SKIN = [(255, 168, 182), (255, 150, 140), (236, 116, 106), (204, 86, 102), (172, 58, 92)]
SKINS = [("fair", (255, 234, 218)), ("light", (255, 218, 190)), ("tan", (234, 184, 142)),
         ("brown", (186, 128, 88)), ("deep", (124, 80, 54))]
HEAD = [(85, 85), (103, 87), (115, 97), (120, 112), (118, 127), (110, 138), (97, 144.5), (85, 146), (73, 144.5),
        (60, 138), (52, 127), (50, 112), (55, 97), (67, 87)]
EYE_Y = 124


def squeeze(im):
    nw = round(im.width * SQ)
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste(im.resize((nw, im.height), Image.LANCZOS), ((im.width - nw) // 2, 0))
    return out


def body(skin):
    sk = SKINS[skin][1]
    im, d = canvas()
    for a, b in (L_ARM, R_ARM):
        fill(d, capsule(a, b, 5.6), sk)
    fill(d, ell(L_HAND[0] + 1, L_HAND[1] - 1, 4.4, 4.2), sk)
    fill(d, ell(R_HAND[0] - 1, R_HAND[1] - 1, 4.4, 4.2), sk)
    for a, b in (L_LEG, R_LEG):
        fill(d, capsule(a, b, 7.6), sk)
    fill(d, ell(77, 285, 5.4, 3.2), sk)
    fill(d, ell(93, 285, 5.4, 3.2), sk)
    fill(d, [(74, 151), (96, 151), (100, 160), (95, 180), (93, 186), (98, 200), (72, 200), (77, 186), (75, 180),
             (70, 160)], sk)
    d.rectangle((81 * S, 138 * S, 89 * S, 153 * S), fill=sk)
    part(d, [(75, 162), (95, 162), (96, 188), (74, 188)], WHITE)
    part(d, [(72, 190), (98, 190), (99, 204), (86, 206), (84, 206), (71, 204)], (255, 226, 238))
    out = finish(squeeze(im))
    out.alpha_composite(head_layer(sk, BLUSH_BY_SKIN[skin]))
    return out


def head_layer(sk, blush=(255, 168, 182)):
    im, d = canvas()
    fill(d, HEAD, sk)
    im = Image.alpha_composite(im, soft_blush(blush, 0.75))
    return finish(im)


BLUSH_X, BLUSH_Y = (68, 102), 135.5     # just under each eye


def soft_blush(color, strength, rx=4.8, ry=2.4, blur=1.3):
    """Gradient blush on the cheeks, faded at the edges and clipped to the face so it never spills."""
    from PIL import ImageChops
    im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for cx in BLUSH_X:
        d.ellipse(((cx - rx) * S, (BLUSH_Y - ry) * S, (cx + rx) * S, (BLUSH_Y + ry) * S),
                  fill=color + (int(255 * strength),))
    im = im.convert("RGBa").filter(ImageFilter.GaussianBlur(blur * S)).convert("RGBA")  # premultiplied: no dark halo
    face = Image.new("L", im.size, 0)
    ImageDraw.Draw(face).polygon(catmull(HEAD), fill=255)
    face = face.filter(ImageFilter.MinFilter(round(2.5 * S) * 2 + 1))   # stay a little inside the outline
    im.putalpha(ImageChops.multiply(im.split()[3], face))
    return im


def mix(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- eyes, brows, expressions
EYE_COLORS = [("brown", (150, 92, 60)), ("blue", (64, 136, 226)), ("green", (64, 168, 108)),
              ("violet", (148, 98, 222)), ("pink", (236, 98, 160)), ("honey", (214, 150, 44)),
              ("grey", (110, 120, 142))]
EYE_SHAPES = ["open", "wink", "closed"]


def sparkle4(d, x, y, r, c):
    pts = [(x, y - r), (x + r * 0.22, y - r * 0.22), (x + r, y), (x + r * 0.22, y + r * 0.22), (x, y + r),
           (x - r * 0.22, y + r * 0.22), (x - r, y), (x - r * 0.22, y - r * 0.22)]
    d.polygon([(px * S, py * S) for px, py in pts], fill=c)


def open_eye(im, d, cx, o, col):
    """Big dark oval eye, bold rim, white crescent shine, two little curled lashes."""
    y = EYE_Y
    rx, ry = 6.3, 8.2
    d.ellipse(((cx - rx - 1.2) * S, (y - ry - 1.2) * S, (cx + rx + 1.2) * S, (y + ry + 1.2) * S), fill=LINE)
    x0, y0, x1, y1 = round((cx - rx) * S), round((y - ry) * S), round((cx + rx) * S), round((y + ry) * S)
    g = Image.new("RGBA", (x1 - x0, y1 - y0))
    gd = ImageDraw.Draw(g)
    top, bottom = mix(col, (20, 10, 8), 0.72), mix(col, (20, 10, 8), 0.25)
    for yy in range(g.height):
        gd.line((0, yy, g.width, yy), fill=mix(top, bottom, yy / (g.height - 1)) + (255,))
    mask = Image.new("L", g.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, g.width - 1, g.height - 1), fill=255)
    # crescent shine on the lower-left inner edge
    md = ImageDraw.Draw(g)
    md.ellipse((0.9 * S, 1.4 * S, g.width - 2.6 * S, g.height - 0.9 * S), fill=(255, 255, 255, 255))
    for yy in range(g.height):
        pass
    inner = Image.new("RGBA", g.size, (0, 0, 0, 0))
    idr = ImageDraw.Draw(inner)
    for yy in range(g.height):
        idr.line((0, yy, g.width, yy), fill=mix(top, bottom, yy / (g.height - 1)) + (255,))
    imask = Image.new("L", g.size, 0)
    ImageDraw.Draw(imask).ellipse((2.0 * S, 0, g.width + 0.6 * S, g.height - 2.0 * S), fill=255)
    g.paste(inner, (0, 0), imask)
    im.paste(g, (x0, y0), mask)
    sparkle4(d, cx + 1.6, y - 3.4, 2.6, WHITE)          # star sparkles inside the eye
    sparkle4(d, cx - 1.8, y + 1.2, 1.3, WHITE)
    dot(d, cx + 2.9, y + 0.6, 0.75, WHITE)
    lashes(d, cx, y, rx, ry, o)


def lashes(d, cx, y, rx, ry, o):
    """Fan of long lashes around the top rim, longer toward the outer corner, plus a few lower lashes."""
    n = 9
    for k in range(n):
        u = -1 + 2 * k / (n - 1)                   # -1 inner corner .. 1 outer corner
        a = math.radians(270 + o * u * 78)
        bx, by = cx + (rx + 0.9) * math.cos(a), y + (ry + 0.9) * math.sin(a)
        nx, ny = math.cos(a) / rx, math.sin(a) / ry
        L = math.hypot(nx, ny)
        nx, ny = nx / L, ny / L
        length = 1.4 + 2.4 * ((u + 1) / 2) ** 1.3
        mx, my = bx + nx * length * 0.55, by + ny * length * 0.55
        tx, ty = bx + nx * length + o * length * 0.35, by + ny * length - length * 0.15
        stroke(d, [(bx, by), (mx, my), (tx, ty)], LINE, 0.75)
    for a_deg, ln in ((40, 1.4), (58, 1.2), (74, 0.9)):
        a = math.radians(90 - o * (90 - a_deg))
        bx, by = cx + (rx + 0.8) * math.cos(a), y + (ry + 0.8) * math.sin(a)
        stroke(d, [(bx, by), (bx + o * ln * 0.7, by + ln)], LINE, 0.6)


def closed_eye(d, cx, o):
    y = EYE_Y
    fill(d, [(cx - 6.6, y + 1.8), (cx - 3, y - 2.6), (cx + 3, y - 3.2), (cx + 6.8, y + 0.6), (cx + 3, y - 1.2),
             (cx - 3, y - 0.6)], LINE)
    for k, lx in enumerate((-3, 0, 3, 5.6)):
        bx = cx + lx * o
        by = y - 2.4 + (abs(lx) * 0.25)
        ln = 1.4 + k * 0.5
        stroke(d, [(bx, by), (bx + o * ln * 0.5, by - ln)], LINE, 0.7)


def eyes(ci, shape):
    im, d = canvas()
    col = EYE_COLORS[ci][1]
    for cx, o in ((69, -1), (101, 1)):
        if shape == 2 or (shape == 1 and o == 1):
            closed_eye(d, cx, o)
        else:
            open_eye(im, d, cx, o, col)
    return down(im)


BROWS = ["soft", "arched", "straight", "worried", "dots", "bold", "none"]
BROW_C = (122, 76, 58)


def brows(i):
    if BROWS[i] == "none":
        return None
    im, d = canvas()
    for cx, o in ((69, -1), (101, 1)):
        inner, outer = cx - 4 * o, cx + 5 * o
        y = 110.5
        if i == 0:
            stroke(d, [(inner, y + 0.6), (cx, y - 0.6), (outer, y + 0.4)], BROW_C, 0.9)
        if i == 1:
            stroke(d, [(inner, y + 1), (cx - 0.5 * o, y - 1.8), (outer, y + 0.8)], BROW_C, 1.0)
        if i == 2:
            stroke(d, [(inner, y), (outer, y + 0.4)], BROW_C, 1.2)
        if i == 3:
            stroke(d, [(inner, y - 1.6), (cx, y - 0.2), (outer, y + 1.2)], BROW_C, 1.0)
        if i == 4:
            d.ellipse(((cx - o * 1 - 2.2) * S, (y - 1.4) * S, (cx - o * 1 + 2.2) * S, (y + 1.4) * S), fill=BROW_C)
        if i == 5:
            stroke(d, [(inner, y + 0.8), (cx, y - 0.8), (outer, y + 0.4)], BROW_C, 1.8)
    return down(im)


EXPRS = ["smile", "big smile", "tongue", "laugh", "surprised", "cat", "pout"]   # mouth only
MOUTH_RED, TONGUE = (176, 64, 74), (255, 128, 150)


def mouth(i):
    im, d = canvas()
    if i == 0:
        stroke(d, [(82, 137.3), (85, 139.3), (88, 137.3)], (150, 70, 60), 1.0)
    if i == 1:
        part(d, [(80.8, 136.4), (89.2, 136.4), (88, 139.6), (85, 141.2), (82, 139.6)], MOUTH_RED, 0.8)
        fill(d, ell(85, 140, 2.4, 1.1, 10), TONGUE)
    if i == 3:
        part(d, [(79.6, 135.8), (90.4, 135.8), (89.2, 140.4), (85, 142.6), (80.8, 140.4)], MOUTH_RED, 0.8)
        fill(d, [(80.6, 136.2), (89.4, 136.2), (88.8, 137.6), (81.2, 137.6)], WHITE)
        fill(d, ell(85, 141, 2.8, 1.3, 10), TONGUE)
    if i == 2:
        stroke(d, [(81.5, 137.2), (85, 139.2), (88.5, 137.2)], (150, 70, 60), 1.0)
        part(d, ell(87, 139.6, 1.6, 1.5, 10), TONGUE, 0.6)
    if i == 4:
        part(d, ell(85, 138.6, 1.7, 2.1, 10), MOUTH_RED, 0.7)
    if i == 5:
        stroke(d, [(81.4, 137), (83.2, 138.8), (85, 137.4), (86.8, 138.8), (88.6, 137)], (150, 70, 60), 0.9)
    if i == 6:
        part(d, ell(85, 138.2, 1.7, 1.3, 10), (255, 120, 150), 0.6)
        stroke(d, [(84, 137.6), (86, 137.6)], (190, 80, 100), 0.4)
    return down(im)


# ---------------------------------------------------------------- makeup (drawn over the face, no outline)
MAKEUPS = ["none", "long lashes", "glitter blush", "glossy lips", "freckles", "star sticker", "heart blush",
           "pastel shadow"]


def makeup(i):
    if i == 0:
        return None
    im, d = canvas()
    y = EYE_Y
    for cx, o in ((69, -1), (101, 1)):
        if i == 1:
            for lx in (5.2, 6.6):
                stroke(d, [(cx + lx * o, y - 6 + (lx - 5.2) * 2), (cx + (lx + 2.4) * o, y - 8.6 + (lx - 5.2) * 2.4)],
                       LINE, 1.0)
            for lx in (-2, 1, 4):
                stroke(d, [(cx + lx * o, y + 9.2), (cx + lx * 1.2 * o, y + 11)], LINE, 0.7)
        if i == 7:
            d.chord(((cx - 7.5) * S, (y - 13.5) * S, (cx + 7.5) * S, (y - 4.5) * S), 180, 360, fill=(206, 170, 255))
            dot(d, cx + 3 * o, y - 11, 0.6, WHITE)
    if i == 2:
        im = Image.alpha_composite(im, soft_blush((255, 96, 150), 0.95, 5.6, 3.0, 1.5))
        d = ImageDraw.Draw(im)
        for cx in BLUSH_X:
            for dx, dy in ((-3, -1), (2, 1), (0, -2), (3, -2)):
                dot(d, cx + dx * 0.8, BLUSH_Y + dy * 0.6, 0.5, WHITE)
    if i == 3:
        part(d, [(81.6, 137.4), (85, 136.6), (88.4, 137.4), (85, 140.4)], (255, 96, 140), 0.6)
        dot(d, 83.6, 137.7, 0.6, WHITE)
    if i == 4:
        for x, yy in ((58, 134), (61.5, 136.5), (56.5, 137.5), (109, 134), (112.5, 136.5), (114, 133.5), (82.5, 134.5),
                      (87.5, 134.5)):
            dot(d, x, yy, 0.6, (176, 104, 70))
    if i == 5:
        star(d, 111, 137, 3.4, (255, 220, 90), 0.6)
        part(d, heart_pts(59, 137.5, 0.55), (255, 120, 170), 0.5)
    if i == 6:
        im = Image.alpha_composite(im, soft_blush((255, 120, 160), 0.6))
        d = ImageDraw.Draw(im)
        for cx in BLUSH_X:
            part(d, heart_pts(cx, BLUSH_Y, 0.7), (255, 120, 160), 0.5)
    if i == 7:
        pass
    return down(im)


# ---------------------------------------------------------------- hair
HAIRS = [("choco layers", (96, 54, 42), (150, 96, 76), (60, 30, 24), "curtain"),
         ("cocoa streaks", (110, 66, 48), (196, 140, 104), (70, 38, 28), "curtain"),
         ("pink streaks", (70, 46, 50), (246, 150, 196), (40, 24, 28), "curtain"),
         ("mint waves", (150, 226, 196), (216, 248, 234), (90, 178, 142), "curtain"),
         ("honey tails", (255, 210, 116), (255, 240, 200), (214, 160, 62), "blunt"),
         ("pink buns", (255, 150, 190), (255, 216, 232), (222, 92, 142), "blunt"),
         ("black bob", (52, 42, 54), (120, 104, 130), (20, 14, 22), "side"),
         ("lilac side pony", (190, 162, 246), (236, 224, 255), (138, 108, 208), "curtain"),
         ("candy stripes", (110, 186, 236), (220, 244, 252), (70, 140, 200), "blunt"),
         ("sunset ombre", (255, 150, 186), (255, 226, 236), (214, 104, 140), "curtain"),
         ("mermaid ombre", (120, 214, 200), (226, 250, 244), (80, 170, 160), "blunt"),
         ("curly pigtails", (255, 150, 200), (255, 220, 236), (214, 90, 150), "blunt"),
         ("puffy curls", (176, 120, 240), (226, 206, 255), (126, 80, 196), "blunt"),
         ("high ponytail", (60, 40, 40), (130, 100, 100), (24, 14, 16), "side"),
         ("flowy waves", (255, 214, 110), (255, 242, 196), (214, 160, 60), "side"),
         ("short curls", (176, 70, 50), (226, 130, 100), (120, 40, 30), "blunt")]

HAIR_SHAPE = {8: 3, 9: 3, 10: 4}          # these styles reuse a silhouette: waves, waves, tails
HAIR_FX = {                                # streaks / ombre on a few styles only
    1: ("rays", [(214, 160, 116)], 17, 4.6),
    2: ("rays", [(246, 150, 200)], 17, 5.0),
    8: ("rays", [(214, 240, 252), (150, 226, 214)], 4.5, 1.4),
    9: ("grad", (255, 140, 186), (255, 196, 140)),
    10: ("grad", (120, 220, 204), (255, 168, 206), (186, 170, 244)),
}


def hair_fx(im, base, fx):
    """Recolour the plain hair fill: bold streaks fanning from the part, or a top-to-bottom gradient."""
    from PIL import ImageChops
    solid = Image.new("RGB", im.size, base)
    diff = ImageChops.difference(im.convert("RGB"), solid).convert("L")
    mask = ImageChops.multiply(diff.point(lambda v: 255 if v < 6 else 0), im.split()[3])
    if fx[0] == "grad":
        g = Image.new("RGBA", im.size)
        gd = ImageDraw.Draw(g)
        for y in range(0, H * S, S):
            t = min(1.0, max(0.0, (y / S - 80) / 150))
            if len(fx) > 3:                                   # 3-stop gradient: top -> middle -> bottom
                col = mix(fx[1], fx[3], t * 2) if t < 0.5 else mix(fx[3], fx[2], (t - 0.5) * 2)
            else:
                col = mix(fx[1], fx[2], t)
            gd.rectangle((0, y, W * S, y + S), fill=col + (255,))
        im.paste(g, (0, 0), mask)
        return
    _, colours, spacing, width = fx
    st = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(st)
    cx, cy = 85, 76
    k = 0
    a = 10.0
    while a <= 170.0:                                       # rays fanning down and out from the part
        r = math.radians(a)
        col = colours[k % len(colours)]
        x1, y1 = cx + 44 * math.cos(r), cy + 40 * math.sin(r)           # fan over the head...
        pts = catmull([(cx, cy), (x1, y1), (x1 + 6 * math.cos(r), y1 + 40), (x1 + 8 * math.cos(r), 330)],
                      closed=False)                                    # ...then flow straight down
        sd.line(pts, fill=col + (255,), width=round(width * S), joint="curve")
        a += spacing
        k += 1
    m2 = ImageChops.multiply(mask, st.split()[3])
    im.paste(st, (0, 0), m2)

FRINGE = {
    "blunt": [(46, 148), (44, 118), (50, 96), (64, 83), (85, 78), (106, 83), (120, 96), (126, 118), (124, 148),
              (120, 158), (116, 144), (117, 124), (114, 108), (104, 109.5), (94, 108), (85, 109.5), (76, 108),
              (66, 109.5), (56, 108), (53, 124), (54, 144), (50, 158)],
    "side": [(46, 148), (44, 118), (50, 96), (64, 83), (85, 78), (106, 83), (120, 96), (126, 118), (124, 148),
             (120, 158), (116, 144), (117, 122), (112, 104), (98, 101), (82, 104), (68, 111), (57, 116), (53, 128),
             (54, 144), (50, 158)],
    "curtain": [(46, 150), (44, 118), (50, 96), (64, 83), (85, 78), (106, 83), (120, 96), (126, 118), (124, 150),
                (120, 162), (115.5, 146), (116, 126), (110, 110), (103, 104), (95, 100.5), (89.5, 95), (85, 91.5),
                (80.5, 95), (75, 100.5), (67, 104), (60, 110), (54, 126), (54.5, 146), (50, 162)],
}


def fringe(df, c, dk, hi, style):
    fill(df, FRINGE[style], c)
    if style == "curtain":
        fill(df, [(89, 95), (97, 101), (101.5, 114), (95, 104.5)], c)        # pointy wisps by the part
        fill(df, [(81, 95), (73, 101), (68.5, 114), (75, 104.5)], c)
        stroke(df, [(85, 80.5), (85, 90.5)], dk, 0.9)
        stroke(df, [(98, 86), (106, 96), (110, 108)], dk, 0.8)
        stroke(df, [(72, 86), (64, 96), (60, 108)], dk, 0.8)
    elif style == "blunt":
        for x in (66, 85, 104):
            stroke(df, [(x, 108.5), (x + 0.5, 100)], dk, 0.8)
    else:
        stroke(df, [(70, 109), (80, 98), (92, 92)], dk, 0.8)
    stroke(df, [(50.5, 124), (50, 144)], dk, 0.8)
    stroke(df, [(119.5, 124), (120, 144)], dk, 0.8)


def curls(d, cx, cy, rx, ry, r, c, n=14):
    """Cloud of round curls around an oval (used by curly styles)."""
    for k in range(n):
        a = 2 * math.pi * k / n
        fill(d, ell(cx + rx * math.cos(a), cy + ry * math.sin(a), r, r, 10), c)
    fill(d, ell(cx, cy, rx, ry, 16), c)


def hair(i):
    _, c, hi, dk, style = HAIRS[i]
    shape = HAIR_SHAPE.get(i, i)
    bi, db = canvas()
    fi, df = canvas()
    if shape in (1, 2):      # long straight hair with highlight streaks
        fill(db, [(48, 100), (122, 100), (128, 140), (129, 228), (114, 224), (100, 230), (85, 224), (70, 230),
                  (56, 224), (41, 228), (42, 140)], c)
    if shape == 0:      # long layered hair with pointy flicked ends
        fill(db, [(48, 100), (122, 100), (128, 130), (132, 158), (125, 168), (134, 194), (124, 200), (131, 226),
                  (115, 214), (108, 230), (98, 213), (85, 224), (72, 213), (62, 230), (55, 214), (39, 226), (46, 200),
                  (36, 194), (45, 168), (38, 158), (42, 130)], c)
        for x, sd in ((48, 1), (122, -1)):
            stroke(db, [(x, 172), (x + 3 * sd, 192), (x + 1 * sd, 210)], dk, 0.8)
    if shape == 3:
        fill(db, [(50, 100), (120, 100), (130, 140), (126, 170), (134, 196), (124, 214), (128, 228), (110, 226),
                  (98, 218), (85, 224), (72, 218), (60, 226), (42, 228), (46, 214), (36, 196), (44, 170), (40, 140)], c)
        for x, sd in ((46, 1), (124, -1)):
            stroke(db, [(x, 150), (x + 4 * sd, 172), (x, 196), (x + 3 * sd, 214)], dk, 0.8)
    if shape == 4:
        fill(db, ell(85, 114, 37, 34, 16), c)
        for side in (1, -1):
            tail = [(50, 100), (38, 118), (33, 150), (38, 178), (33, 200), (42, 214), (53, 207), (48, 188), (54, 160),
                    (56, 130), (58, 108)]
            fill(db, tail if side == 1 else mirror(tail), c)
            x = 42 if side == 1 else 128
            stroke(db, [(x, 130), (x - 2 * side, 156), (x + 1 * side, 182)], dk, 0.8)
        for bx in (52, 118):
            bow(df, bx, 102, 0.8, (232, 60, 84), WHITE)
    if shape == 5:
        fill(db, [(48, 104), (122, 104), (126, 140), (120, 152), (50, 152), (44, 140)], c)
        for bx in (58, 112):
            fill(df, ell(bx, 89, 11.5, 11, 14), c)
            stroke(df, [(bx - 5, 88), (bx, 83.5), (bx + 5, 87), (bx + 1, 92)], dk, 0.8)
    if shape == 6:
        fill(db, [(46, 100), (124, 100), (131, 130), (129, 152), (118, 159), (52, 159), (41, 152), (39, 130)], c)
        stroke(db, [(46, 150), (56, 156), (68, 157)], dk, 0.8)
        stroke(db, [(124, 150), (114, 156), (102, 157)], dk, 0.8)
    if shape == 7:
        fill(db, ell(85, 114, 37, 34, 16), c)
        fill(db, [(112, 96), (128, 98), (139, 120), (141, 150), (135, 176), (141, 198), (128, 206), (123, 186),
                  (127, 160), (123, 130), (114, 112)], c)
        stroke(db, [(132, 120), (134, 150), (130, 176)], dk, 0.8)
        part(df, ell(120, 99, 5, 4, 12), (255, 130, 180), 0.9)
    if shape == 11:     # big bouncy curly pigtails
        fill(db, ell(85, 112, 37, 33, 16), c)
        for sd in (1, -1):
            cx_ = 85 - sd * 46
            for k in range(7):
                a = 2 * math.pi * k / 7
                fill(db, ell(cx_ + 8 * math.cos(a), 140 + 12 * math.sin(a), 8, 8, 12), c)
            fill(db, ell(cx_, 140, 11, 15, 14), c)
            for k in range(3):
                stroke(db, [(cx_ - 4, 128 + k * 10), (cx_ + 1, 124 + k * 10), (cx_ + 4, 130 + k * 10)], dk, 0.8)
            bow(df, 85 - sd * 34, 104, 0.7, (232, 60, 90), WHITE)
    if shape == 12:     # puffy cloud curls
        curls(db, 85, 122, 44, 40, 9, c, 22)
        for k in range(10):
            a = 2 * math.pi * k / 10
            x_, y_ = 85 + 40 * math.cos(a), 122 + 36 * math.sin(a)
            stroke(db, [(x_ - 3, y_), (x_, y_ - 3), (x_ + 3, y_)], dk, 0.8)
    if shape == 13:     # sleek high ponytail
        fill(db, ell(85, 114, 36, 32, 16), c)
        fill(db, [(92, 80), (112, 70), (132, 82), (140, 116), (134, 156), (140, 190), (126, 204), (122, 176),
                  (128, 134), (118, 100), (102, 88)], c)
        stroke(db, [(120, 90), (132, 120), (128, 160)], dk, 0.8)
        part(df, ell(106, 80, 4.5, 3.5, 12), (255, 130, 180), 0.9)
    if shape == 14:     # long flowy waves blown to one side
        fill(db, [(48, 100), (122, 100), (134, 130), (146, 160), (138, 186), (152, 210), (140, 228), (124, 218),
                  (110, 232), (96, 216), (80, 226), (62, 212), (44, 220), (48, 196), (38, 170), (44, 140)], c)
        for p_ in ([(60, 150), (56, 180), (62, 206)], [(124, 150), (136, 180), (130, 210)]):
            stroke(db, p_, dk, 0.8)
        spiral = [(146 + 6 * math.cos(t) * (1 - t / 9), 214 + 6 * math.sin(t) * (1 - t / 9)) for t in
                  [k * 0.6 for k in range(12)]]
        stroke(db, spiral, dk, 0.9)
    if shape == 15:     # short bouncy curls
        curls(db, 85, 112, 38, 32, 7, c, 18)
        for k in range(8):
            a = math.pi * (0.1 + 0.8 * k / 7)
            x_, y_ = 85 + 40 * math.cos(a), 116 + 34 * math.sin(a)
            stroke(db, [(x_ - 2.5, y_), (x_, y_ - 2.5), (x_ + 2.5, y_)], dk, 0.8)
    fringe(df, c, dk, hi, style)
    if i in HAIR_FX:
        hair_fx(bi, c, HAIR_FX[i])
        hair_fx(fi, c, HAIR_FX[i])
    return finish(bi), finish(fi)


# ---------------------------------------------------------------- tops
TORSO = [(73, 151), (97, 151), (99.5, 162), (97, 182), (98, 195), (85, 196.5), (72, 195), (73, 182), (70.5, 162)]
CAMI = [(75, 158), (95, 158), (97.5, 170), (96.5, 195), (85, 196.5), (73.5, 195), (72.5, 170)]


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


TOPS = ["candy tank", "bear tee", "strawberry top", "sailor blouse", "gingham cami", "fluffy hoodie",
        "polka sundress", "angel dress", "devil corset", "jersey 15", "pink robe dress",
        "lilac kebaya", "nyonya kebaya", "hot pink kebaya", "white lace kebaya",
        "mod romper", "retro circle dress", "dot crop cardigan"]

KEBAYAS = {11: ((196, 166, 246), "embroidery", WHITE, (230, 222, 255)),
           12: ((255, 176, 200), "flowers", (255, 236, 244), (90, 130, 230)),
           13: ((236, 66, 136), "white flowers", (255, 214, 232), WHITE),
           14: ((255, 252, 246), "pink flowers", (255, 252, 246), (255, 130, 170))}


def kebaya(im, d, colour, motif, lace, accent):
    """Fitted long-sleeve kebaya: scalloped lace edge, pointed front hem, kerongsang brooches."""
    body_pts = [(73, 151), (97, 151), (99.5, 162), (97, 180), (101, 204), (90, 212), (85, 204), (80, 212), (69, 204),
                (73, 180), (70.5, 162)]
    def motif_fn(td):
        for y in range(152, 214, 7):
            for x in range(60, 112, 7):
                xx = x + (3.5 if (y // 7) % 2 else 0)
                if motif == "embroidery":
                    sparkle4(td, xx, y, 1.6, accent)
                elif motif == "flowers":
                    flower(td, xx, y, 2.6, accent if (x // 7) % 2 else (250, 150, 80), (255, 230, 120), line=False)
                elif motif == "white flowers":
                    flower(td, xx, y, 2.4, accent, (255, 214, 90), line=False)
                elif motif == "pink flowers" and y > 180:
                    flower(td, xx, y, 2.6, accent, (255, 220, 120), line=False)
                    dot(td, xx + 2.5, y + 2, 0.9, (120, 200, 140))
    for arm, hand in ((L_ARM, L_HAND), (R_ARM, R_HAND)):
        sl = capsule(arm[0], (hand[0] + (arm[0][0] - hand[0]) * 0.16, hand[1] - 5.5), 9.5)
        pattern(im, sl, colour, motif_fn)
        part(d, sl, None, 1.0)
        cx_, cy_ = hand[0] + (arm[0][0] - hand[0]) * 0.16, hand[1] - 5.5
        for k in range(3):
            dot(d, cx_ - 3 + k * 3, cy_ + 2.2, 1.3, lace)
    pattern(im, body_pts, colour, motif_fn)
    part(d, body_pts, None, 1.0)
    for x, y in ((70, 205), (74, 208), (78, 211), (92, 211), (96, 208), (100, 205)):   # scalloped lace hem
        part(d, ell(x, y, 2.3, 2.0, 10), lace, 0.6)
    stroke(d, [(79, 151), (85, 168), (91, 151)], lace, 1.6)                           # lace collar edge
    for k, y in enumerate((172, 182, 192)):                                            # kerongsang brooches
        part(d, ell(85, y, 2.4, 2.4, 10), (255, 210, 90), 0.6)
        if k < 2:
            stroke(d, [(85, y + 2.4), (86, y + 5), (85, y + 7.6)], (255, 210, 90), 0.6)



def top(i):  # drawn wide, squeezed in finish(sq=True)
    im, d = canvas()
    if i == 0:
        c = (150, 206, 250)
        for x0, x1 in ((77, 78), (93, 92)):
            stroke(d, [(x0, 160), (x1, 151)], c, 2.2)
        pattern(im, CAMI, c, polka((255, 255, 255, 170), 1.1, 6))
        lace_row(d, 74, 96, 158, 2.0, (255, 182, 214))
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
    if i == 6:
        for x0, x1 in ((77, 78), (93, 92)):
            stroke(d, [(x0, 160), (x1, 151)], WHITE, 1.8)
        cols = [(255, 150, 190), (130, 200, 250), (255, 214, 90), (180, 150, 240), (140, 220, 160)]
        pattern(im, [(74, 158), (96, 158), (99, 175), (107, 220), (85, 223), (63, 220), (71, 175)], WHITE,
                lambda td: [dot(td, x + (4 if (y // 8) % 2 else 0), y, 1.5, cols[(x // 8 + y // 8) % 5])
                            for y in range(160, 226, 8) for x in range(60, 112, 8)])
        part(d, [(74, 158), (96, 158), (99, 175), (107, 220), (85, 223), (63, 220), (71, 175)], None, 1.0)
        for x in range(63, 109, 6):
            part(d, ell(x, 222, 3.6, 3, 10), (206, 180, 252), 0.7)
    if i == 7:
        puff_sleeves(d, WHITE, (230, 236, 244))
        fill(d, [(73, 151), (97, 151), (100, 165), (104, 206), (85, 210), (66, 206), (70, 165)], WHITE)
        for y_ in (186, 207):
            for x in range(66 if y_ == 207 else 69, 104 if y_ == 207 else 101, 5):
                part(d, ell(x, y_, 3, 2.6, 10), WHITE, 0.6)
        star(d, 85, 156, 2.6, (255, 220, 90), 0.5)
    if i == 8:
        stroke(d, [(77, 160), (79, 151)], (206, 36, 60), 1.2)
        stroke(d, [(93, 160), (91, 151)], (206, 36, 60), 1.2)
        fill(d, [(73, 161), (79, 157), (85, 161), (91, 157), (97, 161), (99, 193), (71, 193)], (206, 36, 60))
        for y_ in range(166, 192, 5):
            stroke(d, [(82, y_), (88, y_ + 3)], (150, 20, 40), 0.7)
            stroke(d, [(88, y_), (82, y_ + 3)], (150, 20, 40), 0.7)
    if i == 9:
        puff_sleeves(d, (186, 192, 204), None, 0.42, 12)
        fill(d, TORSO, (150, 200, 240))
        stroke(d, [(77, 152), (85, 158), (93, 152)], WHITE, 1.2)
        d.text((85 * S, 176 * S), "15", font=ImageFont.truetype(FONT, 13 * S), anchor="mm", fill=(255, 236, 120),
               stroke_width=round(0.8 * S), stroke_fill=WHITE)
    if i == 10:
        puff_sleeves(d, (255, 182, 206), WHITE)
        part(d, [(70, 200), (100, 200), (105, 215), (65, 215)], WHITE, 0.8)
        for x in range(65, 106, 5):
            part(d, ell(x, 215.5, 2.8, 2.4, 10), WHITE, 0.6)
        pattern(im, [(73, 151), (97, 151), (100, 165), (103, 205), (85, 208), (67, 205), (70, 165)], (255, 182, 206),
                polka(WHITE, 1.1, 6))
        part(d, [(73, 151), (97, 151), (100, 165), (103, 205), (85, 208), (67, 205), (70, 165)], None, 1.0)
        bow(d, 85, 158, 0.75, (240, 90, 150))
    if i in KEBAYAS:
        kebaya(im, d, *KEBAYAS[i])
    if i == 15:
        romper = [(73, 151), (97, 151), (99.5, 162), (97, 182), (100, 192), (102, 212), (87, 213), (85, 203),
                  (83, 213), (68, 212), (70, 192), (73, 182), (70.5, 162)]
        def swirl_fn(td):
            for x, y, r, col in ((76, 166, 6, (250, 140, 60)), (94, 180, 7, (255, 110, 170)), (78, 200, 6, (250, 140, 60)),
                                 (96, 206, 5, (255, 220, 90)), (88, 160, 4, (255, 220, 90))):
                td.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=col)
                td.ellipse(((x - r * 0.5) * S, (y - r * 0.5) * S, (x + r * 0.5) * S, (y + r * 0.5) * S), fill=(120, 200, 110))
        pattern(im, romper, (120, 200, 110), swirl_fn)
        part(d, romper, None, 1.0)
        stroke(d, [(79, 151), (85, 158), (91, 151)], (250, 140, 60), 1.4)
    if i == 16:
        puff_sleeves(d, (255, 236, 150), None, 0.34, 12)
        dress = [(73, 151), (97, 151), (100, 165), (106, 220), (85, 223), (64, 220), (70, 165)]
        def circles(td):
            for y in range(150, 226, 9):
                for x in range(58, 114, 9):
                    xx = x + (4.5 if (y // 9) % 2 else 0)
                    td.ellipse(((xx - 3.6) * S, (y - 3.6) * S, (xx + 3.6) * S, (y + 3.6) * S), fill=(250, 120, 170))
                    td.ellipse(((xx - 1.8) * S, (y - 1.8) * S, (xx + 1.8) * S, (y + 1.8) * S), fill=(255, 214, 120))
        pattern(im, dress, (236, 70, 140), circles)
        part(d, dress, None, 1.0)
        fill(d, [(70, 178), (100, 178), (100.5, 184), (69.5, 184)], (255, 226, 90))
        bow(d, 93, 181, 0.6, (255, 226, 90))
        stroke(d, [(93, 183), (96, 196)], (255, 226, 90), 1.4)
    if i == 17:
        cardi = [(73, 151), (97, 151), (99.5, 162), (98, 182), (85, 184), (72, 182), (70.5, 162)]
        dots_ = [(255, 110, 170), (120, 200, 110), (250, 150, 60), (120, 170, 240), (120, 70, 50)]
        def bigdots(td):
            for y in range(146, 206, 8):
                for x in range(40, 132, 8):
                    xx = x + (4 if (y // 8) % 2 else 0)
                    col = dots_[(x // 8 + y // 8) % 5]
                    td.ellipse(((xx - 2.6) * S, (y - 2.6) * S, (xx + 2.6) * S, (y + 2.6) * S), fill=col)
        for arm in (L_ARM, R_ARM):
            sl = sleeve_pts(arm, 0.75, 9.5)
            pattern(im, sl, WHITE, bigdots)
            part(d, sl, None, 1.0)
        pattern(im, cardi, WHITE, bigdots)
        part(d, cardi, None, 1.0)
        stroke(d, [(85, 160), (85, 183)], (120, 70, 50), 0.8)
    return finish(im, sq=True)


# ---------------------------------------------------------------- bottoms
BOTTOMS = ["polka skirt", "gingham skirt", "tutu", "dot capris", "tartan mini", "patch shorts",
           "devil pants", "sport shorts", "none", "floral batik sarong", "parang batik sarong", "ikat sarong",
           "white mini shorts"]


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
    if i == 6:
        fill(d, [(70, 191), (100, 191), (101, 204), (97, 262), (87, 262), (85, 210), (83, 262), (73, 262), (69, 204)],
             (206, 36, 60))
        stroke(d, [(76, 200), (78, 258)], (150, 20, 40), 0.8)
        stroke(d, [(94, 200), (92, 258)], (150, 20, 40), 0.8)
    if i == 7:
        fill(d, [(70, 191), (100, 191), (102, 212), (87, 213), (85, 204), (83, 213), (68, 212)], (130, 190, 240))
        stroke(d, [(70, 194), (69, 211)], WHITE, 1.4)
        stroke(d, [(100, 194), (101, 211)], WHITE, 1.4)
    if i == 8:
        return None
    if i in (9, 10, 11):
        sarong = [(71, 191), (99, 191), (100, 220), (98, 276), (72, 276), (70, 220)]
        if i == 9:
            def motif(td):
                td.polygon(catmull(sarong), fill=(255, 176, 204))
                for y in range(196, 276, 12):
                    for x in range(64, 106, 12):
                        xx = x + (6 if (y // 12) % 2 else 0)
                        flower(td, xx, y, 4, (70, 120, 220), (255, 150, 80), line=False)
                        fill(td, ell(xx + 4, y + 4, 2.6, 1.2, 8), (40, 170, 130))
                td.rectangle((60 * S, 270 * S, 110 * S, 278 * S), fill=(246, 110, 70))
            pattern(im, sarong, (255, 176, 204), motif)
        if i == 10:
            def motif(td):
                td.polygon(catmull(sarong), fill=(196, 70, 50))
                for k in range(-12, 16):
                    x0 = 40 + k * 7
                    td.line((x0 * S, 190 * S, (x0 + 40) * S, 280 * S), fill=(40, 50, 100, 255), width=round(1.6 * S))
                    td.line(((x0 + 3) * S, 190 * S, (x0 + 43) * S, 280 * S), fill=(250, 220, 180, 255), width=S)
                td.polygon([(86 * S, 191 * S), (99 * S, 191 * S), (98 * S, 276 * S), (90 * S, 276 * S)], fill=(30, 100, 70))
                for y in range(198, 274, 8):
                    sparkle4(td, 93, y, 1.8, (250, 220, 180))
            pattern(im, sarong, (196, 70, 50), motif)
        if i == 11:
            def motif(td):
                td.polygon(catmull(sarong), fill=(190, 40, 150))
                for y in range(196, 266, 10):
                    for x in range(62, 108, 10):
                        xx = x + (5 if (y // 10) % 2 else 0)
                        td.polygon([(xx * S, (y - 3.5) * S), ((xx + 3.5) * S, y * S), (xx * S, (y + 3.5) * S),
                                    ((xx - 3.5) * S, y * S)], fill=(255, 214, 70))
                td.rectangle((60 * S, 264 * S, 110 * S, 278 * S), fill=(255, 200, 40))
                td.rectangle((60 * S, 268 * S, 110 * S, 270 * S), fill=(176, 30, 80))
            pattern(im, sarong, (190, 40, 150), motif)
        part(d, sarong, None, 1.0)
        stroke(d, [(92, 192), (88, 230), (90, 276)], (0, 0, 0, 90), 0.8)       # wrap fold
    if i == 12:
        fill(d, [(70, 189), (100, 189), (102, 206), (87, 207), (85, 199), (83, 207), (68, 206)], WHITE)
        part(d, [(70, 189), (100, 189), (100.5, 193), (69.5, 193)], (120, 200, 110), 0.8)
        part(d, [(83, 189.5), (87, 189.5), (87, 192.5), (83, 192.5)], (255, 226, 90), 0.6)
    return finish(im, sq=True)


# ---------------------------------------------------------------- shoes
SHOES = ["flower sandals", "strawberry mary janes", "pastel sneakers", "fluffy boots", "cowgirl boots",
         "lace-up sandals", "devil boots", "striped socks", "sneakers + socks", "beaded slippers",
         "strappy heels", "orange knee socks", "dotty tights", "pink lace-up heels"]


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
        if i == 5:
            part(d, [(x - 8, 286), (x + 8, 286), (x + 8, 294), (x - 8, 294)], WHITE)
            for k in range(5):
                yy = 282 - k * 6
                stroke(d, [(x - 4, yy), (x + 4, yy - 4)], WHITE, 1.4)
                stroke(d, [(x + 4, yy), (x - 4, yy - 4)], WHITE, 1.4)
        if i == 6:
            fill(d, [(x - 6, 244), (x + 6, 244), (x + 6, 280), (x + 10, 286), (x + 10, 294), (x - 7, 294), (x - 7, 280)],
                 (206, 36, 60))
            stroke(d, [(x - 6, 252), (x + 6, 252)], (150, 20, 40), 1.0)
            part(d, [(x - 7, 290), (x - 3, 290), (x - 4, 296), (x - 6, 296)], (150, 20, 40), 0.6)
        if i == 7:
            pattern(im, [(x - 5, 246), (x + 5, 246), (x + 5, 282), (x - 5, 282)], WHITE,
                    lambda td: [td.rectangle(((x - 6) * S, yy * S, (x + 6) * S, (yy + 2.5) * S), fill=(255, 140, 180))
                                for yy in range(246, 282, 5)])
            part(d, [(x - 5, 246), (x + 5, 246), (x + 5, 282), (x - 5, 282)], None, 0.8)
            fill(d, [(x - 8, 293), (x - 7, 283), (x + 6, 282), (x + 10, 288), (x + 9, 293)], (255, 150, 190))
        if i == 8:
            part(d, [(x - 5, 266), (x + 5, 266), (x + 5, 282), (x - 5, 282)], WHITE, 0.8)
            fill(d, [(x - 8, 292), (x - 7, 281), (x - 1, 276), (x + 6, 279), (x + 10, 285), (x + 10, 293)],
                 (244, 170, 80))
            stroke(d, [(x - 8, 291), (x + 10, 291)], WHITE, 2.0)
            stroke(d, [(x - 3, 279), (x + 2, 282)], WHITE, 1.0)
        if i == 9:
            fill(d, [(x - 8, 293), (x - 7, 285), (x + 6, 284), (x + 10, 289), (x + 9, 293)], (236, 60, 130))
            for k, col in enumerate(((255, 220, 90), (120, 200, 250), WHITE, (120, 220, 160))):
                dot(d, x - 4 + k * 3, 287.5, 0.9, col)
        if i == 10:
            part(d, [(x - 7, 290), (x + 9, 289), (x + 9, 293), (x - 7, 294)], (196, 170, 246), 0.8)
            for yy in (284, 279, 274):
                stroke(d, [(x - 4, yy), (x + 5, yy - 1)], (196, 170, 246), 1.6)
            stroke(d, [(x - 7, 291), (x - 6, 297)], (150, 120, 210), 1.4)
        if i == 11:
            part(d, [(x - 5, 244), (x + 5, 244), (x + 5, 284), (x - 5, 284)], (250, 140, 60), 0.8)
            fill(d, [(x - 8, 293), (x - 7, 285), (x + 6, 284), (x + 10, 289), (x + 9, 293)], (255, 226, 90))
        if i == 12:
            legs_ = [(x - 5, 208), (x + 5, 208), (x + 5.5, 284), (x - 5.5, 284)]
            pattern(im, legs_, (160, 210, 70),
                    lambda td: [td.ellipse(((x - 3 + (2.5 if (yy // 7) % 2 else 0)) * S, yy * S,
                                            (x + 1 + (2.5 if (yy // 7) % 2 else 0)) * S, (yy + 5) * S),
                                           fill=(250, 196, 120)) for yy in range(208, 284, 7)])
            part(d, legs_, None, 0.8)
            part(d, [(x - 7, 290), (x + 9, 289), (x + 9, 293), (x - 7, 294)], (220, 40, 60), 0.8)
            stroke(d, [(x - 7, 291), (x - 6, 297)], (170, 20, 40), 1.4)
        if i == 13:
            part(d, [(x - 7, 290), (x + 9, 289), (x + 9, 293), (x - 7, 294)], (255, 130, 180), 0.8)
            for k in range(4):
                yy = 284 - k * 5
                stroke(d, [(x - 4, yy), (x + 4, yy - 3)], (255, 130, 180), 1.2)
                stroke(d, [(x + 4, yy), (x - 4, yy - 3)], (255, 130, 180), 1.2)
            stroke(d, [(x - 7, 291), (x - 6, 297)], (220, 90, 150), 1.4)

    return finish(im, sq=True)


# ---------------------------------------------------------------- head accessories
HEADS = ["none", "polka bow", "strawberry clips", "beret", "heart shades", "flower crown", "round glasses",
         "pink cap", "cream cap", "halo", "devil horns", "visor", "sanggul bun", "hibiscus"]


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
        for cx in (69, 101):
            part(d, heart_pts(cx, 124, 3.2), (255, 96, 150), 1.3)
            dot(d, cx - 4.5, 119.5, 1.5, (255, 214, 232))
        stroke(d, [(79, 121), (85, 119.5), (91, 121)], lw=1.2)
    if i == 5:
        cols = [(255, 150, 190), (255, 230, 110), WHITE, (190, 170, 255), (255, 150, 190), (255, 230, 110), WHITE]
        for k, col in enumerate(cols):
            a = math.pi + (k + 0.5) / len(cols) * math.pi
            x, y = 85 + 36 * math.cos(a), 112 + 32 * math.sin(a)
            fill(d, ell(x + 3, y + 2, 3, 2, 8), LEAF)
            flower(d, x, y, 5, col, (255, 200, 80))
    if i == 6:
        for cx in (69, 101):
            d.ellipse(((cx - 9.5) * S, 113.5 * S, (cx + 9.5) * S, 134.5 * S), outline=LINE, width=round(1.4 * S))
            d.ellipse(((cx - 8.5) * S, 114.5 * S, (cx + 8.5) * S, 133.5 * S), outline=(240, 120, 170), width=S)
        stroke(d, [(78.5, 122), (85, 120), (91.5, 122)], lw=1.3)
    if i in (7, 8):          # baker-boy cap with band, flower and button
        c, dk = ((214, 150, 184), (176, 104, 146)) if i == 7 else ((250, 240, 222), (214, 196, 168))
        fill(d, [(47, 104), (45, 90), (54, 76), (70, 69), (100, 69), (116, 76), (125, 90), (123, 104)], c)
        stroke(d, [(85, 70), (84, 86), (85, 96)], dk, 0.9)
        stroke(d, [(66, 72), (62, 86), (60, 98)], dk, 0.8)
        stroke(d, [(104, 72), (108, 86), (110, 98)], dk, 0.8)
        part(d, [(46, 96), (124, 96), (126, 106), (85, 109), (44, 106)], dk, 1.0)
        dot(d, 85, 69.5, 1.6, dk)
        flower(d, 62, 92, 5, (255, 182, 214), (255, 236, 244))
        part(d, ell(51, 101, 4, 4, 12), (176, 96, 48), 0.8)
        for ox, oy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            dot(d, 51 + ox * 1.1, 101 + oy * 1.1, 0.5, (255, 226, 190))
    if i == 9:
        part(d, ell(85, 73, 17, 4.6, 16), (255, 214, 90), 1.0)
        d.polygon(catmull(ell(85, 73, 11.5, 2.4, 14)), fill=(0, 0, 0, 0))
        part(d, ell(85, 73, 11.5, 2.4, 14), None, 0.8)
    if i == 10:
        for sd in (-1, 1):
            x0 = 85 + sd * 19
            fill(d, [(x0 - 5 * sd, 92), (x0 + 6 * sd, 70), (x0 + 3 * sd, 84), (x0 + 6 * sd, 94)], (206, 36, 60))
    if i == 11:
        part(d, [(50, 96), (120, 96), (121, 104), (49, 104)], (150, 210, 244), 1.0)
        part(d, [(52, 103), (118, 103), (106, 111), (85, 113), (64, 111)], (150, 210, 244), 1.0)
        star(d, 106, 99.5, 2.8, (255, 150, 190), 0.5)
    if i == 12:
        fill(d, ell(104, 92, 11, 9, 14), (60, 40, 34))
        stroke(d, [(98, 90), (104, 86), (110, 90)], (110, 80, 66), 0.9)
        stroke(d, [(94, 98), (118, 82)], (255, 210, 90), 1.4)
        dot(d, 118, 82, 1.8, (255, 210, 90))
        flower(d, 96, 98, 4.2, (255, 120, 170), (255, 230, 120))
    if i == 13:
        for k in range(5):
            a = -math.pi / 2 + k * 2 * math.pi / 5
            fill(d, ell(114 + 5 * math.cos(a), 104 + 5 * math.sin(a), 4.4, 4.4, 10), (240, 60, 90))
        fill(d, ell(114, 104, 2, 2, 8), (255, 220, 90))
        stroke(d, [(114, 104), (118, 99)], (255, 220, 90), 0.8)
    return finish(im) if i else None


# ---------------------------------------------------------------- bling (jewelry + bags)
BLINGS = ["none", "bow necklace", "candy beads", "heart choker", "strawberry bag", "star tote", "heart purse",
          "star wand", "flip phone", "selendang sash", "beaded bag"]


BACKS = ["none", "angel wings", "pink puffy wings", "dreamy spiral wings", "rainbow wings", "fairy wings",
         "devil wings", "devil tail"]
N_WING = 4                       # flap frames (played back and forth)
PIVOT_L, PIVOT_R = (78, 164), (92, 164)


def rot(pts, pivot, ang, sy=1.0):
    ca, sa = math.cos(ang), math.sin(ang)
    out = []
    for x, y in pts:
        dx, dy = x - pivot[0], (y - pivot[1]) * sy
        out.append((pivot[0] + dx * ca - dy * sa, pivot[1] + dx * sa + dy * ca))
    return out


def wing_pair(d, im, left, f, draw):
    """Draw a left wing and its mirror, flapped by frame f (0 = down, N_WING-1 = up)."""
    ang = math.radians(-4 + 16 * f / (N_WING - 1))           # tip lifts as it flaps
    sy = 1.0 - 0.10 * f / (N_WING - 1)
    L = rot(left, PIVOT_L, ang, sy)
    R = mirror(rot(left, PIVOT_L, ang, sy))
    draw(L, 1, ang, sy)
    draw(R, -1, ang, sy)


def back(i, f=0):
    if i == 0:
        return None
    im, d = canvas()
    feather = [(78, 162), (60, 146), (40, 142), (30, 152), (42, 160), (32, 168), (46, 174), (38, 184), (56, 184),
               (76, 174)]
    puffy = [(78, 162), (66, 146), (48, 136), (32, 140), (30, 152), (40, 158), (34, 168), (46, 174), (60, 176),
             (76, 172)]
    if i == 1:
        def dr(w, sd, a, sy):
            fill(d, w, WHITE)
            for k in range(3):
                q = rot([(52 - k * 6, 156 + k * 6), (46 - k * 6, 160 + k * 6)], PIVOT_L, a, sy)
                stroke(d, q if sd == 1 else mirror(q), (206, 214, 232), 0.8)
        wing_pair(d, im, feather, f, dr)
    if i == 2:
        def dr(w, sd, a, sy):
            fill(d, w, (255, 196, 220))
            q = rot([(42, 150), (50, 148), (52, 156), (46, 158)], PIVOT_L, a, sy)
            stroke(d, q if sd == 1 else mirror(q), (236, 130, 170), 1.0)
            q = rot([(56, 166), (62, 168)], PIVOT_L, a, sy)
            stroke(d, q if sd == 1 else mirror(q), (255, 236, 244), 1.4)
        wing_pair(d, im, puffy, f, dr)
    if i == 3:
        def dr(w, sd, a, sy):
            fill(d, w, WHITE)
            spiral = [(40 + 6 * math.cos(t) * (1 - t / 9), 160 + 6 * math.sin(t) * (1 - t / 9))
                      for t in [k * 0.6 for k in range(14)]]
            q = rot(spiral, PIVOT_L, a, sy)
            stroke(d, q if sd == 1 else mirror(q), (186, 150, 236), 1.0)
            for k in range(2):
                q = rot([(54 - k * 6, 148 + k * 2), (50 - k * 6, 144 + k * 2)], PIVOT_L, a, sy)
                stroke(d, q if sd == 1 else mirror(q), (186, 150, 236), 0.8)
        wing_pair(d, im, puffy, f, dr)
    if i == 4:
        bands = [(255, 186, 214), (255, 222, 160), (255, 248, 176), (190, 240, 200), (176, 214, 250), (210, 190, 250)]
        def dr(w, sd, a, sy):
            def paint(td):
                for k, col in enumerate(bands):
                    q = rot([(80, 140 + k * 7), (20, 130 + k * 7), (20, 138 + k * 7), (80, 148 + k * 7)], PIVOT_L, a, sy)
                    q = q if sd == 1 else mirror(q)
                    td.polygon([(x * S, y * S) for x, y in q], fill=col + (255,))
            pattern(im, w, bands[0], paint)
        wing_pair(d, im, feather, f, dr)
    if i == 5:
        upper = [(80, 160), (62, 136), (42, 124), (30, 132), (34, 150), (50, 162), (76, 166)]
        lower = [(78, 168), (54, 172), (42, 186), (48, 198), (62, 194), (78, 176)]
        def dr(w, sd, a, sy):
            for part_, cols in ((upper, ((255, 150, 200), (150, 210, 250))), (lower, ((200, 170, 250), (255, 190, 220)))):
                q = rot(part_, PIVOT_L, a, sy)
                q = q if sd == 1 else mirror(q)
                pattern(im, q, cols[0], lambda td, q=q, cols=cols: td.polygon(
                    catmull([(sum(x for x, _ in q) / len(q), sum(y for _, y in q) / len(q))] + q[1:4]),
                    fill=cols[1] + (200,)))
                part(d, q, None, 0.9)
            for spot in ((44, 140), (52, 184)):
                q = rot([spot], PIVOT_L, a, sy)[0]
                q = q if sd == 1 else (170 - q[0], q[1])
                sparkle4(d, q[0], q[1], 2.4, WHITE)
        wing_pair(d, im, upper, f, lambda w, sd, a, sy: None)
        wing_pair(d, im, upper, f, dr)
    if i == 6:
        bat = [(78, 164), (58, 140), (36, 132), (44, 146), (32, 150), (44, 160), (34, 168), (50, 172), (74, 176)]
        wing_pair(d, im, bat, f, lambda w, sd, a, sy: fill(d, w, (120, 40, 80)))
    if i == 7:
        sway = (f - 1.5) * 2
        stroke(d, [(90, 196), (104, 204), (110 + sway, 222), (118 + sway * 1.5, 232)], (206, 36, 60), 1.8)
        fill(d, [(114 + sway * 1.5, 230), (124 + sway * 1.5, 226), (122 + sway * 1.5, 238)], (206, 36, 60))
    return finish(im, sq=True)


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
    if i == 7:
        stroke(d, [(111, 206), (120, 184)], (255, 236, 180), 1.4)
        star(d, 121, 180, 5, (255, 220, 90), 0.8)
        sparkle4(d, 128, 173, 2.4, WHITE)
    if i == 8:
        fill(d, [(52, 195), (61, 193), (64, 211), (55, 213)], (255, 150, 190))
        fill(d, [(54, 197), (60, 196), (61.5, 203), (55.5, 204)], (180, 226, 250))
    if i == 9:
        fill(d, [(74, 152), (82, 152), (100, 198), (104, 222), (98, 224), (94, 200)], (250, 120, 80))
        stroke(d, [(79, 156), (97, 200)], (255, 170, 130), 1.0)
    if i == 10:
        stroke(d, [(53, 206), (57, 198), (63, 206)], (236, 60, 200), 1.2)
        fill(d, [(48, 206), (68, 206), (70, 226), (46, 226)], (246, 90, 210))
        for yy in range(208, 226, 3):
            for xx in range(48, 70, 3):
                dot(d, xx + (1.5 if (yy // 3) % 2 else 0), yy, 0.9, (255, 170, 236))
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


def arch(x0, x1, top, bottom=320):
    return [(x0, bottom), (x0, top + 60), (x0 + 6, top + 24), (x0 + 24, top + 6), (85, top), (x1 - 24, top + 6),
            (x1 - 6, top + 24), (x1, top + 60), (x1, bottom)]


CURTAIN_PINK, CURTAIN_DARK, CURTAIN_LIGHT = (246, 168, 200), (222, 112, 156), (255, 214, 230)
GOLD, GOLD_DARK = (214, 168, 80), (140, 96, 44)


def drape(d, pts, folds):
    """A soft pink curtain panel with fold lines."""
    fill(d, pts, CURTAIN_PINK)
    for f in folds:
        stroke(d, f, CURTAIN_DARK, 1.4)
        stroke(d, [(x + 2.2, y) for x, y in f], CURTAIN_LIGHT, 1.0)
    part(d, pts, None, 1.0)


def valance(d):
    """Swagged drapes across the top with trims, rosettes and bead strings with little flowers."""
    for x0, x1 in ((-4, 85), (85, 174)):
        mid = (x0 + x1) / 2
        part(d, [(x0, 0), (x1, 0), (x1, 18), (mid, 40), (x0, 18)], CURTAIN_PINK, 1.0)          # pink swag
        stroke(d, [(x0 + 2, 22), (mid, 44), (x1 - 2, 22)], (210, 232, 160), 2.6)              # green trim
        stroke(d, [(x0 + 3, 26), (mid, 48.5), (x1 - 3, 26)], (252, 216, 140), 2.2)            # yellow trim
        stroke(d, [(x0 + 4, 12), (mid, 32), (x1 - 4, 12)], CURTAIN_DARK, 1.0)                 # swag fold
        for k in range(7):                                                                    # bead strings
            t = (k + 0.5) / 7
            bx = x0 + (x1 - x0) * t
            by = 26 + 22 * math.sin(t * math.pi) + 2
            ln = 6 + 4 * math.sin(t * math.pi)
            for b in range(3):
                dot(d, bx, by + 2 + b * 2.2, 0.7, WHITE)
            flower(d, bx, by + 4 + ln, 2.4, (255, 140, 180), (255, 220, 120))
    for x in (6, 85, 164):                                                                    # rosettes
        flower(d, x, 16, 6, (240, 96, 150), (255, 214, 90))


GLASS = arch(30, 140, 75)
N_SHINE, N_DRAPE, N_SPARKLE = 10, 6, 8


def lotus(d, cx, cy, r):
    for k in range(6):
        a = -math.pi / 2 + (k - 2.5) * 0.42
        px, py = cx + r * 0.55 * math.cos(a), cy + r * 0.55 * math.sin(a)
        d.polygon(catmull([(cx, cy + r * 0.2), (px - r * 0.22, py), (cx + (px - cx) * 1.35, cy + (py - cy) * 1.35),
                           (px + r * 0.22, py)]), fill=(246, 160, 190))
        stroke(d, [(cx, cy + r * 0.15), (px, py)], (255, 214, 228), 0.5)
    fill(d, ell(cx, cy + r * 0.15, r * 0.25, r * 0.16, 10), (255, 230, 140))
    for side in (-1, 1):
        fill(d, ell(cx + side * r * 0.6, cy + r * 0.45, r * 0.38, r * 0.14, 10), (150, 214, 170))


def lotus_wall():
    """Original pastel diamond-tile wallpaper with lotus flowers (pink, mint, blue, lilac)."""
    im = Image.new("RGBA", (W * S, H * S), (176, 214, 240, 255))
    d = ImageDraw.Draw(im)
    for y in range(0, 320, 2):                                     # blue -> pink wash
        t = y / 320
        d.rectangle((0, y * S, W * S, (y + 2) * S), fill=mix((176, 214, 240), (246, 206, 224), t))
    step = 42
    for gy in range(-1, 9):
        for gx in range(-1, 6):
            cx, cy = gx * step + (step / 2 if gy % 2 else 0), gy * step * 0.9
            dia = [(cx, cy - 20), (cx + 20, cy), (cx, cy + 20), (cx - 20, cy)]
            d.polygon([(x * S, y * S) for x, y in dia], fill=(196, 230, 214) if (gx + gy) % 2 else (214, 200, 246))
            d.line([(x * S, y * S) for x, y in dia + dia[:1]], fill=WHITE, width=S)
            lotus(d, cx, cy + 2, 12)
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                dot(d, cx + 26 * math.cos(a), cy + 26 * math.sin(a), 1.2, (255, 240, 170))
    return im


def dreamy_wall():
    """Soft pastel holographic clouds (pink, butter, mint, lavender) with gentle swirls and sparkles."""
    import random
    rnd = random.Random(5)
    im = Image.new("RGBA", (W * S, H * S), (253, 236, 240, 255))
    layer = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer, "RGBA")
    cols = [(255, 182, 206), (255, 236, 170), (196, 240, 206), (220, 200, 250), (255, 206, 226), (250, 250, 200)]
    for _ in range(26):
        x, y, r = rnd.uniform(-20, 190), rnd.uniform(-20, 340), rnd.uniform(18, 46)
        ld.ellipse(((x - r) * S, (y - r * 0.8) * S, (x + r) * S, (y + r * 0.8) * S), fill=cols[rnd.randrange(6)] + (150,))
    layer = layer.filter(ImageFilter.GaussianBlur(9 * S))
    im.alpha_composite(layer)
    sw = Image.new("RGBA", im.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sw)
    for cx, cy, r in ((60, 120, 30), (120, 220, 26), (40, 260, 20), (130, 70, 22)):
        pts = [(cx + r * math.cos(t) * (1 - t / 14), cy + r * 0.8 * math.sin(t) * (1 - t / 14)) for t in
               [k * 0.4 for k in range(30)]]
        sd.line(catmull(pts, closed=False), fill=(255, 255, 255, 170), width=round(2.4 * S), joint="curve")
    im.alpha_composite(sw.filter(ImageFilter.GaussianBlur(1.4 * S)))
    d = ImageDraw.Draw(im)
    for _ in range(40):
        dot(d, rnd.uniform(0, 170), rnd.uniform(0, 320), rnd.uniform(0.3, 0.8), WHITE)
    for _ in range(8):
        sparkle4(d, rnd.uniform(0, 170), rnd.uniform(0, 320), rnd.uniform(1.5, 2.8), WHITE)
    return im


def room_base(sparkles=False):
    """Wall, ornate gold mirror (glass without shine), round rug."""
    im = dreamy_wall()
    d = ImageDraw.Draw(im)
    part(d, arch(22, 148, 66), GOLD, 1.4)
    part(d, arch(26, 144, 70.5), GOLD_DARK, 0.8)
    for k in range(13):
        a = math.pi + k / 12 * math.pi
        dot(d, 85 + 61 * math.cos(a), 94 + 30 * math.sin(a), 0.9, (255, 236, 170))
    pattern(im, GLASS, (232, 234, 240), lambda td: (
        [td.rectangle((0, y * S, W * S, (y + 1) * S), fill=(212, 214, 226, int(170 * y / 320))) for y in range(60, 320)]))
    part(d, GLASS, None, 1.0)
    side = [(17, 291), (17, 324), (153, 324), (153, 291)]                     # platform side down to the floor
    fill(d, side, (214, 172, 96))
    d.rectangle((17 * S, 300 * S, 153 * S, 304 * S), fill=(240, 206, 130))
    for k in range(9):
        dot(d, 25 + k * 15, 312, 1.3, (255, 232, 170))
    d.line((17 * S, 291 * S, 17 * S, 324 * S), fill=LINE, width=round(1.2 * S))
    d.line((153 * S, 291 * S, 153 * S, 324 * S), fill=LINE, width=round(1.2 * S))
    part(d, ell(85, 291, 68, 14, 18), (226, 212, 168), 1.2)
    part(d, ell(85, 291, 56, 10.5, 16), (236, 226, 190), 0.8)
    part(d, ell(85, 291, 36, 6.5, 14), (214, 192, 130), 0.8)
    for k in range(16):
        a = 2 * math.pi * k / 16
        dot(d, 85 + 46 * math.cos(a), 291 + 8.5 * math.sin(a), 0.9, (196, 160, 96))
    fill(d, ell(85, 293.5, 16, 2.6, 14), (186, 160, 110))           # soft shadow under the feet
    if sparkles:
        for x, y, r in ((44, 96, 3.5), (128, 104, 4), (40, 250, 3), (132, 236, 3.5), (60, 80, 2.5), (114, 84, 2.5)):
            sparkle4(d, x, y, r, WHITE)
    return down(im)


def shine_frame(k):
    """Soft white bands sliding across the mirror glass (k = 0 .. N_SHINE-1)."""
    im, d = canvas()
    x = -110 + k * 24
    pattern(im, GLASS, None, lambda td: [
        td.polygon([((x + o) * S, 320 * S), ((x + o + w) * S, 320 * S), ((x + o + w + 110) * S, 40 * S),
                    ((x + o + 110) * S, 40 * S)], fill=(255, 255, 255, 170)) for o, w in ((0, 18), (26, 7))])
    return down(im)


DRAPE_L = [(-4, 0), (30, 0), (26, 50), (16, 110), (22, 170), (14, 240), (26, 324), (-4, 324)]


def drape_frame(side, f):
    """Side curtain gently swaying: bottom moves most, top stays pinned."""
    im, d = canvas()
    ph = f / N_DRAPE * 2 * math.pi
    def wave(pts):
        out = []
        for x, y in pts:
            dx = math.sin(ph + y / 45) * 6.5 * (y / 320) ** 0.9
            out.append((x + dx, y))
        return out
    body = wave(DRAPE_L)
    folds = [wave([(8, 10), (6, 120), (9, 320)]), wave([(18, 30), (12, 140), (17, 320)])]
    if side == "R":
        body = mirror(body)
        folds = [mirror(f_) for f_ in folds]
    drape(d, body, folds)
    return down(im)


SPARKLE_SPOTS = [(44, 110, 5), (126, 104, 6), (36, 170, 4), (134, 160, 5), (40, 230, 5), (130, 236, 4),
                 (60, 88, 3.5), (110, 86, 4), (52, 270, 3.5), (120, 276, 4), (30, 132, 3), (140, 200, 3.5)]


def sparkle_frame(k):
    """Twinkling sparkles around her on the reveal; each spot pulses at its own time."""
    im, d = canvas()
    for n, (x, y, r) in enumerate(SPARKLE_SPOTS):
        ph = (k / N_SPARKLE + n * 0.37) % 1.0
        size = max(0.0, math.sin(ph * math.pi))
        if size < 0.15:
            continue
        col = (255, 250, 210) if n % 3 == 0 else WHITE
        sparkle4(d, x, y, r * size, col)
        if n % 2 == 0:
            dot(d, x + r * 0.9, y - r * 0.9, 0.6 * size, (255, 182, 214))
    return down(im)


def bg_dress():
    return room_base()


def bg_reveal():
    return room_base(sparkles=True)


def room(bg, shine_k=3, drape_f=0):
    """Full room for previews: base + shine + curtains + valance."""
    r = bg.copy()
    if shine_k is not None:
        r.alpha_composite(SHINES_IMG[shine_k])
    r.alpha_composite(DRAPES_IMG["L"][drape_f]); r.alpha_composite(DRAPES_IMG["R"][drape_f])
    r.alpha_composite(VALANCE_IMG)
    return r


SHINES_IMG, DRAPES_IMG, VALANCE_IMG = [], {}, None


def curtain(frac):
    """Closing curtains: two soft pink panels that slide in under the swag valance."""
    im, d = canvas()
    w = 85 * frac
    for x0, x1, sd in ((0, w, 1), (170 - w, 170, -1)):
        if x1 - x0 < 1:
            continue
        d.rectangle((x0 * S, 0, x1 * S, H * S), fill=CURTAIN_PINK)
        x = x0 + 3
        while x < x1:
            stroke(d, [(x, 0), (x + 1.5, 160), (x, 320)], CURTAIN_DARK, 1.4)
            stroke(d, [(x + 3, 0), (x + 4.5, 160), (x + 3, 320)], CURTAIN_LIGHT, 1.0)
            x += 9
        edge = x1 if sd == 1 else x0
        d.line((edge * S, 0, edge * S, H * S), fill=LINE, width=S)
    valance(d)
    return down(im)


PICK_Y = 28   # top of the item picker boxes (firmware uses the same value)
LABEL_FALLBACK = {"back"}   # no Canva label yet -> drawn with the label font
LABEL_ORDER = ["skin", "hair", "eyes", "colour", "brows", "mouth", "makeup", "top", "bottom", "shoes", "head",
               "bling", "outfit saved!", "my cyber deck", "dress up", "wi-fi"]
_LABELS = {}


def label(name, scale=1.0):
    """Your Hatter labels from Canva (art/labels/hatter-sheet.png), cut out one by one."""
    if not _LABELS:
        sheet = Image.open(HERE / "labels" / "hatter-sheet.png").convert("RGBA")
        a = sheet.split()[3]
        rows = [any(a.getpixel((x, y)) > 20 for x in range(sheet.width)) for y in range(sheet.height)]
        bands, y = [], 0
        while y < sheet.height:
            if rows[y]:
                y0 = y
                while y < sheet.height and rows[y]:
                    y += 1
                bands.append((y0, y))
            y += 1
        for nm, (y0, y1) in zip(LABEL_ORDER, bands):
            band = sheet.crop((0, y0, sheet.width, y1))
            band = band.crop(band.getbbox())
            px = band.load()
            for yy in range(band.height):
                for xx in range(band.width):
                    r, g, b, a = px[xx, yy]
                    if a:
                        t = max(0.0, min(1.0, ((r + g + b) / 3 - 150) / 90))
                        px[xx, yy] = mix((150, 20, 84), (236, 52, 140), t) + (a,)
            pad = Image.new("RGBA", (band.width + 4, band.height + 4), (0, 0, 0, 0))
            pad.alpha_composite(band, (2, 2))
            ring = pad.split()[3].point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(3))
            out = Image.new("RGBA", pad.size, (255, 255, 255, 0))
            out.putalpha(ring)
            out.alpha_composite(pad)
            _LABELS[nm] = out
    if name not in _LABELS:
        tmp = Image.new("RGBA", (120 * 4, 20 * 4), (0, 0, 0, 0))
        ImageDraw.Draw(tmp).text((60 * 4, 10 * 4), name, font=ImageFont.truetype(FONT, 12 * 4), anchor="mm",
                                 fill=(236, 52, 140), stroke_width=4, stroke_fill=WHITE)
        tmp = tmp.resize((120, 20), Image.LANCZOS)
        _LABELS[name] = tmp.crop(tmp.getbbox())
    im = _LABELS[name]
    if scale != 1.0:
        im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    return im


def put(base, im, cx, cy):
    base.alpha_composite(im, (round(cx - im.width / 2), round(cy - im.height / 2)))


CATS = ["skin", "hair", "eyes", "colour", "brows", "mouth", "makeup", "top", "bottom", "shoes", "head", "bling",
        "back"]


def ui_header(cat):
    im, d = canvas()
    d.rounded_rectangle((38 * S, 3 * S, 132 * S, 19 * S), radius=8 * S, fill=WHITE, outline=PINK, width=S)
    star(d, 46, 11, 2.6, (255, 200, 90), 0.5)
    star(d, 124, 11, 2.6, (255, 200, 90), 0.5)
    for k in range(len(CATS)):
        dot(d, 85 - (len(CATS) - 1) * 3.5 + k * 7, 23.5, 1.7, PINK if k == CATS.index(cat) else WHITE)
    im = down(im)
    put(im, label(cat), 85, 11)
    return im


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
    im = down(im)
    put(im, label("outfit saved!"), 85, 77.5)
    return im


def none_thumb():
    im = Image.new("RGBA", (30 * S, 30 * S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((6 * S, 6 * S, 24 * S, 24 * S), outline=(244, 170, 200), width=2 * S)
    d.line((10 * S, 20 * S, 20 * S, 10 * S), fill=(244, 170, 200), width=2 * S)
    return im.resize((30, 30), Image.LANCZOS)


def face_thumb(img, size=30, skin=(255, 234, 218)):
    """Zoom the eyes/brows/mouth strip to fill the whole box, on a skin-coloured tile."""
    c = img.crop(img.getbbox())
    s_ = size / c.width
    c = c.resize((size, max(1, round(c.height * s_))), Image.LANCZOS)
    t = Image.new("RGBA", (size, size), skin + (255,))
    t.alpha_composite(c, (0, (size - c.height) // 2))
    return t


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
    """Retro bubbles on cream: pink, light pink, chocolate, tan and baby-blue dots with rings."""
    im = Image.new("RGBA", (W * S, H * S), (252, 246, 242, 255))
    d = ImageDraw.Draw(im, "RGBA")
    HOT, SOFT, CHOC, TAN, BLUE = (236, 92, 156), (240, 170, 196), (78, 40, 30), (196, 156, 120), (196, 222, 234)
    dots = [(30, 30, 22, HOT), (118, 18, 18, SOFT), (150, 70, 24, HOT), (70, 60, 12, CHOC), (12, 110, 20, SOFT),
            (100, 112, 16, BLUE), (58, 150, 9, TAN), (150, 160, 22, SOFT), (20, 200, 24, HOT), (92, 196, 20, SOFT),
            (140, 236, 14, CHOC), (54, 252, 10, BLUE), (110, 286, 26, HOT), (24, 300, 16, SOFT), (160, 304, 12, TAN)]
    for x, y, r, c in dots:
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), fill=c + (235,))
    rings = [(60, 22, 9, CHOC, 1.4), (132, 128, 10, TAN, 1.6), (40, 176, 12, HOT, 0.8), (124, 200, 18, CHOC, 1.2),
             (80, 240, 7, TAN, 1.4), (150, 282, 9, BLUE, 1.6), (8, 250, 8, SOFT, 1.4)]
    for x, y, r, c, w in rings:
        d.ellipse(((x - r) * S, (y - r) * S, (x + r) * S, (y + r) * S), outline=c, width=round(w * S))
    for x, y, r in ((44, 92, 20), (128, 160, 20), (60, 290, 22), (100, 40, 14)):
        for k in range(36):
            a = 2 * math.pi * k / 36
            dot(d, x + r * math.cos(a), y + r * math.sin(a), 0.6, (226, 90, 140))
    im = down(im)
    plate = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(plate).rounded_rectangle((14, 30, 156, 68), radius=14, fill=(255, 250, 248, 235),
                                            outline=(236, 92, 156), width=2)
    im.alpha_composite(plate)
    put(im, label("my cyber deck", 1.45), 85, 49)
    return im


def home_pill(text, on):
    im, d = canvas()
    d.rounded_rectangle((12 * S, 2 * S, 158 * S, 38 * S), radius=18 * S, fill=(255, 236, 244) if on else WHITE,
                        outline=MAGENTA if on else (244, 192, 209), width=round((2.2 if on else 1.2) * S))
    if on:
        star(d, 28, 20, 4.5, (255, 200, 90), 0.6)
        star(d, 142, 20, 4.5, (255, 200, 90), 0.6)
    out = im.crop((0, 0, W * S, 40 * S)).resize((W, 40), Image.LANCZOS)
    put(out, label(text, 1.3), 85, 20)
    return out



# ---------------------------------------------------------------- build
def main():
    bodies = [body(i) for i in range(len(SKINS))]
    eye_l = [eyes(c, sh) for c in range(len(EYE_COLORS)) for sh in range(len(EYE_SHAPES))]
    brw = [brows(i) for i in range(len(BROWS))]
    mth = [mouth(i) for i in range(len(EXPRS))]
    mks = [makeup(i) for i in range(len(MAKEUPS))]
    hb, hf = zip(*[hair(i) for i in range(len(HAIRS))])
    tops = [top(i) for i in range(len(TOPS))]
    bots = [bottom(i) for i in range(len(BOTTOMS))]
    shs = [shoes(i) for i in range(len(SHOES))]
    hds = [head(i) for i in range(len(HEADS))]
    bls = [bling(i) for i in range(len(BLINGS))]
    bks_anim = [[back(i, f) for f in range(N_WING)] for i in range(len(BACKS))]
    bks = [fr[1] for fr in bks_anim]
    NS = len(EYE_SHAPES)

    def girl(sk, h, es, ec, br, mo, mk, t, b, s, hd=0, bl=0, bk=0):   # same order as CATS
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for L in (bks[bk], hb[h], bodies[sk], eye_l[ec * NS + es], brw[br], mth[mo], mks[mk], bots[b], tops[t],
                  shs[s], hf[h], hds[hd], bls[bl]):
            if L is not None:
                g.alpha_composite(L)
        return g

    def face_img(ey=0, br=0, fc=0, mk=0, es=0):
        g = head_layer(SKINS[0][1])
        for L in (eye_l[ey * NS + es], brw[br], mth[fc], mks[mk]):
            if L is not None:
                g.alpha_composite(L)
        return g

    head_only = face_img()

    def hair_thumb(i):
        g = head_only.copy()
        g.alpha_composite(hb[i]); g.alpha_composite(hf[i])
        return thumb(g.crop((28, 66, 142, 245)))

    def makeup_thumb(i):
        if mks[i] is None:
            return none_thumb()
        return face_thumb(face_img(mk=i).crop((54, 110, 116, 142)))

    def brow_thumb(i):
        if brw[i] is None:
            return none_thumb()
        return face_thumb(face_img(br=i).crop((58, 104, 112, 134)))

    def acc_thumb(img, crop):
        if img is None:
            return none_thumb()
        return thumb(img.crop(crop) if crop else img)

    thumbs = [[thumb(b.crop((46, 80, 124, 150))) for b in bodies], [hair_thumb(i) for i in range(len(HAIRS))],
              [face_thumb(face_img(es=k).crop((58, 112, 112, 136))) for k in range(len(EYE_SHAPES))],
              [face_thumb(face_img(ey=c).crop((58, 112, 112, 136))) for c in range(len(EYE_COLORS))],
              [brow_thumb(i) for i in range(len(BROWS))],
              [face_thumb(face_img(fc=i).crop((70, 128, 100, 146))) for i in range(len(EXPRS))],
              [makeup_thumb(i) for i in range(len(MAKEUPS))], [thumb(x) for x in tops], [acc_thumb(x, None) for x in bots],
              [thumb(x) for x in shs], [acc_thumb(x, None) for x in hds], [acc_thumb(x, None) for x in bls],
              [acc_thumb(x, None) for x in bks]]
    global VALANCE_IMG
    SHINES_IMG[:] = [shine_frame(k) for k in range(N_SHINE)]
    DRAPES_IMG["L"] = [drape_frame("L", f) for f in range(N_DRAPE)]
    DRAPES_IMG["R"] = [drape_frame("R", f) for f in range(N_DRAPE)]
    VALANCE_IMG = curtain(0)
    bgd, bgr, foot, frame, box = bg_dress(), bg_reveal(), ui_footer(), sel_frame(), ui_box()
    arrL, arrR = ui_arrow(False), ui_arrow(True)

    def dress_screen(outfit, cat, sel):
        s = room(bgd, 3, 1); s.alpha_composite(girl(*outfit)); s.alpha_composite(ui_header(CATS[cat]))
        off = max(0, min(sel - 3, len(thumbs[cat]) - 4))
        for k in range(min(4, len(thumbs[cat]))):
            x = 6 + k * 40
            s.alpha_composite(box, (x, PICK_Y)); s.alpha_composite(thumbs[cat][off + k], (x + 4, PICK_Y + 4))
            if off + k == sel:
                s.alpha_composite(frame, (x, PICK_Y))
        if off > 0:
            s.alpha_composite(arrL, (0, PICK_Y + 13))
        if off + 4 < len(thumbs[cat]):
            s.alpha_composite(arrR, (164, PICK_Y + 13))
        return s

    panels = [("eyes", dress_screen((0, 0, 1, 1, 0, 0, 0, 0, 0, 0, 1, 1), 2, 1)),
              ("colour", dress_screen((1, 4, 0, 4, 3, 4, 1, 2, 2, 1, 0, 4), 3, 4)),
              ("mouth", dress_screen((3, 1, 0, 2, 1, 3, 5, 3, 4, 4, 3, 1), 5, 3)),
              ("makeup", dress_screen((2, 3, 2, 5, 0, 1, 2, 1, 1, 0, 5, 2), 6, 2))]
    p = room(bgd); p.alpha_composite(girl(4, 2, 0, 3, 0, 1, 6, 4, 1, 0, 2, 5)); p.alpha_composite(curtain(0.7))
    panels.append(("curtain closing", p))
    p = room(bgr, 5, 2); p.alpha_composite(girl(4, 2, 0, 3, 0, 1, 6, 4, 1, 0, 2, 5)); p.alpha_composite(curtain(0.1))
    p.alpha_composite(sparkle_frame(2)); p.alpha_composite(saved_pill()); panels.append(("ta-da reveal", p))
    for k, o in enumerate([(1, 11, 0, 0, 0, 0, 0, 16, 8, 13, 0, 9, 3), (0, 12, 1, 4, 0, 0, 0, 7, 8, 5, 9, 7, 5),
                           (2, 2, 0, 3, 3, 1, 0, 12, 9, 9, 13, 10, 2)]):
        p = room(bgr, 2 + k * 2, k % 4); p.alpha_composite(girl(*o)); p.alpha_composite(sparkle_frame(k * 3))
        panels.append((f"outfit {k + 1}", p))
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
    sp = [("BG_DRESS", bgd, "full"), ("BG_REVEAL", bgr, "full")]
    sparkles = [sparkle_frame(k) for k in range(N_SPARKLE)]
    groups = {"SPARKLE": sparkles, "BACK": [fr for frames in bks_anim for fr in frames], "SHINE": SHINES_IMG, "DRAPE_L": DRAPES_IMG["L"], "DRAPE_R": DRAPES_IMG["R"], "BODY": bodies, "EYE": eye_l, "BROW": brw, "MOUTH": mth, "MAKEUP": mks, "HAIR_BACK": hb, "HAIR_FRONT": hf, "TOP": tops, "BOTTOM": bots, "SHOES": shs, "HEAD": hds,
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
    extra = [f"static const uint8_t ITEM_COUNT[{len(CATS)}] = {{" + ", ".join(str(len(r)) for r in thumbs) + "};",
             f"static const int EYE_SHAPES = {NS};",
             f"static const int PICK_Y = {PICK_Y};",
             f"static const int N_SHINE = {N_SHINE};",
             f"static const int N_DRAPE = {N_DRAPE};",
             f"static const int N_SPARKLE = {N_SPARKLE};",
             f"static const int N_WING = {N_WING};"]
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
    meta = {"sprites": DEMO, "counts": [len(r) for r in thumbs], "cats": CATS, "apps": APP_LABELS,
            "eyeShapes": NS, "pickY": PICK_Y, "nShine": N_SHINE, "nDrape": N_DRAPE, "nSparkle": N_SPARKLE, "nWing": N_WING}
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
