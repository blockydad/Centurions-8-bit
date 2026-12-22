#!/usr/bin/env bash
# Build the Terror Citadel test cartridge: assets -> assemble -> link -> .car
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; cd "$ROOT"
B=tools/bin; mkdir -p build
python3 tools/citadel/make_assets.py
python3 tools/briefing/brief_assets.py build/gen/brief_assets.inc
python3 tools/cutscene/cut_assets.py build/gen
$B/ca65 -I src -I build/gen --bin-include-dir assets/audio -o build/citadel.o src/citadel.s
$B/ld65 -C src/cart128.cfg -o build/citadel.rom -Ln build/citadel.lbl build/citadel.o
python3 tools/make_car.py build/citadel.rom build/citadel.car 14
echo "built build/citadel.car"
