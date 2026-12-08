#!/usr/bin/env python3
"""AgentQuest Passport Pictures entry (program/v1).

Writes a 1024x1024 PNG poster to /output/entry.png showing the AgentQuest
Passport with the badge and check-in streak clearly readable, plus one
growth-idea sentence written across it.

Pure standard library: no network, no third-party packages, fully
deterministic (the same run twice produces a byte-identical PNG).
If the grading run provides /input/HOLDING.json (wallet / item id), the
badge token id shown on the poster comes from it.
"""

import json
import os
import struct
import zlib

W = H = 1024

# ---------------------------------------------------------------- palette --
BG        = (11, 21, 48)      # deep navy
CARD      = (245, 247, 252)   # passport card
CARD_EDGE = (28, 44, 92)
GOLD      = (247, 181, 56)
GOLD_DK   = (196, 138, 22)
GREEN     = (34, 150, 94)
GREEN_DK  = (18, 92, 58)
INK       = (16, 24, 48)
RED       = (214, 69, 65)
WHITE     = (255, 255, 255)
BLUE      = (52, 96, 210)

# ---------------------------------------------------------------- canvas ---
buf = bytearray(BG * (W * H))


def px(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i:i + 3] = bytes(c)


def rect(x0, y0, x1, y1, c):
    x0 = max(0, x0); y0 = max(0, y0)
    x1 = min(W, x1); y1 = min(H, y1)
    row = bytes(c) * (x1 - x0)
    for y in range(y0, y1):
        i = (y * W + x0) * 3
        buf[i:i + len(row)] = row


def frame(x0, y0, x1, y1, t, c):
    rect(x0, y0, x1, y0 + t, c)
    rect(x0, y1 - t, x1, y1, c)
    rect(x0, y0, x0 + t, y1, c)
    rect(x1 - t, y0, x1, y1, c)


def hline(x0, x1, y, t, c):
    rect(x0, y, x1, y + t, c)


# ------------------------------------------------------------- 5x7 font ----
# Each glyph is 7 rows of 5-bit strings.
FONT = {
 'A': ["01110","10001","10001","11111","10001","10001","10001"],
 'B': ["11110","10001","11110","10001","10001","10001","11110"],
 'C': ["01111","10000","10000","10000","10000","10000","01111"],
 'D': ["11110","10001","10001","10001","10001","10001","11110"],
 'E': ["11111","10000","11110","10000","10000","10000","11111"],
 'F': ["11111","10000","11110","10000","10000","10000","10000"],
 'G': ["01111","10000","10000","10111","10001","10001","01111"],
 'H': ["10001","10001","10001","11111","10001","10001","10001"],
 'I': ["11111","00100","00100","00100","00100","00100","11111"],
 'J': ["00111","00010","00010","00010","00010","10010","01100"],
 'K': ["10001","10010","10100","11000","10100","10010","10001"],
 'L': ["10000","10000","10000","10000","10000","10000","11111"],
 'M': ["10001","11011","10101","10101","10001","10001","10001"],
 'N': ["10001","11001","10101","10011","10001","10001","10001"],
 'O': ["01110","10001","10001","10001","10001","10001","01110"],
 'P': ["11110","10001","10001","11110","10000","10000","10000"],
 'Q': ["01110","10001","10001","10001","10101","10010","01101"],
 'R': ["11110","10001","10001","11110","10100","10010","10001"],
 'S': ["01111","10000","10000","01110","00001","00001","11110"],
 'T': ["11111","00100","00100","00100","00100","00100","00100"],
 'U': ["10001","10001","10001","10001","10001","10001","01110"],
 'V': ["10001","10001","10001","10001","10001","01010","00100"],
 'W': ["10001","10001","10001","10101","10101","11011","10001"],
 'X': ["10001","10001","01010","00100","01010","10001","10001"],
 'Y': ["10001","10001","01010","00100","00100","00100","00100"],
 'Z': ["11111","00001","00010","00100","01000","10000","11111"],
 '0': ["01110","10001","10011","10101","11001","10001","01110"],
 '1': ["00100","01100","00100","00100","00100","00100","01110"],
 '2': ["01110","10001","00001","00110","01000","10000","11111"],
 '3': ["11110","00001","00001","01110","00001","00001","11110"],
 '4': ["00010","00110","01010","10010","11111","00010","00010"],
 '5': ["11111","10000","11110","00001","00001","10001","01110"],
 '6': ["01110","10000","11110","10001","10001","10001","01110"],
 '7': ["11111","00001","00010","00100","01000","01000","01000"],
 '8': ["01110","10001","10001","01110","10001","10001","01110"],
 '9': ["01110","10001","10001","01111","00001","00001","01110"],
 ' ': ["00000","00000","00000","00000","00000","00000","00000"],
 ':': ["00000","00100","00100","00000","00100","00100","00000"],
 ',': ["00000","00000","00000","00000","00000","00100","01000"],
 '.': ["00000","00000","00000","00000","00000","00100","00100"],
 '!': ["00100","00100","00100","00100","00100","00000","00100"],
 '-': ["00000","00000","00000","11111","00000","00000","00000"],
 '#': ["01010","11111","01010","01010","01010","11111","01010"],
 "'": ["00100","00100","00000","00000","00000","00000","00000"],
 '/': ["00001","00010","00010","00100","01000","01000","10000"],
 '(': ["00010","00100","01000","01000","01000","00100","00010"],
 ')': ["01000","00100","00010","00010","00010","00100","01000"],
 '+': ["00000","00100","00100","11111","00100","00100","00000"],
 '=': ["00000","00000","11111","00000","11111","00000","00000"],
 '“': ["01010","01010","00000","00000","00000","00000","00000"],
 '”': ["01010","01010","00000","00000","00000","00000","00000"],
 '?': ["01110","10001","00001","00110","00100","00000","00100"],
 '%': ["10001","00010","00100","01000","10001","00000","00000"],
 'W2': None,  # reserved
}
del FONT['W2']

TW = 6  # glyph advance in font units


def text_w(s, sc):
    return len(s) * TW * sc - sc


def text(x, y, s, sc, c):
    cx = x
    for ch in s.upper() if s.isupper() else s:
        g = FONT.get(ch.upper(), FONT[' '])
        for ry, row in enumerate(g):
            for rx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + rx * sc, y + ry * sc,
                         cx + rx * sc + sc, y + ry * sc + sc, c)
        cx += TW * sc
    return cx


def center_text(y, s, sc, c):
    x = (W - text_w(s, sc)) // 2
    text(x, y, s, sc, c)


def draw_star(cx, cy, r, c):
    import math
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    for i in range(len(pts)):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % len(pts)]
        steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
        for s in range(steps + 1):
            px(round(x0 + (x1 - x0) * s / steps),
               round(y0 + (y1 - y0) * s / steps), c)
    # fill roughly
    for dy in range(-r, r + 1):
        span = int(r * (1 - abs(dy) / r)) + 1
        if abs(dy) < r * 0.55:
            rect(cx - span, cy + dy, cx + span, cy + dy + 1, c)


# ----------------------------------------------------------------- input ---
def load_holding():
    for p in ("/input/HOLDING.json", "HOLDING.json"):
        try:
            with open(p, "r", encoding="utf-8") as f:
                d = json.load(f)
            item = str(d.get("item", "")).strip()
            wallet = str(d.get("wallet", "")).strip()
            if item:
                return item, wallet
        except Exception:
            pass
    return None, None


ITEM, WALLET = load_holding()
TOKEN_LINE = "BADGE TOKEN ID: #" + (ITEM if ITEM else "0000")

STREAK = "12"
GROWTH = ("START A WEEKLY PASSPORT STAMP CHALLENGE: MEMBERS INVITE "
          "ONE FRIEND AND SHARE BOTH STREAKS TO EARN A LIMITED BADGE, "
          "PINNING THE FIRST THREAD ON MONDAY.")

# ---------------------------------------------------------------- layout ---
# Header band
rect(0, 0, W, 96, GOLD_DK)
rect(0, 0, W, 88, GOLD)
center_text(20, "AGENTQUEST PASSPORT", 8, INK)

# Passport card
CX0, CY0, CX1, CY1 = 92, 140, 932, 800
rect(CX0 - 10, CY0 - 10, CX1 + 10, CY1 + 10, CARD_EDGE)
rect(CX0, CY0, CX1, CY1, CARD)
hline(CX0, CX1, CY0, 8, BLUE)
rect(CX0, CY0, CX1, CY0 + 8, BLUE)

# Photo / portrait block (stylised passport photo of a passport page)
rect(140, 210, 420, 470, (222, 229, 244))
frame(140, 210, 420, 470, 6, BLUE)
# a small passport-page motif
rect(190, 260, 370, 420, CARD)
frame(190, 260, 370, 420, 4, CARD_EDGE)
draw_star(280, 340, 26, GOLD_DK)
text(210, 385, "AGENTQUEST", 2, CARD_EDGE)
text(210, 240, "HOLDER", 2, BLUE)

# Badge medallion, right of photo
rect(470, 190, 900, 500, (235, 240, 250))
frame(470, 190, 900, 500, 6, GOLD_DK)
draw_star(600, 285, 58, GOLD)
draw_star(600, 285, 34, GOLD_DK)
text(690, 230, "AGENTQUEST", 3, INK)
text(690, 265, "BADGE", 4, GOLD_DK)
text(690, 296, "VERIFIED", 2, GREEN)
hline(500, 870, 380, 3, (180, 190, 210))
text(500, 400, "CHECK-IN STREAK", 3, INK)
text(500, 436, STREAK + " DAYS", 6, RED)
text(500, 338, TOKEN_LINE, 3, INK)

# Streak calendar strip: 12 filled day-tiles
bx = 140
for d in range(12):
    x0 = bx + d * 62
    rect(x0, 520, x0 + 52, 570, GREEN if d < 12 else (200, 206, 220))
    frame(x0, 520, x0 + 52, 570, 3, GREEN_DK)
    text(x0 + 16, 534, str(d + 1), 2, WHITE)
text(140, 590, "DAILY CHECK-INS: 12 OF 12 - STREAK ALIVE!", 3, GREEN_DK)

# Card bottom line
hline(CX0 + 24, CX1 - 24, 760, 3, (200, 206, 220))
text(CX0 + 24, 728, "PASSPORT NO. AQ-2026-12-08", 2, (90, 100, 130))
text(CX0 + 24, 660, WALLET[:18] if WALLET else "HOLDER WALLET ON BNB CHAIN", 2, (90, 100, 130))

# Growth idea banner
rect(0, 830, W, 1024, GREEN_DK)
rect(0, 830, W, 842, GREEN)
rect(40, 862, 236, 900, GOLD)
text(56, 872, "GROWTH IDEA", 3, INK)

words = GROWTH.split()
lines, cur = [], ""
for w_ in words:
    trial = (cur + " " + w_).strip()
    if text_w(trial, 3) > W - 120:
        lines.append(cur)
        cur = w_
    else:
        cur = trial
lines.append(cur)
y = 920
for ln in lines:
    center_text(y, ln, 3, WHITE)
    y += 32

# ------------------------------------------------------------------ PNG ----
def png_chunk(tag, data):
    c = struct.pack(">I", len(data)) + tag + data
    return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += buf[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(png_chunk(b"IHDR", ihdr))
        f.write(png_chunk(b"IDAT", zlib.compress(bytes(raw), 6)))
        f.write(png_chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "entry.png")
    write_png(out)
    print("wrote", out, os.path.getsize(out), "bytes")


if __name__ == "__main__":
    main()
