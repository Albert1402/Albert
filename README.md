# Vorblick

Web-App für Tempolimit, Gefahren und Blitzer mit deutscher Ansage. In Deutschland dürfen Fahrer Blitzer-Warnungen während der Fahrt nicht nutzen (§ 23 Abs. 1c StVO).

Daten: © OpenStreetMap-Mitwirkende, OpenFreeMap, Bayerische Vermessungsverwaltung, Natural Earth, Copernicus Sentinel-2 / BKG.

## Dienste für die Navigation

- Route: OSRM-Server des FOSSGIS e. V. (https://routing.openstreetmap.de/about.html): höchstens eine Anfrage pro Sekunde, keine starke Nutzung, Quellenangabe.
- Adresssuche: Photon (https://photon.komoot.io), Nutzung in vernünftigem Umfang.
- Ersatz, wenn Photon ausfällt: Nominatim. Es gilt https://operations.osmfoundation.org/policies/nominatim/ : höchstens eine Anfrage pro Sekunde für alle Nutzer zusammen, keine Suche beim Tippen, Ergebnisse zwischenspeichern, Quellenangabe. Die App fragt dort nur an, wenn jemand auf «Suchen» tippt.

- Meldungen: Supabase, Gratis-Plan (Tabellen und Regeln in `server/schema.sql`). Der Schlüssel in `index.html` ist der öffentliche.

Für viele Nutzer oder eine kostenpflichtige App braucht es eigene oder bezahlte Server.

Ortsliste orte.json: GeoNames (https://www.geonames.org), CC BY 4.0, über das Paket all-the-cities.
