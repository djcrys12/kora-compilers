#!/usr/bin/env python3
"""Crea una ISO9660 válida en Python puro (sin dependencias) con los archivos de una carpeta.
Uso: make_iso.py <carpeta> <salida.iso> [ETIQUETA]
Nombres 8.3 en mayúsculas (compatibilidad máxima). Para ISO arrancable con xorriso ver workflow."""
import os, struct, sys, time

SECTOR = 2048
def both16(v): return struct.pack("<H", v) + struct.pack(">H", v)
def both32(v): return struct.pack("<I", v) + struct.pack(">I", v)
def dir_record(extent, size, flags, name):
    n = name if isinstance(name, bytes) else name.encode()
    rec = bytearray()
    rec += b"\x00"            # len (se rellena)
    rec += b"\x00"            # ext attr len
    rec += both32(extent)
    rec += both32(size)
    tm = time.gmtime()
    rec += bytes([tm.tm_year-1900, tm.tm_mon, tm.tm_mday, tm.tm_hour, tm.tm_min, tm.tm_sec, 0])
    rec += bytes([flags, 0, 0])          # flags, unit size, gap
    rec += both16(1)                      # volume seq
    rec += bytes([len(n)]) + n
    if len(n) % 2 == 0: rec += b"\x00"
    rec[0] = len(rec)
    return bytes(rec)

def iso_name(fn):
    base, _, ext = fn.rpartition(".")
    if not base: base, ext = ext, ""
    clean = "".join(c if c.isalnum() or c == "_" else "_" for c in base.upper())[:8] or "FILE"
    ext = "".join(c for c in ext.upper() if c.isalnum())[:3]
    return f"{clean}.{ext};1" if ext else f"{clean};1"

def main():
    src, out = sys.argv[1], sys.argv[2]
    label = (sys.argv[3] if len(sys.argv) > 3 else "KORA").upper()[:32]
    files = []
    for root, _, names in os.walk(src):
        for n in sorted(names):
            p = os.path.join(root, n)
            files.append((os.path.relpath(p, src), p))
    # Layout: 16 system + PVD + terminator + path table L + path table M + root dir + datos
    pvd_sec, term_sec, ptl_sec, ptm_sec, root_sec = 16, 17, 18, 19, 20
    next_sec = 21
    entries = []
    for rel, p in files:
        data = open(p, "rb").read()
        entries.append((iso_name(os.path.basename(rel)), next_sec, len(data), data))
        next_sec += max(1, (len(data) + SECTOR - 1) // SECTOR)
    total = next_sec
    root = dir_record(root_sec, SECTOR, 2, b"\x00") + dir_record(root_sec, SECTOR, 2, b"\x01")
    for name, ext, size, _ in entries:
        root += dir_record(ext, size, 0, name)
    root = root.ljust(SECTOR, b"\x00")
    path_table = bytes([1, 0]) + struct.pack("<I", root_sec) + struct.pack("<H", 1) + b"\x00\x00"
    pvd = bytearray(SECTOR)
    pvd[0] = 1; pvd[1:6] = b"CD001"; pvd[6] = 1
    pvd[40:72] = label.encode().ljust(32, b" ")
    pvd[80:88] = both32(total)
    pvd[120:124] = both16(1); pvd[124:128] = both16(1)
    pvd[128:132] = both16(SECTOR)
    pvd[132:140] = both32(len(path_table))
    struct.pack_into("<I", pvd, 140, ptl_sec); struct.pack_into(">I", pvd, 148, ptm_sec)
    rec = dir_record(root_sec, SECTOR, 2, b"\x00")
    pvd[156:156+len(rec)] = rec
    term = bytearray(SECTOR); term[0] = 255; term[1:6] = b"CD001"; term[6] = 1
    with open(out, "wb") as f:
        f.write(b"\x00" * SECTOR * 16)
        f.write(bytes(pvd)); f.write(bytes(term))
        f.write(path_table.ljust(SECTOR, b"\x00"))
        # path table M (big-endian)
        ptm = bytes([1, 0]) + struct.pack(">I", root_sec) + struct.pack(">H", 1) + b"\x00\x00"
        f.write(ptm.ljust(SECTOR, b"\x00"))
        f.write(root)
        for _, _, _, data in entries:
            f.write(data.ljust(max(SECTOR, ((len(data)+SECTOR-1)//SECTOR)*SECTOR), b"\x00"))
    print(f"OK iso={out} archivos={len(entries)} sectores={total} bytes={os.path.getsize(out)}")

if __name__ == "__main__":
    main()
