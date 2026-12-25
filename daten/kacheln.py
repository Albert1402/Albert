"""Macht aus OpenStreetMap-Auszügen kleine Dateien für die App: feste Blitzer und Tempolimits je Kachel.
  osmium export ... | kacheln.py land  CODE ja|nein grenze.geojson welt.geojson teil/CODE
  kacheln.py zusammen welt.geojson teil/ ziel/"""
import json, math, os, sys
from collections import defaultdict
from shapely import STRtree
from shapely.geometry import Point, box, shape
from shapely.ops import unary_union
from shapely.prepared import prep

G = 0.12
FEST = {'none': 0, 'walk': 7, 'DE:rural': 100, 'DE:motorway': 0, 'DE:zone30': 30, 'DE:zone:30': 30, 'DE:living_street': 7,
        'AT:rural': 100, 'AT:motorway': 130, 'FR:rural': 80, 'FR:motorway': 130, 'IT:rural': 90, 'IT:motorway': 130, 'CZ:rural': 90, 'CZ:motorway': 130,
        'PL:rural': 90, 'PL:motorway': 140, 'ES:rural': 90, 'ES:motorway': 120, 'CH:rural': 80, 'CH:motorway': 120, 'HU:rural': 90, 'HU:motorway': 130, 'SK:rural': 90}
HAUPT = {'motorway', 'trunk', 'primary', 'secondary', 'tertiary'}
kachelvon = lambda x, y: (math.floor(y / G + 1e-9), math.floor(x / G + 1e-9))

def limit(s):
    """Liefert (Zahl, ist_mph) oder None."""
    if s is None: return None
    if s in FEST: return FEST[s], False
    if s.endswith(':urban') and not s.startswith('GB'): return 50, False
    s = s.split(';')[0].strip(); mph = s.endswith('mph'); s = s[:-3].strip() if mph else s
    return (int(s), mph) if s.isdigit() and 0 < int(s) <= (80 if mph else 140) else None

def teile(punkte):
    """Zerlegt eine Straße in Stücke je Kachel, mit einem Punkt Überlappung."""
    akt, stueck = kachelvon(*punkte[0]), [punkte[0]]
    for a, b in zip(punkte, punkte[1:]):
        stueck.append(b)
        if kachelvon(*b) != akt:
            yield akt, stueck
            akt, stueck = kachelvon(*b), [a, b]
    if len(stueck) > 1: yield akt, stueck

class Welt:
    def __init__(self, datei):
        self.namen, self.formen = [], []
        for f in json.load(open(datei))['features']:
            p = f['properties']; c = p.get('ISO_A2_EH') or '-99'
            c = {'KOS': 'XK', 'CYN': 'CY'}.get(p.get('ADM0_A3'), c)
            g = shape(f['geometry'])
            for t in getattr(g, 'geoms', [g]): self.namen.append(c); self.formen.append(t)
        self.baum = STRtree(self.formen)
    def land(self, x, y):
        i = self.baum.query_nearest(Point(x, y), max_distance=0.3)
        return self.namen[i[0]] if len(i) else ''

    def zellen(self, ky, kx):
        """Länder in 8 x 8 Feldern einer Kachel, von Süden nach Norden, von Westen nach Osten."""
        da = {self.namen[i] for i in self.baum.query(box(kx * G, ky * G, (kx + 1) * G, (ky + 1) * G), predicate='intersects')}
        if len(da) == 1: return list(da)
        if not da: return [self.land((kx + .5) * G, (ky + .5) * G)]
        return [self.land((kx + (i + .5) / 8) * G, (ky + (j + .5) / 8) * G) for j in range(8) for i in range(8)]

def lies(quelle):
    for z in quelle:
        z = z.strip('\x1e \n')
        if z: yield json.loads(z)

def land(code, blitzer, grenze, welt, ziel):
    formen = [shape(f['geometry']) for f in json.load(open(grenze))['features'] if f['geometry']['type'].endswith('Polygon') and code in (f['properties'].get('ISO3166-1'), f['properties'].get('ISO3166-1:alpha2'))]
    if formen:
        im = prep(unary_union(formen).simplify(0.0005)); hier = lambda x, y: im.contains(Point(x, y))
    else:  # Länder mit Überseegebieten: Grenze aus Natural Earth
        w = Welt(welt); erlaubt = {code, 'GB'} if code == 'IE' else {code, 'SM', 'VA'} if code == 'IT' else {code, 'GI'} if code == 'ES' else {code}
        hier = lambda x, y: w.land(x, y) in erlaubt
    k = defaultdict(lambda: ([], []))
    for f in lies(sys.stdin):
        t, g = f['properties'], f['geometry']; l = limit(t.get('maxspeed')); art = 4 if l and l[1] else 0
        if g['type'] == 'Point':
            x, y = g['coordinates']
            if blitzer and t.get('highway') == 'speed_camera' and hier(x, y): k[kachelvon(x, y)][0].append([f['id'], round(y, 5), round(x, 5), l[0] if l else 0] + ([1] if art else []))
        elif g['type'] == 'LineString' and l:
            h = t.get('highway', '').replace('_link', ''); art += (1 if h in HAUPT else 0) + (2 if t.get('oneway') in ('yes', '1') or h == 'motorway' else 0)
            for (ky, kx), st in teile(g['coordinates']):
                r, vy, vx = [l[0], art], 0, 0
                for x, y in st:
                    iy, ix = round((y - ky * G) * 1e5), round((x - kx * G) * 1e5); r += [iy - vy, ix - vx]; vy, vx = iy, ix
                k[ky, kx][1].append(json.dumps(r, separators=(',', ':')))
    os.makedirs(os.path.dirname(ziel) or '.', exist_ok=True)
    with open(ziel, 'w') as d:
        for (ky, kx), (b, w) in k.items(): d.write(json.dumps([ky, kx, b, w], separators=(',', ':')) + '\n')
    n = sum(len(b) for b, _ in k.values())
    print(f'{code}: {len(k)} Kacheln, {n} Blitzer, Grenze {"genau" if formen else "grob"}, {os.path.getsize(ziel) / 1e6:.0f} MB', flush=True)

def zusammen(welt, teil, ziel):
    w = Welt(welt); orte = defaultdict(list); offen = {}
    for c in sorted(os.listdir(teil)):
        offen[c] = open(f'{teil}/{c}', 'rb'); pos = 0
        for z in offen[c]:
            ky, kx = z[1:40].split(b',')[:2]; orte[int(ky), int(kx)].append((c, pos)); pos += len(z)
    summe = nb = 0
    for (ky, kx), wo in orte.items():
        b, s = {}, {}
        for c, pos in wo:
            offen[c].seek(pos); _, _, bb, ww = json.loads(offen[c].readline())
            for q in bb: b[q[0]] = q
            for q in ww: s[q] = 1
        zellen = w.zellen(ky, kx)
        codes = sorted(set(zellen))
        kopf = f'"land":"{codes[0]}"' if len(codes) == 1 else f'"land":"","g":{json.dumps(codes, separators=(",", ":"))},"z":"{"".join(str(codes.index(z)) for z in zellen)}"'
        t = '{%s,"b":%s,"w":[%s]}' % (kopf, json.dumps(list(b.values()), separators=(',', ':')), ','.join(s))
        os.makedirs(f'{ziel}/{ky}', exist_ok=True); open(f'{ziel}/{ky}/{kx}.json', 'w').write(t); summe += len(t); nb += len(b)
    print(f'Zusammen: {len(orte)} Kacheln, {nb} Blitzer, {summe / 1e6:.0f} MB')
    if nb < int(os.environ.get('MIN_BLITZER', '15000')): sys.exit('Zu wenige Blitzer, Daten unvollständig')
    if summe > 950e6: sys.exit('Zu groß für GitHub Pages')

if __name__ == '__main__':
    a = sys.argv
    if a[1] == 'land': land(a[2], a[3] == 'ja', *a[4:7])
    else: zusammen(*a[2:5])
