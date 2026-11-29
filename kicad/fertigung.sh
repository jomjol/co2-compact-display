#!/bin/sh
# Erzeugt die Fertigungsdaten aus co2_kompakt.kicad_pcb (KiCad 7/8: kicad-cli)
set -e
cd "$(dirname "$0")"
PCB=co2_kompakt.kicad_pcb
OUT=fertigung
rm -rf "$OUT"; mkdir -p "$OUT/gerber"
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Mask,B.Mask,F.Silkscreen,B.Silkscreen,B.Paste,Edge.Cuts \
  --no-x2 --subtract-soldermask --use-drill-file-origin -o "$OUT/gerber/" "$PCB"
kicad-cli pcb export drill --format excellon --drill-origin plot --excellon-units mm \
  --generate-map --map-format gerberx2 -o "$OUT/gerber/" "$PCB"
kicad-cli pcb export pos --side both --format csv --units mm --use-drill-file-origin \
  -o "$OUT/bestueckung_positionen.csv" "$PCB"
kicad-cli pcb export svg --layers B.Cu,B.Mask,B.Silkscreen,Edge.Cuts --mirror --exclude-drawing-sheet \
  --page-size-mode 2 -o "$OUT/vorschau_unterseite.svg" "$PCB"
kicad-cli pcb export svg --layers F.Cu,F.Mask,F.Silkscreen,Edge.Cuts --exclude-drawing-sheet \
  --page-size-mode 2 -o "$OUT/vorschau_oberseite.svg" "$PCB"
(cd "$OUT/gerber" && rm -f ../co2_kompakt_gerber.zip && zip -q ../co2_kompakt_gerber.zip *)
echo "fertig: $OUT/co2_kompakt_gerber.zip"
