#!/usr/bin/env python3
"""
UNMAKER Doom II Soundtrack WAD Builder — Engine
Reads tracklist.json and source files, produces .wad + .pk3.

Usage:  python3 build/build_wad.py [tracklist.json]

You don't need to edit this file. Edit tracklist.json instead.
"""

import struct, os, subprocess, sys, shutil, zipfile, json
from pathlib import Path

BASE_DIR    = Path(__file__).resolve().parent.parent
BUILD_DIR   = BASE_DIR / "build"
UNMAKER_DIR = BASE_DIR / "Unmaker"
SONIC_DIR   = BASE_DIR / "SONIC FRAGMENTS"
DEADS_DIR   = BASE_DIR / "Deads"

# Source file discovery — maps "PREFIX/TrackName" → actual file path
SOURCE_DIRS = {
    "UNMAKER": UNMAKER_DIR,
    "SONIC":   SONIC_DIR,
    "DEADS":   DEADS_DIR,
}

# ─── Helpers ─────────────────────────────────────────────────────────────────

def discover_sources():
    """Build a map of all discoverable source tracks → file paths."""
    sources = {}

    # UNMAKER: "UNMAKER/Imperial" → Unmaker/01. Imperial.mp3
    def _title_case(s):
        return s.strip().title()

    pattern_map = {
        "UNMAKER": lambda f: _title_case(f.name.split(". ", 1)[1].replace(".mp3", ""))
                            if ".mp3" in f.name.lower() else None,
        "SONIC":   lambda f: _title_case(f.name.split(" - ")[2].replace(" - SONIC FRAGMENTS.wav", ""))
                            if f.name.count(" - ") >= 2 and f.suffix.lower() == ".wav" else None,
        "DEADS":   lambda f: _title_case(f.name.split(". ", 1)[1].replace(".mp3", ""))
                            if ".mp3" in f.name.lower() else None,
    }

    for prefix, directory in SOURCE_DIRS.items():
        if not directory.exists():
            print(f"  ⚠ Source directory {directory} not found, skipping {prefix}")
            continue
        for f in sorted(directory.iterdir()):
            if not f.is_file():
                continue
            extract = pattern_map[prefix]
            try:
                name = extract(f)
                if name:
                    key = f"{prefix}/{name}"
                    sources[key] = f
            except Exception:
                pass

    return sources


def fmt_name(name):
    name = name[:8].encode("ascii")
    return name + b"\x00" * (8 - len(name))


def convert_to_ogg(source_path, dest_path, force=False):
    if dest_path.exists() and not force:
        return
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y",
        "-i", str(source_path),
        "-c:a", "libvorbis",
        "-q:a", "5",
        "-vn",
        str(dest_path)
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"\n  ERROR converting {source_path}:")
        print(result.stderr)
        sys.exit(1)


def build_wad(wad_path, ogg_dir, lumps):
    lumps_data = [(name, (ogg_dir / f"{name}.ogg").read_bytes()) for name, _ in lumps]
    num_lumps = len(lumps_data)

    with open(wad_path, "wb") as wad:
        wad.write(b"PWAD")
        wad.write(struct.pack("<I", num_lumps))
        dir_off_pos = wad.tell()
        wad.write(struct.pack("<I", 0))

        entries = []
        for name, data in lumps_data:
            offset = wad.tell()
            wad.write(data)
            entries.append((name, offset, len(data)))

        dir_offset = wad.tell()
        for name, offset, size in entries:
            wad.write(struct.pack("<II", offset, size))
            wad.write(fmt_name(name))

        wad.seek(dir_off_pos)
        wad.write(struct.pack("<I", dir_offset))

    sz = os.path.getsize(wad_path)
    print(f"  → {wad_path.name}  ({sz / 1024 / 1024:.1f} MB, {num_lumps} lumps)")


def build_pk3(pk3_path, ogg_dir, lumps):
    with zipfile.ZipFile(pk3_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for name, _ in lumps:
            zf.write(ogg_dir / f"{name}.ogg", f"music/{name}.ogg")
    sz = os.path.getsize(pk3_path)
    print(f"  → {pk3_path.name}  ({sz / 1024 / 1024:.1f} MB)")


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    # Determine tracklist path
    if len(sys.argv) > 1:
        tl_path = Path(sys.argv[1])
    else:
        tl_path = BASE_DIR / "tracklist.json"

    if not tl_path.exists():
        print(f"ERROR: Tracklist not found: {tl_path}")
        print("Create a tracklist.json or pass one as argument.")
        sys.exit(1)

    print("=" * 58)
    print("  UNMAKER — Doom Soundtrack Mod Builder")
    print("=" * 58)
    print()

    # 1. Load tracklist
    print(f"Loading tracklist: {tl_path.name}")
    with open(tl_path) as f:
        tracklist = json.load(f)
    # Strip comments (keys starting with //)
    lumps = [(k, v) for k, v in tracklist.items() if not k.startswith("//")]
    lumps.sort(key=lambda x: LUMP_ORDER.get(x[0], 999))

    print(f"  {len(lumps)} lumps mapped")
    print()

    # 2. Discover source files
    print("Scanning source directories...")
    sources = discover_sources()
    if not sources:
        print("  No source files found! Check your directory structure.")
        print(f"  Expected: {UNMAKER_DIR}/, {SONIC_DIR}/, {DEADS_DIR}/")
        sys.exit(1)
    print(f"  {len(sources)} unique tracks found")
    print()

    # 3. Validate all referenced sources exist
    print("Validating sources...")
    needed = set(v for _, v in lumps)
    missing = [k for k in needed if k not in sources]
    if missing:
        print("  MISSING SOURCES:")
        for k in missing:
            print(f"    ✗ {k}")
        print("\n  Available tracks:")
        for k in sorted(sources):
            print(f"    ✓ {k}")
        sys.exit(1)
    else:
        print(f"  All {len(needed)} required sources found ✓")
    print()

    # 4. Convert to OGG (with caching)
    ogg_cache = BUILD_DIR / "ogg_cache"
    force_reencode = "--force" in sys.argv
    print("Converting to OGG Vorbis (cached)...")
    for key in needed:
        safe = key.replace("/", "_").replace(" ", "_")
        dst = ogg_cache / f"{safe}.ogg"
        src = sources[key]
        print(f"  {key}...", end=" ")
        convert_to_ogg(src, dst, force_reencode)
        print("cached" if not force_reencode else "re-encoded")
    print()

    # 5. Link lumps to per-lump OGG files
    lump_ogg = BUILD_DIR / "lump_ogg"
    lump_ogg.mkdir(exist_ok=True)
    for name, key in lumps:
        safe = key.replace("/", "_").replace(" ", "_")
        src = ogg_cache / f"{safe}.ogg"
        dst = lump_ogg / f"{name}.ogg"
        if not dst.exists():
            dst.hardlink_to(src)

    # 6. Build WAD + PK3 — output name based on tracklist filename
    name = "UnmakerDoomII" if tl_path.stem == "tracklist" else tl_path.stem
    wad_name = f"{name}.wad"
    pk3_name = f"{name}.pk3"
    print(f"Building mod files ({name})...")
    build_wad(BUILD_DIR / wad_name, lump_ogg, lumps)
    build_pk3(BUILD_DIR / pk3_name, lump_ogg, lumps)
    print()

    # 7. Cleanup
    shutil.rmtree(lump_ogg, ignore_errors=True)
    print("Done!  Files in build/:")
    for f in sorted(BUILD_DIR.iterdir()):
        if f.is_file() and f.suffix in (".wad", ".pk3"):
            print(f"    {f.name}  ({f.stat().st_size / 1024 / 1024:.1f} MB)")
    print()


LUMP_ORDER = {
    # ── Screens ──
    "d_dm2ttl": 0,   # Doom II title
    "d_dm2int": 1,   # Doom II intermission
    "d_read_m": 2,   # Doom II help text
    "d_intro":  3,   # Doom 1 demo intro
    "d_inter":  4,   # Doom 1 intermission
    "d_bunny":  5,   # Doom 1 credits / bunny scroll
    # ── Doom II maps ──
    "d_runnin": 10,  # MAP01
    "d_stalks": 2,   # MAP02
    "d_countd": 3,   # MAP03
    "d_betwee": 4,   # MAP04
    "d_doom":   5,   # MAP05
    "d_the_da": 6,   # MAP06
    "d_shawn":  7,   # MAP07
    "d_ddtblu": 8,   # MAP08
    "d_in_cit": 9,   # MAP09
    "d_dead":   10,  # MAP10
    "d_stlks2": 11,  # MAP11
    "d_theda2": 12,  # MAP12
    "d_doom2":  13,  # MAP13
    "d_ddtbl2": 14,  # MAP14
    "d_runni2": 15,  # MAP15
    "d_dead2":  16,  # MAP16
    "d_stlks3": 17,  # MAP17
    "d_romero": 18,  # MAP18
    "d_shawn2": 19,  # MAP19
    "d_messag": 20,  # MAP20
    "d_count2": 21,  # MAP21
    "d_ddtbl3": 22,  # MAP22
    "d_ampie":  23,  # MAP23
    "d_theda3": 24,  # MAP24
    "d_adrian": 25,  # MAP25
    "d_messg2": 26,  # MAP26
    "d_romer2": 27,  # MAP27
    "d_tense":  28,  # MAP28
    "d_shawn3": 29,  # MAP29
    "d_openin": 30,  # MAP30
    "d_evil":   31,  # MAP31
    "d_ultima": 32,  # MAP32
    # ── Doom 1 maps (Ultimate Doom, 4 episodes) ──
    "d_e1m1": 100,  "d_e1m2": 101,  "d_e1m3": 102,  "d_e1m4": 103,
    "d_e1m5": 104,  "d_e1m6": 105,  "d_e1m7": 106,  "d_e1m8": 107,
    "d_e1m9": 108,
    "d_e2m1": 200,  "d_e2m2": 201,  "d_e2m3": 202,  "d_e2m4": 203,
    "d_e2m5": 204,  "d_e2m6": 205,  "d_e2m7": 206,  "d_e2m8": 207,
    "d_e2m9": 208,
    "d_e3m1": 300,  "d_e3m2": 301,  "d_e3m3": 302,  "d_e3m4": 303,
    "d_e3m5": 304,  "d_e3m6": 305,  "d_e3m7": 306,  "d_e3m8": 307,
    "d_e3m9": 308,
    "d_e4m1": 400,  "d_e4m2": 401,  "d_e4m3": 402,  "d_e4m4": 403,
    "d_e4m5": 404,  "d_e4m6": 405,  "d_e4m7": 406,  "d_e4m8": 407,
    "d_e4m9": 408,
}


if __name__ == "__main__":
    main()
