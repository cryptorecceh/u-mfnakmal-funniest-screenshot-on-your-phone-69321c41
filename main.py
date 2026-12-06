#!/usr/bin/env python3
"""Funniest Screenshot On Your Phone.

A program that draws one phone screenshot and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output).

The picture is a WhatsApp-style family group chat, drawn from scratch in
pure Python stdlib: a single-stroke vector font, vector shapes for the
phone chrome (status bar, header, bubbles, input bar) and a PNG encoder
built on zlib/struct. No network, no clock, no randomness, no third-party
code: every run writes byte-identical output.

Run it:
    MAKEFUN_OUTPUT_DIR=/output python3 main.py
Check it:
    python3 main.py --check
"""

import os
import struct
import sys
import zlib

W = 768
H = 1024

# ---------------------------------------------------------------------------
# Single-stroke vector font. Each glyph is a list of strokes on a 10 x 14
# grid (x 0..10, y 0..14); cap top y=1, baseline y=12, x-height top y=5,
# descenders reach y=14. A stroke is a polyline; a one-point stroke is a dot.
# The renderer scales the grid (scale 4 = 2 px per unit) and draws each
# stroke as a thick line, so letters stay smooth instead of blocky.
# ---------------------------------------------------------------------------
STROKES = {
    'A': [[(1, 12), (5, 1), (9, 12)], [(3, 8), (7, 8)]],
    'B': [[(1, 12), (1, 1), (7, 1), (9, 3), (9, 5), (7, 6), (1, 6)],
          [(7, 6), (9, 8), (9, 10), (7, 12), (1, 12)]],
    'C': [[(9, 3), (7, 1), (3, 1), (1, 3), (1, 10), (3, 12), (7, 12), (9, 10)]],
    'D': [[(1, 12), (1, 1), (7, 1), (9, 3), (9, 10), (7, 12), (1, 12)]],
    'E': [[(9, 1), (1, 1), (1, 12), (9, 12)], [(1, 7), (6, 7)]],
    'F': [[(9, 1), (1, 1), (1, 12)], [(1, 7), (6, 7)]],
    'G': [[(9, 3), (7, 1), (3, 1), (1, 3), (1, 10), (3, 12), (7, 12),
           (9, 10), (9, 6), (6, 6)]],
    'H': [[(1, 1), (1, 12)], [(9, 1), (9, 12)], [(1, 7), (9, 7)]],
    'I': [[(5, 1), (5, 12)], [(2, 1), (8, 1)], [(2, 12), (8, 12)]],
    'J': [[(8, 1), (8, 10), (6, 12), (3, 12), (1, 10)]],
    'K': [[(1, 1), (1, 12)], [(9, 1), (1, 7)], [(3, 5), (9, 12)]],
    'L': [[(1, 1), (1, 12), (9, 12)]],
    'M': [[(1, 12), (1, 1), (5, 8), (9, 1), (9, 12)]],
    'N': [[(1, 12), (1, 1), (9, 12), (9, 1)]],
    'O': [[(3, 1), (7, 1), (9, 3), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 3), (3, 1)]],
    'P': [[(1, 12), (1, 1), (7, 1), (9, 3), (9, 6), (7, 7), (1, 7)]],
    'Q': [[(3, 1), (7, 1), (9, 3), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 3), (3, 1)], [(6, 9), (9, 12)]],
    'R': [[(1, 12), (1, 1), (7, 1), (9, 3), (9, 6), (7, 7), (1, 7)],
          [(5, 7), (9, 12)]],
    'S': [[(9, 3), (7, 1), (4, 1), (2, 3), (2, 5), (4, 7), (7, 7), (9, 9),
           (9, 11), (7, 12), (4, 12), (2, 11)]],
    'T': [[(1, 1), (9, 1)], [(5, 1), (5, 12)]],
    'U': [[(1, 1), (1, 10), (3, 12), (7, 12), (9, 10), (9, 1)]],
    'V': [[(1, 1), (5, 12), (9, 1)]],
    'W': [[(1, 1), (3, 12), (5, 5), (7, 12), (9, 1)]],
    'X': [[(1, 1), (9, 12)], [(9, 1), (1, 12)]],
    'Y': [[(1, 1), (5, 7), (9, 1)], [(5, 7), (5, 12)]],
    'Z': [[(1, 1), (9, 1), (1, 12), (9, 12)]],
    'a': [[(3, 5), (7, 5), (9, 7), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 7), (3, 5)], [(9, 5), (9, 12)]],
    'b': [[(1, 1), (1, 12)], [(1, 6), (5, 5), (8, 6), (8, 10), (6, 12), (1, 12)]],
    'c': [[(8, 6), (6, 5), (3, 5), (1, 7), (1, 10), (3, 12), (6, 12), (8, 11)]],
    'd': [[(9, 1), (9, 12)], [(9, 5), (5, 5), (2, 6), (2, 10), (4, 12), (9, 12)]],
    'e': [[(8, 6), (6, 5), (3, 5), (1, 7), (1, 9), (3, 12), (6, 12), (8, 10)],
          [(1, 8), (8, 8)]],
    'f': [[(8, 3), (6, 1), (4, 2), (4, 12)], [(2, 6), (7, 6)]],
    'g': [[(3, 5), (7, 5), (9, 7), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 7), (3, 5)], [(9, 5), (9, 13), (7, 14), (4, 14)]],
    'h': [[(1, 1), (1, 12)], [(1, 6), (4, 5), (7, 5), (8, 7), (8, 12)]],
    'i': [[(5, 5), (5, 12)], [(5, 2)]],
    'j': [[(7, 5), (7, 12), (5, 14), (3, 14)], [(7, 2)]],
    'k': [[(1, 1), (1, 12)], [(8, 5), (1, 9)], [(3, 7), (8, 12)]],
    'l': [[(5, 1), (5, 12)], [(3, 12), (7, 12)]],
    'm': [[(1, 12), (1, 6), (3, 5), (5, 6), (5, 12)],
          [(5, 6), (7, 5), (9, 6), (9, 12)]],
    'n': [[(1, 12), (1, 6), (3, 5), (6, 5), (8, 7), (8, 12)]],
    'o': [[(3, 5), (7, 5), (9, 7), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 7), (3, 5)]],
    'p': [[(1, 5), (1, 14)], [(1, 6), (5, 5), (8, 6), (8, 10), (6, 12), (1, 12)]],
    'q': [[(9, 5), (9, 14)], [(9, 6), (5, 5), (2, 6), (2, 10), (4, 12), (9, 12)]],
    'r': [[(1, 12), (1, 5)], [(1, 6), (4, 5), (6, 6), (7, 8)]],
    's': [[(8, 6), (6, 5), (4, 5), (2, 6), (2, 8), (4, 9), (6, 9), (8, 10),
           (8, 11), (6, 12), (4, 12), (2, 11)]],
    't': [[(5, 1), (5, 12)], [(2, 6), (8, 6)], [(5, 12), (8, 11)]],
    'u': [[(1, 5), (1, 10), (3, 12), (6, 12), (8, 10), (8, 5)]],
    'v': [[(1, 5), (5, 12), (9, 5)]],
    'w': [[(1, 5), (3, 12), (5, 7), (7, 12), (9, 5)]],
    'x': [[(1, 5), (9, 12)], [(9, 5), (1, 12)]],
    'y': [[(1, 5), (5, 12), (9, 5)], [(5, 12), (5, 14), (3, 14)]],
    'z': [[(1, 5), (9, 5), (1, 12), (9, 12)]],
    '0': [[(3, 1), (7, 1), (9, 3), (9, 10), (7, 12), (3, 12), (1, 10),
           (1, 3), (3, 1)]],
    '1': [[(6, 1), (6, 12)], [(4, 3), (6, 1)], [(3, 12), (8, 12)]],
    '2': [[(2, 3), (3, 1), (7, 1), (9, 3), (9, 6), (6, 9), (2, 12), (9, 12)]],
    '3': [[(2, 1), (7, 1), (9, 3), (9, 5), (7, 6), (3, 6)],
          [(7, 6), (9, 8), (9, 10), (7, 12), (2, 12)]],
    '4': [[(7, 1), (7, 12)], [(1, 8), (8, 8)], [(7, 1), (1, 8)]],
    '5': [[(9, 1), (1, 1), (1, 6), (7, 6), (9, 8), (9, 11), (7, 12), (1, 12)]],
    '6': [[(8, 2), (5, 1), (2, 4), (1, 8), (1, 10), (3, 12), (7, 12),
           (9, 10), (9, 7), (7, 5), (4, 5)]],
    '7': [[(1, 1), (9, 1), (5, 12)]],
    '8': [[(3, 1), (7, 1), (9, 3), (9, 5), (7, 7), (3, 7), (1, 5), (1, 3), (3, 1)],
          [(3, 7), (7, 7), (9, 9), (9, 11), (7, 12), (3, 12), (1, 10),
           (1, 8), (3, 7)]],
    '9': [[(3, 1), (7, 1), (9, 3), (9, 6), (7, 8), (3, 8), (1, 6), (1, 3), (3, 1)],
          [(9, 6), (9, 12)]],
    ' ': [],
    '.': [[(5, 12)]],
    ',': [[(5, 12)], [(5, 12), (4, 14)]],
    '!': [[(5, 1), (5, 9)], [(5, 12)]],
    '?': [[(2, 4), (3, 1), (7, 1), (9, 3), (9, 5), (7, 7), (5, 7), (5, 9)],
          [(5, 12)]],
    "'": [[(5, 1), (4, 4)]],
    '"': [[(3, 1), (2, 4)], [(7, 1), (6, 4)]],
    '-': [[(1, 8), (9, 8)]],
    '(': [[(6, 1), (3, 4), (3, 9), (6, 12)]],
    ')': [[(4, 1), (7, 4), (7, 9), (4, 12)]],
    ':': [[(5, 5)], [(5, 11)]],
    ';': [[(5, 5)], [(5, 11)], [(5, 11), (4, 13)]],
    '/': [[(8, 1), (2, 12)]],
    '%': [[(3, 2), (5, 2), (5, 4), (3, 4), (3, 2)],
          [(7, 9), (9, 9), (9, 11), (7, 11), (7, 9)], [(8, 1), (2, 12)]],
    '&': [[(8, 3), (6, 1), (3, 1), (1, 3), (1, 5), (3, 7), (8, 7), (9, 9),
           (9, 11), (7, 12), (3, 12)]],
    '+': [[(5, 3), (5, 11)], [(1, 7), (9, 7)]],
    '=': [[(1, 5), (9, 5)], [(1, 9), (9, 9)]],
    '$': [[(5, 1), (5, 12)],
          [(8, 3), (6, 1), (3, 1), (1, 3), (1, 5), (3, 7), (7, 7), (9, 9),
           (9, 11), (7, 12), (4, 12), (2, 11)]],
    '@': [[(8, 3), (6, 1), (3, 1), (1, 4), (1, 9), (3, 12), (7, 12),
           (9, 10), (9, 5), (7, 4), (5, 5), (5, 8), (8, 8)]],
    '#': [[(3, 1), (3, 12)], [(7, 1), (7, 12)], [(1, 4), (9, 4)], [(1, 8), (9, 8)]],
    '*': [[(5, 1), (5, 11)], [(1, 4), (9, 10)], [(9, 4), (1, 10)]],
    '_': [[(1, 12), (9, 12)]],
    '[': [[(8, 1), (2, 1), (2, 12), (8, 12)]],
    ']': [[(2, 1), (8, 1), (8, 12), (2, 12)]],
    '<': [[(8, 1), (2, 7), (8, 12)]],
    '>': [[(2, 1), (8, 7), (2, 12)]],
    '~': [[(1, 7), (3, 5), (5, 7), (7, 9), (9, 7)]],
    '^': [[(1, 7), (5, 1), (9, 7)]],
    '|': [[(5, 1), (5, 12)]],
}

# WhatsApp-ish palette.
GREEN = (7, 94, 84)        # header / status bar
GREEN_DARK = (6, 72, 65)
CHAT_BG = (236, 229, 221)  # chat wallpaper
BUB_LEFT = (255, 255, 255)
BUB_RIGHT = (220, 248, 198)
INK = (18, 20, 20)
MUTE = (110, 116, 118)
NAME_RED = (211, 47, 47)   # group sender colour for Grandma
NAME_BLUE = (25, 118, 210)  # group sender colour for Mom
PILL = (122, 126, 128)     # date pill
TICK = (83, 189, 235)      # blue read ticks
MIC = (0, 168, 132)
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (220, 60, 50)        # low battery


class Canvas:
    """A plain RGB canvas with a few filled-shape helpers."""

    def __init__(self, w, h, colour):
        self.w = w
        self.h = h
        self.px = bytearray(colour * (w * h))

    def set(self, x, y, colour):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(colour)

    def rect(self, x, y, w, h, colour):
        x0 = max(0, x)
        y0 = max(0, y)
        x1 = min(self.w, x + w)
        y1 = min(self.h, y + h)
        if x1 <= x0 or y1 <= y0:
            return
        row = bytes(colour) * (x1 - x0)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def line(self, x0, y0, x1, y1, colour, thick=1):
        """Bresenham line, square brush of `thick` pixels."""
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        half = thick // 2
        while True:
            for a in range(-half, half + 1):
                for b in range(-half, half + 1):
                    self.set(x0 + a, y0 + b, colour)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def disc(self, cx, cy, r, colour):
        for yy in range(cy - r, cy + r + 1):
            half = int((r * r - (yy - cy) ** 2) ** 0.5) if abs(yy - cy) <= r else -1
            if half < 0:
                continue
            self.rect(cx - half, yy, half * 2 + 1, 1, colour)

    def ring(self, cx, cy, r, colour, thick=2):
        for yy in range(cy - r - thick, cy + r + thick + 1):
            for xx in range(cx - r - thick, cx + r + thick + 1):
                d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5
                if abs(d - r) <= thick / 2.0:
                    self.set(xx, yy, colour)

    def arc(self, cx, cy, r, a0, a1, colour, thick=3):
        """Arc segment, angles in degrees, 0 = east, going clockwise."""
        import math
        steps = max(8, int(r * 1.2))
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            x = int(round(cx + r * math.cos(a)))
            y = int(round(cy + r * math.sin(a)))
            self.disc(x, y, thick // 2, colour)

    def rounded(self, x, y, w, h, r, colour):
        """Filled rounded rectangle."""
        self.rect(x + r, y, w - 2 * r, h, colour)
        self.rect(x, y + r, w, h - 2 * r, colour)
        for cx, cy in ((x + r, y + r), (x + w - r - 1, y + r),
                       (x + r, y + h - r - 1), (x + w - r - 1, y + h - r - 1)):
            self.disc(cx, cy, r, colour)

    def triangle(self, pts, colour):
        """Filled triangle, scanline fill."""
        (x0, y0), (x1, y1), (x2, y2) = pts
        ymin = max(0, min(y0, y1, y2))
        ymax = min(self.h - 1, max(y0, y1, y2))
        for yy in range(ymin, ymax + 1):
            xs = []
            for (ax, ay), (bx, by) in (((x0, y0), (x1, y1)),
                                       ((x1, y1), (x2, y2)),
                                       ((x2, y2), (x0, y0))):
                if ay == by:
                    continue
                if min(ay, by) <= yy < max(ay, by) or (yy == max(ay, by) and ay != by):
                    t = (yy - ay) / (by - ay)
                    xs.append(ax + t * (bx - ax))
            if len(xs) >= 2:
                xa, xb = int(min(xs)), int(max(xs))
                self.rect(xa, yy, xb - xa + 1, 1, colour)


def glyph_bounds(ch):
    """(min_x, max_x) of a glyph's strokes, or None if it draws nothing."""
    strokes = STROKES.get(ch)
    if not strokes:
        return None
    xs = [px for stroke in strokes if stroke for (px, py) in stroke]
    if not xs:
        return None
    return (min(xs), max(xs))


def glyph_advance(ch):
    """Advance of one character, in grid units.

    Proportional: a glyph advances its own drawn width plus a 3-unit
    gap, so narrow glyphs (i, ., space) stop leaving the wide gaps a
    fixed advance gave them. Glyphs are drawn shifted so their first
    stroke starts at x=1, keeping the gap uniform.
    """
    if ch == ' ':
        return 5
    b = glyph_bounds(ch)
    if b is None:
        return 12
    return (b[1] - b[0]) + 3


def text_width(text, scale):
    """Advance of `text` at `scale` (scale 4 = 2 px per grid unit)."""
    unit = scale / 2.0
    total = sum(int(round(glyph_advance(ch) * unit)) for ch in text)
    return total - int(round(2 * unit))


def draw_text(cv, x, y, text, scale, colour):
    """Draw text with the stroke font; returns x just past the last glyph."""
    unit = scale / 2.0
    thick = max(2, int(round(unit * 1.5)))
    cx = x
    for ch in text:
        strokes = STROKES.get(ch)
        if strokes is None:
            cx += int(round(glyph_advance(ch) * unit))
            continue
        b = glyph_bounds(ch)
        shift = 1 - b[0] if b else 0
        for stroke in strokes:
            if len(stroke) == 1:
                px, py = stroke[0]
                cv.disc(int(round(cx + (px + shift) * unit)), int(round(y + py * unit)),
                        max(1, thick // 2), colour)
            else:
                for (ax, ay), (bx, by) in zip(stroke, stroke[1:]):
                    cv.line(int(round(cx + (ax + shift) * unit)), int(round(y + ay * unit)),
                            int(round(cx + (bx + shift) * unit)), int(round(y + by * unit)),
                            colour, thick)
        cx += int(round(glyph_advance(ch) * unit))
    return cx


def wrap(text, max_chars):
    """Greedy word wrap; returns a list of lines, each <= max_chars."""
    lines = []
    for chunk in text.split('\n'):
        words = chunk.split(' ')
        cur = ''
        for word in words:
            trial = word if not cur else cur + ' ' + word
            if len(trial) <= max_chars:
                cur = trial
            else:
                if cur:
                    lines.append(cur)
                while len(word) > max_chars:
                    lines.append(word[:max_chars])
                    word = word[max_chars:]
                cur = word
        if cur or not lines:
            lines.append(cur)
    return lines


def png_bytes(cv):
    """Encode the canvas as a PNG (truecolour, filter 0 per row)."""
    raw = bytearray()
    for yy in range(cv.h):
        raw.append(0)
        raw += cv.px[yy * cv.w * 3:(yy + 1) * cv.w * 3]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        out = struct.pack('>I', len(data)) + kind + data
        return out + struct.pack('>I', zlib.crc32(kind + data) & 0xFFFFFFFF)

    ihdr = struct.pack('>IIBBBBB', cv.w, cv.h, 8, 2, 0, 0, 0)
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
            + chunk(b'IDAT', comp) + chunk(b'IEND', b''))


# ---------------------------------------------------------------------------
# The joke. A family group chat at 2:41 AM. Grandma opens with the roast
# itself, asks everyone to pass it to Mom — while Mom is reading every
# word — and the last two lines reframe the whole thing: she knew all
# along, and she meant it.
# (side, sender-or-None, text, time)
# ---------------------------------------------------------------------------
CHAT = [
    ('left', 'Grandma', 'the chicken was dry', '2:41 AM'),
    ('right', None, 'Grandma, hello to you too', '2:41 AM'),
    ('left', 'Grandma', 'tell your mother', '2:42 AM'),
    ('right', None, 'Mom is IN this chat', '2:43 AM'),
    ('left', 'Grandma', 'I know', '2:43 AM'),
    ('left', 'Mom', 'MOM.', '2:44 AM'),
    ('left', 'Grandma', 'the rice was dry too', '2:44 AM'),
]

NAME_COLOURS = {'Grandma': (211, 47, 47), 'Mom': (25, 118, 210)}

TITLE = 'Family'
SUBTITLE = 'Grandma, Mom, Dad, you'
CLOCK = '2:44 AM'
BATTERY = 3  # percent, drawn red: the phone is about to die too


def draw_status_bar(cv):
    cv.rect(0, 0, W, 46, GREEN)
    draw_text(cv, 28, 9, CLOCK, 3, WHITE)
    # signal bars
    bx = W - 210
    for i, bh in enumerate((8, 13, 18, 23)):
        cv.rect(bx + i * 11, 34 - bh, 7, bh, WHITE)
    # wifi: dot plus three arcs fanning upward
    wx = W - 152
    cv.arc(wx, 40, 22, 215, 325, WHITE, 3)
    cv.arc(wx, 40, 15, 215, 325, WHITE, 3)
    cv.arc(wx, 40, 8, 215, 325, WHITE, 3)
    cv.disc(wx, 40, 3, WHITE)
    # battery: outline, red sliver, nub, percent text
    draw_text(cv, W - 118, 9, '3%', 3, (255, 120, 110))
    cv.rect(W - 66, 12, 44, 22, WHITE)
    cv.rect(W - 64, 14, 40, 18, GREEN)
    cv.rect(W - 63, 15, 2, 16, RED)
    cv.rect(W - 21, 18, 5, 10, WHITE)


def draw_header(cv):
    cv.rect(0, 46, W, 104, GREEN)
    # back arrow
    cv.line(34, 98, 58, 74, WHITE, 4)
    cv.line(34, 98, 58, 122, WHITE, 4)
    # group avatar: grey circle, two heads and shoulders
    ax, ay = 96, 98
    cv.disc(ax, ay, 34, (200, 205, 207))
    cv.disc(ax - 11, ay - 8, 9, WHITE)
    cv.disc(ax + 12, ay - 10, 8, WHITE)
    cv.rect(ax - 22, ay + 4, 20, 18, WHITE)
    cv.rect(ax + 3, ay + 2, 20, 18, WHITE)
    cv.rect(ax - 22, ay + 4, 20, 6, WHITE)
    cv.rect(ax + 3, ay + 2, 20, 6, WHITE)
    # title and subtitle
    draw_text(cv, 152, 62, TITLE, 5, WHITE)
    draw_text(cv, 152, 106, SUBTITLE, 3, (200, 230, 225))
    # video camera icon
    vx = W - 172
    cv.rounded(vx, 82, 44, 30, 6, WHITE)
    cv.rect(vx + 2, 84, 40, 26, GREEN)
    cv.triangle([(vx + 44, 86), (vx + 44, 108), (vx + 62, 97)], WHITE)
    # three-dot menu
    for i in range(3):
        cv.disc(W - 52, 78 + i * 20, 4, WHITE)


def draw_date_pill(cv, y):
    label = 'Today'
    w = text_width(label, 3) + 36
    x = (W - w) // 2
    cv.rounded(x, y, w, 36, 18, PILL)
    draw_text(cv, x + 18, y + 6, label, 3, WHITE)
    return y + 36


def bubble_size(text, max_chars, with_name):
    lines = wrap(text, max_chars)
    inner = max(text_width(line, 4) for line in lines)
    w = inner + 40
    h = 12 + len(lines) * 34 + 20
    if with_name:
        h += 24
    return lines, w, h


def draw_bubble(cv, x, y, side, sender, text, time, ticks):
    max_chars = 23
    with_name = sender is not None
    lines, w, h = bubble_size(text, max_chars, with_name)
    colour = BUB_LEFT if side == 'left' else BUB_RIGHT
    cv.rounded(x, y, w, h, 22, colour)
    # tail
    if side == 'left':
        cv.triangle([(x, y + 8), (x + 26, y + 8), (x, y + 34)], colour)
    else:
        cv.triangle([(x + w, y + 8), (x + w - 26, y + 8), (x + w, y + 34)], colour)
    ty = y + 12
    if with_name:
        draw_text(cv, x + 20, ty, sender, 3, NAME_COLOURS.get(sender, NAME_RED))
        ty += 24
    for line in lines:
        draw_text(cv, x + 20, ty, line, 4, INK)
        ty += 34
    # timestamp bottom-right, blue double tick on own messages
    tw = text_width(time, 2)
    tx = x + w - 20 - tw
    if ticks:
        tx -= 34
    draw_text(cv, tx, y + h - 22, time, 2, MUTE)
    if ticks:
        vx = x + w - 48
        vy = y + h - 14
        cv.line(vx, vy, vx + 6, vy + 6, TICK, 2)
        cv.line(vx + 6, vy + 6, vx + 14, vy - 6, TICK, 2)
        cv.line(vx + 8, vy, vx + 14, vy + 6, TICK, 2)
        cv.line(vx + 14, vy + 6, vx + 22, vy - 6, TICK, 2)
    return h


def draw_input_bar(cv):
    y = 934
    cv.rect(0, y, W, 90, CHAT_BG)
    # white message field
    cv.rounded(24, y + 12, 590, 62, 30, WHITE)
    draw_text(cv, 52, y + 28, 'Message', 3, MUTE)
    # paperclip: small ring + stem
    cv.ring(560, y + 43, 10, MUTE, 3)
    cv.line(560, y + 53, 560, y + 62, MUTE, 3)
    # green mic button
    cv.disc(W - 62, y + 43, 32, MIC)
    cv.rounded(W - 70, y + 24, 16, 26, 8, WHITE)
    cv.line(W - 62, y + 50, W - 62, y + 60, WHITE, 3)
    cv.line(W - 72, y + 56, W - 52, y + 56, WHITE, 3)
    # home indicator
    cv.rounded(W // 2 - 70, H - 12, 140, 6, 3, (60, 60, 60))


def render():
    cv = Canvas(W, H, CHAT_BG)
    draw_status_bar(cv)
    draw_header(cv)
    y = draw_date_pill(cv, 164) + 12
    for side, sender, text, time in CHAT:
        _, w, h = bubble_size(text, 23, sender is not None)
        if side == 'left':
            x = 28
        else:
            x = W - 28 - w
        used = draw_bubble(cv, x, y, side, sender, text, time, side == 'right')
        y += used + 6
    draw_input_bar(cv)
    return cv


def output_path():
    return os.path.join(os.environ.get('MAKEFUN_OUTPUT_DIR', '/output'), 'entry.png')


def run():
    data = png_bytes(render())
    path = output_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(data)
    print('wrote %s (%d bytes, %dx%d)' % (path, len(data), W, H))
    return 0


def all_drawn_text():
    seen = [TITLE, SUBTITLE, CLOCK, '3%', 'Today', 'Message']
    for _, sender, text, time in CHAT:
        if sender:
            seen.append(sender)
        seen.append(text)
        seen.append(time)
    return ''.join(seen)


def check():
    """Render in memory and report the gate numbers; exit 0 when valid."""
    data = png_bytes(render())
    ok = True
    problems = []
    if not data.startswith(b'\x89PNG\r\n\x1a\n'):
        ok = False
        problems.append('not a PNG')
    if len(data) > 1048576:
        ok = False
        problems.append('over 1 MiB: %d bytes' % len(data))
    if W > 1024 or H > 1024:
        ok = False
        problems.append('over 1024x1024')
    for ch in all_drawn_text():
        if ch not in STROKES and ch != ' ':
            ok = False
            problems.append('glyph missing: %r' % ch)
    print('size: %dx%d, bytes: %d, limit: 1048576' % (W, H, len(data)))
    print('messages: %d, glyphs covered: %s' % (len(CHAT), 'yes' if ok else 'NO'))
    if problems:
        print('PROBLEMS: ' + '; '.join(problems))
        return 1
    print('OK')
    return 0


if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == '--check':
        sys.exit(check())
    sys.exit(run())
