"""Builds one episode: long video (16:9) + Shorts (9:16), thumbnail and a manifest for publishing.

Usage: python pipeline/build.py episodes/0001-ariane-5.json out/
"""
import os, sys, json, subprocess, tempfile, random
import numpy as np, soundfile as sf
from PIL import Image, ImageFilter, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from render import render, base, font, draw_rocket, FG, ACC, RED, MUTED
from tts import tts, backend, SR
import brand

EP = json.load(open(sys.argv[1]))
OUT = sys.argv[2]
WORK = tempfile.mkdtemp(prefix="fp_")
os.makedirs(OUT, exist_ok=True)
FPS = 30
ASSETS = brand.ensure_assets(os.path.join(HERE, "..", "assets"))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-2000:]); raise SystemExit(1)

def clip(img_path, dur, out, w, h, z0=1.0, z1=1.12, shake=False, flash=False):
    n = max(1, int(round(dur * FPS)))
    z = f"{z0}+({z1}-{z0})*on/{n}"
    sx = "+8*sin(on*2.1)" if shake else ""
    sy = "+6*cos(on*2.7)" if shake else ""
    vf = (f"scale={int(w*1.5)}:{int(h*1.5)},zoompan=z='{z}':x='iw/2-(iw/zoom/2){sx}':y='ih/2-(ih/zoom/2){sy}'"
          f":d={n}:s={w}x{h}:fps={FPS}")
    if flash:
        vf += ",fade=t=in:st=0:d=0.18:color=white"
    vf += ",format=yuv420p"
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", img_path, "-vf", vf, "-frames:v", str(n),
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", out])
    return n / FPS

def ass_time(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def chunks(text, maxw):
    ws = text.split(); out = []
    while ws:
        out.append(" ".join(ws[:maxw])); ws = ws[maxw:]
    if len(out) > 1 and len(out[-1].split()) <= 2:
        last = out.pop(); out[-1] += " " + last
    return out

def write_ass(events, path, resx, resy, size, marginv, maxw):
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {resx}
PlayResY: {resy}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter ExtraBold,{size},&H00FFFFFF,&H000000FF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,7,3,2,60,60,{marginv},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for start, dur, text in events:
        words = text.split()
        wts = [len(x) + 3 for x in words]
        tot = sum(wts)
        times = []; t = start
        for wt in wts:
            times.append((t, t + dur * wt / tot)); t += dur * wt / tot
        for g in range(0, len(words), maxw):
            grp = list(range(g, min(g + maxw, len(words))))
            for j in grp:
                a, b = times[j]
                if j == grp[-1] and g + maxw < len(words): pass
                parts = []
                for k in grp:
                    wd = words[k].upper()
                    if k == j:
                        parts.append("{\\c&H00D7FF&\\fscx112\\fscy112}" + wd + "{\\c&HFFFFFF&\\fscx100\\fscy100}")
                    else:
                        parts.append(wd)
                pop = "{\\fscx85\\fscy85\\t(0,90,\\fscx100\\fscy100)}" if j == grp[0] else ""
                lines.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{pop}" + " ".join(parts))
    open(path, "w").write(hdr + "\n".join(lines) + "\n")

def music(total, path):
    # ambient drone: low minor chord with slow swells + filtered noise
    t = np.arange(int(total * SR)) / SR
    sig = np.zeros_like(t)
    for f, a in [(55, 0.5), (65.4, 0.3), (82.4, 0.3), (110, 0.15), (164.8, 0.06)]:
        sig += a * np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.05 * t))
    sig *= 0.6 + 0.4 * np.sin(2 * np.pi * t / 23.0) ** 2
    noise = np.random.default_rng(1).standard_normal(len(t))
    k = 400; noise = np.convolve(noise, np.ones(k) / k, mode="same") * 3
    sig += noise
    fade = np.minimum(1, np.minimum(t / 3, (total - t) / 3))
    sig = sig / np.max(np.abs(sig)) * 0.07 * fade
    sf.write(path, sig, SR)

def sfx_whoosh(n):
    t = np.arange(n) / SR
    noise = np.random.default_rng(n).standard_normal(n)
    env = np.sin(np.pi * t / t[-1]) ** 2
    # crude band sweep: difference of moving averages with changing width
    k = 12; lp = np.convolve(noise, np.ones(k) / k, mode="same")
    return (noise - lp) * env * 0.25

def sfx_boom(n):
    t = np.arange(n) / SR
    f = 70 * np.exp(-t * 3) + 35
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 4) * 0.9

def assemble(items, name, w, h, vertical=False, hook=None):
    """items: list of (spec, text, pause_after, scene_start)."""
    audio, events, clips, t = [], [], [], 0.0
    fx = []  # (time, kind)
    for i, (spec, text, pause, first) in enumerate(items):
        a = tts(text)
        seg = np.concatenate([np.zeros(int(0.04 * SR)), a, np.zeros(int(pause * SR))])
        dur = len(seg) / SR
        img = render(spec)
        if vertical:
            img = verticalize(img, hook)
        ip = f"{WORK}/{name}_{i:03d}.png"; img.save(ip)
        alert = bool(spec.get("alert")) or spec.get("dev", 0) > 0.5 or spec.get("stage") == 2
        shots = [(dur, 1.0, 1.10)] if dur < 3.2 else [(dur * 0.5, 1.0, 1.08), (dur * 0.5, 1.22, 1.30)]
        if i % 2: shots = [(d_, z1, z0) for d_, z0, z1 in shots]  # alternate push-in / pull-out
        real = 0.0
        for k, (d_, z0, z1) in enumerate(shots):
            cp = f"{WORK}/{name}_{i:03d}_{k}.mp4"
            real += clip(ip, d_, cp, w, h, z0, z1, shake=alert and k == 0, flash=(first and k == 0) or (alert and k == 0))
            clips.append(cp)
        if first or alert: fx.append((t, "boom" if alert else "whoosh"))
        n = int(round(real * SR))
        seg = np.pad(seg, (0, max(0, n - len(seg))))[:n]
        events.append((t + 0.04, len(a) / SR, text))
        audio.append(seg); t += real
    voice = np.concatenate(audio)
    fxa = np.zeros_like(voice)
    for ft, kind in fx:
        st = max(0, int((ft - 0.15) * SR)) if kind == "whoosh" else int(ft * SR)
        snd = sfx_whoosh(int(0.45 * SR)) if kind == "whoosh" else sfx_boom(int(0.9 * SR))
        e = min(len(fxa), st + len(snd)); fxa[st:e] += snd[: e - st]
    sf.write(f"{WORK}/{name}_voice.wav", voice, SR)
    sf.write(f"{WORK}/{name}_fx.wav", fxa * 0.5, SR)
    music(t, f"{WORK}/{name}_music.wav")
    with open(f"{WORK}/{name}_list.txt", "w") as f:
        for c in clips: f.write(f"file '{c}'\n")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{WORK}/{name}_list.txt",
         "-c", "copy", f"{WORK}/{name}_silent.mp4"])
    ass = f"{WORK}/{name}.ass"
    if vertical:
        write_ass(events, ass, w, h, 92, 400, 3)
    else:
        write_ass(events, ass, w, h, 78, 70, 3)
    out = f"{WORK if not vertical else OUT}/{name}.mp4"
    vf = f"ass={ass}:fontsdir=/usr/share/fonts/opentype/inter"
    if vertical:
        # retention progress bar at the bottom
        pass
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{WORK}/{name}_silent.mp4", "-i", f"{WORK}/{name}_voice.wav",
         "-i", f"{WORK}/{name}_music.wav", "-i", f"{WORK}/{name}_fx.wav", "-i", ASSETS["watermark"],
         "-filter_complex",
         "[1:a][2:a][3:a]amix=inputs=3:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a];"
         + (f"[4:v]scale=480:-1[wm];color=c=0xFF7020:s=1080x18:r=30[bar];[0:v][wm]overlay=(W-w)/2:430,{vf}[v1];[v1][bar]overlay=x='-w+w*t/{t:.2f}':y=H-18:shortest=1[v]" if vertical else f"[0:v][4:v]overlay=W-w-40:36,{vf}[v]"),
         "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
         "-movflags", "+faststart", out])
    print(name, round(t, 1), "s")
    return out, t, events

def verticalize(img, hook):
    V = Image.new("RGB", (1080, 1920))
    bg = img.resize((3413, 1920)).crop((1166, 0, 2246, 1920)).filter(ImageFilter.GaussianBlur(40))
    bg = Image.eval(bg, lambda v: int(v * 0.45))
    V.paste(bg, (0, 0))
    fg = img.resize((1296, 729)).crop((108, 0, 1188, 729))
    V.paste(fg, (0, 540))
    d = ImageDraw.Draw(V)
    if hook:
        f = font(96, "ExtraBold")
        tw = d.textlength(hook, font=f)
        d.rectangle(((1080 - tw) / 2 - 30, 250, (1080 + tw) / 2 + 30, 380), fill=ACC)
        d.text(((1080 - tw) / 2, 260), hook, font=f, fill=(10, 10, 10))
    return V

def endscreen_clip():
    p = f"{WORK}/end.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-i", ASSETS["endscreen"], "-f", "lavfi", "-i",
         "sine=frequency=55:sample_rate=48000", "-filter_complex",
         "[1:a]volume=0.05,afade=t=in:d=1,afade=t=out:st=8:d=2,aformat=channel_layouts=stereo[a]",
         "-map", "0:v", "-map", "[a]", "-t", "10", "-r", "30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", p])
    return p

def thumbnail(cfg, path):
    im, d = base(True)
    im = im.resize((1280, 720)); d = ImageDraw.Draw(im)
    draw_rocket(d, 1050, 650, 1.05, 35, FG)
    for k in range(40):
        r = random.Random(k); x = 1050 + r.uniform(-260, 120); y = 300 + r.uniform(-160, 200); s_ = r.uniform(6, 26)
        d.ellipse((x - s_, y - s_, x + s_, y + s_), fill=ACC if k % 3 else RED)
    d.text((60, 120), cfg["line1"], font=font(170, "ExtraBold"), fill=FG)
    d.text((60, 300), cfg["line2"], font=font(130, "ExtraBold"), fill=FG)
    f = font(110, "ExtraBold"); w = d.textlength(cfg["badge"], font=f)
    d.rectangle((60, 480, 110 + w, 610), fill=ACC)
    d.text((85, 488), cfg["badge"], font=f, fill=(10, 10, 10))
    im.save(path)

def main():
    eid = EP["id"]
    print("TTS backend:", backend())
    items, starts = [], []
    for sc in EP["scenes"]:
        for i, ln in enumerate(sc["lines"]):
            if i == 0: starts.append((sc["id"], len(items)))
            items.append((ln["visual"], ln["text"], 0.45 if i == len(sc["lines"]) - 1 else 0.12, i == 0))
    long_path, total, events = assemble(items, f"{eid}_long", 1920, 1080)
    # append end screen
    final = f"{OUT}/{eid}_long.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", long_path, "-i", endscreen_clip(), "-filter_complex",
         "[0:v][0:a][1:v][1:a]concat=n=2:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
         "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", final])
    os.remove(long_path)
    # chapters from caption event start times
    chapters = []
    for sid, idx in starts:
        t = 0.0 if idx == 0 else events[idx][0] - 0.04
        chapters.append(f"{int(t // 60)}:{int(t % 60):02d} {EP.get('chapters', {}).get(sid, sid)}")
    lut = {sc["id"]: sc["lines"] for sc in EP["scenes"]}
    shorts = []
    for sh in EP["shorts"]:
        its = []
        if sh.get("intro"):
            its.append((sh.get("intro_visual", {"t": "title", "big": "", "small": ""}), sh["intro"], 0.08, True))
        for ref in sh["lines"]:
            ln = lut[ref["scene"]][ref["index"]]
            its.append((ln["visual"], ln["text"], 0.08, False))
        its.append(({"t": "title", "big": "Full story on the channel", "small": "@FailurePointts"}, sh["outro"], 0.5, True))
        p, _, _ = assemble(its, f"{eid}_{sh['name']}", 1080, 1920, vertical=True, hook=sh["hook"])
        shorts.append({"file": os.path.basename(p), "title": sh["title"]})
    thumb = f"{OUT}/{eid}_thumbnail.png"
    thumbnail(EP["thumbnail"], thumb)
    desc = EP["description"] + "\n\nChapters:\n" + "\n".join(chapters) + "\n\nSources:\n" + \
        "\n".join("- " + s_ for s_ in EP.get("sources", [])) + \
        "\n\nNarration is AI-generated. Visuals are illustrative graphics."
    manifest = {"id": eid, "tts": backend(),
                "long": {"file": os.path.basename(final), "title": EP["title"], "description": desc,
                         "tags": EP.get("tags", []), "thumbnail": os.path.basename(thumb)},
                "shorts": shorts}
    json.dump(manifest, open(f"{OUT}/{eid}_manifest.json", "w"), indent=1)
    print(json.dumps(manifest, indent=1)[:1500])

if __name__ == "__main__":
    main()
