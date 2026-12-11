# Der perfekte Keks

Auswertungen der jährlichen Keks-Verkostung als statische Seiten, ein Ordner je Jahrgang.

## Aufbau

- `index.html`: Übersicht aller Jahrgänge (erzeugt)
- `stil.css`, `report.js`: gemeinsamer Stil und gemeinsame Diagramme aller Jahrgänge
- `vorlagen/`: HTML-Vorlagen für Startseite und Jahrgangsseite
- `einlesen.py`: liest die Auswertungstabelle (ODS) eines Jahres und schreibt die anonymen Rohdaten
- `auswertung.py`: berechnet für alle Jahrgänge Zahlen und Texte und schreibt die Seiten
- `<jahr>/`: ein Jahrgang
  - `jahr.json`: Art der Verkostung (`rang`: Kekse in Reihenfolge bringen, `note`: 1 bis 10 Punkte je Keks), Punkte für Platz 1, optional `monat` und `hinweis` (Anmerkung unter der Rangliste)
  - `stimmzettel.csv`: anonymisiert, `bogen,keks,platz` oder `bogen,keks,note`
  - `kekse.csv`: Nummer und Name der Kekse
  - `daten.js`, `index.html`: erzeugt, nicht von Hand ändern

## Ansehen

Online: https://rgrund-inform.github.io/DerPerfekteKekse/ (ein Jahrgang z. B. https://rgrund-inform.github.io/DerPerfekteKekse/2026/). GitHub Pages veröffentlicht den Stand von `main`.

Lokal: `index.html` im Browser öffnen. Die Seite lädt d3 von cdnjs und braucht dafür Internet.

## Daten neu berechnen

```sh
python3 auswertung.py
```

Schreibt `daten.js` und `index.html` aller Jahrgänge und die Startseite. Texte ändert man in `auswertung.py`, den Seitenaufbau in `vorlagen/`.

## Neuer Jahrgang

```sh
python3 einlesen.py <tabelle.ods> <jahr>
python3 auswertung.py
```

`einlesen.py` übernimmt nur Stimmzettel und Keksnamen. Namen von Bäckern und Testern gehören nicht in dieses Repo, die Tabellen selbst auch nicht.
