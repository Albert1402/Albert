#!/usr/bin/env bash
# Baut die Kartendaten: bauen.sh auszug.osm.pbf ziel/
set -euo pipefail
cd "$(dirname "$0")"; Q=$(realpath "$1"); mkdir -p "$2"; Z=$(realpath "$2"); T=$(mktemp -d)
osmium getid -r -t "$Q" r51477 -o "$T/de.osm.pbf"
osmium export "$T/de.osm.pbf" --geometry-types=polygon -f geojson -o "$T/de.geojson"
osmium tags-filter "$Q" n/highway=speed_camera w/maxspeed -o "$T/a.osm.pbf"
osmium tags-filter "$T/a.osm.pbf" n/highway=speed_camera w/highway=motorway,motorway_link,trunk,trunk_link,primary,primary_link,secondary,secondary_link,tertiary,tertiary_link,unclassified,residential,living_street -o "$T/b.osm.pbf"
osmium export "$T/b.osm.pbf" --geometry-types=point,linestring -u type_id -f geojsonseq -c export.json | python3 kacheln.py "$T/de.geojson" "$Z"
rm -rf "$T"
