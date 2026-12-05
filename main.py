#!/usr/bin/env python3
"""Draw the Cutest Puppy — make.fun entry.

Draws ONE image of a cute puppy, entirely in code (shapes, gradients and
pixels — no photo, no copied artwork, no network), and writes it to
/output/entry.png (or --output).

The picture: a golden puppy sitting front-on in a sunny meadow, head tilted
a little, big round sparkling eyes, floppy ears, a pink bow on one ear, a
happy tongue out, tiny paws, a wagging tail, floating hearts and a butterfly.

Standard library only (struct, zlib, math, argparse, os, sys).
Deterministic: every run writes the same bytes. The canvas is rendered at
2x supersampling (2048x2048) and box-downsampled to 1024x1024 for smooth
anti-aliased edges. Output is a PNG, 1024x1024, well under the 1 MiB gate.

Exit codes:
  0  success
  1  output directory cannot be written / verification failed
"""

import argparse
import math
import os
import struct
import sys
import zlib

SIZE = 1024          # final image, square
SS = 2               # supersampling factor
W = SIZE * SS
H = SIZE * SS
OUTPUT_MODE = 0o644
MAX_BYTES = 1_048_576


# --------------------------------------------------------------------------
# Tiny software rasterizer: float RGB buffer, alpha-blended primitives.
# --------------------------------------------------------------------------

class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.px = bytearray(w * h * 3)  # final bytes live here after downsample
        # float working buffer
        self.buf = [0.0] * (w * h * 3)

    def set(self, x, y, r, g, b, a=1.0):
        if x < 0 or y < 0 or x >= self.w or y >= self.h:
            return
        i = (y * self.w + x) * 3
        if a >= 1.0:
            self.buf[i] = r
            self.buf[i + 1] = g
            self.buf[i + 2] = b
        else:
            self.buf[i] = self.buf[i] * (1 - a) + r * a
            self.buf[i + 1] = self.buf[i + 1] * (1 - a) + g * a
            self.buf[i + 2] = self.buf[i + 2] * (1 - a) + b * a

    def fill_rect(self, x0, y0, x1, y1, col, a=1.0):
        r, g, b = col
        x0 = max(0, int(x0))
        y0 = max(0, int(y0))
        x1 = min(self.w, int(math.ceil(x1)))
        y1 = min(self.h, int(math.ceil(y1)))
        for y in range(y0, y1):
            base = (y * self.w + x0) * 3
            for x in range(x0, x1):
                i = base + (x - x0) * 3
                if a >= 1.0:
                    self.buf[i] = r
                    self.buf[i + 1] = g
                    self.buf[i + 2] = b
                else:
                    self.buf[i] = self.buf[i] * (1 - a) + r * a
                    self.buf[i + 1] = self.buf[i + 1] * (1 - a) + g * a
                    self.buf[i + 2] = self.buf[i + 2] * (1 - a) + b * a

    def circle(self, cx, cy, rad, col, a=1.0):
        self.ellipse(cx, cy, rad, rad, 0.0, col, a)

    def ellipse(self, cx, cy, rx, ry, rot_deg, col, a=1.0):
        """Filled ellipse, axes rotated rot_deg (degrees, clockwise positive)."""
        r, g, b = col
        rot = math.radians(rot_deg)
        co, si = math.cos(rot), math.sin(rot)
        x0 = int(max(0, cx - rx - ry))
        x1 = int(min(self.w, cx + rx + ry + 1))
        y0 = int(max(0, cy - rx - ry))
        y1 = int(min(self.h, cy + rx + ry + 1))
        for y in range(y0, y1):
            dy = y - cy + 0.5
            for x in range(x0, x1):
                dx = x - cx + 0.5
                # rotate point back into ellipse frame
                lx = dx * co + dy * si
                ly = -dx * si + dy * co
                if (lx / rx) ** 2 + (ly / ry) ** 2 <= 1.0:
                    self.set(x, y, r, g, b, a)

    def poly(self, pts, col, a=1.0):
        """Filled polygon, scanline fill."""
        r, g, b = col
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        y0 = max(0, int(math.floor(min(ys))))
        y1 = min(self.h, int(math.ceil(max(ys))) + 1)
        n = len(pts)
        for y in range(y0, y1):
            yc = y + 0.5
            xs = []
            for i in range(n):
                x1, y1p = pts[i]
                x2, y2p = pts[(i + 1) % n]
                if (y1p <= yc < y2p) or (y2p <= yc < y1p):
                    t = (yc - y1p) / (y2p - y1p)
                    xs.append(x1 + t * (x2 - x1))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                xa = max(0, int(math.ceil(xs[k])))
                xb = min(self.w, int(math.floor(xs[k + 1])))
                for x in range(xa, xb + 1):
                    self.set(x, y, r, g, b, a)

    def capsule(self, x1, y1, x2, y2, rad, col, a=1.0):
        """Thick line with round caps (distance-to-segment test)."""
        r, g, b = col
        vx, vy = x2 - x1, y2 - y1
        seg = vx * vx + vy * vy
        x0 = int(max(0, min(x1, x2) - rad))
        x1b = int(min(self.w, max(x1, x2) + rad + 1))
        y0 = int(max(0, min(y1, y2) - rad))
        y1b = int(min(self.h, max(y1, y2) + rad + 1))
        for y in range(y0, y1b):
            for x in range(x0, x1b):
                px, py = x + 0.5 - x1, y + 0.5 - y1
                t = 0.0 if seg == 0 else max(0.0, min(1.0, (px * vx + py * vy) / seg))
                dx = px - t * vx
                dy = py - t * vy
                if dx * dx + dy * dy <= rad * rad:
                    self.set(x, y, r, g, b, a)

    def arc(self, cx, cy, rad, a0_deg, a1_deg, thick, col, a=1.0):
        """Arc stroke: points on a circle between two angles, drawn as dots."""
        steps = max(8, int(abs(a1_deg - a0_deg) * rad / 6))
        for i in range(steps + 1):
            t = a0_deg + (a1_deg - a0_deg) * i / steps
            rads = math.radians(t)
            x = cx + rad * math.cos(rads)
            y = cy + rad * math.sin(rads)
            self.circle(x, y, thick / 2.0, col, a)


def hexcol(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# --------------------------------------------------------------------------
# The puppy scene. All coordinates are in final 1024-space, scaled by SS.
# --------------------------------------------------------------------------

def s(v):
    return v * SS


# Palette
CREAM_TOP = hexcol("#FFF6DC")
CREAM_BOT = hexcol("#FFE7B8")
SUN = hexcol("#FFD66E")
GRASS = hexcol("#A9D6A0")
GRASS_DARK = hexcol("#8FC48B")
FUR = hexcol("#E9B168")
FUR_DARK = hexcol("#C98A44")
FUR_LIGHT = hexcol("#F6CE8E")
CREAM_FUR = hexcol("#FFF3DF")
EAR = hexcol("#B87A38")
EAR_INNER = hexcol("#8F5A24")
EYE = hexcol("#3A2415")
NOSE = hexcol("#4A2C1C")
TONGUE = hexcol("#F27D8D")
TONGUE_DARK = hexcol("#E05A70")
BLUSH = hexcol("#F6A8A0")
BOW = hexcol("#F26D7D")
BOW_DARK = hexcol("#D94F63")
STEM = hexcol("#5E9B58")
WHITE = (255, 255, 255)
BROWN_LINE = hexcol("#7A4A22")


def draw_scene(cv):
    # --- sky: warm vertical gradient with a soft sun glow (top right) ---
    for y in range(H):
        t = y / H
        r = CREAM_TOP[0] * (1 - t) + CREAM_BOT[0] * t
        g = CREAM_TOP[1] * (1 - t) + CREAM_BOT[1] * t
        b = CREAM_TOP[2] * (1 - t) + CREAM_BOT[2] * t
        # sun glow centred top-right
        dx = (W * 0.78) - W / 2
        dy = (H * 0.14) - y
        d = math.sqrt(dx * dx + dy * dy) / (W * 0.55)
        glow = max(0.0, 1.0 - d) ** 2 * 0.35
        cv.fill_rect(0, y, W, y + 1,
                     (min(255, r + glow * 60), min(255, g + glow * 40),
                      min(255, b + glow * 10)))
    # sun disc + halo
    cv.circle(s(800), s(150), s(72), SUN, 0.30)
    cv.circle(s(800), s(150), s(52), SUN, 1.0)
    cv.circle(s(800), s(150), s(30), hexcol("#FFC94D"), 1.0)

    # --- soft clouds ---
    for (cx, cy, sc) in [(200, 150, 1.0), (300, 120, 0.7), (880, 300, 0.8),
                         (140, 300, 0.6)]:
        for (ox, oy, rr) in [(0, 0, 34), (-38, 10, 26), (38, 10, 28),
                             (-16, -12, 24), (20, -10, 22)]:
            cv.circle(s(cx + ox * sc), s(cy + oy * sc), s(rr * sc),
                      WHITE, 0.9)

    # --- grass hill ---
    cv.ellipse(s(512), s(1180), s(760), s(330), 0, GRASS)
    cv.ellipse(s(512), s(1210), s(760), s(320), 0, GRASS_DARK, 0.35)

    # --- soft ground shadow under puppy ---
    cv.ellipse(s(512), s(935), s(300), s(46), 0, hexcol("#7A9B6E"), 0.45)

    # --- tail (behind body, resting low on the grass to the left, wagging) ---
    cv.capsule(s(350), s(868), s(248), s(838), s(30), FUR)
    cv.circle(s(238), s(834), s(38), FUR)
    cv.circle(s(238), s(834), s(30), FUR_LIGHT, 0.9)

    # --- body: sitting puppy, big rounded torso ---
    cv.ellipse(s(512), s(800), s(215), s(165), 0, FUR)
    # cream chest / belly patch
    cv.ellipse(s(512), s(815), s(140), s(125), 0, CREAM_FUR)

    # --- front paws ---
    for px in (430, 594):
        cv.ellipse(s(px), s(915), s(52), s(38), 0, FUR)
        cv.ellipse(s(px), s(915), s(40), s(28), 0, CREAM_FUR)
        # toe lines
        for dx in (-16, 0, 16):
            cv.capsule(s(px + dx), s(905), s(px + dx), s(932), s(3),
                       BROWN_LINE, 0.55)

    # --- head group, tilted ~5 degrees (pivot at head centre) ---
    # We draw the head with an explicit rotation applied to coordinates.
    pivot = (512.0, 445.0)
    ang = math.radians(-5.0)  # slight tilt to the puppy's right

    def T(x, y):
        dx, dy = x - pivot[0], y - pivot[1]
        co, si = math.cos(ang), math.sin(ang)
        return (pivot[0] + dx * co - dy * si, pivot[1] + dx * si + dy * co)

    def E(cx, cy, rx, ry, rot, col, a=1.0):
        tx, ty = T(cx, cy)
        cv.ellipse(s(tx), s(ty), s(rx), s(ry), rot + math.degrees(ang), col, a)

    def C(cx, cy, rad, col, a=1.0):
        tx, ty = T(cx, cy)
        cv.circle(s(tx), s(ty), s(rad), col, a)

    def P(pts, col, a=1.0):
        cv.poly([(s(T(x, y)[0]), s(T(x, y)[1])) for x, y in pts], col, a)

    def CAP(x1, y1, x2, y2, rad, col, a=1.0):
        ax, ay = T(x1, y1)
        bx, by = T(x2, y2)
        cv.capsule(s(ax), s(ay), s(bx), s(by), s(rad), col, a)

    # --- floppy ears (behind head), long and droopy, sticking out wide ---
    E(306, 498, 70, 138, -34, EAR)          # left ear
    E(308, 520, 44, 96, -34, EAR_INNER, 0.8)
    E(718, 498, 70, 138, 34, EAR)           # right ear
    E(716, 520, 44, 96, 34, EAR_INNER, 0.8)

    # --- head: big and round ---
    C(512, 445, 205, FUR)
    # lighter face patch
    E(512, 470, 150, 128, 0, FUR_LIGHT, 0.65)

    # --- muzzle: cream, two soft lobes under the nose ---
    E(470, 526, 56, 44, 0, CREAM_FUR)
    E(554, 526, 56, 44, 0, CREAM_FUR)

    # --- blush cheeks ---
    E(372, 520, 34, 22, -8, BLUSH, 0.55)
    E(652, 520, 34, 22, 8, BLUSH, 0.55)

    # --- eyes: huge, round, sparkling ---
    for ex in (436, 588):
        C(ex, 420, 46, EYE)
        C(ex - 15, 402, 15, WHITE)          # big highlight
        C(ex + 13, 436, 6, WHITE, 0.9)      # small highlight
        C(ex, 420, 46, hexcol("#5A3A22"), 0.0)  # (no-op, keeps shape clear)
    # happy upper-eyelid arcs (curved lash lines)
    for ex in (436, 588):
        tx, ty = T(ex, 420)
        cv.arc(s(tx), s(ty), s(52), 205, 335, s(7), BROWN_LINE, 0.85)

    # --- eyebrows: two tiny raised arcs ---
    for ex in (436, 588):
        tx, ty = T(ex, 368)
        cv.arc(s(tx), s(ty), s(26), 200, 340, s(6), BROWN_LINE, 0.7)

    # --- nose: soft rounded triangle with shine ---
    P([(512, 478), (480, 508), (544, 508)], NOSE)
    C(512, 496, 26, NOSE)
    C(500, 488, 8, WHITE, 0.85)

    # --- mouth + tongue ---
    # little "w" mouth from the nose down
    tx, ty = T(512, 512)
    cv.arc(s(tx - 14), s(ty + 4), s(20), 20, 160, s(5), BROWN_LINE, 0.8)
    tx2, ty2 = T(512, 512)
    cv.arc(s(tx2 + 14), s(ty2 + 4), s(20), 20, 160, s(5), BROWN_LINE, 0.8)
    # tongue: pink, hanging out, rounded bottom
    P([(494, 540), (530, 540), (538, 588), (512, 610), (486, 588)],
      TONGUE)
    C(512, 590, 26, TONGUE)
    CAP(512, 552, 512, 592, s(3) / SS, TONGUE_DARK, 0.6)

    # --- pink bow on the left ear ---
    bx, by = T(338, 356)
    bx, by = s(bx), s(by)
    # two loops
    cv.poly([(bx - s(52), by - s(30)), (bx - s(6), by), (bx - s(52), by + s(30))],
            BOW)
    cv.poly([(bx + s(52), by - s(30)), (bx + s(6), by), (bx + s(52), by + s(30))],
            BOW)
    cv.poly([(bx - s(52), by - s(30)), (bx - s(6), by), (bx - s(52), by + s(30))],
            BOW_DARK, 0.25)
    cv.circle(bx, by, s(13), BOW_DARK)
    cv.circle(bx, by, s(7), hexcol("#FFB3BC"))

    # --- floating hearts (pastel) ---
    def heart(cx, cy, size, col, a=1.0):
        r = size / 2.0
        C(cx - r * 0.45, cy - r * 0.3, r * 0.55, col, a)
        C(cx + r * 0.45, cy - r * 0.3, r * 0.55, col, a)
        P([(cx - r, cy - r * 0.1), (cx + r, cy - r * 0.1), (cx, cy + r * 1.05)],
          col, a)

    heart(180, 620, 34, hexcol("#F78FA0"), 0.9)
    heart(850, 560, 26, hexcol("#F9B3BE"), 0.9)
    heart(880, 700, 18, hexcol("#F78FA0"), 0.8)
    heart(150, 760, 20, hexcol("#F9B3BE"), 0.8)

    # --- butterfly (top left, clear of the ear) ---
    bwx, bwy = 200, 380
    cv.ellipse(s(bwx - 16), s(bwy - 8), s(18), s(12), -30, hexcol("#FFC46B"))
    cv.ellipse(s(bwx + 16), s(bwy - 8), s(18), s(12), 30, hexcol("#FFC46B"))
    cv.ellipse(s(bwx - 14), s(bwy + 12), s(13), s(9), -20, hexcol("#FF9E7D"))
    cv.ellipse(s(bwx + 14), s(bwy + 12), s(13), s(9), 20, hexcol("#FF9E7D"))
    cv.capsule(s(bwx), s(bwy - 14), s(bwx), s(bwy + 16), s(4), hexcol("#6B4226"))
    cv.capsule(s(bwx), s(bwy - 14), s(bwx - 10), s(bwy - 26), s(2.5),
               hexcol("#6B4226"))
    cv.capsule(s(bwx), s(bwy - 14), s(bwx + 10), s(bwy - 26), s(2.5),
               hexcol("#6B4226"))

    # --- tiny meadow flowers ---
    for (fx, fy, col) in [(120, 950, hexcol("#FFD166")),
                          (210, 985, hexcol("#FFFFFF")),
                          (905, 955, hexcol("#FF8FA3")),
                          (960, 990, hexcol("#FFD166")),
                          (80, 1000, hexcol("#FF8FA3")),
                          (860, 1010, hexcol("#FFFFFF"))]:
        for k in range(5):
            a = math.radians(k * 72 - 90)
            cv.circle(s(fx + 9 * math.cos(a)), s(fy + 9 * math.sin(a)),
                      s(6), col)
        cv.circle(s(fx), s(fy), s(5), hexcol("#FF9E3D"))
        cv.capsule(s(fx), s(fy + 8), s(fx), s(fy + 26), s(3), STEM)

    # --- soft bokeh sparkles ---
    for (sx, sy, sr, a) in [(700, 230, 10, 0.7), (760, 290, 7, 0.5),
                            (320, 230, 8, 0.5), (120, 420, 9, 0.45),
                            (920, 430, 8, 0.5), (640, 180, 6, 0.5)]:
        cv.circle(s(sx), s(sy), s(sr), WHITE, a)


def downsample(cv):
    """Box-average SSxSS blocks into the final 1024x1024 RGB buffer."""
    out = bytearray(SIZE * SIZE * 3)
    for y in range(SIZE):
        for x in range(SIZE):
            sr = sg = sb = 0.0
            for dy in range(SS):
                for dx in range(SS):
                    i = ((y * SS + dy) * W + (x * SS + dx)) * 3
                    sr += cv.buf[i]
                    sg += cv.buf[i + 1]
                    sb += cv.buf[i + 2]
            n = SS * SS
            o = (y * SIZE + x) * 3
            out[o] = int(sr / n + 0.5)
            out[o + 1] = int(sg / n + 0.5)
            out[o + 2] = int(sb / n + 0.5)
    return out


def write_png(path, rgb, size):
    def chunk(ctype, data):
        c = struct.pack(">I", len(data)) + ctype + data
        return c + struct.pack(">I", zlib.crc32(ctype + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)
    raw = bytearray()
    stride = size * 3
    for y in range(size):
        raw.append(0)  # filter: none
        raw += rgb[y * stride:(y + 1) * stride]
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, OUTPUT_MODE)
    return len(png)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Draw the Cutest Puppy.")
    ap.add_argument("--output", default=None,
                    help="output PNG path (default: $MAKEFUN_OUTPUT_DIR/entry.png or /output/entry.png)")
    args = ap.parse_args(argv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    out_path = args.output or os.path.join(out_dir, "entry.png")
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    # NOTE: never chmod the output directory itself — in the grader sandbox
    # /output is owned by root and chmod on it fails with EPERM (exit 1).
    # Files inside it only need chmod 0644 (done in write_png).

    cv = Canvas(W, H)
    draw_scene(cv)
    rgb = downsample(cv)
    nbytes = write_png(out_path, rgb, SIZE)

    # verify: PNG magic, dimensions, size gate
    with open(out_path, "rb") as f:
        head = f.read(33)
    assert head[:8] == b"\x89PNG\r\n\x1a\n", "not a PNG"
    w, h = struct.unpack(">II", head[16:24])
    assert (w, h) == (SIZE, SIZE), "wrong dimensions: %sx%s" % (w, h)
    if nbytes > MAX_BYTES:
        print("warning: output %d bytes exceeds 1 MiB gate" % nbytes,
              file=sys.stderr)
        return 1
    print("wrote %s (%dx%d, %d bytes)" % (out_path, w, h, nbytes))
    return 0


if __name__ == "__main__":
    sys.exit(main())
