"""Berechnet aus stimmzettel.csv und kekse.csv die Datei daten.js für den Report.

Aufruf im Ordner des Jahrgangs:  python3 auswertung.py
Braucht nur die Python-Standardbibliothek.
"""
import csv
import json
import random
from pathlib import Path

ORDNER = Path(__file__).parent
SIMULATIONEN = 20000
SEED = 2026


def lies(name):
    with open(ORDNER / name, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def raenge(werte):
    """Ränge mit Mittelwert bei Gleichstand."""
    reihenfolge = sorted(range(len(werte)), key=lambda i: werte[i])
    rang = [0.0] * len(werte)
    i = 0
    while i < len(reihenfolge):
        j = i
        while j + 1 < len(reihenfolge) and werte[reihenfolge[j + 1]] == werte[reihenfolge[i]]:
            j += 1
        for k in range(i, j + 1):
            rang[reihenfolge[k]] = (i + j) / 2 + 1
        i = j + 1
    return rang


def pearson(a, b):
    n = len(a)
    ma, mb = sum(a) / n, sum(b) / n
    sa = sum((x - ma) ** 2 for x in a)
    sb = sum((y - mb) ** 2 for y in b)
    if sa == 0 or sb == 0:
        return 0.0
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (sa * sb) ** 0.5


def spearman(a, b):
    return pearson(raenge(a), raenge(b))


def hauptachse(matrix, start):
    """Größter Eigenvektor einer symmetrischen Matrix per Potenzmethode."""
    v = start[:]
    for _ in range(2000):
        w = [sum(zeile[j] * v[j] for j in range(len(v))) for zeile in matrix]
        laenge = sum(x * x for x in w) ** 0.5
        v = [x / laenge for x in w]
    eigenwert = sum(v[i] * sum(matrix[i][j] * v[j] for j in range(len(v))) for i in range(len(v)))
    return v, eigenwert


def main():
    kekse = [{"keks": int(k["keks"]), "name": k["name"]} for k in lies("kekse.csv")]
    stimmen = [{"bogen": int(s["bogen"]), "keks": int(s["keks"]), "platz": int(s["platz"])} for s in lies("stimmzettel.csv")]
    nummern = [k["keks"] for k in kekse]
    name = {k["keks"]: k["name"] for k in kekse}
    boegen = sorted({s["bogen"] for s in stimmen})
    platz = {(s["bogen"], s["keks"]): s["platz"] for s in stimmen}
    n_kekse = len(nummern)

    # Plätze je Keks über alle Bögen
    spalte = {k: [platz[(b, k)] for b in boegen] for k in nummern}

    # Zufallsverteilung der Korrelation: Bögen mit rein zufälliger Reihenfolge.
    # Weil jeder Bogen jeden Platz genau einmal vergibt, liegt der Erwartungswert bei -1/(n-1), nicht bei 0.
    zufall = random.Random(SEED)
    null_werte = []
    reihenfolge = list(range(1, n_kekse + 1))
    for _ in range(SIMULATIONEN):
        a, b = [], []
        for _ in boegen:
            zufall.shuffle(reihenfolge)
            a.append(reihenfolge[0])
            b.append(reihenfolge[1])
        null_werte.append(spearman(a, b))
    null_mittel = sum(null_werte) / len(null_werte)
    null_abstand = sorted(abs(v - null_mittel) for v in null_werte)

    def p_wert(r):
        abstand = abs(r - null_mittel) - 1e-12
        lo, hi = 0, len(null_abstand)
        while lo < hi:
            mitte = (lo + hi) // 2
            if null_abstand[mitte] < abstand:
                lo = mitte + 1
            else:
                hi = mitte
        return (len(null_abstand) - lo) / len(null_abstand)

    paare = []
    for i, a in enumerate(nummern):
        for b in nummern[i + 1:]:
            r = spearman(spalte[a], spalte[b])
            ohne_einen = []
            for weg in range(len(boegen)):
                ohne_einen.append(spearman(
                    [v for j, v in enumerate(spalte[a]) if j != weg],
                    [v for j, v in enumerate(spalte[b]) if j != weg],
                ))
            paare.append({
                "paar": f"{a}-{b}", "a": a, "b": b, "name_a": name[a], "name_b": name[b],
                "r": round(r, 3), "p": p_wert(r),
                "r_min_ohne_einen_bogen": round(min(ohne_einen), 3),
                "r_max_ohne_einen_bogen": round(max(ohne_einen), 3),
                "beide_top3": sum(1 for bo in boegen if platz[(bo, a)] <= 3 and platz[(bo, b)] <= 3),
            })

    # Korrektur für viele Vergleiche nach Benjamini-Hochberg
    nach_p = sorted(paare, key=lambda q: q["p"])
    bisher = 1.0
    for rang in range(len(nach_p), 0, -1):
        q = nach_p[rang - 1]
        bisher = min(bisher, q["p"] * len(nach_p) / rang)
        q["p_korrigiert"] = round(bisher, 3)
    for q in paare:
        q["p"] = round(q["p"], 3)

    # Karte der Bögen: Hauptkomponentenanalyse der zentrierten Platz-Matrix
    mittel = {k: sum(spalte[k]) / len(boegen) for k in nummern}
    zentriert = [[platz[(b, k)] - mittel[k] for k in nummern] for b in boegen]
    kov = [[sum(z[i] * z[j] for z in zentriert) / (len(boegen) - 1) for j in range(n_kekse)] for i in range(n_kekse)]
    gesamt = sum(kov[i][i] for i in range(n_kekse))
    start = [1.0 + 0.1 * i for i in range(n_kekse)]
    achse1, wert1 = hauptachse(kov, start)
    rest = [[kov[i][j] - wert1 * achse1[i] * achse1[j] for j in range(n_kekse)] for i in range(n_kekse)]
    achse2, wert2 = hauptachse(rest, start)
    sieger = max(nummern, key=lambda k: -mittel[k])
    # Vorzeichen festlegen: rechts stehen Bögen, die den Sieger mögen; oben die, die Achse-2-Liebling mögen
    if achse1[nummern.index(sieger)] > 0:
        achse1 = [-v for v in achse1]
    liebling2 = max(range(n_kekse), key=lambda i: abs(achse2[i]))
    if achse2[liebling2] > 0:
        achse2 = [-v for v in achse2]

    def achsentext(achse):
        sortiert = sorted(range(n_kekse), key=lambda i: achse[i])
        return {
            "plus": [name[nummern[i]] for i in sortiert[:3] if achse[i] < -0.25],
            "minus": [name[nummern[i]] for i in reversed(sortiert[-3:]) if achse[i] > 0.25],
        }

    punkte = {k: sum(10 - p for p in spalte[k]) for k in nummern}
    karte = []
    for zeile, b in zip(zentriert, boegen):
        # Nähe zur Mehrheit: Vergleich mit der Rangliste aller anderen Bögen
        andere = {k: punkte[k] - (10 - platz[(b, k)]) for k in nummern}
        konsens = spearman([platz[(b, k)] for k in nummern], [-andere[k] for k in nummern])
        karte.append({
            "bogen": b,
            "x": round(sum(z * a for z, a in zip(zeile, achse1)), 3),
            "y": round(sum(z * a for z, a in zip(zeile, achse2)), 3),
            "konsens": round(konsens, 3),
            "gruppe": "Gegenstimmen" if konsens < 0 else "Mehrheit",
        })

    daten = {
        "stimmzettel": stimmen,
        "kekse": kekse,
        "paare": paare,
        "waehlerkarte": karte,
        "achsen": {
            "x": achsentext(achse1), "y": achsentext(achse2),
            "anteil": round((wert1 + wert2) / gesamt, 3),
        },
    }
    text = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
    (ORDNER / "daten.js").write_text(f"// Erzeugt von auswertung.py, nicht von Hand ändern.\nconst DATEN = {text};\n", encoding="utf-8")
    print(f"daten.js geschrieben: {len(boegen)} Bögen, {n_kekse} Kekse, {len(paare)} Paare")


if __name__ == "__main__":
    main()
