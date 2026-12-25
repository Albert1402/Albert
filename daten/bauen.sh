#!/usr/bin/env bash
# Baut die Teildaten eines Landes: bauen.sh CODE ja|nein auszug.osm.pbf welt.geojson teil/
set -euo pipefail
C=$1; Q=$(realpath "$3"); W=$(realpath "$4"); mkdir -p "$5"; Z=$(realpath "$5"); T=$(mktemp -d); cd "$(dirname "$0")"
H=motorway,motorway_link,trunk,trunk_link,primary,primary_link,secondary,secondary_link,tertiary,tertiary_link
[ "$C" = DE ] && H=$H,unclassified,residential,living_street
osmium tags-filter "$Q" n/highway=speed_camera w/maxspeed "r/ISO3166-1=$C" "r/ISO3166-1:alpha2=$C" -o "$T/a.osm.pbf"
osmium tags-filter "$T/a.osm.pbf" "r/ISO3166-1=$C" "r/ISO3166-1:alpha2=$C" -o "$T/g.osm.pbf"
osmium export "$T/g.osm.pbf" --geometry-types=polygon -f geojson -o "$T/g.geojson" 2>/dev/null || echo '{"features":[]}' > "$T/g.geojson"
osmium tags-filter "$T/a.osm.pbf" n/highway=speed_camera "w/highway=$H" -o "$T/b.osm.pbf"
osmium export "$T/b.osm.pbf" --geometry-types=point,linestring -u type_id -f geojsonseq -c export.json | python3 kacheln.py land "$C" "$2" "$T/g.geojson" "$W" "$Z/$C"
rm -rf "$T"
