"""Eine Liste aller Blitzer für die Karte und die Routenplanung: blitzerliste.py teil/ ziel.json"""
import json, os, re, sys
b = {}
for c in sorted(os.listdir(sys.argv[1])):
    for z in open(f'{sys.argv[1]}/{c}'):
        if re.match(r'\[-?\d+,-?\d+,\[\],', z): continue
        for q in json.loads(z)[2]: b[q[0]] = q
json.dump(list(b.values()), open(sys.argv[2], 'w'), separators=(',', ':'))
print(f'Blitzerliste: {len(b)} Blitzer, {os.path.getsize(sys.argv[2]) / 1e6:.1f} MB')
if len(b) < int(os.environ.get('MIN_BLITZER', '15000')): sys.exit('Zu wenige Blitzer')
