#!/usr/bin/env python3
"""Renderiza un video KORA 1080p con ffmpeg: escenas, subtítulos, voz opcional y portada.
Uso: render_video.py --title "..." --spec "..." --out video.mp4 [--vertical] [--scene-seconds 3]
La voz usa espeak-ng si está instalado; si no, pista silenciosa AAC (nunca finge voz)."""
import argparse, os, shutil, subprocess, sys, tempfile, textwrap

def run(cmd):
    print("+", " ".join(cmd)); subprocess.run(cmd, check=True)

def scenes_from(title, spec):
    lines = [l.strip(" -•\t") for l in spec.replace("\r", "").split("\n") if len(l.strip()) > 12]
    scenes = [title] + lines[:5]
    if len(scenes) < 3:
        scenes += ["Hecho con KORA, tu agente de IA", "Hecha y diseñada en Puebla por DJ Crys"]
    return scenes[:6]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--title", default="Video KORA")
    ap.add_argument("--spec", default="")
    ap.add_argument("--out", default="kora-video.mp4")
    ap.add_argument("--vertical", action="store_true")
    ap.add_argument("--scene-seconds", type=float, default=3.0)
    a = ap.parse_args()
    W, H = (1080, 1920) if a.vertical or "vertical" in a.spec.lower() else (1920, 1080)
    scenes = scenes_from(a.title, a.spec)
    font = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    if not os.path.exists(font):
        font = subprocess.check_output(["fc-match", "-f", "%{file}", "DejaVu Sans:bold"]).decode().strip()
    colors = ["0x123a6d", "0x0e7c86", "0x7b2d8b", "0xc94f30", "0x14532d", "0x334155"]
    with tempfile.TemporaryDirectory() as td:
        parts, srt = [], []
        t = 0.0
        for i, text in enumerate(scenes):
            wrapped = "\n".join(textwrap.wrap(text, 34 if W > H else 22)[:5])
            txt = os.path.join(td, f"s{i}.txt"); open(txt, "w", encoding="utf-8").write(wrapped)
            part = os.path.join(td, f"s{i}.mp4")
            vf = (f"drawtext=fontfile={font}:textfile={txt}:fontcolor=white:fontsize={64 if W>H else 58}"
                  f":x=(w-text_w)/2:y=(h-text_h)/2:line_spacing=14:shadowcolor=black@0.6:shadowx=3:shadowy=3,"
                  f"fade=t=in:st=0:d=0.4,fade=t=out:st={a.scene_seconds-0.4}:d=0.4,format=yuv420p")
            run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                 f"gradients=s={W}x{H}:c0={colors[i%len(colors)]}:c1=0x0b1020:speed=0.02:d={a.scene_seconds}:r=30",
                 "-vf", vf, "-t", str(a.scene_seconds), "-c:v", "libx264", "-preset", "medium",
                 "-b:v", "18M", "-maxrate", "25M", "-bufsize", "36M", part])
            parts.append(part)
            def ts(x): return f"{int(x//3600):02d}:{int(x%3600//60):02d}:{x%60:06.3f}".replace(".", ",")
            srt.append(f"{i+1}\n{ts(t)} --> {ts(t+a.scene_seconds)}\n{text}\n"); t += a.scene_seconds
        lst = os.path.join(td, "list.txt")
        open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        silent = os.path.join(td, "silent.mp4")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
        # Voz espeak-ng si existe; si no, silencio AAC limpio.
        voice = os.path.join(td, "voice.wav"); have_voice = False
        if shutil.which("espeak-ng"):
            narration = ". ".join(scenes)
            r = subprocess.run(["espeak-ng", "-v", "es", "-s", "155", "-w", voice, narration])
            have_voice = r.returncode == 0 and os.path.exists(voice)
        total = a.scene_seconds * len(scenes)
        audio_in = ["-i", voice] if have_voice else ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
        run(["ffmpeg", "-y", "-i", silent, *audio_in, "-map", "0:v", "-map", "1:a",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
             "-t", str(total), "-movflags", "+faststart", a.out])
        base = os.path.splitext(a.out)[0]
        open(base + ".srt", "w", encoding="utf-8").write("\n".join(srt))
        run(["ffmpeg", "-y", "-i", a.out, "-frames:v", "1", base + "-portada.png"])
        print(f"OK video={a.out} {W}x{H} escenas={len(scenes)} voz={'espeak-ng' if have_voice else 'sin-voz'}")

if __name__ == "__main__":
    main()
