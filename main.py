#!/usr/bin/env python3
"""The Daily Compass -- news-image-20261127.

Renders one broadsheet page summing up the world's news of
Friday, 27 November 2026, to entry.png (1024x1024, PNG).

Pure Python standard library, deterministic: the same input always
produces the same bytes. No network, no files read, no time, no
randomness. Run with MAKEFUN_OUTPUT_DIR=<dir> python3 main.py.

Layout: masthead + dateline, lead story (the Gulf) with a refinery
scene, a two-column row (New Zealand, markets with a bar chart),
a second two-column row (Japan, Ukraine), an IN BRIEF box and a
footer naming the day.
"""

import os
import struct
import sys
import zlib

# ---------------------------------------------------------------- font
# Hand-built 5x7 bitmap glyphs, one row per string, '#' = ink, '.' = off.
# Every glyph is exactly 5 columns by 7 rows. Unknown characters fall
# back to '?'. Only printable ASCII is used anywhere in the copy.

FONT = {
    'A': (".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'B': ("####.", "#...#", "#...#", "####.", "#...#", "#...#", "####."),
    'C': (".####", "#....", "#....", "#....", "#....", "#....", ".####"),
    'D': ("####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."),
    'E': ("#####", "#....", "#....", "####.", "#....", "#....", "#####"),
    'F': ("#####", "#....", "#....", "####.", "#....", "#....", "#...."),
    'G': (".####", "#....", "#....", "#.###", "#...#", "#...#", ".###."),
    'H': ("#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"),
    'I': (".###.", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'J': ("..###", "...#.", "...#.", "...#.", "...#.", "#..#.", ".##.."),
    'K': ("#...#", "#..#.", "#.#..", "##...", "#.#..", "#..#.", "#...#"),
    'L': ("#....", "#....", "#....", "#....", "#....", "#....", "#####"),
    'M': ("#...#", "##.##", "#.#.#", "#.#.#", "#...#", "#...#", "#...#"),
    'N': ("#...#", "##..#", "##..#", "#.#.#", "#..##", "#..##", "#...#"),
    'O': (".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'P': ("####.", "#...#", "#...#", "####.", "#....", "#....", "#...."),
    'Q': (".###.", "#...#", "#...#", "#...#", "#.#.#", "#..#.", ".##.#"),
    'R': ("####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"),
    'S': (".####", "#....", "#....", ".###.", "....#", "....#", "####."),
    'T': ("#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."),
    'U': ("#...#", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."),
    'V': ("#...#", "#...#", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'W': ("#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"),
    'X': ("#...#", "#...#", ".#.#.", "..#..", ".#.#.", "#...#", "#...#"),
    'Y': ("#...#", "#...#", ".#.#.", "..#..", "..#..", "..#..", "..#.."),
    'Z': ("#####", "....#", "...#.", "..#..", ".#...", "#....", "#####"),
    '0': (".###.", "#...#", "#..##", "#.#.#", "##..#", "#...#", ".###."),
    '1': ("..#..", ".##..", "..#..", "..#..", "..#..", "..#..", ".###."),
    '2': (".###.", "#...#", "....#", "...#.", "..#..", ".#...", "#####"),
    '3': ("####.", "....#", "....#", ".###.", "....#", "....#", "####."),
    '4': ("...#.", "..##.", ".#.#.", "#..#.", "#####", "...#.", "...#."),
    '5': ("#####", "#....", "####.", "....#", "....#", "#...#", ".###."),
    '6': (".###.", "#....", "#....", "####.", "#...#", "#...#", ".###."),
    '7': ("#####", "....#", "...#.", "...#.", "..#..", "..#..", "..#.."),
    '8': (".###.", "#...#", "#...#", ".###.", "#...#", "#...#", ".###."),
    '9': (".###.", "#...#", "#...#", ".####", "....#", "....#", ".###."),
}

FONT.update({
    'a': (".....", ".....", ".####", "....#", ".####", "#...#", ".###."),
    'b': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "####."),
    'c': (".....", ".....", ".####", "#....", "#....", "#....", ".####"),
    'd': ("....#", "....#", ".####", "#...#", "#...#", "#...#", ".###."),
    'e': (".....", ".....", ".###.", "#...#", "#####", "#....", ".###."),
    'f': ("..##.", ".#..#", ".#...", "####.", ".#...", ".#...", ".#..."),
    'g': (".....", ".####", "#...#", "#...#", ".####", "....#", ".###."),
    'h': ("#....", "#....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'i': (".....", "..#..", ".....", ".##..", "..#..", "..#..", ".###."),
    'j': (".....", "...#.", ".....", "..##.", "...#.", "#..#.", ".##.."),
    'k': ("#....", "#....", "#..#.", "#.#..", "##...", "#.#..", "#..#."),
    'l': (".##..", "..#..", "..#..", "..#..", "..#..", "..#..", ".###."),
    'm': (".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"),
    'n': (".....", ".....", "####.", "#...#", "#...#", "#...#", "#...#"),
    'o': (".....", ".....", ".###.", "#...#", "#...#", "#...#", ".###."),
    'p': (".....", ".....", "####.", "#...#", "#...#", "####.", "#...."),
    'q': (".....", ".....", ".####", "#...#", "#...#", ".####", "....#"),
    'r': (".....", ".....", "#.##.", "##..#", "#....", "#....", "#...."),
    's': (".....", ".....", ".####", "#....", ".###.", "....#", "####."),
    't': (".#...", ".#...", "####.", ".#...", ".#...", ".#...", "..##."),
    'u': (".....", ".....", "#...#", "#...#", "#...#", "#...#", ".###."),
    'v': (".....", ".....", "#...#", "#...#", "#...#", ".#.#.", "..#.."),
    'w': (".....", ".....", "#...#", "#...#", "#.#.#", "#.#.#", ".#.#."),
    'x': (".....", ".....", "#...#", ".#.#.", "..#..", ".#.#.", "#...#"),
    'y': (".....", ".....", "#...#", "#...#", ".#.#.", "..#..", "..#.."),
    'z': (".....", ".....", "#####", "...#.", "..#..", ".#...", "#####"),
    ' ': (".....", ".....", ".....", ".....", ".....", ".....", "....."),
    '.': (".....", ".....", ".....", ".....", ".....", ".##..", ".##.."),
    ',': (".....", ".....", ".....", ".....", ".##..", ".##..", ".#..."),
    ':': (".....", ".##..", ".##..", ".....", ".##..", ".##..", "....."),
    ';': (".....", ".##..", ".##..", ".....", ".##..", ".##..", ".#..."),
    '!': ("..#..", "..#..", "..#..", "..#..", "..#..", ".....", "..#.."),
    '?': (".###.", "#...#", "....#", "...#.", "..#..", ".....", "..#.."),
    "'": ("..#..", "..#..", ".#...", ".....", ".....", ".....", "....."),
    '"': (".#.#.", ".#.#.", ".#.#.", ".....", ".....", ".....", "....."),
    '-': (".....", ".....", ".....", ".###.", ".....", ".....", "....."),
    '/': ("....#", "....#", "...#.", "..#..", ".#...", "#....", "#...."),
    '(': ("...#.", "..#..", ".#...", ".#...", ".#...", "..#..", "...#."),
    ')': (".#...", "..#..", "...#.", "...#.", "...#.", "..#..", ".#..."),
    '%': ("##..#", "##..#", "...#.", "..#..", ".#...", "#..##", "#..##"),
    '$': ("..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."),
    '&': (".##..", "#..#.", "#..#.", ".#...", "#.#.#", "#..#.", ".##.#"),
    '+': (".....", "..#..", "..#..", ".###.", "..#..", "..#..", "....."),
    '=': (".....", ".....", ".###.", ".....", ".###.", ".....", "....."),
    '*': (".....", ".#.#.", ".###.", "#####", ".###.", ".#.#.", "....."),
    '#': (".#.#.", ".#.#.", "#####", ".#.#.", "#####", ".#.#.", ".#.#."),
    '@': (".###.", "#...#", "#.###", "#.#.#", "#.##.", "#....", ".###."),
    '_': (".....", ".....", ".....", ".....", ".....", ".....", "#####"),
    '[': (".###.", ".#...", ".#...", ".#...", ".#...", ".#...", ".###."),
    ']': (".###.", "...#.", "...#.", "...#.", "...#.", "...#.", ".###."),
})

# ---------------------------------------------------------------- canvas
W, H = 1024, 1024

PAPER = (246, 241, 227)
INK = (25, 25, 25)
GREEN = (20, 83, 45)
RED = (155, 27, 27)
GOLD = (176, 132, 30)
NIGHT = (23, 37, 56)
STEEL = (122, 132, 142)
FLAME = (255, 122, 20)
EMBER = (255, 196, 40)
SEA = (30, 90, 140)
MUTED = (90, 84, 70)


class Canvas:
    """A plain RGB pixel buffer with primitive drawing helpers."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = color

    def rect(self, x, y, w, h, color):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, color)

    def hline(self, x, y, w, color):
        self.rect(x, y, w, 1, color)

    def vline(self, x, y, h, color):
        self.rect(x, y, 1, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                return
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color):
        # Filled disc via horizontal spans.
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) * (yy - cy)) ** 0.5)
            self.rect(cx - half, yy, 2 * half + 1, 1, color)

    def triangle(self, x0, y0, x1, y1, x2, y2, color):
        # Filled triangle by scanlines between the three edges.
        pts = sorted(((x0, y0), (x1, y1), (x2, y2)), key=lambda p: p[1])
        (ax, ay), (bx, by), (cx, cy) = pts

        def edge_x(y, p, q):
            if q[1] == p[1]:
                return p[0]
            return p[0] + (q[0] - p[0]) * (y - p[1]) / (q[1] - p[1])

        for y in range(ay, cy + 1):
            if y < by:
                xa = edge_x(y, (ax, ay), (bx, by))
            else:
                xa = edge_x(y, (bx, by), (cx, cy))
            xb = edge_x(y, (ax, ay), (cx, cy))
            lo, hi = (xa, xb) if xa <= xb else (xb, xa)
            self.rect(int(lo), y, int(hi) - int(lo) + 1, 1, color)


def png_bytes(canvas):
    """Encode the canvas as a PNG (8-bit RGB, no ancillary chunks)."""
    raw = bytearray()
    stride = canvas.w * 3
    for y in range(canvas.h):
        raw.append(0)
        raw += canvas.px[y * stride:(y + 1) * stride]
    data = zlib.compress(bytes(raw), 9)

    def chunk(kind, payload):
        out = struct.pack(">I", len(payload)) + kind + payload
        out += struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", canvas.w, canvas.h, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", data)
        + chunk(b"IEND", b"")
    )


# ------------------------------------------------------------------- text

def glyph(ch):
    return FONT.get(ch, FONT['?'])


def text_width(text, scale):
    return len(text) * 6 * scale


def draw_text(cv, x, y, text, scale, color):
    """Draw text at scale; returns the width in pixels."""
    cx = x
    for ch in text:
        rows = glyph(ch)
        for ry, row in enumerate(rows):
            for rx, bit in enumerate(row):
                if bit == '#':
                    cv.rect(cx + rx * scale, y + ry * scale, scale, scale, color)
        cx += 6 * scale
    return cx - x


def draw_text_centered(cv, cx, y, text, scale, color):
    w = text_width(text, scale)
    draw_text(cv, cx - w // 2, y, text, scale, color)
    return w


def wrap(text, max_chars):
    """Greedy word wrap to at most max_chars per line."""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        cur = ""
        for word in words:
            trial = word if not cur else cur + " " + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                cur = word
        if cur:
            lines.append(cur)
    return lines


def draw_para(cv, x, y, text, scale, color, max_chars, leading):
    """Draw a wrapped paragraph; returns the y just below the last line."""
    line_h = 7 * scale + leading
    for line in wrap(text, max_chars):
        draw_text(cv, x, y, line, scale, color)
        y += line_h
    return y


def kicker(cv, x, y, text, color):
    draw_text(cv, x, y, text, 2, color)
    return y + 7 * 2 + 4


# ------------------------------------------------------------------ scenes

def compass_rose(cv, cx, cy, r, color, accent):
    """Four-point compass star inside a ring."""
    cv.circle(cx, cy, r, color)
    cv.circle(cx, cy, r - 3, PAPER)
    cv.triangle(cx, cy - r + 4, cx + 4, cy, cx - 4, cy, color)      # N
    cv.triangle(cx, cy + r - 4, cx + 4, cy, cx - 4, cy, color)      # S
    cv.triangle(cx + r - 4, cy, cx, cy - 4, cx, cy + 4, color)      # E
    cv.triangle(cx - r + 4, cy, cx, cy - 4, cx, cy + 4, color)      # W
    cv.circle(cx, cy, 3, accent)


def refinery_scene(cv, x, y, w, h):
    """Night refinery under attack: towers, flame, smoke, sea."""
    cv.rect(x, y, w, h, NIGHT)
    # Stars.
    for sx, sy in ((18, 14), (52, 30), (96, 10), (150, 26), (210, 12),
                   (260, 30), (310, 16), (340, 34), (120, 40), (230, 44)):
        if sx < w - 4:
            cv.set(x + sx, y + sy, (220, 220, 200))
    ground = y + h - 46
    # Refinery towers and tanks.
    cv.rect(x + 24, ground - 96, 26, 96, STEEL)
    cv.rect(x + 58, ground - 70, 22, 70, (96, 106, 116))
    cv.rect(x + 88, ground - 118, 20, 118, STEEL)
    cv.rect(x + 116, ground - 52, 44, 52, (96, 106, 116))
    cv.rect(x + 168, ground - 84, 24, 84, STEEL)
    cv.rect(x + 200, ground - 58, 52, 58, (96, 106, 116))
    cv.rect(x + 260, ground - 78, 22, 78, STEEL)
    cv.rect(x + 290, ground - 48, 48, 48, (96, 106, 116))
    # Lit windows.
    for wx, wy in ((30, ground - 88), (30, ground - 66), (64, ground - 62),
                   (94, ground - 108), (94, ground - 86), (174, ground - 74),
                   (206, ground - 50), (266, ground - 68), (296, ground - 40)):
        cv.rect(x + wx, wy, 5, 5, EMBER)
    # Chimney with flame and smoke.
    cv.rect(x + 330, ground - 128, 12, 128, (70, 78, 88))
    cv.triangle(x + 324, ground - 128, x + 348, ground - 128,
                x + 336, ground - 168, FLAME)
    cv.triangle(x + 330, ground - 128, x + 342, ground - 128,
                x + 336, ground - 152, EMBER)
    cv.circle(x + 348, ground - 172, 9, (150, 150, 148))
    cv.circle(x + 362, ground - 186, 12, (150, 150, 148))
    cv.circle(x + 380, ground - 198, 10, (150, 150, 148))
    # Ground and sea.
    cv.rect(x, ground, w, 10, (52, 58, 66))
    cv.rect(x, ground + 10, w, h - (ground - y) - 10, SEA)
    for wy in (ground + 18, ground + 26, ground + 34):
        for wx in range(12, w - 20, 34):
            cv.hline(x + wx, wy, 18, (120, 180, 220))
    # Small tanker on the sea.
    cv.rect(x + 40, ground + 14, 74, 10, (30, 30, 30))
    cv.rect(x + 52, ground + 4, 12, 10, (30, 30, 30))
    cv.rect(x + 88, ground + 6, 8, 8, (30, 30, 30))


def bar_chart(cv, x, y, w, h, values, color, accent):
    """Simple rising bar chart with a baseline."""
    cv.rect(x, y, w, h, (238, 232, 214))
    base = y + h - 14
    n = len(values)
    bw = (w - 16) // n
    top = max(values)
    for i, v in enumerate(values):
        bh = max(4, int((h - 26) * v / top))
        bx = x + 8 + i * bw
        c = accent if i == n - 1 else color
        cv.rect(bx + 2, base - bh, bw - 4, bh, c)
    cv.hline(x + 4, base, w - 8, INK)


def warning_triangle(cv, cx, cy, s, color):
    cv.triangle(cx, cy - s, cx - s, cy + s, cx + s, cy + s, color)
    cv.rect(cx - 2, cy - s + 12, 4, s - 4, INK)
    cv.rect(cx - 2, cy + s - 8, 4, 4, INK)


def ballot_box(cv, x, y, w, h, color):
    cv.rect(x + 8, y + 26, w - 16, h - 30, color)
    cv.rect(x + 4, y + 18, w - 8, 10, color)
    cv.rect(x + w // 2 - 14, y + 21, 28, 4, PAPER)
    cv.rect(x + w // 2 - 10, y + 2, 20, 18, PAPER)
    cv.rect(x + w // 2 - 10, y + 2, 20, 2, INK)
    cv.rect(x + w // 2 - 10, y + 2, 2, 18, INK)
    cv.rect(x + w // 2 + 8, y + 2, 2, 18, INK)
    # Check mark on the box.
    cv.line(x + 18, y + h - 22, x + 30, y + h - 10, PAPER)
    cv.line(x + 30, y + h - 10, x + 52, y + h - 34, PAPER)


def sun_disc(cv, cx, cy, r, color):
    cv.circle(cx, cy, r, color)
    rays = ((1, 0), (0.7071, 0.7071), (0, 1), (-0.7071, 0.7071),
            (-1, 0), (-0.7071, -0.7071), (0, -1), (0.7071, -0.7071))
    for dx, dy in rays:
        cv.set(cx + int((r + 8) * dx), cy + int((r + 8) * dy), color)


# ------------------------------------------------------------------ layout

LEAD_BODY = (
    "A projectile struck Aramco's Jazan refinery, killing a Nepalese "
    "worker and halting some operations. Drones blamed on Iran hit a "
    "Kuwaiti air-defence site, killing two Italian technicians. "
    "Brent held near $96."
)
NZ_BODY = (
    "The final count gave Luxon's coalition 65 of 130 seats, one short "
    "of a majority. The centrist Opportunity Party, with seven seats, "
    "now decides who governs."
)
MARKETS_BODY = (
    "Asian shares steadied as November ended. The Nikkei rose 0.7% and "
    "Seoul's Kospi 2%. The dollar headed for a third monthly gain; "
    "Brent held near $96."
)
JAPAN_BODY = (
    "Japan is considering a 56.3 trillion yen defence plan for fiscal "
    "2027-31, Asahi reports - well below the military's 70-80 "
    "trillion yen ask."
)
UKRAINE_BODY = (
    "Zelenskyy said Russia is preparing a new mass strike in the coming "
    "days, urging Ukrainians to heed air-raid alerts. Energy sites are "
    "the likely targets."
)
BRIEFS = (
    "RUSSIA: Ukrainian drones set the Slavyansk refinery ablaze in Krasnodar.",
    "U.S.: Thanksgiving nor'easter delays 2,100 flights; Macy's parade put off.",
    "SOUTH KOREA: Bank of Korea lifts its rate to 3.25%; growth outlook raised.",
    "AFRICA: Guinea-Bissau's junta puts elections off to November 2028.",
)


def story_column(cv, x, y, kick, heads, body, max_chars, icon):
    """One two-column story: kicker, headline lines, body, icon panel."""
    yy = kicker(cv, x, y, kick, RED)
    for head in heads:
        draw_text(cv, x, yy, head, 3, INK)
        yy += 7 * 3 + 3
    yy += 4
    draw_para(cv, x, yy, body, 2, INK, max_chars, 3)
    icon(cv, x + 324, y + 20, 148, 120)


def compose():
    cv = Canvas(W, H, PAPER)

    # Masthead: compass rose + name, centred as one group.
    mast = "THE DAILY COMPASS"
    total = 52 + 16 + text_width(mast, 8)
    x0 = (W - total) // 2
    compass_rose(cv, x0 + 26, 30 + 28, 26, GREEN, RED)
    draw_text(cv, x0 + 68, 30, mast, 8, GREEN)
    cv.rect(24, 96, W - 48, 3, GREEN)

    # Dateline.
    draw_text(cv, 24, 106, "VOL. I - No. 27", 2, INK)
    draw_text_centered(cv, W // 2, 106, "FRIDAY, 27 NOVEMBER 2026", 2, INK)
    right = "ONE PAGE - THE WORLD"
    draw_text(cv, W - 24 - text_width(right, 2), 106, right, 2, INK)
    cv.rect(24, 128, W - 48, 3, GREEN)

    # Lead story: the Gulf.
    yy = kicker(cv, 24, 140, "THE GULF", RED)
    draw_text(cv, 24, yy, "GULF IN FLAMES", 4, INK)
    draw_text(cv, 24, yy + 34, "Jazan refinery hit; two killed in Kuwait", 2, INK)
    draw_para(cv, 24, yy + 58, LEAD_BODY, 2, INK, 46, 4)
    draw_text(cv, 24, yy + 58 + 5 * 18 + 16,
              "Tehran denies any role in the Kuwait attack.", 2, INK)
    refinery_scene(cv, 600, 140, 400, 256)
    draw_text(cv, 600, 402, "The Jazan refinery after Thursday's strike.", 1, MUTED)
    cv.rect(24, 414, W - 48, 2, INK)

    # Row two: New Zealand | Markets.
    story_column(cv, 24, 426, "NEW ZEALAND",
                 ["HUNG PARLIAMENT", "IN WELLINGTON"], NZ_BODY, 26,
                 lambda c, x, y, w, h: ballot_box(c, x, y, w, h, GREEN))
    story_column(cv, 528, 426, "MARKETS",
                 ["SHARES STEADY", "AFTER A BRUISING", "MONTH"],
                 MARKETS_BODY, 26,
                 lambda c, x, y, w, h: bar_chart(c, x, y, w, h,
                                                  [3, 2, 2, 4, 6, 5],
                                                  GREEN, GOLD))
    draw_text(cv, 852, 572, "NIKKEI +0.7%", 1, MUTED)
    cv.vline(512, 426, 208, INK)
    cv.rect(24, 644, W - 48, 2, INK)

    # Row three: Japan | Ukraine.
    story_column(cv, 24, 656, "JAPAN",
                 ["TOKYO WEIGHS A", "BIG DEFENCE RISE"], JAPAN_BODY, 26,
                 lambda c, x, y, w, h: sun_disc(c, x + w // 2, y + 52, 30, RED))
    draw_text_centered(cv, 422, 772, "56.3T YEN", 2, INK)
    story_column(cv, 528, 656, "UKRAINE",
                 ["KYIV WARNS OF", "A NEW MASS STRIKE"], UKRAINE_BODY, 26,
                 lambda c, x, y, w, h: warning_triangle(c, x + w // 2,
                                                        y + 52, 34, EMBER))
    cv.vline(512, 656, 208, INK)
    cv.rect(24, 874, W - 48, 2, INK)

    # IN BRIEF box.
    cv.rect(24, 886, W - 48, 98, PAPER)
    for xx in (24, 25, W - 25, W - 26):
        cv.vline(xx, 886, 98, GREEN)
    for yy2 in (886, 887, 983, 984):
        cv.hline(24, yy2, W - 48, GREEN)
    draw_text(cv, 40, 896, "IN BRIEF", 2, RED)
    yy = 914
    for brief in BRIEFS:
        cv.rect(40, yy + 3, 8, 8, GREEN)
        draw_text(cv, 56, yy, brief, 2, INK)
        yy += 17

    # Footer.
    draw_text_centered(
        cv, W // 2, 996,
        "The Daily Compass - Friday, 27 November 2026 - "
        "Entry for make.fun news-image-20261127",
        1, MUTED)
    return cv


def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    data = png_bytes(compose())
    path = os.path.join(outdir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    print("wrote %s (%d bytes)" % (path, len(data)))


if __name__ == "__main__":
    main()
