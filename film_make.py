# SPDX-License-Identifier: GPL-3.0-or-later
"""Assemble the one-minute demo film from the stills in film_src/ (see film_render.py).
usage: python3 film_make.py [--preview]     -> film_out/AutoEnvironment_Demo.mp4
One encoded file per scene, joined with the concat demuxer; the soundtrack is synthesised here.
"""
import os, sys, subprocess, math, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "film_src")
OUT = os.path.join(HERE, "film_draft" if os.environ.get("FILM_DRAFT") else "film_out")
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1280, 720, 30
BEAT = 12                      # frames per beat at 150 BPM
FD = "/usr/share/fonts/opentype/inter/"
F = lambda name, size: ImageFont.truetype(FD + name, size)
F_NAME, F_REF, F_HUD, F_TITLE, F_SUB = (F("Inter-Bold.otf", 46), F("Inter-Regular.otf", 24), F("Inter-SemiBold.otf", 18),
                                        F("Inter-Bold.otf", 84), F("Inter-Regular.otf", 32))
PRESETS = [("Granite_Coast", "GRANITE COAST", "Lofoten · Land's End"),
           ("Columnar_Basalt", "COLUMNAR BASALT", "Giant's Causeway · Reynisfjara"),
           ("Chalk_Cliffs", "CHALK CLIFFS", "Étretat · Seven Sisters"),
           ("Navajo_Sandstone", "NAVAJO SANDSTONE", "Zion · Lake Powell"),
           ("Tower_Karst", "TOWER KARST", "Hạ Long Bay · Phang Nga")]
PD = {k: (n, r) for k, n, r in PRESETS}
PULLS = {1: "RAISE AN ISLAND", 2: "EXTRUDE A MESA AND A PEAK", 3: "EXTRUDE A SEA CLIFF",
         4: "PUSH OUT AN OVERHANG, SINK A CAVE", 5: "EXTRUDE SEA STACKS"}
BURSTS = {1: ["Granite_Coast", "Tower_Karst"], 2: ["Columnar_Basalt", "Navajo_Sandstone"],
          3: ["Chalk_Cliffs", "Granite_Coast"], 4: ["Navajo_Sandstone", "Tower_Karst"]}
ACCENT = (255, 196, 64)
FZ = 1.14                      # film-camera stills are cropped to hide the far edge of the sea

_cache = {}


def still(name):
    if name not in _cache:
        p = os.path.join(SRC, name + ".png")
        if not os.path.exists(p) and os.environ.get("FILM_DRAFT"):     # draft cut before all stills exist
            im = Image.new("RGB", (960, 540), (70, 74, 82))
            ImageDraw.Draw(im).text((40, 250), name, font=F_SUB, fill=(255, 255, 255))
            _cache[name] = im
            return im
        _cache[name] = Image.open(p).convert("RGB")
    return _cache[name]


def ease(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def frame_from(im, zoom=1.0, cx=0.5, cy=0.5):
    """Cover-fit crop of a still at a zoom factor, centred on (cx, cy) in 0..1."""
    sw, sh = im.size
    cw, ch = sw / zoom, sh / zoom
    x0 = min(max(cx * sw - cw / 2, 0), sw - cw)
    y0 = min(max(cy * sh - ch / 2, 0), sh - ch)
    return im.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def overlay(hud=None, hud_on=False, caption=None, name=None, ref=None, slider=None):
    """Static text layer for a shot (RGBA)."""
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    if name:
        grad = Image.new("L", (1, 220))
        grad.putdata([int(150 * (i / 219) ** 1.6) for i in range(220)])
        ov.paste((0, 0, 0), (0, H - 220, W, H), grad.resize((W, 220)))
        d = ImageDraw.Draw(ov)
        d.rectangle([56, H - 128, 62, H - 52], fill=ACCENT + (255,))
        d.text((80, H - 134), name, font=F_NAME, fill=(255, 255, 255, 255))
        if ref:
            d.text((82, H - 78), ref, font=F_REF, fill=(255, 255, 255, 215))
    if hud:
        top = Image.new("L", (1, 150))
        top.putdata([int(105 * (1 - i / 149) ** 1.5) for i in range(150)])
        shade = Image.new("RGBA", (W, 150), (0, 0, 0, 0))
        shade.putalpha(top.resize((W, 150)))
        ov.alpha_composite(shade, (0, 0))
        d = ImageDraw.Draw(ov)
        tw = d.textlength(hud, font=F_HUD)
        fill = ACCENT + (255,) if hud_on else (255, 255, 255, 40)
        d.rounded_rectangle([56, 44, 56 + tw + 28, 44 + 34], radius=17, fill=fill,
                            outline=None if hud_on else (255, 255, 255, 200), width=2)
        d.text((70, 50), hud, font=F_HUD, fill=(20, 20, 20, 255) if hud_on else (255, 255, 255, 235))
        if caption:
            d.text((56 + tw + 46, 50), caption, font=F_HUD, fill=(255, 255, 255, 235))
    if slider is not None:
        label, v = slider
        x0, x1, y = W - 420, W - 80, 62
        d.text((x0, y - 34), label, font=F_HUD, fill=(255, 255, 255, 240))
        vt = f"{v:.1f}"
        d.text((x1 - d.textlength(vt, font=F_HUD), y - 34), vt, font=F_HUD, fill=(255, 255, 255, 255))
        d.rounded_rectangle([x0, y, x1, y + 8], radius=4, fill=(255, 255, 255, 90))
        d.rounded_rectangle([x0, y, x0 + (x1 - x0) * v + 1, y + 8], radius=4, fill=ACCENT + (255,))
        kx = x0 + (x1 - x0) * v
        d.ellipse([kx - 11, y - 7, kx + 11, y + 15], fill=(255, 255, 255, 255))
    return ov


def comp(base, ov=None, ov_a=1.0, flash=0.0):
    if ov is not None and ov_a > 0:
        if ov_a < 1:
            o = ov.copy()
            o.putalpha(o.getchannel("A").point(lambda a: int(a * ov_a)))
            ov = o
        base = Image.alpha_composite(base.convert("RGBA"), ov).convert("RGB")
    if flash > 0:
        base = Image.blend(base, Image.new("RGB", (W, H), (255, 255, 255)), flash)
    return base


class Scene:
    def __init__(self, name):
        self.name = name
        self.tmp = os.path.join(OUT, name + ".part.mp4")
        self.final = os.path.join(OUT, name + ".mp4")
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                                   "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17",
                                   "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), self.tmp],
                                  stdin=subprocess.PIPE)
        self.n = 0

    def add(self, im):
        self.p.stdin.write(im.tobytes())
        self.n += 1

    def close(self):
        self.p.stdin.close()
        if self.p.wait() != 0:
            raise RuntimeError("ffmpeg failed on " + self.name)
        os.replace(self.tmp, self.final)
        print(f"scene {self.name}: {self.n} frames", flush=True)
        return self.final


def hold(sc, im, n, ov=None, z0=1.0, z1=1.06, cx=0.5, cy=0.5, flash_in=True, ov_fade=4):
    for i in range(n):
        t = i / max(n - 1, 1)
        fr = frame_from(im, z0 + (z1 - z0) * t, cx, cy)
        fl = (0.75, 0.4, 0.15)[i] if flash_in and i < 3 else 0.0
        sc.add(comp(fr, ov, min(1.0, (i + 1) / ov_fade), fl))


def scene_intro():
    sc = Scene("s00_intro")
    im = still("clay_s1_f0")
    n = 8 * BEAT
    for i in range(n):
        fr = frame_from(im, FZ + 0.05 * (1 - i / (n - 1)), 0.5, 1.0).convert("RGBA")
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        a1 = ease(i / 10.0)
        a2 = ease((i - 2 * BEAT) / 8.0)
        t1 = "AutoEnvironment"
        d.text(((W - d.textlength(t1, font=F_TITLE)) / 2, 250), t1, font=F_TITLE, fill=(255, 255, 255, int(255 * a1)))
        t2 = "Pull geometry. Get a world."
        d.text(((W - d.textlength(t2, font=F_SUB)) / 2, 362), t2, font=F_SUB, fill=ACCENT + (int(255 * a2),))
        out = Image.alpha_composite(fr, ov).convert("RGB")
        if i >= n - 4:      # dip toward the first pull
            out = Image.blend(out, frame_from(im, FZ + 0.05 * (1 - i / (n - 1)), 0.5, 1.0), (i - (n - 5)) / 5.0)
        sc.add(out)
    return sc.close()


def scene_stage(S):
    sc = Scene(f"s{S:02d}_stage")
    cap = f"PULL {S} OF 5  ·  {PULLS[S]}"
    ov_clay = overlay(hud="BLOCKOUT", caption=cap)
    for i in range(1, 9):                       # the pull itself, on threes
        fr = frame_from(still(f"clay_s{S}_f{i}"), FZ, 0.5, 1.0)
        for k in range(3):
            sc.add(comp(fr, ov_clay))
    last = still(f"clay_s{S}_f8")
    for i in range(BEAT):                       # beat of anticipation
        sc.add(comp(frame_from(last, FZ + 0.012 * i / BEAT, 0.5, 1.0), ov_clay))
    if S < 5:
        a, b = BURSTS[S]
        ims = {k: still(f"s{S}_{k}") for k in (a, b)}
        for j, k in enumerate((a, b)):          # strobe
            for i in range(6):
                sc.add(comp(frame_from(ims[k], FZ, 0.5, 1.0), overlay(hud="RENDER", hud_on=True), 1.0, 0.7 if i == 0 else 0.0))
        for k in (a, b):
            ov = overlay(hud="RENDER", hud_on=True, caption=cap, name=PD[k][0], ref=PD[k][1])
            hold(sc, ims[k], 4 * BEAT, ov, FZ, FZ + 0.08, 0.5, 1.0)
    else:
        keys = [k for k, _, _ in PRESETS]
        for k in keys[:2]:
            for i in range(6):
                sc.add(comp(frame_from(still(f"s5_{k}"), FZ, 0.5, 1.0), overlay(hud="RENDER", hud_on=True), 1.0, 0.7 if i == 0 else 0.0))
        for k, n in zip(keys, (19, 19, 19, 19, 20)):
            ov = overlay(hud="RENDER", hud_on=True, caption="ONE BLOCKOUT  ·  FIVE GEOLOGIES", name=PD[k][0], ref=PD[k][1])
            hold(sc, still(f"s5_{k}"), n, ov, FZ, FZ + 0.03, 0.5, 1.0, ov_fade=2)
    return sc.close()


def scene_finale(idx):
    k, name, ref = PRESETS[idx]
    sc = Scene(f"s{10 + idx:02d}_finale")
    ov = overlay(hud="RENDER", hud_on=True, caption="SAME BLOCKOUT", name=name, ref=ref)
    hold(sc, still(f"fin_CAM_Hero_{k}"), 5 * BEAT, ov, 1.0, 1.07, 0.42, 0.52)
    hold(sc, still(f"fin_CAM_SeaCave_{k}"), 2 * BEAT, ov, 1.05, 1.0, 0.5, 0.55)
    return sc.close()


ANY = [("cube", "A DEFAULT CUBE", "Tower_Karst"),
       ("plane", "A PLANE WITH A FEW FACES PULLED UP", "Navajo_Sandstone"),
       ("modelled", "A SPHERE, A CUBE AND A CONE", "Chalk_Cliffs")]


def scene_anymesh(idx):
    """The add-on's own workflow: an ordinary mesh as Solid view shows it, then Make Landscape."""
    case, what, k = ANY[idx]
    sc = Scene(f"s{20 + idx:02d}_anymesh")
    ov_clay = overlay(hud="YOUR MESH", caption=what, name="MODEL ANYTHING", ref="Any mesh, any size")
    hold(sc, still(f"any_{case}_clay"), 3 * BEAT, ov_clay, 1.0, 1.04, 0.5, 0.5, ov_fade=2)
    ov = overlay(hud="MAKE LANDSCAPE", hud_on=True, caption=what, name=PD[k][0], ref=PD[k][1])
    hold(sc, still(f"any_{case}_{k}"), 5 * BEAT, ov, 1.0, 1.08, 0.5, 0.5)
    return sc.close()


def scene_controls():
    sc = Scene("s30_controls")
    g = "Granite_Coast"
    for nm, v, n in (("ctl_lf0", 0.0, 32), ("ctl_lf05", 0.5, 32), (f"fin_CAM_Hero_{g}", 1.0, 32)):
        ov = overlay(hud="CONTROL", hud_on=True, caption="YOUR SHAPE  ↔  NATURAL LANDFORM", slider=("LANDFORM", v),
                     name="YOU STAY IN CONTROL", ref="Every rule is a slider")
        hold(sc, still(nm), n, ov, 1.02, 1.02, 0.45, 0.5, flash_in=(v == 0.0), ov_fade=1)
    c = "Chalk_Cliffs"
    for nm, v, n in (("ctl_cave0", 0.0, 24), (f"fin_CAM_SeaCave_{c}", 1.0, 24)):
        ov = overlay(hud="CONTROL", hud_on=True, caption="CAVE AS MODELLED  ↔  CAVE AS THE ROCK MAKES IT",
                     slider=("CAVE STYLE", v), name="YOU STAY IN CONTROL", ref="Every rule is a slider")
        hold(sc, still(nm), n, ov, 1.02, 1.02, 0.5, 0.55, flash_in=False, ov_fade=1)
    return sc.close()


def scene_end(n):
    sc = Scene("s40_end")
    bg = Image.new("RGB", (W, H), (12, 14, 18))
    d = ImageDraw.Draw(bg)
    tw, th = 232, 130
    x = (W - (5 * tw + 4 * 12)) // 2
    for k, name, _ in PRESETS:
        bg.paste(still(f"fin_CAM_Hero_{k}").resize((tw, th), Image.LANCZOS), (x, 150))
        lab = name.title()
        d.text((x + (tw - d.textlength(lab, font=F_HUD)) / 2, 150 + th + 12), lab, font=F_HUD, fill=(255, 255, 255))
        x += tw + 12
    t1 = "AutoEnvironment"
    d.text(((W - d.textlength(t1, font=F_TITLE)) / 2, 370), t1, font=F_TITLE, fill=(255, 255, 255))
    t2 = "Any mesh. Five geologies. A free Blender add-on."
    d.text(((W - d.textlength(t2, font=F_SUB)) / 2, 482), t2, font=F_SUB, fill=ACCENT)
    t3 = "Blender 5.1+  ·  GPL-3.0"
    d.text(((W - d.textlength(t3, font=F_HUD)) / 2, 540), t3, font=F_HUD, fill=(170, 172, 178))
    black = Image.new("RGB", (W, H), (0, 0, 0))
    for i in range(n):
        a = min(1.0, (i + 1) / 8.0) * min(1.0, (n - i) / 18.0)
        sc.add(Image.blend(black, bg, a))
    return sc.close()


# ------------------------------------------------------------------ soundtrack (150 BPM)
SR = 44100


def synth(total_frames, hits, risers):
    n = int(total_frames / FPS * SR)
    L = np.zeros(n + SR)
    t_beat = BEAT / FPS
    rng = np.random.default_rng(3)

    def put(buf, at, gain=1.0):
        i = int(at * SR)
        if i < n:
            L[i:i + len(buf)] += buf[:max(0, len(L) - i)] * gain

    def kick():
        t = np.arange(int(0.32 * SR)) / SR
        return np.sin(2 * np.pi * (48 * t + 70 * (1 - np.exp(-t * 28)) / 28)) * np.exp(-t * 9)

    def clap():
        t = np.arange(int(0.16 * SR)) / SR
        x = rng.standard_normal(len(t)) * np.exp(-t * 34)
        return np.convolve(x, [0.5, -0.5], mode="same")

    def hat(dec=90):
        t = np.arange(int(0.05 * SR)) / SR
        x = rng.standard_normal(len(t)) * np.exp(-t * dec)
        return np.diff(x, prepend=0)

    def note(freq, dur, kind="bass"):
        t = np.arange(int(dur * SR)) / SR
        if kind == "bass":
            x = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(4 * np.pi * freq * t)
            return x * np.minimum(1, t * 200) * np.exp(-t * 3.5)
        x = sum(np.sin(2 * np.pi * freq * m * t + ph) / m for m, ph in ((1, 0), (2, 0.4), (3, 1.1)))
        return x * np.minimum(1, t * 60) * np.exp(-t * (5.0 if kind == "pluck" else 0.9))

    K, C, Hh = kick(), clap(), hat()
    roots = [55.0, 55.0, 43.65, 49.0]            # A, A, F, G (one per bar)
    beats = int(total_frames / BEAT)
    intro, body_end = 8, beats - 10
    for b in range(beats):
        at = b * t_beat
        bar, pos = b // 4, b % 4
        root = roots[bar % 4]
        if b < intro:
            if pos == 0:
                put(note(root * 2, 1.6, "pad"), at, 0.10)
                put(note(root * 3, 1.6, "pad"), at, 0.06)
            put(Hh, at + t_beat / 2, 0.10)
            continue
        if b >= body_end:
            if b == body_end:
                put(K, at, 0.9)
                for m in (2, 3, 4):
                    put(note(roots[0] * m, 3.0, "pad"), at, 0.10)
            continue
        if pos in (0, 2) or (pos == 3 and bar % 2 == 1):
            put(K, at, 0.9)
        if pos == 3 and bar % 2 == 1:
            put(K, at + t_beat / 2, 0.7)
        if pos in (1, 3):
            put(C, at, 0.42)
        for h in range(2):
            put(Hh, at + h * t_beat / 2, 0.16 if h else 0.09)
        put(note(root, t_beat * 0.9), at, 0.34)
        if pos in (1, 3):
            put(note(root * 2, t_beat * 0.45), at + t_beat / 2, 0.2)
        if pos == 0:
            put(note(root * 4, 1.5, "pad"), at, 0.05)
            put(note(root * 6, 1.5, "pad"), at, 0.035)
        if bar >= 17:                              # finale: add an arpeggio
            for h, m in enumerate((4, 6, 8, 6)[pos:pos + 1] + (6, 8, 12, 8)[pos:pos + 1]):
                put(note(root * m, 0.25, "pluck"), at + h * t_beat / 2, 0.07)
    for f in risers:                               # one-beat noise riser into a burst
        t = np.arange(int(t_beat * SR)) / SR
        x = rng.standard_normal(len(t)) * (t / t_beat) ** 2
        x = np.convolve(x, np.ones(6) / 6, mode="same")
        put(x, f / FPS, 0.16)
    for f in hits:                                 # impact on a reveal
        t = np.arange(int(0.5 * SR)) / SR
        x = np.sin(2 * np.pi * 38 * t) * np.exp(-t * 6) + 0.5 * rng.standard_normal(len(t)) * np.exp(-t * 14)
        put(x, f / FPS, 0.5)
    L = L[:n]
    L = np.tanh(L * 1.1) * 0.6
    fade = int(1.2 * SR)
    L[-fade:] *= np.linspace(1, 0, fade)
    # light stereo width: short delayed copy on the right
    R = np.concatenate([np.zeros(180), L[:-180]]) * 0.92 + L * 0.08
    st = np.stack([L, R], 1)
    path = os.path.join(OUT, "track.wav")
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())
    return path


def main():
    files = [scene_intro()]
    hits, risers = [], []
    f0 = 8 * BEAT
    for S in range(1, 6):
        files.append(scene_stage(S))
        risers.append(f0 + 2 * BEAT)
        hits += [f0 + 3 * BEAT, f0 + 4 * BEAT] + ([f0 + 8 * BEAT] if S < 5 else [])
        f0 += 12 * BEAT
    for i in range(5):
        files.append(scene_finale(i))
        hits += [f0, f0 + 5 * BEAT]
        f0 += 7 * BEAT
    for i in range(len(ANY)):
        files.append(scene_anymesh(i))
        risers.append(f0 + 2 * BEAT)
        hits.append(f0 + 3 * BEAT)
        f0 += 8 * BEAT
    files.append(scene_controls())
    hits.append(f0)
    f0 += 144
    end_n = 1800 - f0
    files.append(scene_end(end_n))
    total = f0 + end_n
    lst = os.path.join(OUT, "list.txt")
    open(lst, "w").write("".join(f"file '{f}'\n" for f in files))
    silent = os.path.join(OUT, "video.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    track = synth(total, hits, risers)
    final = os.path.join(OUT, "AutoEnvironment_Demo.mp4")
    subprocess.check_call(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", track, "-map", "0:v", "-map", "1:a",
                           "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", final])
    print("FILM", final, total, "frames")


if __name__ == "__main__":
    main()
