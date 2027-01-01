#!/usr/bin/env python3
"""Renderiza video KORA 1080p con animación 2D real (PIL + ffmpeg).
- Tema de personaje saltando / plataformero: escena animada completa (cielo,
  nubes, colinas, bloques, monedas girando, personaje con física de salto).
- Otros temas: escenas animadas con formas en movimiento y títulos.
Nunca una diapositiva estática. Audio: melodía chiptune sintetizada + efectos.
Uso: render_video.py --title "..." --spec "..." --out video.mp4 [--vertical]
"""
import argparse, math, os, re, struct, subprocess, sys, wave

def ensure_pil():
    try:
        import PIL  # noqa
        return
    except ImportError:
        pass
    for cmd in ([sys.executable, "-m", "pip", "install", "--quiet", "--break-system-packages", "Pillow"],
                [sys.executable, "-m", "pip", "install", "--quiet", "--user", "Pillow"],
                ["sudo", "apt-get", "install", "-y", "-qq", "python3-pil"]):
        print("Instalando Pillow:", " ".join(cmd), flush=True)
        subprocess.run(cmd, check=False)
        try:
            import PIL  # noqa
            return
        except ImportError:
            continue
    raise SystemExit("No se pudo instalar Pillow")
ensure_pil()
from PIL import Image, ImageDraw, ImageFont

def font(size, bold=True):
    paths = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold
             else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in paths:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def parse_duration(spec, default=15):
    m = re.search(r"(\d{1,3})\s*(?:s\b|seg)", spec.lower())
    if m:
        return max(5, min(30, int(m.group(1))))
    return default

# ---------- Personaje plataformero (dibujado por código) ----------
def draw_character(d, x, y, s, phase, jumping):
    """x,y = centro de los pies. s = escala (alto aprox 3.4*s)."""
    skin, red, blue, brown, dark = (255, 205, 150), (225, 30, 30), (30, 80, 220), (120, 70, 30), (40, 30, 25)
    leg = math.sin(phase) * 0.55 * s if not jumping else 0.45 * s
    leg2 = -leg if not jumping else -0.25 * s
    # piernas / zapatos
    d.rectangle([x - 0.42*s, y - 1.15*s, x - 0.05*s + leg*0.4, y - 0.28*s], fill=blue)
    d.rectangle([x + 0.05*s, y - 1.15*s, x + 0.42*s + leg2*0.4, y - 0.28*s], fill=blue)
    d.ellipse([x - 0.62*s + leg, y - 0.34*s, x + 0.05*s + leg, y], fill=brown)
    d.ellipse([x - 0.05*s + leg2, y - 0.34*s, x + 0.62*s + leg2, y], fill=brown)
    # torso overol + camisa
    d.rounded_rectangle([x - 0.55*s, y - 2.15*s, x + 0.55*s, y - 1.05*s], radius=0.22*s, fill=blue)
    d.rectangle([x - 0.55*s, y - 2.15*s, x + 0.55*s, y - 1.78*s], fill=red)
    d.ellipse([x - 0.34*s, y - 1.72*s, x - 0.14*s, y - 1.52*s], fill=(255, 215, 0))
    d.ellipse([x + 0.14*s, y - 1.72*s, x + 0.34*s, y - 1.52*s], fill=(255, 215, 0))
    # brazos
    arm = -0.9*s if jumping else math.sin(phase) * 0.4 * s
    arm2 = 0.35*s if jumping else -math.sin(phase) * 0.4 * s
    d.line([x - 0.5*s, y - 2.0*s, x - 0.95*s, y - 2.0*s + arm], fill=red, width=max(3, int(0.34*s)))
    d.line([x + 0.5*s, y - 2.0*s, x + 0.95*s, y - 2.0*s + arm2], fill=red, width=max(3, int(0.34*s)))
    d.ellipse([x - 1.12*s, y - 2.18*s + arm, x - 0.78*s, y - 1.84*s + arm], fill=(255, 255, 255))
    d.ellipse([x + 0.78*s, y - 2.18*s + arm2, x + 1.12*s, y - 1.84*s + arm2], fill=(255, 255, 255))
    # cabeza
    d.ellipse([x - 0.52*s, y - 3.15*s, x + 0.52*s, y - 2.15*s], fill=skin)
    d.ellipse([x + 0.18*s, y - 2.72*s, x + 0.62*s, y - 2.42*s], fill=skin)  # nariz
    d.ellipse([x + 0.05*s, y - 2.95*s, x + 0.28*s, y - 2.68*s], fill=dark)  # ojo
    d.arc([x - 0.05*s, y - 2.62*s, x + 0.55*s, y - 2.18*s], start=15, end=150, fill=brown, width=max(3, int(0.16*s)))  # bigote
    # gorra roja
    d.pieslice([x - 0.56*s, y - 3.5*s, x + 0.56*s, y - 2.55*s], start=180, end=360, fill=red)
    d.rounded_rectangle([x + 0.05*s, y - 3.12*s, x + 0.85*s, y - 2.92*s], radius=0.1*s, fill=red)
    d.ellipse([x - 0.2*s, y - 3.42*s, x + 0.2*s, y - 3.05*s], fill=(255, 255, 255))
    d.text((x, y - 3.24*s), "M", font=font(int(0.34*s)), fill=red, anchor="mm")

def platformer_frame(W, H, t, dur, title):
    img = Image.new("RGB", (W, H), (92, 148, 252))
    d = ImageDraw.Draw(img, "RGBA")
    # cielo degradado
    for i in range(0, H, 8):
        k = i / H
        d.rectangle([0, i, W, i + 8], fill=(int(92 + 60*k), int(148 + 50*k), 252))
    ground_h = int(H * 0.16)
    gy = H - ground_h
    scroll = t * W * 0.22
    # nubes
    for i in range(7):
        cx = ((i * W * 0.37 - scroll * 0.25) % (W * 1.3)) - W * 0.15
        cy = H * (0.06 + 0.05 * (i % 3))
        r = W * 0.045
        for dx, dy, rr in ((-r, r*0.3, r*0.8), (0, 0, r), (r, r*0.3, r*0.85)):
            d.ellipse([cx+dx-rr, cy+dy-rr*0.6, cx+dx+rr, cy+dy+rr*0.6], fill=(255, 255, 255, 235))
    # colinas
    for i in range(4):
        hx = ((i * W * 0.55 - scroll * 0.5) % (W * 1.6)) - W * 0.3
        d.pieslice([hx, gy - H*0.28, hx + W*0.6, gy + H*0.28], start=180, end=360, fill=(60, 190, 70))
    # bloques flotantes + monedas
    bw = W * 0.11
    coins = 0
    for i in range(9):
        bx = ((i * W * 0.34 - scroll) % (W * 1.5)) - W * 0.25
        by = gy - H * (0.30 + 0.13 * (i % 3))
        if i % 3 == 1:  # bloque ?
            d.rounded_rectangle([bx, by, bx + bw, by + bw], radius=bw*0.12, fill=(245, 160, 30), outline=(150, 85, 10), width=max(2, int(bw*0.05)))
            d.text((bx + bw/2, by + bw/2), "?", font=font(int(bw*0.62)), fill=(255, 255, 255), anchor="mm")
        else:  # ladrillo
            d.rectangle([bx, by, bx + bw, by + bw*0.62], fill=(190, 90, 45), outline=(120, 50, 25), width=max(2, int(bw*0.04)))
            d.line([bx, by + bw*0.31, bx + bw, by + bw*0.31], fill=(120, 50, 25), width=max(2, int(bw*0.04)))
            d.line([bx + bw/2, by, bx + bw/2, by + bw*0.31], fill=(120, 50, 25), width=max(2, int(bw*0.04)))
        # moneda girando sobre el bloque
        spin = abs(math.cos(t * 4 + i))
        cw = bw * 0.34 * max(0.12, spin)
        cx, cy = bx + bw/2, by - bw*0.42 + math.sin(t*3 + i) * bw*0.06
        d.ellipse([cx - cw/2, cy - bw*0.3, cx + cw/2, cy + bw*0.3], fill=(255, 215, 0), outline=(200, 150, 0), width=max(2, int(bw*0.04)))
        coins += 1
    # tubos verdes
    for i in range(3):
        px = ((i * W * 0.85 - scroll) % (W * 1.7)) - W * 0.3
        pw, ph = W * 0.13, H * (0.14 + 0.05 * i)
        d.rectangle([px, gy - ph, px + pw, gy], fill=(35, 170, 60), outline=(20, 110, 40), width=3)
        d.rectangle([px - pw*0.1, gy - ph - H*0.035, px + pw*1.1, gy - ph], fill=(45, 195, 75), outline=(20, 110, 40), width=3)
    # suelo
    d.rectangle([0, gy, W, H], fill=(200, 120, 60))
    d.rectangle([0, gy, W, gy + ground_h*0.22], fill=(70, 200, 80))
    tile = W * 0.09
    off = -(scroll % tile)
    for x in range(int(off - tile), W + int(tile), int(tile)):
        d.line([x, gy, x, H], fill=(160, 90, 45), width=2)
    for yy in (gy + ground_h*0.5, gy + ground_h*0.78):
        d.line([0, yy, W, yy], fill=(160, 90, 45), width=2)
    # personaje: ciclo correr -> saltar (parábola) -> correr
    cycle = 2.4
    ct = t % cycle
    px = W * 0.42
    s = H * 0.052
    if ct < 0.9:
        py, jumping, phase = gy, False, t * 14
    elif ct < 1.9:
        k = (ct - 0.9) / 1.0
        py = gy - math.sin(k * math.pi) * H * 0.30
        jumping, phase = True, 0
        # estrella al recoger moneda en el pico
        if 0.42 < k < 0.62:
            for a in range(8):
                ang = a * math.pi / 4 + t * 6
                r1, r2 = s*0.7, s*1.5
                d.line([px + math.cos(ang)*r1, py - 3.6*s + math.sin(ang)*r1,
                        px + math.cos(ang)*r2, py - 3.6*s + math.sin(ang)*r2],
                       fill=(255, 240, 120), width=max(2, int(s*0.12)))
    else:
        py, jumping, phase = gy, False, t * 14
    # sombra
    sh = max(0.35, 1 - (gy - py) / (H * 0.45))
    d.ellipse([px - s*1.1*sh, gy - s*0.18, px + s*1.1*sh, gy + s*0.18], fill=(0, 0, 0, int(90*sh)))
    draw_character(d, px, py, s, phase, jumping)
    # HUD monedas + título
    d.ellipse([W*0.04, H*0.03, W*0.04 + H*0.035, H*0.03 + H*0.035], fill=(255, 215, 0), outline=(200, 150, 0), width=3)
    d.text((W*0.04 + H*0.045, H*0.03 + H*0.017), "x %02d" % (int(t // cycle) * 3 + 3),
           font=font(int(H*0.032)), fill=(255, 255, 255), anchor="lm",
           stroke_width=3, stroke_fill=(0, 0, 0))
    if t < 3.0:
        a = 255 if t < 2.4 else int(255 * (3.0 - t) / 0.6)
        d.text((W/2, H*0.16), title[:42], font=font(int(W*0.062)), fill=(255, 255, 255, a),
               anchor="mm", stroke_width=5, stroke_fill=(180, 30, 30, a))
    subs = ["¡Vamos a saltar!", "¡Salta alto!", "¡Monedas!", "¡Todo bien!", "¡Hasta luego!"]
    sub = subs[min(len(subs)-1, int(t / max(1, dur) * len(subs)))]
    d.text((W/2, H*0.93), sub, font=font(int(H*0.03)), fill=(255, 255, 255),
           anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0))
    return img

def generic_frame(W, H, t, dur, title, scenes):
    img = Image.new("RGB", (W, H), (18, 24, 54))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(0, H, 8):
        k = i / H
        d.rectangle([0, i, W, i + 8], fill=(int(18 + 40*k), int(24 + 30*k), int(54 + 60*k)))
    for i in range(26):  # partículas flotando
        x = (i * 173 + t * (20 + i % 5 * 9)) % W
        y = (i * 211 + math.sin(t * 1.4 + i) * 26) % H
        r = 4 + (i % 4) * 3
        d.ellipse([x-r, y-r, x+r, y+r], fill=[(0, 220, 220, 160), (255, 110, 140, 160),
                                              (160, 110, 255, 160), (255, 210, 80, 160)][i % 4])
    seg = dur / max(1, len(scenes))
    idx = min(len(scenes) - 1, int(t / seg))
    local = (t - idx * seg) / seg
    scale = 0.92 + 0.08 * min(1, local * 3)
    text = scenes[idx][:90]
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) > 26:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    if cur: lines.append(cur)
    fs = int(W * 0.055 * scale)
    y = H/2 - len(lines) * fs * 0.65
    for ln in lines[:5]:
        d.text((W/2, y), ln, font=font(fs), fill=(255, 255, 255), anchor="mm",
               stroke_width=4, stroke_fill=(0, 0, 0, 160))
        y += fs * 1.3
    d.rectangle([W*0.1, H*0.9, W*0.1 + W*0.8 * (t/dur), H*0.9 + 8], fill=(0, 220, 220))
    d.text((W/2, H*0.06), "KORA", font=font(int(W*0.04)), fill=(255, 255, 255, 200), anchor="mm")
    return img

def synth_audio(path, dur, platformer):
    sr = 48000
    notes = [659, 659, 0, 659, 0, 523, 659, 0, 784, 0, 0, 392] if platformer else \
            [523, 587, 659, 784, 659, 587, 523, 440]
    step = 0.21 if platformer else 0.42
    frames = bytearray()
    total = int(dur * sr)
    for n in range(total):
        t = n / sr
        f = notes[int(t / step) % len(notes)]
        v = 0.0
        if f:
            ph = (t % step) / step
            env = max(0.0, 1 - ph * 1.6)
            v += 0.30 * env * (1 if math.sin(2*math.pi*f*t) >= 0 else -1) * 0.6
            v += 0.12 * env * math.sin(2*math.pi*f*2*t)
        bass = [131, 98, 110, 98][int(t / (step*4)) % 4]
        v += 0.16 * math.sin(2*math.pi*bass*t)
        if platformer and (t % 2.4) > 1.32 and (t % 2.4) < 1.5:  # moneda
            v += 0.22 * math.sin(2*math.pi*1568*t)
        v = max(-0.9, min(0.9, v))
        frames += struct.pack("<hh", int(v*32767), int(v*32767))
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(bytes(frames))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="Video KORA")
    ap.add_argument("--spec", default="")
    ap.add_argument("--out", default="kora-video.mp4")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--scene-seconds", type=float, default=3.0)
    a = ap.parse_args()
    spec_low = (a.title + " " + a.spec).lower()
    vertical = a.vertical or "vertical" in spec_low
    W, H = (1080, 1920) if vertical else (1920, 1080)
    dur = parse_duration(a.spec, 15)
    platformer = bool(re.search(r"mario|brinc|salt|plataform|moneda|videojuego|personaje", spec_low))
    lines = [l.strip(" -•\t#*") for l in a.spec.split("\n") if 12 < len(l.strip()) < 110]
    scenes = [a.title] + lines[:4]
    # dibujar a media resolución y escalar: rápido y nítido
    w2, h2 = W // 2, H // 2
    fps = 30
    audio = a.out + ".wav"
    synth_audio(audio, dur, platformer)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w2}x{h2}",
           "-r", str(fps), "-i", "-", "-i", audio,
           "-vf", f"scale={W}:{H}:flags=lanczos,format=yuv420p",
           "-c:v", "libx264", "-preset", "medium", "-b:v", "18M", "-maxrate", "25M",
           "-bufsize", "36M", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
           "-t", str(dur), "-movflags", "+faststart", a.out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    cover = None
    for n in range(int(dur * fps)):
        t = n / fps
        frame = platformer_frame(w2, h2, t, dur, a.title) if platformer \
            else generic_frame(w2, h2, t, dur, a.title, scenes)
        if cover is None and t >= 1.2:
            cover = frame.resize((W, H), Image.LANCZOS)
        proc.stdin.write(frame.tobytes())
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        sys.exit("ffmpeg falló")
    base = os.path.splitext(a.out)[0]
    if cover:
        cover.save(base + "-portada.png")
    subs = ["¡Vamos a saltar!", "¡Salta alto!", "¡Monedas!", "¡Todo bien!", "¡Hasta luego!"] if platformer else scenes
    srt, seg = [], dur / len(subs)
    for i, s in enumerate(subs):
        def ts(x): return f"{int(x//3600):02d}:{int(x%3600//60):02d}:{x%60:06.3f}".replace(".", ",")
        srt.append(f"{i+1}\n{ts(i*seg)} --> {ts((i+1)*seg)}\n{s}\n")
    open(base + ".srt", "w", encoding="utf-8").write("\n".join(srt))
    os.remove(audio)
    print(f"OK video={a.out} {W}x{H} dur={dur}s animacion={'plataformero' if platformer else 'escenas'} audio=chiptune")

if __name__ == "__main__":
    main()
