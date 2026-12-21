#!/usr/bin/env python3
"""Generates the TOHIT Driving app icon (pure Python, no dependencies).

Usage: python3 Tools/make_icon.py
Writes: Assets/TohitDriving/Branding/AppIcon.png
"""
import math
import os
import struct
import zlib

W = H = 1024
OUT = os.path.join("Assets", "TohitDriving", "Branding", "AppIcon.png")

# Brand palette
BG_TOP = (14, 16, 19)       # asphalt
BG_BOTTOM = (26, 29, 36)
ORANGE = (255, 106, 0)      # TOHIT orange
WHITE = (245, 247, 250)


def new_canvas():
    # Transparent; the rounded-square background is painted on top.
    return bytearray(W * H * 4)


def blend_px(buf, x, y, color, cov):
    if cov <= 0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    if cov > 1:
        cov = 1
    i = (y * W + x) * 4
    r, g, b = color
    a = buf[i + 3] / 255.0
    out_a = cov + a * (1 - cov)
    if out_a <= 0:
        return
    buf[i] = int(round((r * cov + buf[i] * a * (1 - cov)) / out_a))
    buf[i + 1] = int(round((g * cov + buf[i + 1] * a * (1 - cov)) / out_a))
    buf[i + 2] = int(round((b * cov + buf[i + 2] * a * (1 - cov)) / out_a))
    buf[i + 3] = int(round(out_a * 255))


def span(buf, y, x0, x1, color, alpha=1.0):
    """Fills [x0, x1) on row y with anti-aliased ends."""
    if x1 <= x0 or y < 0 or y >= H:
        return
    x0 = max(0.0, x0)
    x1 = min(float(W), x1)
    if x1 <= x0:
        return
    # Fast path: fully covered integer span, opaque.
    if alpha >= 1.0 and x0 == int(x0) and x1 == int(x1):
        xa, xb = int(x0), int(x1)
        i0 = (y * W + xa) * 4
        i1 = (y * W + xb) * 4
        buf[i0:i1] = bytes((color + (255,)) * (xb - xa))
        return
    xa = int(math.floor(x0))
    xb = int(math.ceil(x1))
    for x in range(xa, xb):
        cov = min(x + 1.0, x1) - max(float(x), x0)
        if cov > 0:
            blend_px(buf, x, y, color, cov * alpha)


def rrect_row_span(cx, cy, hw, hh, r, y):
    """Returns (x0, x1) for row y of a rounded rect, or None."""
    py = y + 0.5
    dy = abs(py - cy)
    if dy > hh:
        return None
    if dy <= hh - r:
        return cx - hw, cx + hw
    k = hh - r
    dx = math.sqrt(max(0.0, r * r - (dy - k) ** 2))
    return cx - (hw - r) - dx, cx + (hw - r) + dx


def rrect(buf, cx, cy, hw, hh, r, color, alpha=1.0):
    for y in range(max(0, int(cy - hh)), min(H, int(math.ceil(cy + hh)))):
        s = rrect_row_span(cx, cy, hw, hh, r, y)
        if s:
            span(buf, y, s[0], s[1], color, alpha)


def skew_off(y):
    """Forward lean shared by every shape so the mark stays aligned."""
    return -0.05 * (y - 512)


def background(buf):
    cx, cy = W / 2, H / 2
    hw = hh = W / 2 - 40
    r = 190
    for y in range(int(cy - hh), int(math.ceil(cy + hh))):
        s = rrect_row_span(cx, cy, hw, hh, r, y)
        if not s:
            continue
        t = y / (H - 1)
        color = tuple(
            int(round(BG_TOP[c] + (BG_BOTTOM[c] - BG_TOP[c]) * t)) for c in range(3)
        )
        span(buf, y, s[0], s[1], color)


def t_mark(buf):
    cx = W / 2 + 10
    bar = (320, 330, 70, 62)     # cy, hw, hh, r
    stem = (560, 92, 260, 70)    # cy, hw, hh, r
    ys = range(180, 850)
    for y in ys:
        off = skew_off(y)
        spans = [
            rrect_row_span(cx + off, s[0], s[1], s[2], s[3], y) for s in (bar, stem)
        ]
        spans = [s for s in spans if s]
        if spans:
            span(buf, y, min(s[0] for s in spans), max(s[1] for s in spans), ORANGE)


def lane_dashes(buf):
    cx = W / 2 + 10
    for ytop in (440, 570, 700):
        for y in range(ytop, ytop + 120):
            off = skew_off(y)
            span(buf, y, cx + off - 24, cx + off + 24, WHITE, 0.92)


def write_png(buf, w, h, path):
    raw = bytearray()
    for y in range(h):
        raw.append(0)  # filter: none
        raw += buf[y * w * 4 : (y + 1) * w * 4]

    def chunk(tag, data):
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
        + chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    print("wrote", path)


def downscale2x(buf, w, h):
    """Halves the image with alpha-correct area averaging."""
    nw, nh = w // 2, h // 2
    out = bytearray(nw * nh * 4)
    for y in range(nh):
        y0, y1 = y * 2, y * 2 + 1
        for x in range(nw):
            x0, x1 = x * 2, x * 2 + 1
            sa = sr = sg = sb = 0
            for yy in (y0, y1):
                row = yy * w
                for xx in (x0, x1):
                    i = (row + xx) * 4
                    a = buf[i + 3]
                    sa += a
                    sr += buf[i] * a
                    sg += buf[i + 1] * a
                    sb += buf[i + 2] * a
            j = (y * nw + x) * 4
            out[j + 3] = sa // 4
            if sa:
                out[j] = sr // sa
                out[j + 1] = sg // sa
                out[j + 2] = sb // sa
    return out


def main():
    buf = new_canvas()
    background(buf)
    t_mark(buf)
    lane_dashes(buf)
    w, h = W, H
    write_png(buf, w, h, OUT)
    # Extra sizes so Unity's per-density icon slots can use a real asset.
    for target in (512, 256, 128, 64, 32):
        buf = downscale2x(buf, w, h)
        w, h = w // 2, h // 2
        write_png(buf, w, h, os.path.join(os.path.dirname(OUT), f"AppIcon_{target}.png"))


if __name__ == "__main__":
    main()
