#!/usr/bin/env python3
"""Generate the SoundDial app icon."""

import math
import os
import subprocess
import sys
from PIL import Image, ImageDraw

SIZE = 1024
CENTER = SIZE // 2


def draw_icon():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = 40
    draw.ellipse([pad, pad, SIZE - pad, SIZE - pad], fill="#1a1a20", outline="#2a2a34", width=8)

    ring_pad = 100
    draw.ellipse([ring_pad, ring_pad, SIZE - ring_pad, SIZE - ring_pad],
                 fill="#222230", outline="#333344", width=4)

    # Volume arc
    arc_pad = 140
    vol = 0.75
    draw.arc([arc_pad, arc_pad, SIZE - arc_pad, SIZE - arc_pad],
             start=-45, end=225, fill="#2a2a34", width=24)
    end_angle = 225 - vol * 270
    draw.arc([arc_pad, arc_pad, SIZE - arc_pad, SIZE - arc_pad],
             start=end_angle, end=225, fill="#c8432e", width=24)

    # Inner knob
    inner_pad = 220
    draw.ellipse([inner_pad, inner_pad, SIZE - inner_pad, SIZE - inner_pad],
                 fill="#2c2c38", outline="#3a3a48", width=3)

    # Pointer
    angle_rad = math.radians(225 - vol * 270)
    p_inner, p_outer = 80, 320
    px1 = CENTER + p_inner * math.cos(angle_rad)
    py1 = CENTER - p_inner * math.sin(angle_rad)
    px2 = CENTER + p_outer * math.cos(angle_rad)
    py2 = CENTER - p_outer * math.sin(angle_rad)
    draw.line([px1, py1, px2, py2], fill="#c8432e", width=16)

    # Center dot
    dot_r = 24
    draw.ellipse([CENTER - dot_r, CENTER - dot_r, CENTER + dot_r, CENTER + dot_r], fill="#3a3a48")

    # Tick marks
    for i in range(28):
        frac = i / 27
        angle = 225 - i * (270 / 27)
        rad = math.radians(angle)
        r_outer = (SIZE // 2) - 80
        r_inner = r_outer - (20 if i % 9 == 0 else 10)
        x1 = CENTER + r_inner * math.cos(rad)
        y1 = CENTER - r_inner * math.sin(rad)
        x2 = CENTER + r_outer * math.cos(rad)
        y2 = CENTER - r_outer * math.sin(rad)
        color = "#c8432e" if frac <= vol else "#2a2a34"
        w = 6 if i % 9 == 0 else 3
        draw.line([x1, y1, x2, y2], fill=color, width=w)

    return img


def create_icns(img, output_dir):
    iconset_dir = os.path.join(output_dir, "SoundDial.iconset")
    os.makedirs(iconset_dir, exist_ok=True)

    for s in [16, 32, 64, 128, 256, 512]:
        img.resize((s, s), Image.LANCZOS).save(
            os.path.join(iconset_dir, f"icon_{s}x{s}.png"))
        img.resize((s * 2, s * 2), Image.LANCZOS).save(
            os.path.join(iconset_dir, f"icon_{s}x{s}@2x.png"))

    img.resize((1024, 1024), Image.LANCZOS).save(
        os.path.join(iconset_dir, "icon_512x512@2x.png"))

    icns_path = os.path.join(output_dir, "SoundDial.icns")
    subprocess.run(["iconutil", "-c", "icns", iconset_dir, "-o", icns_path], capture_output=True)
    subprocess.run(["rm", "-rf", iconset_dir])
    return icns_path


if __name__ == "__main__":
    output = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__))
    img = draw_icon()
    path = create_icns(img, output)
    print(f"Icon created: {path}")
