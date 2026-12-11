"""Generates voicetype/icon.ico (app icon: a sheet of paper with lines of
text, and a pen lying across it whose top tip is shaped like a
microphone) from scratch with Pillow - no SVG renderer needed.

Run once: venv\\Scripts\\python.exe generate_icon.py
Used by build.ps1 (PyInstaller --icon) and installer.iss.
"""
import math
import os

from PIL import Image, ImageDraw

SIZE = 256
OUT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voicetype", "icon.ico")


def _rotate_point(cx, cy, x, y, angle_deg):
    angle = math.radians(angle_deg)
    dx, dy = x - cx, y - cy
    rx = dx * math.cos(angle) - dy * math.sin(angle)
    ry = dx * math.sin(angle) + dy * math.cos(angle)
    return cx + rx, cy + ry


def _rotated_rect(cx, cy, cx0, cy0, w, h, angle_deg):
    """A rect centered at (cx0, cy0) with size (w, h), rotated by
    angle_deg around (cx, cy) - returns a polygon point list."""
    half_w, half_h = w / 2, h / 2
    corners = [
        (cx0 - half_w, cy0 - half_h),
        (cx0 + half_w, cy0 - half_h),
        (cx0 + half_w, cy0 + half_h),
        (cx0 - half_w, cy0 + half_h),
    ]
    return [_rotate_point(cx, cy, x, y, angle_deg) for x, y in corners]


def main():
    img = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Background: rounded blue square.
    draw.rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=40, fill=(47, 111, 237, 255))

    # Paper, tilted slightly, with a few lines of "text".
    paper_angle = -6
    px0, py0, pw, ph = 48, 54, 120, 152
    pcx, pcy = px0 + pw / 2, py0 + ph / 2
    paper_corners = _rotated_rect(pcx, pcy, pcx, pcy, pw, ph, paper_angle)
    draw.polygon(paper_corners, fill=(200, 200, 200, 255), outline=(150, 150, 150, 255), width=2)

    line_specs = [
        (16, 28, 88, (20, 20, 20, 255)),
        (16, 50, 88, (20, 20, 20, 255)),
        (16, 72, 64, (20, 20, 20, 255)),
        (16, 94, 76, (20, 20, 20, 255)),
        (16, 116, 52, (20, 20, 20, 255)),
    ]
    for lx, ly, lw, color in line_specs:
        x0, y0 = px0 + lx, py0 + ly
        x1, y1 = x0 + lw, y0 + 8
        corners = _rotated_rect(pcx, pcy, (x0 + x1) / 2, (y0 + y1) / 2, lw, 8, paper_angle)
        draw.polygon(corners, fill=color)

    # Pen, diagonal across the paper, tip (mic) at the top-right.
    pen_angle = 42
    cx, cy = 128, 128

    def pen_part(cx0, cy0, w, h, fill):
        corners = _rotated_rect(cx, cy, cx0, cy0, w, h, pen_angle)
        draw.polygon(corners, fill=fill)

    pen_part(128, 112, 12, 128, (242, 183, 5, 255))   # yellow barrel
    pen_part(128, 165, 12, 30, (138, 90, 31, 255))    # brown tip base
    # Nib (triangle) at the bottom end of the pen.
    nib = [_rotate_point(cx, cy, x, y, pen_angle) for x, y in [(122, 180), (134, 180), (128, 198)]]
    draw.polygon(nib, fill=(46, 46, 46, 255))

    # Vintage (1950s radio-style) microphone at the top end of the pen:
    # a round mesh head on a narrow neck/stand, not a modern capsule mic.
    pen_part(128, 70, 18, 20, (74, 74, 74, 255))      # stand/neck
    pen_part(128, 58, 26, 8, (200, 200, 200, 255))    # collar ring under the head
    head_center = _rotate_point(cx, cy, 128, 34, pen_angle)
    head_r = 22
    draw.ellipse(
        [head_center[0] - head_r, head_center[1] - head_r, head_center[0] + head_r, head_center[1] + head_r],
        fill=(224, 224, 224, 255), outline=(110, 110, 110, 255), width=2,
    )
    # Horizontal mesh/grille lines across the head (rotated with the pen).
    for dy in (-12, -4, 4, 12):
        pen_part(128, 34 + dy, 36, 2, (150, 150, 150, 255))
    # Vertical mesh seam down the middle.
    pen_part(128, 34, 2, 36, (150, 150, 150, 255))

    img.save(OUT_PATH, format="ICO", sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
    print(f"Ikon disimpan di {OUT_PATH}")


if __name__ == "__main__":
    main()
