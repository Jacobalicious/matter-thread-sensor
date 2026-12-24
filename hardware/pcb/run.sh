#!/bin/bash
# Rebuild the board files: place.py (parts, nets, tracks) -> finish.py (ground pour) -> check -> gerbers. Needs Docker.
set -e
cd "$(dirname "$0")"
K="docker run --rm -u $(id -u):$(id -g) -e HOME=/tmp -v $PWD:/w -w /w kicad/kicad:9.0"
$K python3 /w/place.py
$K python3 /w/finish.py
$K kicad-cli pcb drc --severity-all --format report -o drc.txt sensor.kicad_pcb || true
grep -E "Found|\*\*" drc.txt | head -20
rm -rf out && mkdir -p out/gerbers
$K kicad-cli pcb export gerbers -l F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask -o out/gerbers/ sensor.kicad_pcb
$K kicad-cli pcb export drill --format excellon --excellon-separate-th -o out/gerbers/ sensor.kicad_pcb
echo "Done: zip the files in out/gerbers"
