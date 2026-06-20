#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────────────────────
# UNMAKER Doom II Soundtrack Mod — Rebuild Script
# ──────────────────────────────────────────────────────────────────────────────
# Usage:
#   ./build_mod.sh              # normal rebuild (cached)
#   ./build_mod.sh --force      # force re-encode all audio
#   ./build_mod.sh mylist.json  # use a different tracklist
#
# What it does:
#   1. Reads tracklist.json  (or your custom one)
#   2. Scans Unmaker/, SONIC FRAGMENTS/, Deads/ for source files
#   3. Converts only what's needed to OGG (cached, fast on re-runs)
#   4. Produces build/UnmakerDoomII.wad and build/UnmakerDoomII.pk3
#
# To adjust which track plays on which map → edit tracklist.json
# ──────────────────────────────────────────────────────────────────────────────
set -euo pipefail
cd "$(dirname "$0")"

ARGS=("$@")
PYTHON="${PYTHON:-python3}"

echo "╔══════════════════════════════════════════════════════╗"
echo "║     UNMAKER — Doom II Soundtrack Mod Builder        ║"
echo "╚══════════════════════════════════════════════════════╝"
echo ""

# Run the builder engine
$PYTHON build/build_wad.py "${ARGS[@]}"

echo ""
echo "To test:  gzdoom -file build/UnmakerDoomII.wad"
