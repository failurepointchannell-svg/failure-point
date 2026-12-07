"""Renders 1920x1080 scene images from visual specs (pure PIL, no external assets)."""
import math, random
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H = 1920, 1080
BG = (9, 12, 20)
FG = (236, 238, 242)
MUTED = (140, 148, 165)
ACC = (255, 112, 32)
RED = (235, 64, 52)
BLUE = (80, 160, 255)
GREEN = (70, 200, 120)

F = "/usr/share/fonts/opentype/inter/"
def font(size, w="Bold"):
    return ImageFont.truetype(F + f"Inter-{w}.otf", size)
def mono(size):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", size)

def base(alert=False):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # subtle radial glow
    glow = Image.new("RGB", (W, H), BG)
    gd = ImageDraw.Draw(glow)
    col = (60, 18, 10) if alert else (18, 28, 52)
    gd.ellipse((W*0.15, -H*0.3, W*0.85, H*0.9), fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    im = Image.blend(im, glow, 0.9)
    d = ImageDraw.Draw(im)
    # grid
    for x in range(0, W, 120):
        d.line([(x, 0), (x, H)], fill=(18, 22, 34), width=1)
    for y in range(0, H, 120):
        d.line([(0, y), (W, y)], fill=(18, 22, 34), width=1)
    # film grain
    rnd = random.Random(7)
    for _ in range(9000):
        x, y = rnd.randrange(W), rnd.randrange(H)
        v = rnd.randrange(20, 45)
        d.point((x, y), fill=(v, v, v + 5))
    return im, d

def center_text(d, y, text, f, fill=FG, maxw=1600):
    # wrap
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > maxw and cur:
            lines.append(cur); cur = w
        else:
            cur = t
    if cur: lines.append(cur)
    lh = f.size * 1.18
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        d.text(((W - tw) / 2, y + i * lh), ln, font=f, fill=fill)
    return y + len(lines) * lh

def title(s):
    al = s.get("alert")
    im, d = base(al)
    y = 380 if s.get("small") else 470
    y = center_text(d, y, s["big"], font(124, "ExtraBold"), ACC if al else FG)
    if s.get("small"):
        center_text(d, y + 30, s["small"], font(44, "Medium"), MUTED)
    return im

def stat(s):
    al = s.get("alert")
    im, d = base(al)
    y = center_text(d, 330, s["big"], font(190, "ExtraBold"), ACC if al else FG)
    center_text(d, y + 30, s["small"], font(46, "Medium"), MUTED)
    return im

def timer(s):
    al = s.get("alert")
    im, d = base(al)
    f = mono(220)
    t = s["v"]; tw = d.textlength(t, font=f)
    d.text(((W - tw) / 2, 380), t, font=f, fill=RED if al else FG)
    if s.get("small"):
        center_text(d, 680, s["small"], font(44, "SemiBold"), ACC if al else MUTED)
    if al:
        d.rectangle((40, 40, W - 40, H - 40), outline=RED, width=6)
    return im

def draw_rocket(d, cx, base_y, scale=1.0, angle=0.0, col=FG):
    # simple Ariane-5-like silhouette: core + two boosters
    def rot(pts):
        a = math.radians(angle)
        return [(cx + (x * math.cos(a) - y * math.sin(a)) * scale,
                 base_y + (x * math.sin(a) + y * math.cos(a)) * scale) for x, y in pts]
    core = [(-28, 0), (28, 0), (28, -380), (0, -450), (-28, -380)]
    b1 = [(-70, 10), (-34, 10), (-34, -230), (-52, -270), (-70, -230)]
    b2 = [(34, 10), (70, 10), (70, -230), (52, -270), (34, -230)]
    for p in (core, b1, b2):
        d.polygon(rot(p), fill=col)
    d.polygon(rot([(-18, 0), (18, 0), (26, 30), (-26, 30)]), fill=MUTED)

def rocket(s):
    im, d = base()
    draw_rocket(d, 560, 900, 1.5)
    d.text((900, 380), s["label"], font=font(120, "ExtraBold"), fill=FG)
    d.text((905, 530), s["sub"], font=font(46, "Medium"), fill=MUTED)
    d.line([(905, 620), (1500, 620)], fill=ACC, width=6)
    return im

def sats(s):
    im, d = base()
    cx, cy = W / 2, 430
    pts = [(cx, cy - 200), (cx - 230, cy + 120), (cx + 230, cy + 120), (cx + 40, cy + 20)]
    for i in range(4):
        for j in range(i + 1, 4):
            d.line([pts[i], pts[j]], fill=(60, 80, 120), width=3)
    for x, y in pts:
        d.ellipse((x - 34, y - 22, x + 34, y + 22), fill=FG)
        d.rectangle((x - 90, y - 8, x - 40, y + 8), fill=BLUE)
        d.rectangle((x + 40, y - 8, x + 90, y + 8), fill=BLUE)
    center_text(d, 760, s["small"], font(46, "SemiBold"), FG)
    return im

def location(s):
    im, d = base()
    cx, cy, r = 600, 540, 330
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(70, 90, 130), width=4)
    for k in range(-2, 3):
        rr = r * math.cos(math.radians(k * 25))
        yy = cy + r * math.sin(math.radians(k * 25))
        d.line([(cx - rr, yy), (cx + rr, yy)], fill=(40, 55, 85), width=2)
        ww = abs(r * math.sin(math.radians(k * 30)))
        d.ellipse((cx - ww, cy - r, cx + ww, cy + r), outline=(40, 55, 85), width=2)
    px, py = cx + 40, cy - 20
    d.ellipse((px - 18, py - 18, px + 18, py + 18), fill=ACC)
    d.ellipse((px - 45, py - 45, px + 45, py + 45), outline=ACC, width=4)
    d.text((1050, 420), s["big"], font=font(130, "ExtraBold"), fill=FG)
    d.text((1056, 580), s["small"], font=font(44, "Medium"), fill=MUTED)
    return im

def traj(s):
    im, d = base(s.get("dev", 0) > 0.5)
    gx0, gy0 = 200, 860
    d.line([(gx0, gy0), (1750, gy0)], fill=MUTED, width=3)
    d.text((gx0, gy0 + 20), "LAUNCH PAD", font=font(30, "SemiBold"), fill=MUTED)
    # nominal path
    nom = [(gx0 + 200 + 1300 * (t ** 1.6), gy0 - 800 * t) for t in [i / 60 for i in range(61)]]
    d.line(nom, fill=(60, 80, 120), width=5)
    upto = s.get("upto", 1.0)
    n = int(60 * upto)
    path = nom[: n + 1]
    if s.get("dev", 0) > 0.5:
        k = int(60 * 0.62)
        path = nom[: k + 1]
        x, y = path[-1]
        for i in range(1, 9):
            x += 22 + i * 2; y += -14 + i * 3
            path.append((x, y))
    d.line(path, fill=GREEN if s.get("dev", 0) < 0.5 else RED, width=8)
    if s.get("ghost"):
        d.text((1150, 160), "COMPUTER THINKS:  \"OFF COURSE!\"", font=font(44, "Bold"), fill=ACC)
        d.text((1150, 220), "REALITY:  on course", font=font(40, "Medium"), fill=GREEN)
    x, y = path[-1]
    ang = 20 if s.get("dev", 0) < 0.5 else 75
    draw_rocket(d, x, y + 40, 0.18, ang, FG)
    if s.get("dev", 0) > 0.5 and not s.get("ghost"):
        for i in range(14):
            a = random.Random(i).uniform(0, 6.28); rr = random.Random(i + 50).uniform(30, 110)
            d.ellipse((x + rr * math.cos(a) - 8, y + rr * math.sin(a) - 8, x + rr * math.cos(a) + 8, y + rr * math.sin(a) + 8), fill=ACC)
    return im

def box(d, xy, label, sub, col, fill=(20, 26, 40)):
    d.rounded_rectangle(xy, radius=24, fill=fill, outline=col, width=5)
    x0, y0, x1, y1 = xy
    f = font(46, "Bold"); tw = d.textlength(label, font=f)
    d.text(((x0 + x1) / 2 - tw / 2, y0 + 50), label, font=f, fill=FG)
    f2 = font(30, "Medium"); tw = d.textlength(sub, font=f2)
    d.text(((x0 + x1) / 2 - tw / 2, y0 + 115), sub, font=f2, fill=col)

def arrow(d, a, b, col, w=6):
    d.line([a, b], fill=col, width=w)
    ang = math.atan2(b[1] - a[1], b[0] - a[0])
    p1 = (b[0] - 26 * math.cos(ang - 0.4), b[1] - 26 * math.sin(ang - 0.4))
    p2 = (b[0] - 26 * math.cos(ang + 0.4), b[1] - 26 * math.sin(ang + 0.4))
    d.polygon([b, p1, p2], fill=col)

def sri(s):
    st = s["state"]
    im, d = base(st in ("bothdown", "misread"))
    if st == "intro":
        box(d, (660, 330, 1260, 560), "INERTIAL REFERENCE", "gyroscopes + accelerometers", BLUE)
        center_text(d, 680, "the rocket's \"inner ear\"", font(56, "SemiBold"), FG)
        return im
    a_col = BLUE; b_col = MUTED; a_sub = "ACTIVE"; b_sub = "HOT STANDBY"
    if st == "error": b_col = RED; b_sub = "OPERAND ERROR"
    if st in ("bothdown", "diag", "misread"):
        a_col = RED; b_col = RED; a_sub = "SHUT DOWN"; b_sub = "SHUT DOWN"
    box(d, (180, 200, 720, 430), "SRI 1", a_sub, a_col)
    box(d, (180, 620, 720, 850), "SRI 2", b_sub, b_col)
    if st != "intro" and st != "two":
        box(d, (1200, 410, 1740, 640), "FLIGHT COMPUTER", "steers the nozzles", ACC if st == "misread" else BLUE)
        lc = ACC if st in ("diag", "misread") else BLUE
        arrow(d, (720, 315), (1200, 500), lc)
        arrow(d, (720, 735), (1200, 560), MUTED)
    if st == "same":
        center_text(d, 880, "same hardware · same software", font(48, "Bold"), ACC)
    if st == "two":
        center_text(d, 880, "two identical units for redundancy", font(48, "SemiBold"), FG)
    if st == "diag":
        d.text((780, 240), "0101 1110 0011 ...", font=mono(44), fill=ACC)
        d.text((780, 300), "diagnostic message", font=font(32, "Medium"), fill=MUTED)
    if st == "misread":
        d.text((1210, 680), "reads it as", font=font(34, "Medium"), fill=MUTED)
        d.text((1210, 725), "FLIGHT DATA", font=font(58, "ExtraBold"), fill=RED)
    if st == "bothdown":
        center_text(d, 880, "SRI 2 fails ·  ~0.05 s later SRI 1 fails", font(44, "SemiBold"), RED)
    if st == "error":
        center_text(d, 880, "rule: on error → report and shut down", font(44, "SemiBold"), FG)
    return im

def bits(s):
    st = s["stage"]
    im, d = base(st == 2)
    # 64-bit bar
    x0, y0 = 260, 300
    cell = 22
    d.text((x0, y0 - 70), "64-BIT FLOATING POINT  ·  horizontal bias (BH)", font=font(38, "SemiBold"), fill=FG)
    for i in range(64):
        c = BLUE if i < 12 else (50, 90, 150)
        d.rectangle((x0 + i * cell, y0, x0 + i * cell + cell - 4, y0 + 70), fill=c)
    if st >= 1:
        y1 = 620
        d.text((x0, y1 - 70), "16-BIT SIGNED INTEGER", font=font(38, "SemiBold"), fill=FG)
        bx0 = x0 + 24 * cell
        for i in range(16):
            d.rectangle((bx0 + i * cell, y1, bx0 + i * cell + cell - 4, y1 + 70), fill=GREEN if st == 1 else RED)
        arrow(d, (x0 + 32 * cell, y0 + 85), (x0 + 32 * cell, y1 - 20), ACC if st == 2 else MUTED)
    if st == 2:
        center_text(d, 830, "OVERFLOW", font(110, "ExtraBold"), RED)
    return im

def rng(s):
    im, d = base()
    center_text(d, 260, "a 16-bit signed integer holds", font(50, "Medium"), MUTED)
    f = mono(110)
    t = "−32,768 … 32,767"
    tw = d.textlength(t, font=f)
    d.text(((W - tw) / 2, 400), t, font=f, fill=FG)
    d.line([(260, 700), (1660, 700)], fill=GREEN, width=10)
    d.line([(1660, 700), (1800, 700)], fill=RED, width=10)
    d.text((1580, 730), "doesn't fit →", font=font(36, "SemiBold"), fill=RED)
    return im

def code(s):
    im, d = base()
    d.rounded_rectangle((260, 220, 1660, 860), radius=24, fill=(14, 18, 28), outline=(50, 60, 85), width=3)
    lines = [
        ("-- illustrative pseudocode, not the original source", MUTED),
        ("", FG),
        ("vertical_bias   := protect(to_int16(VB));", FG),
        ("horizontal_bias := to_int16(BH);   -- unprotected", ACC),
        ("", FG),
        ("-- assumption: BH stays small", MUTED),
        ("-- true on Ariane 4. false on Ariane 5.", RED),
    ]
    for i, (t, c) in enumerate(lines):
        d.text((320, 290 + i * 72), t, font=mono(40), fill=c)
    return im

def doc(s):
    im, d = base()
    d.rectangle((640, 120, 1280, 960), fill=(232, 230, 222))
    d.text((690, 190), s["big"], font=font(34, "ExtraBold"), fill=(20, 20, 20))
    d.text((690, 245), s["small"], font=font(24, "Medium"), fill=(70, 70, 70))
    rnd = random.Random(3)
    for i in range(22):
        w = rnd.randint(380, 520)
        d.rectangle((690, 320 + i * 27, 690 + w, 332 + i * 27), fill=(160, 158, 150))
    return im

def compare(s):
    im, d = base()
    center_text(d, 150, "horizontal velocity build-up, early flight", font(46, "SemiBold"), MUTED)
    d.text((240, 400), "ARIANE 4", font=font(52, "Bold"), fill=FG)
    d.rectangle((600, 400, 600 + 220, 470), fill=BLUE)
    d.text((240, 620), "ARIANE 5", font=font(52, "Bold"), fill=FG)
    d.rectangle((600, 620, 600 + 1100, 690), fill=ACC)
    d.text((1460, 720), "≈ 5×", font=font(90, "ExtraBold"), fill=ACC)
    return im

LESSONS = ["Turn off functions not needed in flight", "Test with real trajectory data",
           "Don't let a software error kill a working sensor", "Specify real limits for every value"]
def lessons(s):
    im, d = base()
    d.text((240, 160), "INQUIRY BOARD · KEY LESSONS", font=font(46, "Bold"), fill=ACC)
    for i, t in enumerate(LESSONS):
        on = i < s["n"]
        y = 300 + i * 150
        d.rounded_rectangle((240, y, 300, y + 60), radius=10, outline=GREEN if on else MUTED, width=5)
        if on:
            d.line([(252, y + 30), (268, y + 48), (292, y + 12)], fill=GREEN, width=7)
        d.text((340, y), t, font=font(50, "SemiBold"), fill=FG if on else MUTED)
    return im

R = {"title": title, "stat": stat, "timer": timer, "rocket": rocket, "sats": sats, "location": location,
     "traj": traj, "sri": sri, "bits": bits, "range": rng, "code": code, "doc": doc, "compare": compare,
     "lessons": lessons}

def render(spec):
    return R[spec["t"]](spec)
