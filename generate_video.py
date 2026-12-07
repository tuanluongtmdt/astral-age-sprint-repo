#!/usr/bin/env python3
"""Astral Age Sprint - video generator.

Builds video.mp4: a 45-second vertical (1080x1920) 80s New Age space-magic
fantasy pilot, rendered frame by frame with Pillow and assembled with ffmpeg.
Every visual is drawn by this program (gradients, nebulae, starfields, chrome
geometry, glowing sigils, crystals, one original hooded-traveller character);
the audio is a synthesised sine-pad drone made by ffmpeg's aevalsrc.
No borrowed footage, art, music, logos or characters.

Run:  python3 generate_video.py   (writes video.mp4 next to this file)
"""
import math
import os
import random
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFilter

W, H = 720, 1280          # render resolution; ffmpeg upscales to 1080x1920
FPS = 24
DUR = 45.0
N_SCENES = 8
SCENE_LEN = DUR / N_SCENES
TOTAL_FRAMES = int(DUR * FPS)
OUT_W, OUT_H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- helpers

def vgrad(w, h, top, bottom):
    """Vertical gradient image."""
    img = Image.new("RGB", (1, h))
    img.putdata([
        tuple(int(top[c] + (bottom[c] - top[c]) * y / (h - 1)) for c in range(3))
        for y in range(h)
    ])
    return img.resize((w, h))


def add_glow(base, cx, cy, radius, color, alpha=160):
    """Soft radial glow composited onto an RGBA image."""
    s = int(radius * 2)
    glow = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(glow)
    steps = 24
    for i in range(steps, 0, -1):
        a = int(alpha * (1 - i / steps) ** 2)
        r = radius * i / steps
        d.ellipse([radius - r, radius - r, radius + r, radius + r],
                  fill=color + (a,))
    glow = glow.filter(ImageFilter.GaussianBlur(max(2, radius * 0.22)))
    base.alpha_composite(glow, (int(cx - radius), int(cy - radius)))


def nebula(base, rng, palette, count=14, y0=0, y1=None):
    """Soft airbrushed nebula clouds."""
    y1 = y1 or H
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for _ in range(count):
        x = rng.uniform(-80, W + 80)
        y = rng.uniform(y0, y1)
        rx = rng.uniform(90, 260)
        ry = rng.uniform(50, 160)
        col = rng.choice(palette)
        d.ellipse([x - rx, y - ry, x + rx, y + ry],
                  fill=col + (rng.randint(28, 70),))
    layer = layer.filter(ImageFilter.GaussianBlur(70))
    base.alpha_composite(layer)
    layer2 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d2 = ImageDraw.Draw(layer2)
    for _ in range(6):
        x = rng.uniform(0, W)
        y = rng.uniform(y0, y1)
        rx = rng.uniform(40, 120)
        ry = rng.uniform(18, 50)
        col = rng.choice(palette)
        d2.ellipse([x - rx, y - ry, x + rx, y + ry],
                   fill=col + (rng.randint(40, 90),))
    layer2 = layer2.filter(ImageFilter.GaussianBlur(24))
    base.alpha_composite(layer2)


def make_stars(rng, n, y0=0, y1=None):
    y1 = y1 or H
    return [(rng.uniform(0, W), rng.uniform(y0, y1), rng.uniform(0.8, 2.6),
             rng.uniform(0, 6.28), rng.uniform(0.5, 2.0),
             rng.choice([(255, 255, 255), (200, 230, 255),
                         (255, 220, 240), (255, 240, 200)]))
            for _ in range(n)]


def draw_stars(d, stars, t):
    for x, y, r, ph, sp, col in stars:
        a = int(235 * (0.45 + 0.55 * (0.5 + 0.5 * math.sin(ph + t * sp))))
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
        if r > 1.8:
            d.line([x - r * 2.2, y, x + r * 2.2, y], fill=col + (a // 2,), width=1)
            d.line([x, y - r * 2.2, x, y + r * 2.2], fill=col + (a // 2,), width=1)


def draw_traveller(d, cx, base_y, s, rim=(140, 220, 255), staff=False,
                   orb=False, orb_color=(255, 220, 140)):
    """Original hooded-traveller silhouette, dark with a coloured rim light."""
    dark = (8, 8, 22, 255)
    shoulder_y = base_y - s * 0.92
    hem_y = base_y
    w_top = s * 0.16
    w_bot = s * 0.30
    pts = [(cx - w_top, shoulder_y), (cx + w_top, shoulder_y),
           (cx + w_bot, hem_y), (cx + w_bot * 0.55, hem_y - s * 0.02),
           (cx, hem_y - s * 0.05), (cx - w_bot * 0.55, hem_y - s * 0.02),
           (cx - w_bot, hem_y)]
    d.polygon(pts, fill=dark)
    hr = s * 0.13
    hood_cy = shoulder_y - hr * 0.55
    d.ellipse([cx - hr, hood_cy - hr, cx + hr, hood_cy + hr], fill=dark)
    d.polygon([(cx - hr * 0.7, hood_cy - hr * 0.4),
               (cx + hr * 0.15, hood_cy - hr * 1.7),
               (cx + hr * 0.8, hood_cy - hr * 0.2)], fill=dark)
    fr = hr * 0.55
    d.ellipse([cx - fr, hood_cy - fr * 0.7, cx + fr, hood_cy + fr * 0.7],
              fill=(2, 2, 8, 255))
    d.arc([cx - hr, hood_cy - hr, cx + hr, hood_cy + hr], -60, 80,
          fill=rim + (220,), width=3)
    d.line([cx + w_top * 0.9, shoulder_y + 4,
            cx + w_bot * 0.85, hem_y - s * 0.08], fill=rim + (160,), width=3)
    if staff:
        sx = cx + w_top * 1.15
        d.line([sx, base_y - s * 1.15, sx, base_y - s * 0.05],
               fill=(20, 20, 40, 255), width=max(3, int(s * 0.02)))
        if orb:
            d.ellipse([sx - s * 0.07, base_y - s * 1.28,
                       sx + s * 0.07, base_y - s * 1.14],
                      fill=orb_color + (255,))


def draw_sigil(d, cx, cy, r, ang, color, alpha=220):
    """Rotating rune circle: rings, spokes, rune ticks, inner triangle."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=color + (alpha,), width=3)
    d.ellipse([cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82],
              outline=color + (alpha * 3 // 4,), width=2)
    for k in range(8):
        a = ang + k * math.pi / 4
        x1 = cx + math.cos(a) * r * 0.82
        y1 = cy + math.sin(a) * r * 0.82
        x2 = cx + math.cos(a) * r
        y2 = cy + math.sin(a) * r
        d.line([x1, y1, x2, y2], fill=color + (alpha,), width=3)
        mx = cx + math.cos(a) * r * 0.6
        my = cy + math.sin(a) * r * 0.6
        s = r * 0.07
        d.polygon([(mx, my - s), (mx + s, my + s), (mx - s, my + s)],
                  fill=color + (alpha,))
    pts = []
    for k in range(3):
        a = ang * 1.5 + k * 2 * math.pi / 3 - math.pi / 2
        pts.append((cx + math.cos(a) * r * 0.45, cy + math.sin(a) * r * 0.45))
    d.polygon(pts, outline=color + (alpha,), width=3)
    d.ellipse([cx - r * 0.12, cy - r * 0.12, cx + r * 0.12, cy + r * 0.12],
              fill=color + (alpha,))


def draw_crystal(d, x, base_y, w, hgt, color, edge=(255, 255, 255, 120)):
    pts = [(x - w / 2, base_y), (x - w * 0.16, base_y - hgt * 0.70),
           (x, base_y - hgt), (x + w * 0.16, base_y - hgt * 0.70),
           (x + w / 2, base_y)]
    d.polygon(pts, fill=color + (255,))
    d.polygon([(x - w * 0.16, base_y - hgt * 0.70), (x, base_y - hgt),
               (x, base_y), (x - w / 2, base_y)], fill=(255, 255, 255, 45))
    d.line([x, base_y - hgt, x, base_y], fill=edge, width=2)
    d.line([x, base_y - hgt, x - w * 0.16, base_y - hgt * 0.70],
           fill=edge, width=2)
    d.line([x, base_y - hgt, x + w * 0.16, base_y - hgt * 0.70],
           fill=edge, width=2)


def draw_planet(base, cx, cy, r, band_colors, ring_color):
    d = ImageDraw.Draw(base)
    d.ellipse([cx - r * 1.9, cy - r * 0.30, cx + r * 1.9, cy + r * 0.30],
              outline=ring_color + (190,), width=12)
    mask = Image.new("L", (W, H), 0)
    md = ImageDraw.Draw(mask)
    md.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)
    disc = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(disc)
    n = len(band_colors)
    for i, col in enumerate(band_colors):
        y0 = cy - r + 2 * r * i / n
        y1 = cy - r + 2 * r * (i + 1) / n
        dd.rectangle([cx - r, y0, cx + r, y1], fill=col + (255,))
    base.paste(disc, (0, 0), mask)
    d2 = ImageDraw.Draw(base)
    d2.arc([cx - r * 1.9, cy - r * 0.30, cx + r * 1.9, cy + r * 0.30],
           0, 180, fill=ring_color + (220,), width=12)
    d2.arc([cx - r, cy - r, cx + r, cy + r], 180, 300,
           fill=(255, 255, 255, 160), width=6)


def draw_grid(d, vp_x, vp_y, y_base, color, alpha=140):
    for i in range(-8, 9):
        x_bot = vp_x + i * 140
        d.line([vp_x, vp_y, x_bot, H], fill=color + (alpha,), width=2)
    y = y_base
    gap = 26
    while y < H:
        d.line([0, y, W, y], fill=color + (alpha,), width=2)
        y += gap
        gap = int(gap * 1.35)


# ---------------------------------------------------------------- scenes 1-4
# Each builder returns (base_rgba_image, stars, anim) where
# anim(img, draw, t) draws the scene's moving parts for global time t.

def scene_first_light(rng):
    base = vgrad(W, H, (24, 8, 64), (120, 30, 110)).convert("RGBA")
    nebula(base, rng, [(190, 80, 200), (90, 60, 190), (255, 120, 160)],
           count=12)
    stars = make_stars(rng, 170, y1=900)
    draw_planet(base, 540, 330, 150,
                [(255, 190, 120), (230, 140, 160), (200, 110, 180),
                 (170, 90, 190)], (255, 210, 150))
    d = ImageDraw.Draw(base)
    d.polygon([(0, H), (0, 1120), (180, 1060), (360, 1110), (540, 1050),
               (720, 1100), (720, H)], fill=(14, 8, 34, 255))
    d.polygon([(0, H), (0, 1180), (240, 1130), (480, 1170), (720, 1140),
               (720, H)], fill=(8, 5, 22, 255))
    add_glow(base, 360, 1060, 320, (255, 120, 180), alpha=90)

    def anim(img, d, t):
        bob = 3 * math.sin(t * 1.2)
        draw_traveller(d, 300, 1130 + bob, 260, rim=(255, 180, 200))
        add_glow(img, 300, 1000, 90, (255, 150, 200), alpha=50)
        st = t - 1.6
        if 0 <= st <= 0.9:
            x = 120 + st * 520
            y = 260 + st * 150
            d.line([x, y, x - 90, y - 26], fill=(255, 255, 255, 200), width=3)
            d.ellipse([x - 4, y - 4, x + 4, y + 4],
                      fill=(255, 255, 255, 230))

    return base, stars, anim


def scene_chrome_garden(rng):
    base = vgrad(W, H, (6, 40, 60), (10, 90, 110)).convert("RGBA")
    nebula(base, rng, [(40, 200, 220), (20, 120, 180)], count=8, y1=700)
    stars = make_stars(rng, 120, y1=700)
    d = ImageDraw.Draw(base)
    add_glow(base, 360, 760, 420, (255, 90, 180), alpha=110)
    draw_grid(d, 360, 760, 780, (255, 80, 200), alpha=120)
    d.line([0, 760, W, 760], fill=(255, 120, 220, 200), width=3)
    # floating chrome torus
    d.ellipse([150, 330, 570, 630], outline=(30, 40, 60, 255), width=30)
    d.ellipse([150, 330, 570, 630], outline=(160, 200, 235, 255), width=16)
    d.arc([150, 330, 570, 630], 200, 340, fill=(255, 255, 255, 230), width=12)
    # chrome spheres
    for (sx, sy, sr) in [(150, 880, 70), (590, 900, 55), (360, 1010, 85)]:
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr],
                  fill=(70, 95, 130, 255))
        d.ellipse([sx - sr, sy - sr, sx + sr, sy + sr],
                  outline=(200, 235, 255, 255), width=4)
        d.ellipse([sx - sr * 0.55, sy - sr * 0.6, sx - sr * 0.05,
                   sy - sr * 0.1], fill=(255, 255, 255, 200))
    add_glow(base, 360, 480, 260, (120, 220, 255), alpha=60)

    def anim(img, d, t):
        # rotating highlight on the torus
        a0 = t * 45
        d.arc([150, 330, 570, 630], a0, a0 + 70,
              fill=(255, 240, 255, 220), width=12)
        # bobbing glow orbs
        for k, (ox, oy, oc) in enumerate([(180, 420, (255, 120, 200)),
                                          (540, 380, (120, 230, 255)),
                                          (360, 250, (255, 220, 140))]):
            yy = oy + 18 * math.sin(t * 1.1 + k * 2.1)
            d.ellipse([ox - 12, yy - 12, ox + 12, yy + 12],
                      fill=oc + (230,))
            add_glow(img, ox, yy, 46, oc, alpha=70)

    return base, stars, anim


def scene_sigil_sky(rng):
    base = vgrad(W, H, (10, 10, 50), (60, 20, 110)).convert("RGBA")
    nebula(base, rng, [(140, 80, 230), (230, 100, 190)], count=12)
    stars = make_stars(rng, 200, y1=900)
    d = ImageDraw.Draw(base)
    for i, (cx, w, hgt, col) in enumerate(
            [(90, 90, 260, (150, 110, 255)), (210, 120, 380, (110, 210, 255)),
             (360, 150, 470, (200, 120, 255)), (510, 120, 360, (255, 150, 220)),
             (630, 90, 250, (120, 200, 255))]):
        draw_crystal(d, cx, 1280, w, hgt, col)
        add_glow(base, cx, 1280 - hgt * 0.4, 130, col, alpha=55)
    d.polygon([(0, H), (0, 1230), (720, 1230), (720, H)], fill=(10, 6, 30, 255))

    def anim(img, d, t):
        draw_sigil(d, 360, 560, 300, t * 0.25, (255, 200, 120))
        draw_sigil(d, 360, 560, 185, -t * 0.4, (120, 230, 255), alpha=200)
        pulse = 0.6 + 0.4 * math.sin(t * 2.0)
        add_glow(img, 360, 560, 200, (255, 210, 130), alpha=int(70 * pulse))

    return base, stars, anim


def scene_crystal_choir(rng):
    base = vgrad(W, H, (40, 8, 70), (140, 30, 110)).convert("RGBA")
    nebula(base, rng, [(220, 90, 200), (150, 80, 240)], count=10, y1=800)
    stars = make_stars(rng, 50, y1=700)
    d = ImageDraw.Draw(base)
    # light beams from above
    for bx, bw in [(140, 60), (330, 90), (520, 70), (650, 50)]:
        d.polygon([(bx - bw, 0), (bx + bw, 0), (bx + bw * 2.2, H),
                   (bx - bw * 2.2, H)], fill=(255, 220, 255, 26))
    for (cx, w, hgt, col) in [(150, 130, 560, (190, 120, 255)),
                              (300, 170, 780, (120, 210, 255)),
                              (470, 150, 640, (255, 140, 220)),
                              (610, 110, 460, (170, 140, 255))]:
        draw_crystal(d, cx, 1280, w, hgt, col)
    d.polygon([(0, H), (0, 1240), (720, 1240), (720, H)], fill=(12, 6, 34, 255))
    add_glow(base, 300, 700, 300, (200, 140, 255), alpha=70)

    def anim(img, d, t):
        sway = 14 * math.sin(t * 0.5)
        d.polygon([(330 - 45 + sway, 0), (330 + 45 + sway, 0),
                   (330 + 100 + sway, H), (330 - 100 + sway, H)],
                  fill=(255, 230, 255, 30))
        pulse = 0.6 + 0.4 * math.sin(t * 1.6)
        add_glow(img, 300, 900, 180, (140, 220, 255), alpha=int(80 * pulse))

    return base, stars, anim


# ---------------------------------------------------------------- scenes 5-8

def scene_the_gate(rng):
    base = vgrad(W, H, (8, 20, 60), (30, 80, 130)).convert("RGBA")
    nebula(base, rng, [(60, 180, 240), (120, 90, 220)], count=10, y1=800)
    stars = make_stars(rng, 160, y1=800)
    d = ImageDraw.Draw(base)
    # portal: glowing ring with a lighter disc inside
    add_glow(base, 360, 620, 300, (90, 200, 255), alpha=130)
    d.ellipse([110, 370, 610, 870], fill=(70, 140, 220, 110))
    d.ellipse([110, 370, 610, 870], outline=(160, 230, 255, 255), width=10)
    d.ellipse([170, 430, 550, 810], outline=(200, 240, 255, 160), width=4)
    # reflective floor
    d.polygon([(0, H), (0, 1150), (720, 1150), (720, H)], fill=(8, 10, 32, 255))
    d.line([0, 1150, W, 1150], fill=(120, 200, 255, 140), width=3)

    def anim(img, d, t):
        # rotating dashed ring on the portal
        for k in range(12):
            a0 = t * 48 + k * 30
            d.arc([110, 370, 610, 870], a0, a0 + 16,
                  fill=(255, 255, 255, 220), width=8)
        # traveller walks toward the gate, left to centre
        frac = min(1.0, max(0.0, (t % SCENE_LEN) / SCENE_LEN))
        cx = 170 + frac * 130
        bob = 4 * abs(math.sin(t * 3.0))
        draw_traveller(d, cx, 1150 - bob, 230, rim=(140, 220, 255))
        add_glow(img, 360, 620, 220, (120, 210, 255),
                 alpha=int(50 + 30 * math.sin(t * 1.8)))

    return base, stars, anim


def scene_aurora_sea(rng):
    base = vgrad(W, H, (4, 30, 40), (8, 60, 70)).convert("RGBA")
    nebula(base, rng, [(40, 220, 180), (30, 160, 200)], count=8, y1=700)
    stars = make_stars(rng, 150, y1=700)
    d = ImageDraw.Draw(base)
    # chrome sea
    d.rectangle([0, 900, W, H], fill=(10, 40, 52, 255))
    for i in range(14):
        y = 920 + i * 26
        d.line([0, y, W, y], fill=(120, 230, 220, 60), width=2)
    # floating monoliths
    for (mx, mw, mh, my) in [(110, 90, 320, 900), (330, 110, 430, 900),
                             (570, 80, 280, 900)]:
        d.rectangle([mx, my - mh, mx + mw, my], fill=(12, 16, 34, 255))
        d.line([mx, my - mh, mx, my], fill=(120, 240, 220, 220), width=4)
        d.line([mx, my - mh, mx + mw, my - mh],
               fill=(120, 240, 220, 180), width=3)

    def anim(img, d, t):
        # drifting aurora bands
        for band, (y0, amp, col, al) in enumerate([
                (300, 46, (80, 255, 190), 60),
                (430, 60, (90, 200, 255), 50),
                (560, 40, (255, 120, 220), 45)]):
            pts_top, pts_bot = [], []
            for x in range(0, W + 1, 30):
                y = y0 + amp * math.sin(x / 95.0 + t * 0.5 + band * 1.7)
                pts_top.append((x, y))
                pts_bot.append((x, y + 70))
            d.polygon(pts_top + pts_bot[::-1], fill=col + (al,))
        # monolith edge shimmer
        shimmer = int(150 + 90 * math.sin(t * 2.2))
        d.line([110, 580, 110, 900], fill=(120, 240, 220, shimmer), width=4)

    return base, stars, anim


def scene_sigil_storm(rng):
    base = vgrad(W, H, (16, 6, 44), (70, 16, 90)).convert("RGBA")
    nebula(base, rng, [(200, 90, 230), (120, 70, 220)], count=12)
    stars = make_stars(rng, 180, y1=900)
    d = ImageDraw.Draw(base)
    d.polygon([(0, H), (0, 1200), (720, 1200), (720, H)], fill=(10, 5, 26, 255))
    add_glow(base, 360, 600, 200, (255, 190, 120), alpha=100)

    def anim(img, d, t):
        # central orb
        pulse = 0.7 + 0.3 * math.sin(t * 2.4)
        add_glow(img, 360, 600, int(150 * pulse), (255, 210, 140), alpha=120)
        d.ellipse([360 - 46, 600 - 46, 360 + 46, 600 + 46],
                  fill=(255, 230, 170, 255))
        d.ellipse([360 - 46, 600 - 46, 360 + 46, 600 + 46],
                  outline=(255, 255, 255, 200), width=3)
        # small sigils orbiting the orb
        for k in range(10):
            a = t * (0.35 + 0.05 * (k % 3)) + k * math.pi / 5
            rr = 190 + 70 * (k % 2)
            x = 360 + math.cos(a) * rr
            y = 600 + math.sin(a) * rr * 0.8
            col = (255, 200, 120) if k % 2 == 0 else (140, 220, 255)
            draw_sigil(d, x, y, 42, a * 2, col, alpha=210)
        # traveller reaching toward the orb
        draw_traveller(d, 540, 1210, 240, rim=(255, 200, 140))
        d.line([540 - 30, 1210 - 190, 430, 700],
               fill=(255, 220, 160, 200), width=4)

    return base, stars, anim


def scene_return(rng):
    base = vgrad(W, H, (60, 20, 90), (230, 120, 60)).convert("RGBA")
    nebula(base, rng, [(255, 150, 90), (240, 110, 180), (150, 90, 220)],
           count=12)
    stars = make_stars(rng, 120, y1=800)
    draw_planet(base, 200, 300, 120,
                [(255, 200, 130), (235, 150, 150), (205, 120, 175),
                 (175, 100, 190)], (255, 215, 160))
    d = ImageDraw.Draw(base)
    d.polygon([(0, H), (0, 1120), (180, 1060), (360, 1110), (540, 1050),
               (720, 1100), (720, H)], fill=(30, 12, 40, 255))
    d.polygon([(0, H), (0, 1180), (240, 1130), (480, 1170), (720, 1140),
               (720, H)], fill=(16, 8, 28, 255))
    add_glow(base, 360, 1060, 340, (255, 170, 90), alpha=110)

    def anim(img, d, t):
        # rotating dawn rays from the staff orb
        ox, oy = 360 + 260 * 0.16 * 1.15, 1130 - 280 * 1.28
        for k in range(9):
            a = t * 0.25 + k * math.pi * 2 / 9
            x2 = ox + math.cos(a) * 420
            y2 = oy + math.sin(a) * 420
            d.line([ox, oy, x2, y2], fill=(255, 220, 150, 36), width=10)
        pulse = 0.7 + 0.3 * math.sin(t * 2.0)
        add_glow(img, ox, oy, int(170 * pulse), (255, 220, 140), alpha=140)
        bob = 3 * math.sin(t * 1.2)
        draw_traveller(d, 360, 1130 + bob, 280, rim=(255, 210, 150),
                       staff=True, orb=True)

    return base, stars, anim


SCENE_BUILDERS = [
    scene_first_light,
    scene_chrome_garden,
    scene_sigil_sky,
    scene_crystal_choir,
    scene_the_gate,
    scene_aurora_sea,
    scene_sigil_storm,
    scene_return,
]


# ---------------------------------------------------------------- render + audio

def render_frame(scenes, fidx):
    t = fidx / FPS
    si = min(int(t // SCENE_LEN), N_SCENES - 1)
    t_local = t - si * SCENE_LEN
    base, stars, anim = scenes[si]
    img = base.copy()
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    draw_stars(d, stars, t)
    anim(img, d, t)
    img.alpha_composite(ov)
    # slow Ken Burns drift within the scene
    z = 1.0 + 0.045 * (t_local / SCENE_LEN)
    cw, ch = int(W / z), int(H / z)
    x0 = int((W - cw) / 2 + 10 * math.sin(t * 0.11))
    y0 = int((H - ch) / 2 + 8 * math.cos(t * 0.09))
    frame = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
    return frame.convert("RGB")


# Layered sine-pad drone: sub + detuned root + fifth + octave shimmer,
# slow tremolo, 2 s fade-in and 3 s fade-out. Fully synthesised, no samples.
AUDIO_EXPR = (
    "(0.10*sin(2*PI*55*t)"
    "+0.11*sin(2*PI*110*t)*(0.75+0.25*sin(2*PI*0.05*t))"
    "+0.09*sin(2*PI*110.7*t)"
    "+0.08*sin(2*PI*164.81*t)"
    "+0.07*sin(2*PI*220*t)"
    "+0.05*sin(2*PI*277.18*t)*(0.7+0.3*sin(2*PI*0.11*t+1))"
    "+0.035*sin(2*PI*440*t)*(0.5+0.5*sin(2*PI*0.03*t))"
    "+0.02*sin(2*PI*880*t)*(0.5+0.5*sin(2*PI*0.07*t+2)))"
    "*min(1,t/2)*min(1,(45-t)/3)"
)


def build_audio(path):
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
           "aevalsrc='%s':duration=45:sample_rate=44100" % AUDIO_EXPR,
           "-ac", "2", path]
    subprocess.run(cmd, check=True)


def main():
    scenes = [fn(random.Random(1000 + i))
              for i, fn in enumerate(SCENE_BUILDERS)]
    audio_path = os.path.join(HERE, "audio.wav")
    print("synthesising audio...", flush=True)
    build_audio(audio_path)
    out_path = os.path.join(HERE, "video.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
           "-r", str(FPS), "-i", "pipe:0",
           "-i", audio_path,
           "-map", "0:v", "-map", "1:a",
           "-filter:v", "scale=%d:%d:flags=lanczos" % (OUT_W, OUT_H),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
           "-preset", "medium",
           "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart",
           "-shortest", out_path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fidx in range(TOTAL_FRAMES):
            frame = render_frame(scenes, fidx)
            proc.stdin.write(frame.tobytes())
            if fidx % 120 == 0:
                print("frame %d/%d" % (fidx, TOTAL_FRAMES), flush=True)
    finally:
        proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        print("ffmpeg failed with code", rc, file=sys.stderr)
        sys.exit(1)
    print("wrote", out_path)


if __name__ == "__main__":
    main()
