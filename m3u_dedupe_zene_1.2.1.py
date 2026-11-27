#!/usr/bin/env python3
"""M3U duplikáció-szűrő zenei fájlokhoz (ID3 tag, bitráta, hossz) - tkinter GUI.

Külső csomagot nem igényel. MP3 fájlokból olvassa az ID3v1/ID3v2 tageket és az
MPEG fejlécet (bitráta, hossz). Más formátumnál (flac, m4a...) a fájlnevet és az
#EXTINF sort használja. Az egyező tartalmat bájt szinten (SHA-256) is képes keresni.

Hangminta mód (mint a Similarity): a hanganyag spektrumából ujjlenyomatot készít, így
ugyanazt a számot más bitrátán / formátumban is megtalálja. Ehhez kell a numpy és a
miniaudio csomag (python -m pip install numpy miniaudio); egyéb formátumokhoz (m4a, wma)
az ffmpeg is használható, ha benne van a PATH-ban.
"""
import hashlib
import importlib
import importlib.util
import os
import platform
import queue
import re
import shutil
import struct
import subprocess
import sys
import threading
import unicodedata
import urllib.error
import urllib.request
import zipfile
from concurrent.futures.process import BrokenProcessPool
import tkinter as tk
from dataclasses import dataclass, field
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from urllib.parse import unquote, urlparse


__version__ = "1.2.1"      # fő.al.javítás - új kiadásnál elég ezt átírni (és a CHANGELOG.md-t)
APP_NAME = "M3U zenei duplikáció-szűrő"
# A program ikonja (64 px PNG, base64). Újragenerálás: python make_icon.py --b64
APP_ICON_PNG = (
    "iVBORw0KGgoAAAANSUhEUgAAAEAAAABACAYAAACqaXHeAAAIO0lEQVR42u2bi1NU9xXH8++kkzJNp820ncRpmSTENEEQVlgWcIFFHneRy0MQ41sTTKLGTMeZdiaZTGisQMSmrQ8ENZiERKP1AQhoiUbAB8oKCcZokplvzrmF3d/jmr2se5Ow4535zPz4ec7vnPNxvO7VvQ899OB6cMV0LffdTCI8hEGYPxHGdA9JP8rQ9b6bKUQTESLwMyM03VtK3Adf5gslE10E5gjca3Jchq/NGW8kMEdpvK/ha3LGWwjMcVpiGr4q50YLgQRhdhLMnBuNBBIMZ38cKr3XkwkkKNFvjBXe610EEpSuHxw+6B1LIZDg3PtzguEdayKQ4DTdU0CZ91qIQIITsh2+NPtaEgG32F77Hg5tWYPXzHa4Wcch+rNDSfZVDwE3WBE4Dex/xOLbPY+iMu8C3KrlEI8moDj7ikHADRorDoUFMC8Un4BbtRxiaAIC2VdMAm7wkiJgBQmwi1uafx5/Xd6M2sJeuNXLNKYmoCjrsknADV4MHpQENBQft4270jzf+vXJ3fNQ7huCW/3wrJqAAtokEA82bxzH5ZFvMXT+LhrMMWxUBNSTADWH98QYzolXPzboAvxZoyaBeHC25w5mroPtt7Ah2KkI+NSKK/VftuA174kxnGN3dl3gOFo3voaXzb3306MuYDFtEoiFVWVH8ObKN2DkD1g/nxu4Gxbw/sFbWK8IqKNht28LhWN4XacI4By7WtdaUiL3kpJuxNizLiAva8QkMFtqi4+FG7q0I9XaGxy4IwlYpwjgnOPHbodjeC2ew3COWqskb1CK2Vq7C7H0zLNqAnIXjZgEZsuWml1SU0tyByUBh0nAWkMWUBPQBfCeGMM5fH5d1VWsrB+z1ny2GMO1Y+mZZ9UE+BYNmwRmy+aad6WminMHFAFTWGN0SDHVgaOaAN4TYzjnL9vGwzGtOyets8UYrh1LzzyrJsBLmwScECgYDa9fVQQUUZMDgoBDJGC1IqCKhv1UEMDrKkUA53DuzMVnFikCuLbTnhV0AdmLLpkEovHO3yeshiYnv0ND/VW8oggozO3XBKwyDkgxZuATGvorQcBX1p4YwzmqAD5bjOHa3NOG9WN4fdsNOOl/Gl1Aludzk0A0Rke+CTe1u20SL1e3Sk0V+M5ioF/4a7BzCiuNdimmsuhjHBME8Jr3xBjO4dywADqTzxZjuPa2rdcjN9zDU3AyA8+qCfDQJoFojI4KAnZPYpMiwE9N9gsCOmmIFxQBFTYCKhQBnNMpCOAz/YoArs09zFzcm5MZPHYCMj0XTQLREAW0UfHG6hapqcW+Pmr2a0HAl1hh7JdigjYCgooAzuHciICvrbPFGK7dpghwMgPPqgnIoE0C0RiJIiDfRkCDIsCgYY8KAnhtKAIabATkRxHAvTmZIcNOQLrngkkgGqKAXbsn8KIiINfXi7OCgA4aol4RUF7UTUPfEgTcsvakj8uU0yEI4DP5bDGGa3MPogAnM/CsmoC0zAsmgWiIAt5t0wX4cmQBB1hAuSygrLAbnwgCeM17kgDKOaAI4LNVAdyDKMDJDDyrJiA18zOTQDRUARuqm6WmvDk9ioAvsKx8nxRTUviRJoD3xBjO4VxRAJ8tPTBRbVWAkxl4Vk3A87RJIBqigFYqvl4RkE1N9gkC2mmIWkXAEhr2Y0EAr5coAjinXRDAZ2YrArh2qyLAyQzP2wl4LnPIJBCN4dG7goCb1MROqamsnDM2AvbKH5cLP9QE8J4sYK8mgM+WBey0epi5uDcnM/CsmoBnaZNANIZHIgKaqfhaRYBHEbCfhqhWBARo2G5BAK8DigDO2a8I8CgCuHbj1muRG+6hL+FkhmftBMzP+J9JIBpvvH3DKnZz4jtULBvG2qp/SE1lek+jt/+2JKCqbI/8vFDwAbqPCgJozXvS8wLliAL4TD5bEkC1uafla0exaetVOOl/Gl3AMxnnTQJOyMwfCq/XKAIyvKckAfs6J2EqAgoLjtDQU4KAKWtPel6gHM4VBfDZ0hMj1Xbas4Iu4GnaJDBbVisCFioC9tIQlYoAPw37kSCA135FAOe8RL+rM9dbO8ats6UnRqodS89P2wl4KuOcSWC2rKraITWV7j2JHkXA0rL/yB+XC7o0AbwnxnAOn1+49CLKl12y1ny29MRItWPpmWfVBDy58JxJYLYs9kcaH3rnOWtPEtAxiYpSWUA+5XwoCOB1vl8WwDlqrbRsWcBKcwdi6Zln1QQkLxw0CcTCkuJ2bG7YjjTvCetnUcCejgkES/8tNZ5Hw67fcjkcw+s8RQDn2NUabX4qci8p6kSMPesC/kSbBOLBiTORB51/7puAoQjIpWE57s++8xa8zlUEcI7d2T7/Efxt3SZUB3fdT4+6gD8uHDAJxIPadcO4OHwHfYO3kRv8DOWl/5KfF/zvazm8Jz0wUU68+rFBFzCPNgm4QZkiwEvD2sV9vvP//+Y/3vYEUrJOwa1+5tkJeCK93yTgBqWl78nPC4sP28bNzzqO1TVvIt3XDbd6mUYX8Hh6v0HADUpsBLhVyyH6f4//If2sh4AbZORHbnB36QsSTy76L9yq5RD9CxK/T+9LIuAWtZVNaH6lDkGjBW7WcYj91+t/l9YXIpDghO75LbHH0nqbCCQ49/6a3G/TelMIJDg//ELFb9J6uggkKF1Rvyv867SeZAIJirO3SB5dcKaRQIIxu7dHfrXgTAuBBCG2t0aSFpxuITDHiW34meuXC043Epij3N9LUzPXI6mnkokuAnME7jU+r82J1y9ST6YQTUSIwM+M0HRv8X9x0u56OPVkEuEhDML8iTCme/hxXp19cCXg9T0GOO1yVGEYNgAAAABJRU5ErkJggg=="
)
DATA_DIR = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".local" / "share")) / "M3UZeneDedupe"
FFMPEG_DIR = DATA_DIR / "ffmpeg"


def find_ffmpeg():
    """Az ffmpeg útvonala (PATH-ban vagy a program saját mappájában), különben None."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    local = FFMPEG_DIR / ("ffmpeg.exe" if os.name == "nt" else "ffmpeg")
    return str(local) if local.is_file() else None


def _pyinstaller_hints():
    """Soha nem hívjuk meg. Azért van itt, hogy a PyInstaller lássa, mit kell az exe-be tenni."""
    import _cffi_backend  # noqa: F401
    import _miniaudio  # noqa: F401
    import miniaudio  # noqa: F401
    import numpy  # noqa: F401


# ================================================================ lista olvasás
def read_text(path: Path):
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8", errors="replace"), "utf-8-sig"
    for enc in ("utf-8", "cp1250"):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            pass
    return raw.decode("latin-1"), "latin-1"


def parse_playlist(text: str):
    header = "#EXTM3U"
    entries, meta = [], []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.upper().startswith("#EXTM3U"):
            header = line
        elif line.startswith("#"):
            meta.append(line)
        else:
            entries.append((meta, line))
            meta = []
    return header, entries, meta      # a meta az utolsó szám után maradt megjegyzések


def parse_extinf(meta):
    for m in meta:
        if m.upper().startswith("#EXTINF"):
            head, _, text = m.partition(",")
            dur = None
            mm = re.match(r"#EXTINF:\s*(-?\d+(?:\.\d+)?)", head, re.I)
            if mm and float(mm.group(1)) > 0:
                dur = float(mm.group(1))
            return dur, text.strip()
    return None, ""


def resolve_path(raw: str, base: Path):
    """(Path vagy None, relatív-e)."""
    s = raw.strip()
    if s.lower().startswith("file:"):
        s = unquote(urlparse(s).path)
        if re.match(r"^/[A-Za-z]:", s):
            s = s[1:]
        return Path(s), False
    if re.match(r"^[a-z][a-z0-9+.\-]+://", s, re.I):
        return None, False
    p = Path(s)
    if p.is_absolute():
        return p, False
    return base / p, True


# ================================================================ ID3 / MPEG
def decode_text(b: bytes) -> str:
    for enc in ("utf-8", "cp1250"):
        try:
            return b.decode(enc)
        except UnicodeDecodeError:
            pass
    return b.decode("latin-1")


def _synchsafe(b):
    return (b[0] << 21) | (b[1] << 14) | (b[2] << 7) | b[3]


def _frame_text(data: bytes) -> str:
    if not data:
        return ""
    enc, body = data[0], data[1:]
    try:
        if enc == 0:
            s = decode_text(body)
        elif enc == 1:
            s = body.decode("utf-16")
        elif enc == 2:
            s = body.decode("utf-16-be")
        else:
            s = body.decode("utf-8")
    except UnicodeDecodeError:
        s = decode_text(body)
    return s.split("\x00")[0].strip()


ID3_MAP = {"TPE1": "artist", "TP1": "artist", "TIT2": "title", "TT2": "title",
           "TLEN": "tlen", "TLE": "tlen"}


def read_id3v2(f):
    """(tagek dict, a tag teljes mérete bájtban)."""
    f.seek(0)
    head = f.read(10)
    if len(head) < 10 or head[:3] != b"ID3":
        return {}, 0
    ver, flags = head[3], head[5]
    size = _synchsafe(head[6:10])
    data = f.read(size)
    if flags & 0x80 and ver < 4:
        data = data.replace(b"\xff\x00", b"\xff")
    pos = 0
    if flags & 0x40 and len(data) >= 4:
        pos = 4 + struct.unpack(">I", data[:4])[0] if ver == 3 else _synchsafe(data[:4])
    hdr = 6 if ver == 2 else 10
    tags = {}
    while pos + hdr <= len(data) and data[pos] != 0:
        if ver == 2:
            fid = data[pos:pos + 3].decode("latin-1")
            fsize = int.from_bytes(data[pos + 3:pos + 6], "big")
        else:
            fid = data[pos:pos + 4].decode("latin-1")
            raw = data[pos + 4:pos + 8]
            fsize = _synchsafe(raw) if ver == 4 else struct.unpack(">I", raw)[0]
        body = data[pos + hdr:pos + hdr + fsize]
        pos += hdr + fsize
        key = ID3_MAP.get(fid)
        if key and key not in tags:
            tags[key] = _frame_text(body)
    footer = 10 if (ver == 4 and flags & 0x10) else 0
    return tags, 10 + size + footer


def read_id3v1(f, size):
    if size < 128:
        return {}
    f.seek(size - 128)
    b = f.read(128)
    if b[:3] != b"TAG":
        return {}
    cut = lambda x: decode_text(x.split(b"\x00")[0]).strip()  # noqa: E731
    return {"title": cut(b[3:33]), "artist": cut(b[33:63])}


def ape_tag_size(f, end, floor):
    """APEv2 tag mérete a hanganyag végén (pl. mp3gain / ReplayGain), vagy 0."""
    if end - 32 < floor:
        return 0
    f.seek(end - 32)
    b = f.read(32)
    if b[:8] != b"APETAGEX":
        return 0
    size = struct.unpack("<I", b[12:16])[0]
    flags = struct.unpack("<I", b[20:24])[0]
    total = size + (32 if flags & 0x80000000 else 0)
    return total if 32 <= total <= end - floor else 0


BR_TABLE = {
    (1, 1): [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448],
    (1, 2): [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384],
    (1, 3): [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
    (2, 1): [0, 32, 48, 56, 64, 80, 96, 112, 128, 144, 160, 176, 192, 224, 256],
    (2, 2): [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
    (2, 3): [0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160],
}
SAMPLE_RATES = {1: [44100, 48000, 32000], 2: [22050, 24000, 16000], 25: [11025, 12000, 8000]}


def parse_frame_header(b):
    v, l = (b[1] >> 3) & 3, (b[1] >> 1) & 3
    bi, si, pad = (b[2] >> 4) & 15, (b[2] >> 2) & 3, (b[2] >> 1) & 1
    if v == 1 or l == 0 or bi in (0, 15) or si == 3:
        return None
    ver = {3: 1, 2: 2, 0: 25}[v]
    layer = 4 - l
    br = BR_TABLE[(1 if ver == 1 else 2, layer)][bi] * 1000
    sr = SAMPLE_RATES[ver][si]
    if layer == 1:
        spf, flen = 384, (12 * br // sr + pad) * 4
    else:
        spf = 1152 if (layer == 2 or ver == 1) else 576
        flen = (144 if spf == 1152 else 72) * br // sr + pad
    return {"ver": ver, "br": br, "sr": sr, "mono": (b[3] >> 6) == 3, "spf": spf, "flen": flen}


def parse_mpeg(f, start, end):
    """(bitráta kbps, hossz mp, vbr) vagy None."""
    f.seek(start)
    buf = f.read(65536)
    i = 0
    while i + 4 <= len(buf):
        if buf[i] == 0xFF and (buf[i + 1] & 0xE0) == 0xE0:
            h = parse_frame_header(buf[i:i + 4])
            if h and h["flen"] > 4:
                nxt = i + h["flen"]
                if nxt + 2 <= len(buf) and not (buf[nxt] == 0xFF and (buf[nxt + 1] & 0xE0) == 0xE0):
                    i += 1
                    continue
                return _mpeg_info(buf, i, h, start, end)
        i += 1
    return None


def _mpeg_info(buf, i, h, start, end):
    side = (9 if h["mono"] else 17) if h["ver"] != 1 else (17 if h["mono"] else 32)
    x = i + 4 + side
    audio = max(end - (start + i), 0)
    tag = buf[x:x + 4]
    frames = nbytes = None
    vbr = False
    if tag in (b"Xing", b"Info") and len(buf) >= x + 8:
        flags = struct.unpack(">I", buf[x + 4:x + 8])[0]
        p = x + 8
        if flags & 1 and len(buf) >= p + 4:
            frames = struct.unpack(">I", buf[p:p + 4])[0]
            p += 4
        if flags & 2 and len(buf) >= p + 4:
            nbytes = struct.unpack(">I", buf[p:p + 4])[0]
        vbr = tag == b"Xing"
    elif buf[i + 4 + 32:i + 4 + 36] == b"VBRI" and len(buf) >= i + 4 + 32 + 18:
        q = i + 4 + 32
        nbytes = struct.unpack(">I", buf[q + 10:q + 14])[0]
        frames = struct.unpack(">I", buf[q + 14:q + 18])[0]
        vbr = True
    if frames:
        dur = frames * h["spf"] / h["sr"]
        if vbr:
            return round((nbytes or audio) * 8 / dur / 1000), dur, True
        return round(h["br"] / 1000), dur, False
    return round(h["br"] / 1000), audio * 8 / h["br"], False


def read_track(path: Path):
    info = {"artist": "", "title": "", "bitrate": 0, "vbr": False, "duration": None, "size": 0,
            "a_start": 0, "a_end": 0}
    try:
        size = path.stat().st_size
        info["size"] = size
        with open(path, "rb") as f:
            v2, start = read_id3v2(f)
            v1 = read_id3v1(f, size)
            tags = {k: v2.get(k) or v1.get(k, "") for k in ("artist", "title")}
            info.update(tags)
            a_start = min(start, size)
            a_end = max(a_start, size - (128 if v1 else 0))
            a_end = max(a_start, a_end - ape_tag_size(f, a_end, a_start))
            info["a_start"], info["a_end"] = a_start, a_end
            audio = parse_mpeg(f, a_start, a_end)
        if audio:
            info["bitrate"], info["duration"], info["vbr"] = audio
        if info["duration"] is None and v2.get("tlen", "").isdigit():
            info["duration"] = int(v2["tlen"]) / 1000
    except (OSError, struct.error, ValueError, IndexError):
        pass
    return info


# ================================================================ elemek
@dataclass
class Item:
    index: int
    meta: list
    raw: str
    path: object
    is_rel: bool
    fname: str
    exists: bool = False
    artist: str = ""
    title: str = ""
    bitrate: int = 0
    vbr: bool = False
    duration: float = None
    size: int = 0
    source: str = ""
    group: int = 0
    remove: bool = False
    a_start: int = 0
    a_end: int = 0
    h_full: str = None
    h_audio: str = None
    fp: object = None
    sim: float = 0.0


def split_artist_title(text):
    text = re.sub(r"^\s*\d{1,3}\s*[.\-_)]\s*", "", text)
    for sep in (" - ", " – ", " — ", "_-_"):
        if sep in text:
            a, t = text.split(sep, 1)
            return a.strip(), t.strip()
    return "", text.strip()


def build_item(index, meta, raw, base):
    path, is_rel = resolve_path(raw, base)
    fname = re.split(r"[\\/]", raw.strip())[-1]
    if "%" in fname and ("://" in raw or raw.lower().startswith("file:")):
        fname = unquote(fname)
    stem = fname.rsplit(".", 1)[0] if "." in fname else fname
    it = Item(index, meta, raw, path, is_rel, fname)

    info = {}
    if path is not None and path.is_file():
        it.exists = True
        info = read_track(path)
    it.bitrate, it.vbr = info.get("bitrate", 0), info.get("vbr", False)
    it.size, it.duration = info.get("size", 0), info.get("duration")
    it.a_start, it.a_end = info.get("a_start", 0), info.get("a_end", 0)

    ext_dur, ext_text = parse_extinf(meta)
    if it.duration is None:
        it.duration = ext_dur
    a_t, t_t = info.get("artist", ""), info.get("title", "")
    a_n, t_n = split_artist_title(stem)
    a_e, t_e = split_artist_title(ext_text) if ext_text else ("", "")

    it.artist = a_t or a_n or a_e
    it.title = t_t or (t_n if a_n else (t_e or t_n))
    it.source = "ID3" if (a_t and t_t) else ("részben ID3" if (a_t or t_t) else
                                             ("fájlnév" if a_n else ("EXTINF" if a_e else "fájlnév")))
    return it


# ================================================================ csoportosítás
def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s).casefold()
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w]+", " ", s).split())


HASH_MODES = ("hash_file", "hash_audio")
MODE_ORDER = ("tag", "name", "path", "hash_file", "hash_audio", "sim")


def byte_range(it, mode):
    """Az összehasonlítandó bájttartomány: a teljes fájl vagy csak a hanganyag."""
    return (0, it.size) if mode == "hash_file" else (it.a_start, it.a_end)


def hash_range(path, start, end, chunk=1 << 20):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        f.seek(start)
        left = end - start
        while left > 0:
            b = f.read(min(chunk, left))
            if not b:
                break
            h.update(b)
            left -= len(b)
    return h.hexdigest()


def ensure_hashes(items, mode, progress=None):
    """Csak azokat a fájlokat hash-eli, amelyeknek van azonos hosszúságú társa."""
    attr = "h_full" if mode == "hash_file" else "h_audio"
    groups = {}
    for it in items:
        if it.exists:
            s, e = byte_range(it, mode)
            if e - s > 0:
                groups.setdefault(e - s, []).append(it)
    todo = [it for g in groups.values() if len(g) > 1 for it in g if getattr(it, attr) is None]
    cache = {}
    for n, it in enumerate(todo):
        if progress:
            progress(n, len(todo))
        s, e = byte_range(it, mode)
        ck = (os.path.normcase(os.path.normpath(str(it.path))), s, e)
        if ck not in cache:
            try:
                cache[ck] = hash_range(it.path, s, e)
            except OSError:
                cache[ck] = ""  # olvashatatlan
        setattr(it, attr, cache[ck])
    if progress:
        progress(len(todo), len(todo))
    return len(todo)


def key_of(it, mode):
    if mode in HASH_MODES:
        if not it.exists:
            return None
        s, e = byte_range(it, mode)
        if e - s <= 0:
            return None
        h = it.h_full if mode == "hash_file" else it.h_audio
        if h == "":
            return None
        if h is None:
            return ("egyedi", it.index)  # nincs azonos hosszú társa, nem lehet duplikáció
        return ("hash", e - s, h)
    if mode == "tag":
        a, t = norm(it.artist), norm(it.title)
        return (a, t) if a and t else None
    if mode == "name":
        stem = it.fname.rsplit(".", 1)[0] if "." in it.fname else it.fname
        return norm(stem) or None
    if it.path is not None:
        return os.path.normcase(os.path.normpath(str(it.path)))
    return it.raw.strip().casefold()


LOSSLESS = (".flac", ".wav", ".ape", ".wv", ".aif", ".aiff", ".alac")


def score(it, keep_by):
    br = 10 ** 6 if it.fname.lower().endswith(LOSSLESS) else it.bitrate  # veszteségmentes = legjobb
    k = {"bitrate": (br, it.size, it.duration or 0),
         "length": (it.duration or 0, it.bitrate, it.size),
         "size": (it.size, it.bitrate, it.duration or 0)}.get(keep_by, ())
    return (1 if it.exists else 0,) + k + (-it.index,)


def find_duplicates(items, modes, tol, keep_by, progress=None, thr=70.0, logic="and"):
    """modes: egy szempont (szöveg) vagy több (lista). logic: "and" = mindegyik kiválasztott
    szempontnak egyeznie kell, "or" = elég, ha bármelyik egyezik (a találatok összeláncolódnak).
    tol: másodperc vagy None (nem vizsgálja a hosszt). Visszaadja: nem vizsgálható darabszám."""
    if isinstance(modes, str):
        modes = (modes,)
    modes = tuple(dict.fromkeys(modes)) or ("tag",)
    keym = [m for m in modes if m != "sim"]
    simm = "sim" in modes
    for m in modes:
        if m in HASH_MODES:
            ensure_hashes(items, m, progress)
    if all(m in HASH_MODES for m in modes):
        tol = None  # azonos bájtok = azonos hossz, a tűrés itt értelmetlen
    for it in items:
        it.group, it.remove, it.sim = 0, False, 0.0
    sim_cid, skipped_sim = {}, 0
    if simm:
        clusters, skipped_sim = find_similar(items, thr, 10.0 if tol is None else tol, progress)
        for cid, c in enumerate(clusters):
            if len(c) > 1:
                for x in c:
                    sim_cid[x.index] = cid
        for it in items:
            it.group, it.remove = 0, False

    keys = {}
    for it in items:
        ks = [key_of(it, m) for m in keym]
        if simm:
            ks.append(sim_cid.get(it.index))      # None: nincs hasonló párja
        keys[it.index] = ks
    nsim = len(keym)                              # a hangminta-kulcs helye, ha van

    comps = []                                    # a jelölt csoportok
    skipped = 0
    if logic == "or" and len(modes) > 1:
        parent = {it.index: it.index for it in items}

        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        for pos in range(len(modes)):
            first = {}
            for it in items:
                k = keys[it.index][pos]
                if k is None:
                    continue
                if (pos, k) in first:
                    parent[find(it.index)] = find(first[(pos, k)])
                else:
                    first[(pos, k)] = it.index
        by_root = {}
        for it in items:
            real = [k for pos, k in enumerate(keys[it.index]) if not (simm and pos == nsim) and k is not None]
            if not real and not (simm and keys[it.index][nsim] is not None):
                skipped += 1
            by_root.setdefault(find(it.index), []).append(it)
        comps = list(by_root.values())
        if simm and not keym:
            skipped = skipped_sim
    else:
        buckets = {}
        for it in items:
            ks = keys[it.index]
            if any(k is None for k in ks[:len(keym)]):
                skipped += 1
                continue
            if simm and ks[nsim] is None:
                continue                          # nincs hasonló párja: nem lehet duplikáció
            buckets.setdefault(tuple(ks), []).append(it)
        comps = list(buckets.values())
        if simm:
            skipped = max(skipped, skipped_sim)

    found = []
    for members in comps:
        if simm or len(members) < 2:
            found.append(members)                 # a hangminta már figyelte a hosszt
            continue
        clusters = []
        for it in members:
            for c in clusters:
                ref = next((m.duration for m in c if m.duration is not None), None)
                if tol is None or it.duration is None or ref is None or abs(it.duration - ref) <= tol:
                    c.append(it)
                    break
            else:
                clusters.append([it])
        found.extend(clusters)
    gid = 0
    for c in found:
        if len(c) < 2:
            continue
        gid += 1
        best = max(c, key=lambda x: score(x, keep_by))
        for x in c:
            x.group, x.remove = gid, x is not best
    return skipped


# ================================================================ hangminta
# A hanganyagot 11025 Hz-es monóra dekódolja, majd Haitsma-Kalker típusú ujjlenyomatot
# készít: keretenként 32 bit, a 300-3000 Hz közötti sávok energiaváltozásából. Két
# ujjlenyomat bitenkénti eltérése (BER) mutatja a hasonlóságot; ez független a bitrátától,
# a formátumtól, a hangerőtől és a kisebb időeltolódástól (levágott intro, kódoló késleltetés).
SR = 11025
N_FFT, HOP, NBANDS = 2048, 512, 33
MAX_SECONDS = 20 * 60        # ennél hosszabb számnak csak az első 20 perce számít
FP_VERSION = 1
MAX_LAG, SEG = 60, 150       # eltolás-keresés: +-60 keret (~2,8 mp); mintaszakasz: 150 keret
CACHE_FILE = Path.home() / ".m3u_dedupe_hangminta.npz"
_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_LUT = None
_BANDS = {}


class MissingDeps(Exception):
    def __init__(self, msg, fixable=True):
        super().__init__(msg)
        self.fixable = fixable      # igaz: a telepítő ablak segíthet


class Cancelled(Exception):
    pass


@dataclass
class FP:
    bits: object                 # uint32 / keret
    valid: object                # bool / keret (a csendes keretek nem számítanak)
    dur: float                   # hossz másodpercben
    nvalid: int = 0
    sims: dict = field(default_factory=dict)   # már kiszámolt párok: másik elem indexe -> hasonlóság


def need_numpy():
    try:
        import numpy as np
    except ImportError:
        raise MissingDeps("A hangminta alapú összehasonlításhoz a numpy csomag kell.\n\n"
                          "Telepítés (parancssorban):\n"
                          "    python -m pip install numpy miniaudio") from None
    return np


def check_decoder():
    try:
        import miniaudio  # noqa: F401
        return
    except Exception as exc:  # noqa: BLE001 - nem csak ImportError lehet (pl. hiányzó DLL)
        problem = f"{type(exc).__name__}: {exc}"
    if find_ffmpeg():
        return
    msg = ("Nincs elérhető hangdekódoló.\n\nA miniaudio betöltése nem sikerült:\n"
           f"    {problem}\n\n")
    if getattr(sys, "frozen", False):
        msg += ("Ez az exe nem tartalmazza a miniaudio-t. Építsd újra az exe-t úgy, hogy a\n"
                "miniaudio és a numpy már telepítve van ugyanahhoz a Pythonhoz.\n\n")
    else:
        msg += ("Telepítés (parancssorban, ugyanahhoz a Pythonhoz, amivel a programot indítod):\n"
                "    python -m pip install miniaudio\n\n")
    raise MissingDeps(msg + "(vagy tedd az ffmpeg-et a PATH-ba)")


def decode_audio(path: Path):
    """Mono, 11025 Hz-es float32 hullámforma. Hibánál kivételt dob."""
    np = need_numpy()
    err = None
    if path.suffix.lower() in (".mp3", ".flac", ".wav", ".ogg"):
        try:
            import miniaudio
            snd = miniaudio.decode(path.read_bytes(), output_format=miniaudio.SampleFormat.SIGNED16,
                                   nchannels=1, sample_rate=SR)
            pcm = np.frombuffer(snd.samples, dtype=np.int16)
            return pcm[:SR * MAX_SECONDS].astype(np.float32) / 32768.0
        except ImportError:
            pass
        except Exception as exc:  # noqa: BLE001
            err = exc
    ffmpeg = find_ffmpeg()
    if ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-v", "error", "-nostdin", "-i", str(path), "-t", str(MAX_SECONDS),
             "-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"],
            capture_output=True, creationflags=_NO_WINDOW, timeout=900)
        raw = proc.stdout[:len(proc.stdout) // 2 * 2]
        if proc.returncode == 0 and raw:
            return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        err = err or RuntimeError(proc.stderr.decode("utf-8", "replace")[:200])
    raise RuntimeError(f"nem dekódolható: {err}")


def fingerprint(x):
    """Hullámformából FP; None, ha túl rövid vagy néma."""
    np = need_numpy()
    if len(x) < SR * 3:
        return None
    from numpy.lib.stride_tricks import sliding_window_view
    if not _BANDS:
        freqs = np.fft.rfftfreq(N_FFT, 1.0 / SR)
        edges = np.geomspace(300.0, 3000.0, NBANDS + 1)
        w = np.zeros((len(freqs), NBANDS), np.float32)
        for b in range(NBANDS):
            w[(freqs >= edges[b]) & (freqs < edges[b + 1]), b] = 1.0
        _BANDS["w"], _BANDS["win"] = w, np.hanning(N_FFT).astype(np.float32)
    w, win = _BANDS["w"], _BANDS["win"]
    frames = sliding_window_view(x, N_FFT)[::HOP]
    parts = []
    for s in range(0, len(frames), 1024):
        spec = np.fft.rfft(frames[s:s + 1024] * win, axis=1)
        parts.append((spec.real ** 2 + spec.imag ** 2).astype(np.float32) @ w)
    e = np.concatenate(parts).astype(np.float64)
    tot = e.sum(axis=1)
    peak = float(np.percentile(tot, 95))
    if peak <= 0:
        return None
    ok = tot > peak * 1e-5                      # a csendes keretek bitjei megbízhatatlanok
    d = e[:, :-1] - e[:, 1:]
    bits = (d[1:] - d[:-1]) > 0
    valid = ok[1:] & ok[:-1]
    h = np.packbits(bits, axis=1).view(">u4")[:, 0].astype(np.uint32)
    return FP(h, valid, len(x) / SR, int(valid.sum()))


def _popcnt(np, x):
    global _LUT
    if _LUT is None:
        _LUT = (np.unpackbits(np.arange(65536, dtype=">u2").view(np.uint8))
                .reshape(-1, 16).sum(axis=1).astype(np.uint8))
    return _LUT[x & 0xFFFF] + _LUT[x >> 16]


def _coarse(np, a, b):
    """Gyors, durva keresés: (legjobb eltolás keretben, BER) néhány mintaszakasz alapján."""
    from numpy.lib.stride_tricks import sliding_window_view as swv
    n_lags = 2 * MAX_LAG + 1
    la, lb = len(a.bits), len(b.bits)
    seg = min(SEG, max(8, la // 4))
    bp = np.concatenate([np.zeros(MAX_LAG, np.uint32), b.bits, np.zeros(MAX_LAG + seg, np.uint32)])
    vp = np.concatenate([np.zeros(MAX_LAG, bool), b.valid, np.zeros(MAX_LAG + seg, bool)])
    wb, wv = swv(bp, seg), swv(vp, seg)
    err, cnt = np.zeros(n_lags), np.zeros(n_lags)
    for frac in (0.25, 0.5, 0.75):
        s = max(0, min(int(la * frac) - seg // 2, la - seg, lb))
        x = a.bits[s:s + seg][None, :] ^ wb[s:s + n_lags]
        m = wv[s:s + n_lags] & a.valid[s:s + seg][None, :]
        err += np.where(m, _popcnt(np, x), 0).sum(axis=1)
        cnt += m.sum(axis=1)
    ber = np.where(cnt >= 0.9 * seg, err / np.maximum(cnt * 32.0, 1.0), 0.5)
    k = int(np.argmin(ber))
    return k - MAX_LAG, float(ber[k])


def _ber_at(np, a, b, lag):
    """BER a teljes átfedésen; a[i] <-> b[i + lag]. Visszaad: (BER, érvényes keretek száma)."""
    i0, i1 = max(0, -lag), min(len(a.bits), len(b.bits) - lag)
    if i1 - i0 < 8:
        return 0.5, 0
    m = a.valid[i0:i1] & b.valid[i0 + lag:i1 + lag]
    n = int(m.sum())
    if n == 0:
        return 0.5, 0
    e = np.where(m, _popcnt(np, a.bits[i0:i1] ^ b.bits[i0 + lag:i1 + lag]), 0).sum()
    return float(e) / (32.0 * n), n


def similarity(np, a, b):
    """Hasonlóság 0..100 között (100 = azonos hang)."""
    lag, ber = _coarse(np, a, b)
    if ber > 0.40:                               # különböző számok ~0,5 körül vannak
        return 0.0
    best, nbest = 0.5, 0
    for lg in (lag - 1, lag, lag + 1):
        r, n = _ber_at(np, a, b, lg)
        if r < best:
            best, nbest = r, n
    if nbest < 0.5 * min(a.nvalid, b.nvalid):    # az átfedés legalább a fele legyen
        return 0.0
    return max(0.0, 1.0 - 2.0 * best) * 100.0


def _cache_key(path: Path):
    try:
        st = path.stat()
    except OSError:
        return None
    return f"{os.path.normcase(os.path.abspath(path))}|{st.st_size}|{st.st_mtime_ns}"


def load_fp_cache():
    """Gyorsítótár olvasása. Csak sima számtömböket és szöveget tartalmazó .npz fájl, pickle nélkül
    (allow_pickle=False), ezért egy átírt fájl sem futtathat kódot. Bármilyen hiba -> üres tár."""
    try:
        import numpy as np
        with np.load(CACHE_FILE, allow_pickle=False) as z:
            if int(z["v"]) != FP_VERSION:
                return {}
            keys, nbits, nvalid, dur = z["keys"], z["nbits"], z["nvalid"], z["dur"]
            bits_all, packed_all = z["bits"], z["packed"]
            if bits_all.dtype != np.uint32 or packed_all.dtype != np.uint8:
                return {}
            n = len(keys)
            if not (len(nbits) == len(nvalid) == len(dur) == n):
                return {}
            if int(nbits.sum()) != len(bits_all):
                return {}
            out, bo, po = {}, 0, 0
            for i in range(n):
                nb, nv = int(nbits[i]), int(nvalid[i])
                pl = (nv + 7) // 8
                if nb < 0 or nv < 0 or nv > nb or po + pl > len(packed_all):
                    return {}
                out[str(keys[i])] = (bits_all[bo:bo + nb].copy(), packed_all[po:po + pl].copy(), nv, float(dur[i]))
                bo += nb
                po += pl
            return out
    except Exception:  # noqa: BLE001
        return {}


def save_fp_cache(cache):
    try:
        import numpy as np
        keys = list(cache)
        vals = [cache[k] for k in keys]
        tmp = CACHE_FILE.with_name(CACHE_FILE.name + ".tmp")
        with open(tmp, "wb") as f:
            np.savez(f, v=np.array(FP_VERSION),
                     keys=np.array(keys, dtype=str),
                     nbits=np.array([len(v[0]) for v in vals], dtype=np.int64),
                     nvalid=np.array([v[2] for v in vals], dtype=np.int64),
                     dur=np.array([v[3] for v in vals], dtype=np.float64),
                     bits=(np.concatenate([np.asarray(v[0], dtype=np.uint32) for v in vals])
                           if vals else np.zeros(0, np.uint32)),
                     packed=(np.concatenate([np.asarray(v[1], dtype=np.uint8) for v in vals])
                             if vals else np.zeros(0, np.uint8)))
        os.replace(tmp, CACHE_FILE)
    except Exception:  # noqa: BLE001
        pass


WORKERS = None   # None = automatikus; teszteléshez kézzel megadható


def worker_count():
    """Hány processzen készüljenek a hangminták: magok száma - 1 (hogy a felület ne akadjon), max. 8."""
    if WORKERS:
        return WORKERS
    return max(1, min(8, (os.cpu_count() or 1) - 1))


def _fp_worker(path_str):
    """Külön processzben is fut. Visszaad: (útvonal, bitek, érvényesek, hossz, hibaüzenet)."""
    try:
        fp = fingerprint(decode_audio(Path(path_str)))
    except Exception as exc:  # noqa: BLE001 - sérült / nem dekódolható fájl
        return path_str, None, None, 0.0, f"{type(exc).__name__}: {exc}"
    if fp is None:
        return path_str, None, None, 0.0, ""          # túl rövid vagy néma
    return path_str, fp.bits, fp.valid, fp.dur, ""


def _fp_parallel(paths, misses, workers, done, total, progress, label, accept):
    from concurrent.futures import ProcessPoolExecutor, wait, FIRST_COMPLETED
    pool = ProcessPoolExecutor(max_workers=workers)
    pending, nxt = {}, 0
    try:
        while nxt < len(paths) or pending:
            while nxt < len(paths) and len(pending) < workers * 2:   # kevés a függőben: gyors megszakítás
                pending[pool.submit(_fp_worker, paths[nxt])] = paths[nxt]
                nxt += 1
            finished, _ = wait(list(pending), timeout=0.2, return_when=FIRST_COMPLETED)
            for f in finished:
                p = pending.pop(f)
                try:
                    res = f.result()
                except BrokenProcessPool:
                    raise
                except Exception as exc:  # noqa: BLE001
                    res = (p, None, None, 0.0, f"{type(exc).__name__}: {exc}")
                accept(misses[p], res)
                done += 1
            if progress:
                progress(done, total, label)    # itt dobódik a Cancelled
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _make_fingerprints(misses, done, total, progress, label, accept):
    paths = list(misses)
    workers = min(worker_count(), len(paths))
    if workers > 1 and len(paths) >= 4:
        try:
            _fp_parallel(paths, misses, workers, done, total, progress, label, accept)
            return
        except Cancelled:
            raise
        except Exception:  # noqa: BLE001 - nem indítható több processz: egyesével folytatjuk
            pass
    done = total - sum(1 for p in paths if misses[p][0].fp is None)
    for p in paths:
        if misses[p][0].fp is not None:      # a párhuzamos szakaszban már elkészült
            continue
        if progress:
            progress(done, total, label)
        accept(misses[p], _fp_worker(p))
        done += 1


def ensure_fingerprints(items, progress=None):
    """Elkészíti a hiányzó ujjlenyomatokat: előbb a lemezes gyorsítótárból, a többit több processzen."""
    np = need_numpy()
    check_decoder()
    cache = load_fp_cache()
    todo = [it for it in items if it.exists and it.path is not None and it.fp is None]
    label = "Hangminták készítése"
    state = {"dirty": False, "err": None}

    def accept(its, res):
        _, bits, valid, dur, err = res
        if bits is None:
            if err and not state["err"]:
                state["err"] = f"{its[0].fname}: {err}"
            for it in its:
                it.fp = False
            return
        for it in its:
            it.fp = FP(bits, valid, dur, int(valid.sum()))
        key = _cache_key(its[0].path)
        if key:
            cache[key] = (bits, np.packbits(valid), len(valid), dur)
            state["dirty"] = True

    try:
        misses, done = {}, 0
        for it in todo:
            if progress and done % 50 == 0:
                progress(done, len(todo), label)
            key = _cache_key(it.path)
            hit = cache.get(key) if key else None
            if hit:
                bits, packed, nvalid, dur = hit
                valid = np.unpackbits(packed)[:nvalid].astype(bool)
                it.fp = FP(bits, valid, dur, int(valid.sum()))
                done += 1
            else:
                misses.setdefault(str(it.path), []).append(it)
        _make_fingerprints(misses, done, len(todo), progress, label, accept)
        if progress:
            progress(len(todo), len(todo), label)
    finally:
        if state["dirty"]:
            save_fp_cache(cache)
    if state["err"] and not any(isinstance(it.fp, FP) for it in items):
        raise MissingDeps("Egyetlen fájlt sem sikerült dekódolni.\n\nAz első hiba:\n    "
                          f"{state['err']}", fixable=False)


def find_similar(items, thr, tol, progress=None):
    """Hasonló hangú elemek csoportjai: (csoportok listája, nem vizsgálható darabszám)."""
    np = need_numpy()
    ensure_fingerprints(items, progress)
    ok = sorted((it for it in items if isinstance(it.fp, FP)), key=lambda it: it.fp.dur)
    parent = {it.index: it.index for it in ok}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    sims = {}
    n = len(ok)
    for ii, a in enumerate(ok):
        if progress and ii % 4 == 0:
            progress(ii, n, "Hangminták összehasonlítása")
        jj = ii + 1
        while jj < n and ok[jj].fp.dur - a.fp.dur <= tol:
            b = ok[jj]
            jj += 1
            s = a.fp.sims.get(b.index)
            if s is None:
                s = b.fp.sims.get(a.index)
            if s is None:
                s = similarity(np, a.fp, b.fp)
                a.fp.sims[b.index] = s
            if s >= thr:
                parent[root(a.index)] = root(b.index)
                sims[a.index] = max(sims.get(a.index, 0.0), s)
                sims[b.index] = max(sims.get(b.index, 0.0), s)
    if progress:
        progress(n, n, "Hangminták összehasonlítása")
    for it in items:
        it.sim = sims.get(it.index, 0.0)
    groups = {}
    for it in sorted(ok, key=lambda x: x.index):
        groups.setdefault(root(it.index), []).append(it)
    return list(groups.values()), len(items) - n


# ================================================================ külső összetevők
FFMPEG_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
PY_BITS = struct.calcsize("P") * 8
FROZEN = bool(getattr(sys, "frozen", False))


@dataclass
class Dep:
    key: str
    name: str
    ready: bool
    can_install: bool
    note: str
    checked: bool = False


def _win64_os():
    return os.name == "nt" and platform.machine().lower() in ("amd64", "x86_64", "arm64")


def dep_status():
    """A külső összetevők állapota (numpy, miniaudio, ffmpeg)."""
    has_pip = importlib.util.find_spec("pip") is not None
    out = []
    for mod, size in (("numpy", "15-20 MB"), ("miniaudio", "kb. 1 MB")):
        if importlib.util.find_spec(mod) is not None:
            out.append(Dep(mod, mod, True, False, "telepítve"))
        elif FROZEN:
            out.append(Dep(mod, mod, False, False, "az exe nem tartalmazza - építsd újra telepített csomaggal"))
        elif mod == "numpy" and os.name == "nt" and PY_BITS == 32:
            out.append(Dep(mod, mod, False, False, "32 bites Pythonhoz nincs kész csomag (64 bites Python kell)"))
        elif not has_pip:
            out.append(Dep(mod, mod, False, False, "a pip nem érhető el ebben a Pythonban"))
        else:
            out.append(Dep(mod, mod, False, True, f"letöltés: {size}", checked=True))
    ff = find_ffmpeg()
    if ff:
        out.append(Dep("ffmpeg", "ffmpeg", True, False, f"telepítve ({ff})"))
    elif _win64_os():
        out.append(Dep("ffmpeg", "ffmpeg", False, True,
                       "letöltés: kb. 113 MB; opcionális: M4A / AAC / WMA / OPUS fájlokhoz"))
    elif os.name == "nt":
        out.append(Dep("ffmpeg", "ffmpeg", False, False, "az ffmpeg letöltések csak 64 bites Windowsra érhetők el"))
    else:
        out.append(Dep("ffmpeg", "ffmpeg", False, False,
                       "telepítsd a csomagkezelővel (sudo apt install ffmpeg / brew install ffmpeg)"))
    return out


def sim_ready():
    """Használható-e a hangminta mód (numpy + valamelyik dekódoló)?"""
    return (importlib.util.find_spec("numpy") is not None
            and (importlib.util.find_spec("miniaudio") is not None or find_ffmpeg() is not None))


def first_run_pending():
    """Igaz az első indításnál (egyszer), utána hamis."""
    marker = DATA_DIR / "elso_inditas.txt"
    if marker.exists():
        return False
    try:
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        marker.write_text(__version__, encoding="utf-8")
    except OSError:
        pass
    return True


def pip_install(pkg, log, cancel, extra=()):
    """Csomag telepítése pip-pel ugyanabba a Pythonba, amelyik a programot futtatja."""
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-input", *extra, pkg]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL, creationflags=_NO_WINDOW)
    lines = []
    for raw in proc.stdout:
        line = raw.decode("utf-8", "replace").rstrip()
        lines.append(line)
        log(line)
        if cancel():
            proc.terminate()
            proc.wait()
            raise Cancelled()
    if proc.wait() != 0:
        if any("externally-managed-environment" in ln for ln in lines):
            raise RuntimeError(f"A {pkg} telepítését a rendszer Pythonja nem engedi. Használj virtuális "
                               "környezetet (python -m venv), vagy telepítsd a csomagkezelővel.")
        raise RuntimeError(f"A {pkg} telepítése nem sikerült (lásd a naplót).")
    importlib.invalidate_caches()
    try:                                        # frissen létrejött felhasználói csomagmappa
        import site
        user = site.getusersitepackages()
        if os.path.isdir(user) and user not in sys.path:
            site.addsitedir(user)
    except Exception:  # noqa: BLE001
        pass


def _http_get(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": f"M3UZeneDedupe/{__version__}"})
    return urllib.request.urlopen(req, timeout=timeout)


def download_ffmpeg(log, progress, cancel, url=FFMPEG_URL, sha_url=None, dest=None, verify=True):
    """Az ffmpeg.exe letöltése SHA-256 ellenőrzéssel a felhasználói mappába (rendszergazdai jog nélkül)."""
    dest = Path(dest or FFMPEG_DIR)
    sha_url = sha_url or (url + ".sha256")
    dest.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(dest).free < 400 * 1024 * 1024:
        raise RuntimeError("Kevés a szabad hely (legalább 400 MB kell).")
    log("Ellenőrző összeg lekérése…")
    with _http_get(sha_url) as r:
        found = re.search(r"\b[0-9a-fA-F]{64}\b", r.read(4096).decode("ascii", "replace"))
    if not found:
        raise RuntimeError("Az ellenőrző összeg nem értelmezhető, a letöltést nem indítom el.")
    expected = found.group(0).lower()
    part, exe_part = dest / "ffmpeg-letoltes.zip.part", dest / "ffmpeg.exe.part"
    try:
        log("ffmpeg letöltése…")
        h = hashlib.sha256()
        with _http_get(url) as r, open(part, "wb") as f:
            total = int(r.headers.get("Content-Length") or 0)
            got = 0
            while True:
                if cancel():
                    raise Cancelled()
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                f.write(chunk)
                h.update(chunk)
                got += len(chunk)
                progress(got, total)
        if total and got != total:
            raise RuntimeError("A letöltés megszakadt, a fájl nem teljes.")
        if h.hexdigest() != expected:
            raise RuntimeError("A letöltött fájl ellenőrző összege nem egyezik, ezért eldobtam.")
        log("Ellenőrző összeg rendben, kicsomagolás…")
        try:
            with zipfile.ZipFile(part) as z:
                member = next((n for n in z.namelist()
                               if n.replace("\\", "/").lower().endswith("/bin/ffmpeg.exe")), None)
                if member is None:
                    raise RuntimeError("A csomagban nincs bin/ffmpeg.exe.")
                with z.open(member) as src, open(exe_part, "wb") as dst:
                    shutil.copyfileobj(src, dst, 1 << 20)
        except zipfile.BadZipFile:
            raise RuntimeError("A letöltött zip sérült.") from None
        if verify:
            try:
                probe = subprocess.run([str(exe_part), "-version"], capture_output=True, timeout=60,
                                       creationflags=_NO_WINDOW)
                started = probe.returncode == 0
            except (OSError, subprocess.SubprocessError):
                started = False
            if not started:
                raise RuntimeError("A kicsomagolt ffmpeg nem indítható el ezen a gépen.")
        os.replace(exe_part, dest / "ffmpeg.exe")
        log(f"Kész: {dest / 'ffmpeg.exe'}")
    finally:
        for leftover in (part, exe_part):
            try:
                leftover.unlink()
            except OSError:
                pass


def run_install(keys, log, progress, cancel, pip_extra=(), ffmpeg_kwargs=None):
    """A kijelölt összetevők telepítése egymás után. Visszaad: {kulcs: (siker, üzenet)}."""
    results = {}
    for key in keys:
        try:
            if key in ("numpy", "miniaudio"):
                log(f"{key} telepítése…")
                pip_install(key, log, cancel, pip_extra)
            elif key == "ffmpeg":
                download_ffmpeg(log, progress, cancel, **(ffmpeg_kwargs or {}))
            else:
                raise RuntimeError(f"ismeretlen összetevő: {key}")
            results[key] = (True, "kész")
            log(f"{key}: kész.")
        except Cancelled:
            results[key] = (False, "megszakítva")
            log(f"{key}: megszakítva.")
            break
        except urllib.error.HTTPError as exc:
            results[key] = (False, f"A kiszolgáló hibát adott (HTTP {exc.code}).")
            log(f"{key}: HIBA - {results[key][1]}")
        except (urllib.error.URLError, TimeoutError) as exc:
            reason = getattr(exc, "reason", exc)
            results[key] = (False, f"Nem érhető el a letöltő kiszolgáló ({reason}). "
                                   "Ellenőrizd az internetkapcsolatot.")
            log(f"{key}: HIBA - {results[key][1]}")
        except Exception as exc:  # noqa: BLE001
            results[key] = (False, str(exc))
            log(f"{key}: HIBA - {exc}")
    return results


def about_text():
    """A Névjegy ablak és a --version kimenete."""
    def ver(mod):
        try:
            m = __import__(mod)
            return str(getattr(m, "__version__", "elérhető"))
        except Exception:  # noqa: BLE001
            return "nincs telepítve"
    ff = find_ffmpeg()
    return (f"{APP_NAME}\nVerzió: {__version__}\n\n"
            f"Python: {platform.python_version()} ({struct.calcsize('P') * 8} bites)"
            f"{' - exe' if getattr(sys, 'frozen', False) else ''}\n"
            f"Rendszer: {platform.system()} {platform.release()}\n"
            f"numpy: {ver('numpy')}\nminiaudio: {ver('miniaudio')}\n"
            f"ffmpeg: {ff or 'nincs'}\n"
            f"Hangminta-feldolgozás: {worker_count()} processz\n"
            f"Gyorsítótár: {CACHE_FILE}")


# ================================================================ mentés
def out_line(it, base: Path, out_dir: Path):
    if it.path is None or not it.is_rel:
        return it.raw
    try:
        if out_dir.resolve() == base.resolve():
            return it.raw
        return os.path.relpath(it.path, out_dir)
    except ValueError:
        return str(it.path)


def write_playlist(path: Path, header, items, base, enc, nl, tail=()):
    lines = [header]
    for it in items:
        if it.remove:
            continue
        lines.extend(it.meta)
        lines.append(out_line(it, base, path.parent))
    lines.extend(tail)                 # a lista végén álló megjegyzések megmaradnak
    text = nl.join(lines) + nl
    try:
        data = text.encode(enc)
    except UnicodeEncodeError:
        data = text.encode("utf-8")
    path.write_bytes(data)


def fmt_dur(d):
    if d is None:
        return ""
    d = int(round(d))
    return f"{d // 60}:{d % 60:02d}"


def fmt_br(it):
    return f"{'~' if it.vbr else ''}{it.bitrate} kbps" if it.bitrate else ""


# ================================================================ felület
class DepsDialog(tk.Toplevel):
    """Külső összetevők: állapot és telepítés a háttérben (előrehaladás, napló, megszakítás)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.title("Külső összetevők")
        self.transient(parent)
        self.resizable(False, False)
        self.q = queue.Queue()
        self.cancel_flag = False
        self.worker = None
        self.vars = {}
        self.status = tk.StringVar(value="")
        self.protocol("WM_DELETE_WINDOW", self.close)

        frm = ttk.Frame(self, padding=12)
        frm.pack(fill="both", expand=True)
        ttk.Label(frm, text="A hangminta mód (és az M4A / WMA fájlok) ezeket használja.\n"
                            "Jelöld be, amit telepítsek; a letöltés a háttérben fut.").pack(anchor="w")
        self.rows = ttk.Frame(frm)
        self.rows.pack(fill="x", pady=8)
        self.prog = ttk.Progressbar(frm, length=560, maximum=100)
        self.prog.pack(fill="x")
        ttk.Label(frm, textvariable=self.status).pack(anchor="w", pady=(4, 2))
        self.log = tk.Text(frm, height=9, width=80, state="disabled", wrap="word")
        self.log.pack(fill="both", expand=True)
        btns = ttk.Frame(frm)
        btns.pack(fill="x", pady=(8, 0))
        self.go_btn = ttk.Button(btns, text="Telepítés", command=self.start)
        self.go_btn.pack(side="left")
        self.cancel_btn = ttk.Button(btns, text="Megszakítás", command=self.cancel)
        self.cancel_btn.state(["disabled"])
        self.cancel_btn.pack(side="left", padx=8)
        ttk.Button(btns, text="Bezár", command=self.close).pack(side="right")
        self.build_rows()
        self.after(100, self.poll)

    def build_rows(self):
        for child in self.rows.winfo_children():
            child.destroy()
        self.vars = {}
        self.deps = dep_status()
        for r, dep in enumerate(self.deps):
            var = tk.BooleanVar(value=dep.checked)
            self.vars[dep.key] = var
            cb = ttk.Checkbutton(self.rows, text=dep.name, variable=var)
            if not dep.can_install:
                cb.state(["disabled"])
            cb.grid(row=r, column=0, sticky="w", padx=(0, 12), pady=2)
            mark = "✓ " if dep.ready else "✗ "
            ttk.Label(self.rows, text=mark + dep.note).grid(row=r, column=1, sticky="w")
        todo = [d for d in self.deps if d.can_install]
        self.go_btn.state(["!disabled"] if todo and not self.worker else ["disabled"])

    def add_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def start(self):
        keys = [d.key for d in self.deps if d.can_install and self.vars[d.key].get()]
        if not keys:
            self.status.set("Nincs kijelölt összetevő.")
            return
        self.cancel_flag = False
        self.prog.configure(value=0)
        self.go_btn.state(["disabled"])
        self.cancel_btn.state(["!disabled"])
        self.status.set("Telepítés folyamatban…")
        self.worker = threading.Thread(target=self._work, args=(keys,), daemon=True)
        self.worker.start()

    def _work(self, keys):
        res = run_install(keys, lambda t: self.q.put(("log", t)),
                          lambda got, total: self.q.put(("prog", got, total)),
                          lambda: self.cancel_flag)
        self.q.put(("done", res))

    def cancel(self):
        self.cancel_flag = True
        self.status.set("Megszakítás…")

    def poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if item[0] == "log":
                    self.add_log(item[1])
                elif item[0] == "prog":
                    got, total = item[1], item[2]
                    self.prog.configure(value=(100.0 * got / total) if total else 0)
                    self.status.set(f"Letöltés: {got / 1048576:.0f} / {total / 1048576:.0f} MB" if total
                                    else f"Letöltés: {got / 1048576:.0f} MB")
                elif item[0] == "done":
                    self.worker = None
                    self.cancel_btn.state(["disabled"])
                    bad = [k for k, (ok, _) in item[1].items() if not ok]
                    self.status.set("Minden kijelölt összetevő kész." if not bad
                                    else "Nem sikerült: " + ", ".join(bad) + " (lásd a naplót)")
                    self.build_rows()
        except queue.Empty:
            pass
        try:
            self.after(100, self.poll)
        except Exception:  # noqa: BLE001 - az ablak már bezárult
            pass

    def close(self):
        if self.worker is not None:
            self.cancel()          # előbb a futó telepítést állítjuk le
            return
        self.destroy()


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"{APP_NAME} {__version__}")
        try:
            self._icon = tk.PhotoImage(data=APP_ICON_PNG)
            self.iconphoto(True, self._icon)
        except Exception:  # noqa: BLE001 - az ikon nem létfontosságú
            pass
        self.geometry("1040x690")
        self.minsize(820, 480)

        self.items, self.header, self.base, self.enc, self.nl = [], "#EXTM3U", Path("."), "utf-8", "\n"
        self.tail = []
        self.busy = False
        self.pending = False
        self.cancel_flag = False
        self.src_path = None

        self.file_var = tk.StringVar()
        self.mode_vars = {m: tk.BooleanVar(value=(m == "tag")) for m in MODE_ORDER}
        self.logic_var = tk.StringVar(value="and")
        self.use_tol = tk.BooleanVar(value=True)
        self.tol_var = tk.StringVar(value="3")
        self.thr_var = tk.StringVar(value="60")
        self.keep_var = tk.StringVar(value="Legmagasabb bitráta")
        self.only_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value="Nyiss meg egy M3U listát.")

        pad = {"padx": 8, "pady": 4}
        top = ttk.Frame(self)
        top.pack(fill="x", **pad)
        top.columnconfigure(1, weight=1)
        ttk.Label(top, text="Lejátszási lista:").grid(row=0, column=0, sticky="w")
        ttk.Entry(top, textvariable=self.file_var, state="readonly").grid(row=0, column=1, sticky="ew", padx=6)
        self.open_btn = ttk.Button(top, text="Megnyitás…", command=self.pick)
        self.open_btn.grid(row=0, column=2)

        opt = ttk.LabelFrame(self, text="Mi számítson duplikációnak? (több szempont is bejelölhető)")
        opt.pack(fill="x", **pad)
        for text, val in (("Előadó + szám címe (ID3 tag, ennek hiányában fájlnév / EXTINF)", "tag"),
                          ("Fájlnév (kiterjesztés, ékezet, kis/nagybetű nélkül)", "name"),
                          ("Ugyanaz a fájl többször (teljes elérési út)", "path"),
                          ("Tartalom: a teljes fájl bájtra azonos (SHA-256)", "hash_file"),
                          ("Tartalom: a hanganyag bájtra azonos (ID3 / APE tagek nélkül)", "hash_audio"),
                          ("Hangminta hasonlósága, mint a Similarity (más bitráta / formátum is; "
                           "numpy + miniaudio kell)", "sim")):
            ttk.Checkbutton(opt, text=text, variable=self.mode_vars[val],
                            command=self.on_mode).pack(anchor="w", padx=10, pady=1)
        lg = ttk.Frame(opt)
        lg.pack(fill="x", padx=10, pady=(2, 0))
        ttk.Label(lg, text="Több szempontnál:").pack(side="left")
        self.logic_btns = [
            ttk.Radiobutton(lg, text="mindegyiknek egyeznie kell (ÉS)", value="and",
                            variable=self.logic_var, command=self.on_mode),
            ttk.Radiobutton(lg, text="elég, ha bármelyik egyezik (VAGY)", value="or",
                            variable=self.logic_var, command=self.on_mode)]
        for b in self.logic_btns:
            b.pack(side="left", padx=8)
        row = ttk.Frame(opt)
        row.pack(fill="x", padx=10, pady=4)
        self.tol_chk = ttk.Checkbutton(row, text="Csak akkor, ha a hossz eltérése legfeljebb",
                                       variable=self.use_tol, command=self.regroup)
        self.tol_chk.pack(side="left")
        sp = self.tol_spin = ttk.Spinbox(row, from_=0, to=600, width=5, textvariable=self.tol_var,
                                         command=self.regroup)
        sp.pack(side="left", padx=4)
        sp.bind("<Return>", lambda e: self.regroup())
        sp.bind("<FocusOut>", lambda e: self.regroup())
        ttk.Label(row, text="mp").pack(side="left")
        ttk.Label(row, text="     Melyiket tartsa meg:").pack(side="left")
        cb = ttk.Combobox(row, textvariable=self.keep_var, state="readonly", width=22,
                          values=["Legmagasabb bitráta", "Leghosszabb", "Legnagyobb fájlméret",
                                  "Listában az első"])
        cb.pack(side="left", padx=4)
        cb.bind("<<ComboboxSelected>>", lambda e: self.regroup())

        row2 = ttk.Frame(opt)
        row2.pack(fill="x", padx=10, pady=(0, 4))
        ttk.Label(row2, text="Hangminta módban - hasonlósági küszöb:").pack(side="left")
        self.thr_spin = ttk.Spinbox(row2, from_=30, to=100, width=5, textvariable=self.thr_var,
                                    command=self.regroup)
        self.thr_spin.pack(side="left", padx=4)
        self.thr_spin.bind("<Return>", lambda e: self.regroup())
        self.thr_spin.bind("<FocusOut>", lambda e: self.regroup())
        self.thr_spin.state(["disabled"])
        ttk.Label(row2, text="%   (100% = azonos hang; kisebb érték több találatot ad)").pack(side="left")

        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True, **pad)
        cols = ("state", "group", "artist", "title", "bitrate", "length", "sim", "source", "file")
        heads = ("Állapot", "Csop.", "Előadó", "Cím", "Bitráta", "Hossz", "Hasonl.", "Forrás", "Fájlnév")
        widths = (70, 45, 150, 200, 85, 55, 60, 80, 240)
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="browse")
        for c, h, w in zip(cols, heads, widths):
            self.tree.heading(c, text=h)
            self.tree.column(c, width=w, anchor="w", stretch=(c in ("artist", "title", "file")))
        ys = ttk.Scrollbar(mid, command=self.tree.yview)
        self.tree.configure(yscrollcommand=ys.set)
        self.tree.pack(side="left", fill="both", expand=True)
        ys.pack(side="right", fill="y")
        self.tree.tag_configure("remove", foreground="#b00020")
        self.tree.tag_configure("keepdup", foreground="#1a7f37")
        self.tree.bind("<Double-1>", self.toggle)

        bot = ttk.Frame(self)
        bot.pack(fill="x", **pad)
        ttk.Checkbutton(bot, text="Csak a duplikációk mutatása", variable=self.only_var,
                        command=self.refresh).pack(side="left")
        ttk.Button(bot, text="Névjegy…", command=self.about).pack(side="left", padx=(8, 0))
        ttk.Button(bot, text="Külső összetevők…", command=self.open_deps).pack(side="left", padx=8)
        self.save_btn = ttk.Button(bot, text="Mentés másként…", command=self.save)
        self.save_btn.pack(side="right")
        self.cancel_btn = ttk.Button(bot, text="Megszakítás", command=self.do_cancel)
        self.cancel_btn.state(["disabled"])
        self.cancel_btn.pack(side="right", padx=8)
        self.prog = ttk.Progressbar(bot, length=160)
        self.prog.pack(side="right", padx=8)
        ttk.Label(self, textvariable=self.status_var).pack(fill="x", padx=10, pady=(0, 2))
        ttk.Label(self, foreground="#666",
                  text="Tipp: dupla kattintással egy sor állapotát kézzel átkapcsolhatod "
                       "(marad / törlendő).").pack(fill="x", padx=10, pady=(0, 6))
        self.after(400, self.first_run)

    # ---------------------------------------------------------- betöltés
    def pick(self):
        p = filedialog.askopenfilename(
            title="M3U lista kiválasztása",
            filetypes=[("M3U lejátszási lista", "*.m3u *.m3u8"), ("Minden fájl", "*.*")])
        if p:
            self.load(Path(p))

    def load(self, path: Path):
        try:
            text, self.enc = read_text(path)
            self.nl = "\r\n" if "\r\n" in text else "\n"
            self.header, entries, tail = parse_playlist(text)
        except OSError as exc:
            messagebox.showerror("Hiba", f"A lista nem olvasható:\n{exc}")
            return
        self.set_busy(True)
        self.base, self.src_path = path.parent, path
        self.file_var.set(str(path))
        self.items, self.tail, self.skipped = [], tail, 0
        self.tree.delete(*self.tree.get_children())      # a régi lista sorai ne maradjanak ki
        total = max(len(entries), 1)
        self.prog.configure(maximum=total, value=0)
        for i, (meta, raw) in enumerate(entries):
            self.items.append(build_item(i, meta, raw, self.base))
            if i % 15 == 0:
                self.prog.configure(value=i)
                self.status_var.set(f"Beolvasás… {i}/{len(entries)}")
                self.update()
        self.prog.configure(value=total)
        self.set_busy(False)
        self.pending = False
        self.regroup()

    # ---------------------------------------------------------- csoportosítás
    def settings(self):
        try:
            tol = max(0, int(float(self.tol_var.get()))) if self.use_tol.get() else None
        except ValueError:
            tol = 3
        keep = {"Legmagasabb bitráta": "bitrate", "Leghosszabb": "length",
                "Legnagyobb fájlméret": "size"}.get(self.keep_var.get(), "first")
        try:
            thr = min(100.0, max(1.0, float(self.thr_var.get())))
        except ValueError:
            thr = 60.0
        return self.modes(), tol, keep, thr, self.logic_var.get()

    def set_busy(self, flag):
        self.busy = flag
        st = ["disabled"] if flag else ["!disabled"]
        self.open_btn.state(st)
        self.save_btn.state(st)

    def modes(self):
        sel = tuple(m for m in MODE_ORDER if self.mode_vars[m].get())
        if not sel:                                   # legalább egy szempont kell
            self.mode_vars["tag"].set(True)
            sel = ("tag",)
        return sel

    def update_mode_widgets(self):
        modes = self.modes()
        st = ["disabled"] if all(m in HASH_MODES for m in modes) else ["!disabled"]
        self.tol_chk.state(st)
        self.tol_spin.state(st)
        self.thr_spin.state(["!disabled"] if "sim" in modes else ["disabled"])
        for b in self.logic_btns:
            b.state(["!disabled"] if len(modes) > 1 else ["disabled"])

    def on_mode(self):
        self.update_mode_widgets()
        self.regroup()

    def do_cancel(self):
        self.cancel_flag = True

    def open_deps(self):
        dlg = DepsDialog(self)
        dlg.grab_set()
        self.wait_window(dlg)

    def first_run(self):
        if first_run_pending() and any(not d.ready for d in dep_status()):
            self.open_deps()

    def about(self):
        messagebox.showinfo("Névjegy", about_text())

    def hash_progress(self, done, total, label="Tartalom összehasonlítása"):
        self.prog.configure(maximum=max(total, 1), value=done)
        self.status_var.set(f"{label}… {done}/{total}")
        self.update()
        if self.cancel_flag:
            raise Cancelled()

    def regroup(self):
        if not self.items:
            if self.src_path is not None:          # üres lista: a felület is legyen üres
                self.tree.delete(*self.tree.get_children())
                self.skipped = 0
                self.status_var.set("A megnyitott lista üres - nincs mit vizsgálni.")
            return
        if self.busy:  # épp számol: a változtatást a végén érvényesítjük
            self.pending = True
            return
        modes, tol, keep, thr, logic = self.settings()
        heavy = any(m in HASH_MODES or m == "sim" for m in modes)
        done = True
        if heavy:
            self.cancel_flag = False
            self.set_busy(True)
            self.cancel_btn.state(["!disabled"])
        try:
            self.skipped = find_duplicates(self.items, modes, tol, keep, thr=thr, logic=logic,
                                           progress=self.hash_progress if heavy else None)
        except Cancelled:
            done = False
            self.status_var.set("Megszakítva - az eredmény nem változott.")
        except MissingDeps as exc:
            done = False
            if exc.fixable and messagebox.askyesno(
                    "Hiányzó összetevő", f"{exc}\n\nMegnyissam a telepítő ablakot?"):
                self.open_deps()
            elif not exc.fixable:
                messagebox.showerror("Hiba", str(exc))
            if not sim_ready():
                self.mode_vars["sim"].set(False)  # a hangmintát kivesszük
                if not any(v.get() for v in self.mode_vars.values()):
                    self.mode_vars["tag"].set(True)
                self.update_mode_widgets()
            self.pending = True                   # és újraszámolunk
        finally:
            if heavy:
                self.cancel_btn.state(["disabled"])
                self.set_busy(False)
        if done:
            self.refresh()
        if self.pending:
            self.pending = False
            self.regroup()

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        rows = self.items
        if self.only_var.get():
            rows = sorted((i for i in self.items if i.group), key=lambda i: (i.group, i.index))
        for it in rows:
            self.tree.insert("", "end", iid=str(it.index), values=self.row(it), tags=self.tags(it))
        self.update_status()

    def row(self, it):
        if not it.exists and it.path is not None:
            name = it.fname + "  (hiányzik)"
        else:
            name = it.fname
        return ("törlendő" if it.remove else "marad", it.group or "", it.artist, it.title,
                fmt_br(it), fmt_dur(it.duration), f"{it.sim:.0f}%" if it.sim else "", it.source, name)

    @staticmethod
    def tags(it):
        if it.remove:
            return ("remove",)
        return ("keepdup",) if it.group else ()

    def update_status(self):
        rem = sum(1 for i in self.items if i.remove)
        groups = len({i.group for i in self.items if i.group})
        msg = (f"Összes: {len(self.items)}  |  duplikáció-csoport: {groups}  |  "
               f"marad: {len(self.items) - rem}  |  törlendő: {rem}")
        if getattr(self, "skipped", 0):
            modes = self.modes()
            if "sim" in modes:
                why = "hiányzó, nem dekódolható vagy 3 mp-nél rövidebb fájl"
            elif any(m in HASH_MODES for m in modes):
                why = "hiányzó, üres vagy olvashatatlan fájl"
            else:
                why = "nincs előadó/cím"
            msg += f"  |  nem vizsgálható ({why}): {self.skipped}"
        self.status_var.set(msg)

    def toggle(self, event):
        iid = self.tree.identify_row(event.y)
        if not iid:
            return
        it = self.items[int(iid)]
        it.remove = not it.remove
        self.tree.item(iid, values=self.row(it), tags=self.tags(it))
        self.update_status()

    # ---------------------------------------------------------- mentés
    def save(self):
        if not self.items:
            messagebox.showinfo("Mentés", "Előbb nyiss meg egy listát.")
            return
        src = self.src_path
        p = filedialog.asksaveasfilename(
            title="Mentés másként", defaultextension=src.suffix or ".m3u",
            initialdir=str(src.parent), initialfile=src.stem + "_dedup" + src.suffix,
            filetypes=[("M3U lejátszási lista", "*.m3u *.m3u8"), ("Minden fájl", "*.*")])
        if not p:
            return
        try:
            write_playlist(Path(p), self.header, self.items, self.base, self.enc, self.nl, self.tail)
        except OSError as exc:
            messagebox.showerror("Hiba", f"Nem sikerült menteni:\n{exc}")
            return
        kept = sum(1 for i in self.items if not i.remove)
        messagebox.showinfo("Kész", f"Mentve: {p}\n\nBenne maradt: {kept} bejegyzés\n"
                                    f"Eltávolítva: {len(self.items) - kept}")


if __name__ == "__main__":
    import multiprocessing
    if "--version" in sys.argv:
        print(about_text())
        sys.exit(0)
    multiprocessing.freeze_support()   # exe-ben a munkafolyamatok indításához kell
    App().mainloop()
