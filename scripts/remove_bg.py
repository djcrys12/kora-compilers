#!/usr/bin/env python3
"""Quita el fondo de una imagen con rembg y entrega PNG con transparencia.
Uso: remove_bg.py --url <url-imagen> --out sin-fondo.png
     remove_bg.py --in foto.jpg --out sin-fondo.png"""
import argparse, subprocess, sys, urllib.request

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="")
    ap.add_argument("--in", dest="inp", default="")
    ap.add_argument("--out", default="kora-sin-fondo.png")
    a = ap.parse_args()
    if a.url:
        req = urllib.request.Request(a.url, headers={"User-Agent": "kora-compilers"})
        data = urllib.request.urlopen(req, timeout=60).read()
    elif a.inp:
        data = open(a.inp, "rb").read()
    else:
        sys.exit("Falta --url o --in")
    try:
        from rembg import remove, new_session
    except ImportError:
        subprocess.run([sys.executable, "-m", "pip", "install", "--quiet",
                        "--break-system-packages", "rembg[cpu]", "onnxruntime", "Pillow"], check=True)
        from rembg import remove, new_session
    session = new_session("isnet-general-use")
    out = remove(data, session=session)
    open(a.out, "wb").write(out)
    # Verificar transparencia real
    from PIL import Image
    import io
    img = Image.open(io.BytesIO(out))
    alpha = img.convert("RGBA").getchannel("A")
    lo, hi = alpha.getextrema()
    print(f"OK sin-fondo={a.out} {img.size[0]}x{img.size[1]} alpha_min={lo} alpha_max={hi} bytes={len(out)}")
    if lo > 10:
        sys.exit("No quedó transparencia real")

if __name__ == "__main__":
    main()
