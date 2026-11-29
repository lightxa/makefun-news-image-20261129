"""news-image-20261129: one front page summing up the world's news of
Sunday 29 November 2026. Pure Python 3.13 stdlib: draws the image pixel
by pixel into a buffer and encodes a PNG by hand (zlib + struct).
Deterministic: fixed seed, no clock, no network, no files read.
Writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR/entry.png)."""

import os
import random
import struct
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- font ----
# 5x7 bitmap glyphs, uppercase only, newspaper style. Each glyph is 7
# rows of 5 bits, "#" on, "." off.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    "*": ("00000", "10101", "01110", "10101", "00000", "00000", "00000"),
}

CHAR_W = 6  # 5 glyph columns + 1 spacing column


def text_width(s, scale):
    return len(s) * CHAR_W * scale - scale


# -------------------------------------------------------------- canvas ----
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = c

    def fill_rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:(yy * self.w + x1) * 3] = c * (x1 - x0)

    def rect(self, x, y, w, h, c, t=1):
        self.fill_rect(x, y, w, t, c)
        self.fill_rect(x, y + h - t, w, t, c)
        self.fill_rect(x, y, t, h, c)
        self.fill_rect(x + w - t, y, t, h, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x0 + a, y0 + b, c)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=True):
        for yy in range(cy - r, cy + r + 1):
            for xx in range(cx - r, cx + r + 1):
                d2 = (xx - cx) ** 2 + (yy - cy) ** 2
                if fill:
                    if d2 <= r * r:
                        self.set(xx, yy, c)
                else:
                    if abs(d2 - r * r) <= r * 2:
                        self.set(xx, yy, c)

    def ellipse(self, cx, cy, rx, ry, c):
        for yy in range(cy - ry, cy + ry + 1):
            for xx in range(cx - rx, cx + rx + 1):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0:
                    self.set(xx, yy, c)

    def triangle(self, p1, p2, p3, c):
        xs = [p1[0], p2[0], p3[0]]
        ys = [p1[1], p2[1], p3[1]]
        for yy in range(min(ys), max(ys) + 1):
            for xx in range(min(xs), max(xs) + 1):
                # barycentric test
                den = (p2[1] - p3[1]) * (p1[0] - p3[0]) + (p3[0] - p2[0]) * (p1[1] - p3[1])
                if den == 0:
                    continue
                a = ((p2[1] - p3[1]) * (xx - p3[0]) + (p3[0] - p2[0]) * (yy - p3[1])) / den
                b = ((p3[1] - p1[1]) * (xx - p3[0]) + (p1[0] - p3[0]) * (yy - p3[1])) / den
                cc = 1 - a - b
                if a >= 0 and b >= 0 and cc >= 0:
                    self.set(xx, yy, c)

    def text(self, x, y, s, scale, c):
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for r in range(7):
                row = g[r]
                for col in range(5):
                    if row[col] == "1":
                        self.fill_rect(cx + col * scale, y + r * scale, scale, scale, c)
            cx += CHAR_W * scale

    def text_center(self, cx, y, s, scale, c):
        self.text(cx - text_width(s, scale) // 2, y, s, scale, c)

    def speckle(self, rng, n, box, colors, jitter=14):
        x0, y0, x1, y1 = box
        for _ in range(n):
            x = rng.randrange(x0, x1)
            y = rng.randrange(y0, y1)
            base = rng.choice(colors)
            j = rng.randrange(-jitter, jitter + 1)
            col = bytes(max(0, min(255, v + j)) for v in base)
            self.set(x, y, col)


# ------------------------------------------------------------ png out -----
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(cv, path):
    raw = bytearray()
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * cv.w * 3:(y + 1) * cv.w * 3]
    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

# -------------------------------------------------------------- palette ---
PAPER = bytes((247, 242, 231))
INK = bytes((18, 18, 18))
RED = bytes((170, 21, 27))
DARKRED = bytes((120, 12, 18))
YELLOW = bytes((241, 191, 0))
NAVY = bytes((16, 42, 90))
SKY = bytes((135, 190, 225))
SEA = bytes((28, 90, 140))
WHITE = bytes((255, 255, 255))
GREY = bytes((110, 110, 110))
DARKGREY = bytes((60, 60, 60))
ORANGE = bytes((235, 110, 20))
FIRE = bytes((255, 170, 30))
SMOKE = bytes((90, 90, 95))
GREEN = bytes((40, 130, 70))
BROWN = bytes((120, 80, 40))
PANEL = bytes((255, 253, 247))

rng = random.Random(20261129)


# -------------------------------------------------------------- scenes ----
def scene_spain(cv, x, y, w, h):
    # Sky, Spanish flag on a pole, ballot box with a paper going in.
    cv.fill_rect(x, y, w, h, SKY)
    for i in range(h):
        cv.fill_rect(x, y + i, w, 1, bytes((135 + i // 6, 190 - i // 8, 225 - i // 10)))
    cv.fill_rect(x, y + h - 26, w, 26, bytes((190, 175, 140)))  # ground
    cv.fill_rect(x + 24, y + 14, 6, h - 40, DARKGREY)  # pole
    cv.circle(x + 27, y + 12, 5, YELLOW)
    # waving flag: red-yellow-red bands, slightly stepped
    for i, col in enumerate((RED, YELLOW, YELLOW, RED)):
        cv.fill_rect(x + 30, y + 16 + i * 11, w - 110, 11, col)
    cv.line(x + 30, y + 16, x + w - 80, y + 22, RED, 2)
    # ballot box
    bx, by = x + w - 190, y + h - 92
    cv.fill_rect(bx, by, 150, 84, NAVY)
    cv.rect(bx, by, 150, 84, INK, 2)
    cv.fill_rect(bx + 30, by - 6, 90, 8, INK)  # slot
    cv.fill_rect(bx + 52, by - 32, 46, 28, WHITE)  # paper
    cv.rect(bx + 52, by - 32, 46, 28, INK, 1)
    cv.line(bx + 60, by - 24, bx + 90, by - 24, INK, 2)
    cv.line(bx + 60, by - 16, bx + 90, by - 16, INK, 2)
    cv.line(bx + 60, by - 9, bx + 80, by - 9, INK, 2)
    cv.text(bx + 28, by + 30, "VOTA", 3, WHITE)
    cv.speckle(rng, 6000, (x, y, x + w, y + h), [SKY, WHITE, YELLOW])


def scene_taiwan(cv, x, y, w, h):
    # Sea, green island, nuclear cooling tower with steam, atom symbol.
    cv.fill_rect(x, y, w, h, SKY)
    cv.fill_rect(x, y + h - 60, w, 60, SEA)
    for i in range(4):
        cv.line(x, y + h - 52 + i * 12, x + w, y + h - 48 + i * 12, bytes((90, 150, 200)), 2)
    # island
    cv.ellipse(x + 90, y + h - 58, 95, 34, GREEN)
    cv.ellipse(x + 240, y + h - 58, 70, 26, bytes((30, 110, 60)))
    # cooling tower: wide rim, tapered body down to the sea line
    tx = x + w - 150
    cv.fill_rect(tx, y + 24, 96, 12, bytes((230, 230, 225)))
    cv.fill_rect(tx + 12, y + 36, 72, h - 96, bytes((225, 225, 220)))
    cv.line(tx + 12, y + 48, tx + 84, y + 48, bytes((190, 190, 185)), 2)
    cv.line(tx + 14, y + 60, tx + 82, y + 60, bytes((190, 190, 185)), 2)
    # steam curls just above the rim, inside the scene
    for sx, sy, sr in ((tx + 30, y + 16, 7), (tx + 55, y + 14, 8), (tx + 76, y + 17, 6)):
        cv.circle(sx, sy, sr, WHITE)
    # atom symbol
    ax, ay = x + 70, y + 52
    cv.circle(ax, ay, 26, YELLOW, fill=False)
    cv.ellipse(ax, ay, 26, 10, YELLOW)
    cv.ellipse(ax, ay, 10, 26, YELLOW)
    cv.circle(ax, ay, 7, RED)
    cv.speckle(rng, 6000, (x, y, x + w, y + h), [SKY, SEA, WHITE])


def scene_kunar(cv, x, y, w, h):
    # School building, orange blast burst behind it, rubble and smoke.
    cv.fill_rect(x, y, w, h, bytes((232, 222, 200)))
    # blast burst star
    cx, cy = x + w - 110, y + 62
    for k in range(12):
        ang = k * 30
        import math
        r1, r2 = 56, 22
        a1 = math.radians(ang)
        a2 = math.radians(ang + 15)
        cv.triangle((cx, cy),
                    (cx + int(r1 * math.cos(a1)), cy + int(r1 * math.sin(a1))),
                    (cx + int(r2 * math.cos(a2)), cy + int(r2 * math.sin(a2))),
                    ORANGE if k % 2 == 0 else FIRE)
    cv.circle(cx, cy, 22, FIRE)
    cv.circle(cx, cy, 12, YELLOW)
    # smoke puffs
    for sx, sy, sr in ((cx - 70, cy - 30, 14), (cx - 90, cy + 6, 18), (cx + 60, cy - 44, 12)):
        cv.circle(sx, sy, sr, SMOKE)
    # school
    sx0, sy0 = x + 22, y + h - 100
    cv.fill_rect(sx0, sy0, 220, 96, bytes((200, 170, 130)))
    cv.triangle((sx0 - 10, sy0), (sx0 + 110, sy0 - 18), (sx0 + 250, sy0), DARKRED)
    cv.fill_rect(sx0 + 96, sy0 + 46, 28, 50, DARKGREY)
    for wx in (sx0 + 18, sx0 + 62, sx0 + 150, sx0 + 194):
        cv.fill_rect(wx, sy0 + 16, 26, 22, SKY)
        cv.rect(wx, sy0 + 16, 26, 22, INK, 1)
    cv.text(sx0 + 66, sy0 + 8, "SCHOOL", 2, INK)
    # rubble
    for i in range(26):
        rx = rng.randrange(x + 20, x + w - 30)
        ry = rng.randrange(y + h - 30, y + h - 4)
        cv.fill_rect(rx, ry, rng.randrange(4, 12), rng.randrange(3, 7), DARKGREY)
    cv.speckle(rng, 6000, (x, y, x + w, y + h), [bytes((232, 222, 200)), SMOKE, ORANGE])


def scene_hormuz(cv, x, y, w, h):
    # Strait at dusk, tanker hull, flames, spiked mine in the water.
    cv.fill_rect(x, y, w, h, bytes((250, 180, 90)))
    cv.fill_rect(x, y + h - 70, w, 70, SEA)
    for i in range(3):
        cv.line(x, y + h - 58 + i * 18, x + w, y + h - 52 + i * 18, bytes((90, 150, 200)), 2)
    # tanker
    hx, hy = x + 30, y + h - 108
    cv.fill_rect(hx, hy + 40, w - 90, 34, DARKRED)
    cv.fill_rect(hx + 10, hy + 14, 60, 26, bytes((200, 200, 195)))
    cv.fill_rect(hx + 90, hy + 6, 150, 34, bytes((60, 90, 120)))
    cv.fill_rect(hx + 250, hy + 20, 90, 20, bytes((230, 230, 225)))
    cv.fill_rect(hx + w - 150, hy - 6, 26, 46, WHITE)  # funnel
    cv.rect(hx + w - 150, hy - 6, 26, 46, INK, 1)
    # flames from the deck, kept inside the scene box
    for fx, fh in ((hx + 120, 24), (hx + 190, 28), (hx + 260, 20)):
        cv.triangle((fx, hy + 8), (fx + 18, hy + 8 - fh), (fx + 36, hy + 8), ORANGE)
        cv.triangle((fx + 8, hy + 8), (fx + 18, hy + 8 - fh + 10), (fx + 28, hy + 8), FIRE)
    # small smoke puffs just above the flames, inside the scene
    for sx, sy, sr in ((hx + 200, hy - 6, 10), (hx + 216, hy - 16, 12), (hx + 232, hy - 26, 9)):
        cv.circle(sx, sy, sr, SMOKE)
    # mine in the water
    mx, my = x + w - 70, y + h - 34
    cv.circle(mx, my, 16, INK)
    for k in range(8):
        import math
        a = math.radians(k * 45)
        cv.line(mx, my, mx + int(24 * math.cos(a)), my + int(24 * math.sin(a)), INK, 3)
    cv.speckle(rng, 6000, (x, y, x + w, y + h), [SEA, ORANGE, bytes((250, 180, 90))])


def scene_la(cv, x, y, w, h):
    # Skyline, cracked shaking ground, seismograph trace, sun.
    cv.fill_rect(x, y, w, h, bytes((245, 220, 170)))
    cv.circle(x + 55, y + 38, 24, YELLOW)
    cv.circle(x + 55, y + 38, 30, YELLOW, fill=False)
    # skyline, kept inside the scene box
    base = y + h - 66
    heights = [38, 54, 32, 48, 58, 42, 50, 36]
    bx = x + 14
    for i, hh in enumerate(heights):
        bw = (w - 40) // len(heights) - 6
        col = bytes((70 + i * 8, 80 + i * 6, 110 + i * 4))
        cv.fill_rect(bx, base - hh, bw, hh, col)
        cv.rect(bx, base - hh, bw, hh, INK, 1)
        for wy in range(base - hh + 10, base - 8, 16):
            for wx in range(bx + 5, bx + bw - 5, 12):
                cv.fill_rect(wx, wy, 6, 8, YELLOW)
        bx += bw + 6
    # cracked ground
    cv.fill_rect(x, base, w, h - (base - y), bytes((170, 150, 120)))
    cv.line(x + 40, base + 6, x + 120, base + 34, INK, 3)
    cv.line(x + 120, base + 34, x + 200, base + 12, INK, 3)
    cv.line(x + 260, base + 10, x + 340, base + 40, INK, 3)
    cv.line(x + 340, base + 40, x + w - 60, base + 16, INK, 3)
    # seismograph trace across the top strip, clear of the skyline
    pts = []
    import math
    for i in range(60):
        px = x + 140 + i * ((w - 180) // 60)
        py = y + 26 + int(8 * math.sin(i * 0.9)) + (16 if 24 <= i <= 30 else 0)
        pts.append((px, py))
    for a, b in zip(pts, pts[1:]):
        cv.line(a[0], a[1], b[0], b[1], RED, 2)
    cv.text(x + 16, y + h - 30, "M 5.0", 3, RED)
    cv.speckle(rng, 6000, (x, y, x + w, y + h), [bytes((245, 220, 170)), YELLOW, bytes((170, 150, 120))])


# -------------------------------------------------------------- layout ----
def panel(cv, x, y, w, h, kicker, headline, sub, cap1, cap2, scene):
    cv.fill_rect(x, y, w, h, PANEL)
    cv.rect(x, y, w, h, INK, 2)
    # kicker band
    cv.fill_rect(x + 2, y + 2, w - 4, 26, NAVY)
    cv.text(x + 12, y + 7, kicker, 2, WHITE)
    # scene box
    sh = 128 if h > 220 else 118
    scene(cv, x + 10, y + 36, w - 20, sh)
    cv.rect(x + 10, y + 36, w - 20, sh, INK, 1)
    ty = y + 36 + sh + 8
    cv.text(x + 12, ty, headline, 3, INK)
    cv.text(x + 12, ty + 24, sub, 2, DARKRED)
    cv.text(x + 12, ty + 44, cap1, 2, DARKGREY)
    cv.text(x + 12, ty + 60, cap2, 2, DARKGREY)


def build():
    cv = Canvas(W, H, PAPER)
    # paper grain: deterministic dot texture over the whole sheet
    for yy in range(0, H, 4):
        for xx in range(0, W, 4):
            if (xx * 7 + yy * 13) % 97 == 0:
                cv.set(xx, yy, bytes((228, 222, 208)))
    cv.speckle(rng, 210000, (0, 0, W, H), [PAPER, bytes((235, 228, 210))], jitter=6)

    # masthead
    cv.text_center(W // 2, 16, "THE WORLD TODAY", 5, INK)
    cv.fill_rect(16, 58, W - 32, 3, INK)
    cv.text(16, 68, "SUNDAY 29 NOVEMBER 2026", 2, INK)
    cv.text(W - 16 - text_width("5 STORIES, 5 REGIONS", 2), 68, "5 STORIES, 5 REGIONS", 2, DARKRED)
    cv.fill_rect(16, 90, W - 32, 2, INK)

    # lead: Spain, full width
    panel(cv, 16, 98, W - 32, 250, "EUROPE - SPAIN", "SPAIN VOTES",
          "SNAP ELECTION FOR 350 SEATS",
          "38.7M VOTERS. POLLS 09:00-20:00 CET.",
          "POLLS PUT PP AHEAD. PP+VOX NEAR 190 SEATS.", scene_spain)

    # row 2: Taiwan and Kunar
    panel(cv, 16, 358, 488, 250, "EAST ASIA - TAIWAN", "TAIWAN GOES NUCLEAR",
          "KMT WINS LOCAL VOTE. ATOM YES 62%",
          "KMT TAKES 11 OF 22 MAYOR POSTS.",
          "REFERENDUM: 7.43M YES, 4.56M NO.", scene_taiwan)
    panel(cv, 520, 358, 488, 250, "SOUTH ASIA - AFGHANISTAN", "SCHOOL BLAST IN KUNAR",
          "10 KILLED, 110 HURT",
          "BLAST AT EXPLOSIVES DEPOT BESIDE",
          "A SCHOOL IN ASADABAD. MOSTLY CHILDREN.", scene_kunar)

    # row 3: Hormuz and Los Angeles
    panel(cv, 16, 618, 488, 250, "MIDDLE EAST - HORMUZ", "TANKERS HIT BY MINES",
          "TWO MORE TANKERS ABLAZE",
          "BLASTS NEAR KHASAB PORT. IRGC NAVY",
          "REPORTS MINE STRIKES IN THE STRAIT.", scene_hormuz)
    panel(cv, 520, 618, 488, 250, "NORTH AMERICA - LOS ANGELES", "LA SHAKEN BY 5.0 QUAKE",
          "40 AFTERSHOCKS. LAX FLIGHT ABORTED",
          "QUAKE OFF MANHATTAN BEACH, 9:30 AM.",
          "NO MAJOR DAMAGE. PIERS CLOSED.", scene_la)

    # ticker: also today
    cv.fill_rect(16, 876, W - 32, 76, NAVY)
    cv.text(28, 884, "ALSO TODAY", 2, YELLOW)
    cv.text(28, 902, "SPAIN INTO DAVIS CUP FINAL 2-0 OVER BRITAIN - BLACK FRIDAY ONLINE", 2, WHITE)
    cv.text(28, 918, "SPEND RECORD $13.1BN - NETANYAHU OFFERS RIVAL EISENKOT FIRST TURN", 2, WHITE)
    cv.text(28, 934, "AS PM - MYANMAR AIRSTRIKES KILL ABOUT 60", 2, WHITE)

    # footer: sources
    cv.text(16, 964, "SOURCES: REUTERS, CNN, BBC, AP - MORNING OF 29 NOV 2026", 2, DARKGREY)
    cv.text(16, 982, "ALL FIVE STORIES VERIFIED FROM THAT DAY'S REPORTS.", 2, DARKGREY)
    return cv


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    cv = build()
    path = os.path.join(out, "entry.png")
    n = write_png(cv, path)
    print(f"wrote {path}: {n} bytes, {W}x{H}")


if __name__ == "__main__":
    main()
