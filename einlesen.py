"""Liest eine Auswertungstabelle (ODS) der Verkostung und schreibt die anonymen Rohdaten eines Jahrgangs.

Aufruf:  python3 einlesen.py <tabelle.ods> <jahr>

Schreibt <jahr>/stimmzettel.csv, <jahr>/kekse.csv und <jahr>/jahr.json.
Namen von Bäckern und Testern werden nicht übernommen. Braucht nur die Python-Standardbibliothek.
"""
import csv
import json
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

TABELLE = "{urn:oasis:names:tc:opendocument:xmlns:table:1.0}"
TEXT = "{urn:oasis:names:tc:opendocument:xmlns:text:1.0}"


def lies_blaetter(pfad):
    """Alle Tabellenblätter als {Name: Zeilen}, jede Zeile eine Liste von Zelltexten."""
    with zipfile.ZipFile(pfad) as archiv:
        wurzel = ET.fromstring(archiv.read("content.xml"))
    blaetter = {}
    for blatt in wurzel.iter(TABELLE + "table"):
        zeilen = []
        for zeile in blatt.iter(TABELLE + "table-row"):
            zellen = []
            for zelle in zeile:
                if zelle.tag not in (TABELLE + "table-cell", TABELLE + "covered-table-cell"):
                    continue
                inhalt = " ".join("".join(p.itertext()) for p in zelle.iter(TEXT + "p")).strip()
                wiederholt = int(zelle.get(TABELLE + "number-columns-repeated", "1"))
                zellen.extend([inhalt] * min(wiederholt, 100))
            while zellen and not zellen[-1]:
                zellen.pop()
            # Leere Zeilen bleiben als Trenner erhalten, lange Wiederholungen am Blattende nicht.
            wiederholt = int(zeile.get(TABELLE + "number-rows-repeated", "1"))
            zeilen.extend([zellen] * (min(wiederholt, 3) if zellen else 1))
        blaetter[blatt.get(TABELLE + "name")] = zeilen
    return blaetter


def zelle(zeile, spalte):
    return zeile[spalte] if spalte < len(zeile) else ""


def lies_raenge(blatt):
    """Blatt 'Erfassung': eine Zeile je Platz, eine Spalte je Stimmzettel, in den Zellen die Keksnummer."""
    plaetze = []
    for zeile in blatt[1:]:
        if zelle(zeile, 0) != str(len(plaetze) + 1):
            break
        plaetze.append(zeile)
    anzahl = len(plaetze)
    stimmen = []
    bogen = 0
    for spalte in range(1, max(len(z) for z in plaetze)):
        werte = [zelle(z, spalte) for z in plaetze]
        if not any(werte):
            continue
        bogen += 1
        if sorted(werte) != sorted(str(k) for k in range(1, anzahl + 1)):
            raise SystemExit(f"Spalte {spalte}: kein vollständiger Stimmzettel: {werte}")
        for platz, keks in enumerate(werte, start=1):
            stimmen.append({"bogen": bogen, "keks": int(keks), "platz": platz})
    punkte = next((z for z in blatt if zelle(z, 0).lower() == "punkte"), None)
    punkte_platz_1 = int(next(v for v in punkte[1:] if v)) if punkte else anzahl
    return stimmen, punkte_platz_1


def lies_noten(blatt):
    """Blatt 'Berechnung' (2016): eine Zeile je Keks, eine Spalte je Tester, in den Zellen 1 bis 10 Punkte."""
    # Rechts neben den Testern stehen berechnete Spalten, die erste heißt "Durchschnitt".
    ende = blatt[0].index("Durchschnitt") if "Durchschnitt" in blatt[0] else len(blatt[1])
    stimmen = []
    for zeile in blatt[2:]:
        if not zelle(zeile, 0).isdigit():
            continue
        for bogen in range(1, min(ende, len(zeile))):
            if zeile[bogen].isdigit():
                stimmen.append({"bogen": bogen, "keks": int(zeile[0]), "note": int(zeile[bogen])})
    return stimmen


def lies_kekse(blatt, spalte_nummer, spalte_name, nummern):
    kopf = blatt[0]
    nr, bezeichnung = kopf.index(spalte_nummer), kopf.index(spalte_name)
    kekse = []
    for zeile in blatt[1:]:
        if zelle(zeile, nr).isdigit() and int(zeile[nr]) in nummern:
            kekse.append({"keks": int(zeile[nr]), "name": zelle(zeile, bezeichnung)})
    return sorted(kekse, key=lambda k: k["keks"])


def schreibe_csv(pfad, zeilen):
    with open(pfad, "w", newline="", encoding="utf-8") as f:
        schreiber = csv.DictWriter(f, fieldnames=list(zeilen[0]), lineterminator="\n")
        schreiber.writeheader()
        schreiber.writerows(zeilen)


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    quelle, jahr = sys.argv[1], int(sys.argv[2])
    blaetter = lies_blaetter(quelle)
    if "Erfassung" in blaetter:
        stimmen, punkte_platz_1 = lies_raenge(blaetter["Erfassung"])
        einstellung = {"jahr": jahr, "art": "rang", "punkte_platz_1": punkte_platz_1}
        nummern = {s["keks"] for s in stimmen}
        kekse = lies_kekse(blaetter["Übersicht"], "Nr.", "Gebäckbezeichnung", nummern)
    else:
        stimmen = lies_noten(blaetter["Berechnung"])
        einstellung = {"jahr": jahr, "art": "note", "hoechstnote": 10}
        nummern = {s["keks"] for s in stimmen}
        kekse = lies_kekse(blaetter["Zuordnung"], "Keks Nummer", "Bezeichnung", nummern)
    if {k["keks"] for k in kekse} != nummern or not all(k["name"] for k in kekse):
        raise SystemExit(f"Keksnamen unvollständig: {kekse}")
    ordner = Path(__file__).parent / str(jahr)
    ordner.mkdir(exist_ok=True)
    schreibe_csv(ordner / "stimmzettel.csv", stimmen)
    schreibe_csv(ordner / "kekse.csv", kekse)
    datei = ordner / "jahr.json"
    if datei.exists():
        # Von Hand ergänzte Angaben (z. B. der Monat) bleiben erhalten.
        einstellung = {**json.loads(datei.read_text(encoding="utf-8")), **einstellung}
    datei.write_text(json.dumps(einstellung, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{jahr}: {len({s['bogen'] for s in stimmen})} Bögen, {len(kekse)} Kekse, {einstellung}")


if __name__ == "__main__":
    main()
