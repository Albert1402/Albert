#!/usr/bin/env bash
# Lädt die Länder einer Gruppe nacheinander und baut ihre Teildaten: gruppe.sh "DE AT ..." welt.geojson teil/
set -euo pipefail
D=$(dirname "$0")
for C in $1; do
  read -r _ NAME BL < <(grep "^$C " "$D/laender.txt")
  ok=
  for N in $NAME $(case $C in GB) echo great-britain;; MK) echo north-macedonia;; esac); do
    if curl -fsSL --retry 8 --retry-delay 60 --retry-connrefused --connect-timeout 30 -o "$C.osm.pbf" "https://download.geofabrik.de/europe/$N-latest.osm.pbf"; then ok=1; break; fi
  done
  if [ -z "$ok" ]; then echo "::error::$C konnte nicht geladen werden"; exit 1; fi
  "$D/bauen.sh" "$C" "$BL" "$C.osm.pbf" "$2" "$3"
  rm "$C.osm.pbf"
done
