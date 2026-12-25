"""Macht aus dem OpenStreetMap-Auszug kleine Dateien für die App: feste Blitzer und Tempolimits je Kachel.
Aufruf: osmium export ... | python3 kacheln.py grenze.geojson ziel/"""
import json, math, os, sys
from collections import defaultdict
from shapely.geometry import Point, shape
from shapely.ops import unary_union
from shapely.prepared import prep

G = 0.08
FEST = {'none': 0, 'DE:urban': 50, 'DE:rural': 100, 'DE:motorway': 0, 'DE:zone30': 30, 'DE:zone:30': 30, 'DE:living_street': 7, 'walk': 7}
HAUPT = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary'}

def limit(s):
    if s is None: return None
    if s in FEST: return FEST[s]
    s = s.split(';')[0].strip()
    return int(s) if s.isdigit() and 0 < int(s) <= 130 else None

def teile(punkte):
    """Zerlegt eine Straße in Stücke je Kachel, mit einem Punkt Überlappung."""
    k = lambda p: (math.floor(p[1] / G), math.floor(p[0] / G))
    akt, stueck = k(punkte[0]), [punkte[0]]
    for a, b in zip(punkte, punkte[1:]):
        stueck.append(b)
        if k(b) != akt:
            yield akt, stueck
            akt, stueck = k(b), [a, b]
    if len(stueck) > 1: yield akt, stueck

def main(grenze, ziel, quelle):
    flaechen = [shape(f['geometry']) for f in json.load(open(grenze))['features'] if f['geometry']['type'].endswith('Polygon')]
    if not flaechen: sys.exit('Keine Landesgrenze gefunden')
    de = unary_union(flaechen).simplify(0.0005); im_land = prep(de)
    kachel = defaultdict(lambda: ([], []))
    for z in quelle:
        z = z.strip('\x1e \n')
        if not z: continue
        f = json.loads(z); t = f['properties']; g = f['geometry']; l = limit(t.get('maxspeed'))
        if g['type'] == 'Point':
            x, y = g['coordinates']
            if t.get('highway') == 'speed_camera' and im_land.contains(Point(x, y)):
                kachel[math.floor(y / G), math.floor(x / G)][0].append([f['id'], round(y, 5), round(x, 5), l or 0])
        elif g['type'] == 'LineString' and l is not None:
            h = t.get('highway', '').replace('_link', ''); art = (1 if h in HAUPT else 0) + (2 if t.get('oneway') in ('yes', '1') or h == 'motorway' else 0)
            for (ky, kx), st in teile(g['coordinates']):
                r, vy, vx = [l, art], 0, 0
                for x, y in st:
                    iy, ix = round((y - ky * G) * 1e5), round((x - kx * G) * 1e5)
                    r += [iy - vy, ix - vx]; vy, vx = iy, ix
                kachel[ky, kx][1].append(json.dumps(r, separators=(',', ':')))
    n = 0
    for (ky, kx), (b, w) in kachel.items():
        land = 'DE' if im_land.contains(Point((kx + .5) * G, (ky + .5) * G)) else ''
        os.makedirs(f'{ziel}/{ky}', exist_ok=True)
        s = '{"land":"%s","b":%s,"w":[%s]}' % (land, json.dumps(b, separators=(',', ':')), ','.join(w))
        open(f'{ziel}/{ky}/{kx}.json', 'w').write(s); n += len(s)
    blitzer = sum(len(b) for b, _ in kachel.values())
    print(f'{len(kachel)} Kacheln, {blitzer} Blitzer, {sum(len(w) for _, w in kachel.values())} Straßenstücke, {n / 1e6:.0f} MB')
    if blitzer < int(os.environ.get('MIN_BLITZER', '1000')): sys.exit('Zu wenige Blitzer, Daten unvollständig')
    if n > 950e6: sys.exit('Zu groß für GitHub Pages')

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.stdin)
