#!/usr/bin/env python3
"""A program ikonjának előállítása (külső csomag nélkül, csak a Python alapkönyvtára kell).

    python make_icon.py                  -> m3u_dedupe.ico (16-256 px, többméretű)
    python make_icon.py --out ikon.ico   -> más fájlnév
    python make_icon.py --preview e.png  -> előnézeti kép is készül
    python make_icon.py --b64            -> a 64 px-es PNG base64 szövege (az ablak ikonjához)

Motívum: két egymásba csúszó hanghullám (fehér és borostyánsárga), vagyis egy szám és a
másolata, lilás-kék lekerekített négyzeten. 32 px alatt egyszerűsített, 4 oszlopos változat
készül, hogy kis méretben is olvasható maradjon. A színek és az oszlopok az alábbi
állandókban átírhatók.
"""
import base64
import math
import struct
import sys
import zlib
from pathlib import Path

BG_TOP = (124, 92, 240)        # lilás
BG_BOTTOM = (38, 78, 205)      # kék
WHITE = (255, 255, 255)
AMBER = (255, 183, 44)

# (szín, relatív magasság) oszlopok balról jobbra
BARS_FULL = [(WHITE, .34), (AMBER, .58), (WHITE, .72), (AMBER, .98), (WHITE, .62),
             (AMBER, .80), (WHITE, .46), (AMBER, .64), (WHITE, .30)]
BARS_SMALL = [(WHITE, .55), (AMBER, .95), (WHITE, .70), (AMBER, .42)]

SIZES = (16, 24, 32, 48, 64, 128, 256)


def _clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def render(size):
    """RGBA bájtok (size*size*4)."""
    s = float(size)
    small = size < 32
    bars = BARS_SMALL if small else BARS_FULL
    buf = bytearray(size * size * 4)

    # ---- háttér: lekerekített négyzet, függőleges színátmenettel
    m = 0.04 * s if not small else 0.5
    r = 0.23 * s if not small else 0.26 * s
    cx = cy = s / 2.0
    hw = hh = s / 2.0 - m
    for y in range(size):
        t = (y + 0.5) / s
        col = tuple(BG_TOP[k] + (BG_BOTTOM[k] - BG_TOP[k]) * t for k in range(3))
        qy = abs(y + 0.5 - cy) - (hh - r)
        for x in range(size):
            qx = abs(x + 0.5 - cx) - (hw - r)
            d = math.hypot(max(qx, 0.0), max(qy, 0.0)) + min(max(qx, qy), 0.0) - r
            cov = _clamp(0.5 - d)
            if cov > 0:
                i = (y * size + x) * 4
                buf[i], buf[i + 1], buf[i + 2], buf[i + 3] = int(col[0]), int(col[1]), int(col[2]), int(cov * 255 + .5)

    # ---- oszlopok (függőleges "kapszulák")
    n = len(bars)
    span = (0.62 if not small else 0.66) * s
    gap_k = 0.35 if not small else 0.55
    bw = span / (n + (n - 1) * gap_k)
    gap = bw * gap_k
    max_h = (0.56 if not small else 0.62) * s
    x0 = (s - span) / 2.0
    for idx, (color, rel) in enumerate(bars):
        bcx = x0 + bw / 2.0 + idx * (bw + gap)
        half_w = bw / 2.0
        half_h = max(rel * max_h / 2.0, half_w)
        seg = half_h - half_w                       # a kapszula egyenes szakaszának fele
        for y in range(max(0, int(cy - half_h) - 1), min(size, int(cy + half_h) + 2)):
            dy = max(abs(y + 0.5 - cy) - seg, 0.0)
            for x in range(max(0, int(bcx - half_w) - 1), min(size, int(bcx + half_w) + 2)):
                d = math.hypot(x + 0.5 - bcx, dy) - half_w
                cov = _clamp(0.5 - d)
                if cov <= 0:
                    continue
                i = (y * size + x) * 4
                da = buf[i + 3] / 255.0
                oa = cov + da * (1.0 - cov)
                for k in range(3):
                    buf[i + k] = int((color[k] * cov + buf[i + k] * da * (1.0 - cov)) / oa + .5)
                buf[i + 3] = int(oa * 255 + .5)
    return bytes(buf)


def png_bytes(size, rgba):
    raw = b"".join(b"\x00" + rgba[y * size * 4:(y + 1) * size * 4] for y in range(size))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def bmp_entry(size, rgba):
    """ICO-ba ágyazható DIB (BGRA, alulról felfelé) + üres AND-maszk. Minden Windows kezeli."""
    head = struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, 0, 0, 0, 0, 0)
    rows = []
    for y in range(size - 1, -1, -1):
        row = rgba[y * size * 4:(y + 1) * size * 4]
        rows.append(b"".join(bytes((row[i + 2], row[i + 1], row[i], row[i + 3])) for i in range(0, len(row), 4)))
    mask = b"\x00" * (((size + 31) // 32) * 4 * size)
    return head + b"".join(rows) + mask


def ico_bytes(sizes=SIZES):
    entries = []
    for sz in sizes:
        rgba = render(sz)
        entries.append((sz, png_bytes(sz, rgba) if sz >= 256 else bmp_entry(sz, rgba)))
    out = struct.pack("<HHH", 0, 1, len(entries))
    offset = 6 + 16 * len(entries)
    blobs = b""
    for sz, data in entries:
        out += struct.pack("<BBBBHHII", 0 if sz >= 256 else sz, 0 if sz >= 256 else sz, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
        blobs += data
    return out + blobs


def png_b64(size=64):
    return base64.b64encode(png_bytes(size, render(size))).decode("ascii")


def write_icon(path):
    path = Path(path)
    path.write_bytes(ico_bytes())
    return path


def main(argv):
    out = Path("m3u_dedupe.ico")
    if "--b64" in argv:
        print(png_b64())
        return 0
    if "--out" in argv:
        out = Path(argv[argv.index("--out") + 1])
    write_icon(out)
    print(f"Kész: {out} ({', '.join(str(s) for s in SIZES)} px)")
    if "--preview" in argv:
        prev = Path(argv[argv.index("--preview") + 1])
        prev.write_bytes(png_bytes(256, render(256)))
        print(f"Előnézet: {prev}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
