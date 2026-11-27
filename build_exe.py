#!/usr/bin/env python3
"""M3U Zene-duplikáció szűrő - exe készítő (Windows).

    python build_exe.py              -> az éppen futtató Pythonnal épít egy exe-t
    python build_exe.py --both       -> 64 bites ÉS 32 bites exe (py -3-64 / py -3-32 kell hozzá)
    python build_exe.py --x64        -> csak 64 bites (py -3-64)
    python build_exe.py --x86        -> csak 32 bites (py -3-32)
    python build_exe.py --dry-run    -> csak kiírja, mit csinálna, nem épít

Az eredmény a dist mappába kerül: M3U-Zene-Dedupe-<verzió>-x64.exe / -x86.exe.
A verziószámot a m3u_dedupe_zene.py-ból olvassa (__version__), az ikont a make_icon.py készíti.
A 32 bites változatban nincs "Similarity" mód (a numpy-hoz nincs 32 bites Windows csomag).
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "m3u_dedupe_zene.py"
NAME = "M3U-Zene-Dedupe"
BUILD = HERE / "build_tmp"


def read_version():
    m = re.search(r'^__version__\s*=\s*["\']([^"\']+)["\']', SRC.read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("Nem találom a __version__ sort a m3u_dedupe_zene.py-ban.")
    return m.group(1)


def version_tuple(ver):
    nums = [int(x) for x in re.findall(r"\d+", ver)][:4]
    return tuple(nums + [0] * (4 - len(nums)))


def version_file_text(ver):
    t = version_tuple(ver)
    vs = ", ".join(str(x) for x in t)
    dotted = ".".join(str(x) for x in t)
    # csak ASCII, hogy semmilyen kódlap ne zavarjon be
    return f"""VSVersionInfo(
  ffi=FixedFileInfo(filevers=({vs}), prodvers=({vs}), mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', ''),
      StringStruct('FileDescription', 'M3U Zene-duplikacio szuro'),
      StringStruct('FileVersion', '{dotted}'),
      StringStruct('InternalName', '{NAME}'),
      StringStruct('OriginalFilename', '{NAME}.exe'),
      StringStruct('ProductName', 'M3U Zene Dedupe'),
      StringStruct('ProductVersion', '{ver}')])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""


def py_has(cmd, module):
    try:
        r = subprocess.run(cmd + ["-c", f"import {module}"], capture_output=True, timeout=60)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def py_bits(cmd):
    try:
        r = subprocess.run(cmd + ["-c", "import struct;print(struct.calcsize('P')*8)"],
                           capture_output=True, text=True, timeout=60)
        return int(r.stdout.strip()) if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None


def targets(args):
    if "--both" in args:
        return [("x64", ["py", "-3-64"]), ("x86", ["py", "-3-32"])]
    if "--x64" in args:
        return [("x64", ["py", "-3-64"])]
    if "--x86" in args:
        return [("x86", ["py", "-3-32"])]
    bits = struct_bits()
    return [("x64" if bits == 64 else "x86", [sys.executable])]


def struct_bits():
    import struct
    return struct.calcsize("P") * 8


def build_one(label, cmd, ver, ico, verfile, dry):
    print(f"\n=== {label} ({' '.join(cmd)}) ===")
    bits = None if dry else py_bits(cmd)
    if not dry:
        if bits is None:
            print(f"HIBA: a(z) '{' '.join(cmd)}' nem indítható. Telepítsd a megfelelő Pythont (python.org).")
            return None
        print(f"Python: {bits} bites")
        if not py_has(cmd, "PyInstaller"):
            print("HIBA: nincs PyInstaller. Telepítés: " + " ".join(cmd) + " -m pip install pyinstaller")
            return None
    sim = label == "x64"
    if not dry:
        if sim and not py_has(cmd, "numpy"):
            print("FIGYELEM: nincs numpy -> az exe-ben nem lesz Similarity mód. "
                  "Telepítés: " + " ".join(cmd) + " -m pip install numpy")
        if sim and not py_has(cmd, "miniaudio"):
            print("FIGYELEM: nincs miniaudio -> az exe csak ffmpeg-gel tud dekódolni. "
                  "Telepítés: " + " ".join(cmd) + " -m pip install miniaudio")
    if not sim:
        print("Megjegyzés: a 32 bites exe Similarity mód nélkül készül (nincs hozzá numpy).")

    work = BUILD / label
    pi = cmd + ["-m", "PyInstaller", "--clean", "--noconfirm", "--onefile", "--windowed", "--noupx",
                "--name", f"{NAME}-{ver}-{label}",
                "--icon", str(ico), "--version-file", str(verfile),
                "--distpath", str(HERE / "dist"), "--workpath", str(work), "--specpath", str(work)]
    if sim:
        pi += ["--hidden-import", "_cffi_backend", "--hidden-import", "miniaudio"]
    pi.append(str(SRC))
    print("Parancs:", " ".join(pi))
    out = HERE / "dist" / f"{NAME}-{ver}-{label}.exe"
    if dry:
        return out
    if subprocess.call(pi) != 0 or not out.is_file():
        print("HIBA: a PyInstaller nem sikerült.")
        return None
    print(f"Kész: {out} ({out.stat().st_size // 1024} kB)")
    return out


def main(argv):
    dry = "--dry-run" in argv
    ver = read_version()
    print(f"{NAME} verzió: {ver}")
    BUILD.mkdir(exist_ok=True)
    sys.path.insert(0, str(HERE))
    import make_icon
    ico = BUILD / "m3u_dedupe.ico"
    make_icon.write_icon(ico)
    verfile = BUILD / "version_info.txt"
    verfile.write_text(version_file_text(ver), encoding="ascii")

    results = [(lab, build_one(lab, cmd, ver, ico, verfile, dry)) for lab, cmd in targets(argv)]
    print("\n--- Összegzés ---")
    ok = True
    for lab, path in results:
        print(f"{lab}: {path if path else 'SIKERTELEN'}")
        ok = ok and bool(path)
    if not dry:
        shutil.rmtree(BUILD, ignore_errors=True)
        if sys.stdin and sys.stdin.isatty():
            input("Nyomj Entert a kilépéshez...")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
