"""Failure Point branding: logo (profile picture), YouTube banner, watermark."""
import os, sys, math, random
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import font, base, FG, ACC, BG, MUTED

def mark(d, cx, cy, s, width):
    """The mark: a rising line that breaks sharply at the 'failure point' (orange dot)."""
    p0 = (cx - 0.62 * s, cy + 0.42 * s)
    p1 = (cx + 0.05 * s, cy - 0.22 * s)       # failure point
    p2 = (cx + 0.30 * s, cy - 0.30 * s)
    p3 = (cx + 0.58 * s, cy + 0.08 * s)       # breaks and falls
    d.line([p0, p1], fill=FG, width=width, joint="curve")
    d.line([p1, p2, p3], fill=ACC, width=width, joint="curve")
    for p in (p0, p3):
        d.ellipse((p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2), fill=FG if p == p0 else ACC)
    r = width * 1.25
    d.ellipse((p1[0] - r, p1[1] - r, p1[0] + r, p1[1] + r), fill=ACC)
    d.ellipse((p1[0] - r * 2.2, p1[1] - r * 2.2, p1[0] + r * 2.2, p1[1] + r * 2.2), outline=ACC, width=max(3, width // 4))

def glow_bg(w, h, col=(18, 28, 52), strength=0.9):
    im = Image.new("RGB", (w, h), BG)
    g = Image.new("RGB", (w, h), BG)
    ImageDraw.Draw(g).ellipse((w * 0.1, h * -0.2, w * 0.9, h * 0.9), fill=col)
    g = g.filter(ImageFilter.GaussianBlur(min(w, h) // 5))
    return Image.blend(im, g, strength)

def make_all(OUT):
    # --- logo / profile picture (circle-safe) ---
    S = 1024
    logo = glow_bg(S, S)
    d = ImageDraw.Draw(logo)
    mark(d, S / 2 - 10, S / 2 - 30, 520, 44)
    f = font(92, "ExtraBold")
    t = "FP"
    d.text(((S - d.textlength(t, font=f)) / 2, 720), t, font=f, fill=FG)
    logo.save(f"{OUT}/logo_profile_1024.png")
    logo.resize((800, 800), Image.LANCZOS).save(f"{OUT}/logo_profile_800.png")
    # preview with circle crop
    m = Image.new("L", (S, S), 0); ImageDraw.Draw(m).ellipse((0, 0, S, S), fill=255)
    prev = Image.new("RGB", (S, S), (255, 255, 255)); prev.paste(logo, (0, 0), m)


    # --- YouTube banner 2560x1440, safe area 1546x423 centered ---
    W, H = 2560, 1440
    b = glow_bg(W, H, (40, 20, 14), 0.8)
    d = ImageDraw.Draw(b)
    for x in range(0, W, 120): d.line([(x, 0), (x, H)], fill=(20, 24, 36))
    for y in range(0, H, 120): d.line([(0, y), (W, y)], fill=(20, 24, 36))
    # faint trajectory across the full width (decorative, outside safe area is fine)
    pts = [(W * t, H * 0.97 - H * 0.30 * (t ** 1.4)) for t in [i / 80 for i in range(0, 68)]]
    x, y = pts[-1]
    d.line(pts, fill=(70, 80, 105), width=6)
    d.line([(x, y), (x + 120, y - 10), (x + 260, y + 120)], fill=(150, 70, 30), width=6)
    sx0, sy0 = (W - 1546) / 2, (H - 423) / 2
    mark(d, sx0 + 175, H / 2, 210, 20)
    d.text((sx0 + 360, sy0 + 60), "FAILURE POINT", font=font(150, "ExtraBold"), fill=FG)
    d.text((sx0 + 366, sy0 + 245), "How things break, explained.", font=font(62, "Medium"), fill=MUTED)
    d.text((sx0 + 366, sy0 + 330), "NEW DOCUMENTARY EVERY WEEK", font=font(40, "Bold"), fill=ACC)
    b.save(f"{OUT}/youtube_banner_2560x1440.png")


    # --- video watermark (transparent) ---
    wm = Image.new("RGBA", (420, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(wm)
    mark(d, 45, 48, 70, 7)
    d.text((95, 22), "FAILURE POINT", font=font(38, "ExtraBold"), fill=FG + (255,))
    a = wm.split()[3].point(lambda v: int(v * 0.8)); wm.putalpha(a)
    wm.save(f"{OUT}/video_watermark.png")

def endscreen(OUT):
    im, d = base()
    logo = Image.open(f"{OUT}/logo_profile_800.png").resize((300, 300))
    m = Image.new("L", (300, 300), 0); ImageDraw.Draw(m).ellipse((0, 0, 300, 300), fill=255)
    im.paste(logo, (1380, 240), m)
    f = font(56, "ExtraBold"); t = "FAILURE POINT"; d.text((1530 - d.textlength(t, font=f) / 2, 570), t, font=f, fill=FG)
    f2 = font(40, "Medium"); t = "@FailurePointts"; d.text((1530 - d.textlength(t, font=f2) / 2, 650), t, font=f2, fill=ACC)
    d.rounded_rectangle((150, 240, 1150, 800), radius=20, outline=(50, 60, 85), width=4)
    d.text((150, 170), "WATCH NEXT", font=font(44, "SemiBold"), fill=MUTED)
    im.save(f"{OUT}/endscreen.png")


def ensure_assets(OUT):
    """Generate branding assets into OUT if missing; return paths used by the build."""
    OUT = os.path.abspath(OUT)
    os.makedirs(OUT, exist_ok=True)
    if not os.path.exists(f"{OUT}/video_watermark.png"):
        make_all(OUT)
    if not os.path.exists(f"{OUT}/endscreen.png"):
        endscreen(OUT)
    return {"watermark": f"{OUT}/video_watermark.png", "endscreen": f"{OUT}/endscreen.png"}


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "assets")
    make_all(out); endscreen(out)
