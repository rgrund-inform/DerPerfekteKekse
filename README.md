# Der perfekte Keks

Auswertungen der jährlichen Keks-Verkostung als statische Seiten, ein Ordner je Jahrgang.

## Aufbau

- `index.html`: Übersicht aller Jahrgänge
- `stil.css`: gemeinsamer Stil
- `2026/`: Report 2026
  - `stimmzettel.csv`: ein Platz je Bogen und Keks, anonymisiert (`bogen,keks,platz`)
  - `kekse.csv`: Nummer und Name der Kekse
  - `auswertung.py`: berechnet daraus `daten.js` (Korrelationen, Zufallstest, Karte der Bögen)
  - `report.js`, `index.html`: die Seite

## Ansehen

Online: https://rgrund-inform.github.io/DerPerfekteKekse/ (Report 2026: https://rgrund-inform.github.io/DerPerfekteKekse/2026/). GitHub Pages veröffentlicht den Stand von `main`.

Lokal: `2026/index.html` im Browser öffnen. Die Seite lädt d3 von cdnjs und braucht dafür Internet.

## Daten neu berechnen

```sh
cd 2026 && python3 auswertung.py
```

## Neuer Jahrgang

Ordner kopieren, `stimmzettel.csv` und `kekse.csv` ersetzen, `auswertung.py` laufen lassen und den Jahrgang in `index.html` verlinken. Die Texte in `<jahr>/index.html` und der Zufallswert `ZUFALL` in `report.js` gehen von neun Keksen aus.

Die Stimmzettel enthalten keine Namen. Rohdaten mit Namen gehören nicht in dieses Repo.
