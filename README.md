# UNMAKER — Doom Soundtrack Mod

An homage to the Unmaykr (Doom Eternal / Doom 64) - the gun the LLNN named their [Unmaker album](https://www.youtube.com/watch?v=fQBMBB9f8og&list=PLe3UPCHpSqZmkwgUy-st6jjjzfyqcvkOj) after. 

Replace the Doom II (or Doom 1) soundtrack with tracks from LLNN's UNMAKER, SONIC FRAGMENTS, and DEADS projects.

## Files

| File | Purpose |
|------|---------|
| `tracklist.json` | **Edit this** to change which track plays where |
| `build_mod.sh` | **Run this** to rebuild the mod after editing |
| `build/build_wad.py` | Builder engine — leave this alone |
| `build/UnmakerDoomII.wad` | Output — drag onto GZDoom |
| `build/UnmakerDoomII.pk3` | Same thing, different format |

## Usage

```bash
# Build (or rebuild after editing tracklist.json)
./build_mod.sh

# Force re-encode all audio (edit source files → rebuild)
./build_mod.sh --force

# Use a custom tracklist file
./build_mod.sh doom1.json
```

The output filename matches your tracklist: `tracklist.json` → `UnmakerDoomII.wad`, `doom1.json` → `doom1.wad`.

### Playing

```
gzdoom -file build/UnmakerDoomII.wad
```

Or just drag-and-drop the `.wad` or `.pk3` onto the GZDoom window.

## Editing the Tracklist

Open `tracklist.json`. Each entry maps a **lump name** to a **source track**:

```json
"d_runnin": "UNMAKER/Division"
```

The lump name determines where it plays. A full lump reference is in `tracklist.json` itself, but here's the gist:

### Doom II lumps

| Lump | Plays for | Lump | Plays for |
|------|-----------|------|-----------|
| `d_dm2ttl` | Title screen | `d_stlks3` | MAP17 |
| `d_dm2int` | Intermission | `d_romero` | MAP18 |
| `d_read_m` | "Read This!" | `d_shawn2` | MAP19 |
| `d_runnin` | MAP01 | `d_messag` | MAP20 |
| `d_stalks` | MAP02 | `d_count2` | MAP21 |
| `d_countd` | MAP03 | `d_ddtbl3` | MAP22 |
| `d_betwee` | MAP04 | `d_ampie` | MAP23 |
| `d_doom` | MAP05 | `d_theda3` | MAP24 |
| `d_the_da` | MAP06 | `d_adrian` | MAP25 |
| `d_shawn` | MAP07 | `d_messg2` | MAP26 |
| `d_ddtblu` | MAP08 | `d_romer2` | MAP27 |
| `d_in_cit` | MAP09 | `d_tense` | MAP28 |
| `d_dead` | MAP10 | `d_shawn3` | MAP29 |
| `d_stlks2` | MAP11 | `d_openin` | MAP30 |
| `d_theda2` | MAP12 | `d_evil` | MAP31 |
| `d_doom2` | MAP13 | `d_ultima` | MAP32 |
| `d_ddtbl2` | MAP14 | | |
| `d_runni2` | MAP15 | | |
| `d_dead2` | MAP16 | | |

### Doom 1 lumps (for a separate mod)

| Lumps | What |
|-------|------|
| `d_intro` | Demo intro |
| `d_inter` | Intermission |
| `d_bunny` | Credits |
| `d_e1m1` – `d_e1m9` | Episode 1 |
| `d_e2m1` – `d_e2m9` | Episode 2 |
| `d_e3m1` – `d_e3m9` | Episode 3 |
| `d_e4m1` – `d_e4m9` | Episode 4 (Ultimate Doom) |

### Source track prefixes

| Prefix | Source | Format |
|--------|--------|--------|
| `UNMAKER/` | `Unmaker/` | Metal versions (MP3) |
| `SONIC/` | `SONIC FRAGMENTS/` | Synth/orchestral versions (WAV) |
| `DEADS/` | `Deads/` | DEADS tracks (MP3) |

### What tracks are available?

```bash
python3 -c "
import json
tl = json.load(open('tracklist.json'))
for k, v in tl.items():
    if not k.startswith('//') and '/' in v:
        print(f'  {v}')
" | sort -u
```

## Editing audio files

Edit the source MP3/WAV in Audacity, then rebuild with `--force`:

```bash
./build_mod.sh --force
```

Or edit the cached OGG directly in `build/ogg_cache/` and just `./build_mod.sh` (no `--force`) to repack.

## Making a Doom 1 mod

Create a new JSON file (e.g. `doom1.json`) with Doom 1 lump names, referencing the same source tracks:

```json
{
  "d_e1m1": "UNMAKER/Imperial",
  "d_e1m2": "UNMAKER/Desecrator",
  ...
}
```

Then build it:

```bash
./build_mod.sh doom1.json
```

## Disclaimer
This is a mod builder. It does not include any actual mod file or distribute any copyrighted music.

This was built entirely by Opencode's big-pickle LLM model
