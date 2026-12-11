"""Berechnet für jeden Jahrgang daten.js und index.html und schreibt die Startseite.

Aufruf im Hauptordner:  python3 auswertung.py

Ein Jahrgang ist ein Ordner mit jahr.json, stimmzettel.csv und kekse.csv (siehe einlesen.py).
Zwei Arten von Verkostung:
  rang  jeder Bogen bringt alle Kekse in eine Reihenfolge (Spalte platz)
  note  jeder Bogen gibt jedem Keks 1 bis 10 Punkte (Spalte note)
Braucht nur die Python-Standardbibliothek.
"""
import csv
import json
import random
from html import escape
from pathlib import Path

ORDNER = Path(__file__).parent
SIMULATIONEN = 20000
SEED = 2026
FAN_BIS_PLATZ = 3   # rang: Fan ist, wer den Keks unter die ersten drei wählt
FAN_AB_NOTE = 9     # note: Fan ist, wer 9 oder 10 Punkte gibt


# ---------- Statistik ----------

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


class Zufall:
    """Verteilung des Zusammenhangs zweier Kekse, wenn die Bögen rein zufällig ausgefüllt wären."""

    def __init__(self, werte):
        self.mittel = sum(werte) / len(werte)
        self.abstaende = sorted(abs(v - self.mittel) for v in werte)

    def p_wert(self, r):
        """Anteil der Zufallswerte, die mindestens so weit vom Zufallsmittel entfernt liegen wie r."""
        abstand = abs(r - self.mittel) - 1e-12
        lo, hi = 0, len(self.abstaende)
        while lo < hi:
            mitte = (lo + hi) // 2
            if self.abstaende[mitte] < abstand:
                lo = mitte + 1
            else:
                hi = mitte
        return (len(self.abstaende) - lo) / len(self.abstaende)


def zufall_rang(n_kekse, n_boegen):
    """Jeder Bogen vergibt jeden Platz genau einmal; deshalb liegt das Mittel bei -1/(n-1), nicht bei 0."""
    wuerfel = random.Random(SEED)
    reihenfolge = list(range(1, n_kekse + 1))
    werte = []
    for _ in range(SIMULATIONEN):
        a, b = [], []
        for _ in range(n_boegen):
            wuerfel.shuffle(reihenfolge)
            a.append(reihenfolge[0])
            b.append(reihenfolge[1])
        werte.append(spearman(a, b))
    return Zufall(werte)


def zufall_note(n_boegen):
    """Zwei Kekse ohne Zusammenhang: die Reihenfolge der Bögen ist bei beiden unabhängig."""
    wuerfel = random.Random(SEED)
    fest = list(range(n_boegen))
    gemischt = fest[:]
    werte = []
    for _ in range(SIMULATIONEN):
        wuerfel.shuffle(gemischt)
        werte.append(pearson(fest, gemischt))
    return Zufall(werte)


# ---------- Text-Hilfen ----------

def de(wert, stellen=0):
    return f"{wert:.{stellen}f}".replace(".", ",").replace("-", "−")


def aufzaehlung(teile):
    teile = list(teile)
    if len(teile) < 2:
        return "".join(teile)
    return f"{', '.join(teile[:-1])} und {teile[-1]}"


def menge(n, einzahl, mehrzahl):
    return f"{n} {einzahl if n == 1 else mehrzahl}"


def fett(text):
    return f"<b>{text}</b>"


# ---------- Ein Jahrgang ----------

class Jahrgang:
    def __init__(self, ordner):
        self.ordner = ordner
        self.einstellung = json.loads((ordner / "jahr.json").read_text(encoding="utf-8"))
        self.jahr = self.einstellung["jahr"]
        self.art = self.einstellung["art"]
        self.rang = self.art == "rang"
        with open(ordner / "kekse.csv", newline="", encoding="utf-8") as f:
            self.name = {int(z["keks"]): z["name"] for z in csv.DictReader(f)}
        self.kekse = sorted(self.name)
        spalte = "platz" if self.rang else "note"
        with open(ordner / "stimmzettel.csv", newline="", encoding="utf-8") as f:
            self.wert = {(int(z["bogen"]), int(z["keks"])): int(z[spalte]) for z in csv.DictReader(f)}
        self.boegen = sorted({bogen for bogen, _ in self.wert})
        self.n = len(self.kekse)
        self.hoechstwert = self.n if self.rang else self.einstellung["hoechstnote"]

    def html_name(self, keks):
        return escape(self.name[keks])

    def guete(self, bogen, keks):
        """Je höher, desto besser fand der Bogen den Keks. None, wenn er ihn nicht bewertet hat."""
        wert = self.wert.get((bogen, keks))
        if wert is None:
            return None
        return -wert if self.rang else wert

    def ist_fan(self, bogen, keks):
        wert = self.wert.get((bogen, keks))
        if wert is None:
            return False
        return wert <= FAN_BIS_PLATZ if self.rang else wert >= FAN_AB_NOTE

    def wert_text(self, wert):
        return f"Platz {wert}" if self.rang else menge(wert, "Punkt", "Punkte")

    def punkte(self, keks, boegen):
        """rang: Summe der Punkte je Platz. note: Durchschnitt der vergebenen Punkte."""
        werte = [self.wert[(b, keks)] for b in boegen if (b, keks) in self.wert]
        if self.rang:
            return sum(self.einstellung["punkte_platz_1"] - (platz - 1) for platz in werte)
        return round(sum(werte) / len(werte), 9)

    def rangliste(self, boegen=None):
        boegen = self.boegen if boegen is None else boegen
        zeilen = []
        for keks in self.kekse:
            werte = [self.wert[(b, keks)] for b in boegen if (b, keks) in self.wert]
            mittel = sum(werte) / len(werte)
            zeilen.append({
                "keks": keks,
                "name": self.name[keks],
                "punkte": self.punkte(keks, boegen),
                "mittel": mittel,
                "streuung": (sum((w - mittel) ** 2 for w in werte) / len(werte)) ** 0.5,
                "fans": sum(1 for b in boegen if self.ist_fan(b, keks)),
            })
        zeilen.sort(key=lambda z: (-z["punkte"], z["keks"]))
        for z in zeilen:
            z["rang"] = 1 + sum(1 for o in zeilen if o["punkte"] > z["punkte"])
        return zeilen

    def duell(self, a, b):
        """Auf wie vielen Bögen liegt a vor b, b vor a, beide gleich."""
        vorn = hinten = gleich = 0
        for bogen in self.boegen:
            ga, gb = self.guete(bogen, a), self.guete(bogen, b)
            if ga is None or gb is None:
                continue
            if ga > gb:
                vorn += 1
            elif ga < gb:
                hinten += 1
            else:
                gleich += 1
        return vorn, hinten, gleich


def berechne_paare(j):
    zufall = zufall_rang(j.n, len(j.boegen)) if j.rang else None
    zufall_je_anzahl = {}
    paare = []
    for i, a in enumerate(j.kekse):
        for b in j.kekse[i + 1:]:
            gemeinsam = [bo for bo in j.boegen if (bo, a) in j.wert and (bo, b) in j.wert]
            wa = [j.wert[(bo, a)] for bo in gemeinsam]
            wb = [j.wert[(bo, b)] for bo in gemeinsam]
            r = spearman(wa, wb)
            ohne_einen = [
                spearman(wa[:weg] + wa[weg + 1:], wb[:weg] + wb[weg + 1:])
                for weg in range(len(gemeinsam))
            ]
            if j.rang:
                vergleich = zufall
            else:
                if len(gemeinsam) not in zufall_je_anzahl:
                    zufall_je_anzahl[len(gemeinsam)] = zufall_note(len(gemeinsam))
                vergleich = zufall_je_anzahl[len(gemeinsam)]
            paare.append({
                "paar": f"{a}-{b}", "a": a, "b": b, "name_a": j.name[a], "name_b": j.name[b],
                "r": round(r, 3), "p": vergleich.p_wert(r),
                "r_min_ohne_einen_bogen": round(min(ohne_einen), 3),
                "r_max_ohne_einen_bogen": round(max(ohne_einen), 3),
                "beide_fan": sum(1 for bo in gemeinsam if j.ist_fan(bo, a) and j.ist_fan(bo, b)),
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
        q["text"] = paar_text(j, q)
    zufall_r = -1 / (j.n - 1) if j.rang else 0.0
    return paare, zufall_r


def anteil_text(p):
    return "unter 0,01" if p < 0.005 else de(p, 2)


def paar_text(j, q):
    n = q["beide_fan"]
    anfang = "Kein Bogen" if n == 0 else menge(n, "Bogen", "Bögen")
    if j.rang:
        fan = f"{anfang} {'hat' if n < 2 else 'haben'} beide Kekse unter den ersten drei."
    else:
        fan = f"{anfang} {'gibt' if n < 2 else 'geben'} beiden Keksen 9 oder 10 Punkte."
    return (
        f"Zusammenhang {fett(de(q['r'], 2))}. {fan} "
        f"Ohne jeweils einen Bogen gerechnet liegt der Wert zwischen {de(q['r_min_ohne_einen_bogen'], 2)} "
        f"und {de(q['r_max_ohne_einen_bogen'], 2)}. "
        f"Wahrscheinlichkeit, dass so ein Wert bei zufälligen Bögen entsteht: {anteil_text(q['p'])}, "
        f"nach Korrektur für alle Paare {anteil_text(q['p_korrigiert'])}."
    )


def berechne_karte(j, rangliste):
    """Karte der Bögen: Hauptkomponentenanalyse der Güte-Matrix (Bögen mal Kekse)."""
    spalten = {k: [j.guete(b, k) for b in j.boegen] for k in j.kekse}
    # Geschmack statt Großzügigkeit: Bei Noten zählt, wie ein Bogen einen Keks im Vergleich zu seinem eigenen
    # Durchschnitt bewertet. Ranglisten haben diesen Vergleich schon eingebaut, dort ist der Abzug für alle gleich.
    eigener_schnitt = {}
    for b in j.boegen:
        eigene = [j.guete(b, k) for k in j.kekse if (b, k) in j.wert]
        eigener_schnitt[b] = sum(eigene) / len(eigene)
    relativ = {(b, k): j.guete(b, k) - eigener_schnitt[b] for (b, k) in j.wert}
    mittel = {k: sum(relativ[(b, k)] for b in j.boegen if (b, k) in relativ) / sum(1 for b in j.boegen if (b, k) in relativ)
              for k in j.kekse}
    # Fehlende Bewertungen zählen als Durchschnitt des Kekses.
    zentriert = [[(relativ[(b, k)] - mittel[k]) if (b, k) in relativ else 0.0 for k in j.kekse] for b in j.boegen]
    n = j.n
    kov = [[sum(z[a] * z[b] for z in zentriert) / (len(j.boegen) - 1) for b in range(n)] for a in range(n)]
    gesamt = sum(kov[a][a] for a in range(n))
    start = [1.0 + 0.1 * a for a in range(n)]
    achse1, wert1 = hauptachse(kov, start)
    rest = [[kov[a][b] - wert1 * achse1[a] * achse1[b] for b in range(n)] for a in range(n)]
    achse2, wert2 = hauptachse(rest, start)
    # Vorzeichen festlegen: rechts stehen Bögen, die den Sieger mögen; oben die Fans des Kekses, der Achse 2 prägt.
    if achse1[j.kekse.index(rangliste[0]["keks"])] < 0:
        achse1 = [-v for v in achse1]
    praegend = max(range(n), key=lambda a: abs(achse2[a]))
    if achse2[praegend] < 0:
        achse2 = [-v for v in achse2]

    def achsentext(achse):
        sortiert = sorted(range(n), key=lambda a: -achse[a])
        plus = [j.name[j.kekse[a]] for a in sortiert[:3] if achse[a] > 0.25]
        minus = [j.name[j.kekse[a]] for a in reversed(sortiert[-3:]) if achse[a] < -0.25]
        return {"plus": plus or [j.name[j.kekse[sortiert[0]]]], "minus": minus or [j.name[j.kekse[sortiert[-1]]]]}

    summe = {k: sum(v for v in spalten[k] if v is not None) for k in j.kekse}
    karte = []
    for zeile, bogen in zip(zentriert, j.boegen):
        # Nähe zur Mehrheit: Vergleich mit der Wertung aller anderen Bögen
        bewertet = [k for k in j.kekse if (bogen, k) in j.wert]
        eigene = [j.guete(bogen, k) for k in bewertet]
        andere = [summe[k] - j.guete(bogen, k) for k in bewertet]
        konsens = spearman(eigene, andere)
        lieblinge = sorted((k for k in bewertet if j.ist_fan(bogen, k)), key=lambda k: -j.guete(bogen, k))
        vorweg = "Top 3" if j.rang else "9 oder 10 Punkte"
        karte.append({
            "bogen": bogen,
            "x": round(sum(z * a for z, a in zip(zeile, achse1)), 3),
            "y": round(sum(z * a for z, a in zip(zeile, achse2)), 3),
            "konsens": round(konsens, 3),
            "gruppe": "Gegenstimmen" if konsens < 0 else "Mehrheit",
            "tipp": f"Bogen {bogen}\n{vorweg}: {', '.join(j.name[k] for k in lieblinge) or 'keiner'}\n"
                    f"Nähe zur Mehrheit: {de(konsens, 2)}",
        })
    achsen = {"x": achsentext(achse1), "y": achsentext(achse2), "anteil": round((wert1 + wert2) / gesamt, 3)}
    return karte, achsen


def punkte_text(j, punkte):
    return de(punkte) if j.rang else de(punkte, 1)


def geteilte_plaetze(rangliste):
    """Gruppen von Keksen mit gleichem Rang, beste zuerst."""
    gruppen = {}
    for z in rangliste:
        gruppen.setdefault(z["rang"], []).append(z)
    return [(rang, zeilen) for rang, zeilen in sorted(gruppen.items()) if len(zeilen) > 1]


def sieg_ohne_einen_bogen(j, sieger):
    """Bögen, ohne die ein anderer Keks vorn oder gleichauf läge, mit diesen Keksen."""
    kippt = {}
    for weg in j.boegen:
        vorn = {z["keks"] for z in j.rangliste([b for b in j.boegen if b != weg]) if z["rang"] == 1}
        if vorn != sieger:
            kippt[weg] = vorn - sieger
    return kippt


def schreibe_texte(j, rangliste, fans, paare, karte, achsen, zufall_r):
    n_boegen = len(j.boegen)
    erste = [z for z in rangliste if z["rang"] == 1]
    sieger = erste[0]
    zweiter = rangliste[len(erste)]
    geteilt = geteilte_plaetze(rangliste)
    t = {}

    # Kopf
    if len(erste) > 1 and j.rang:
        t["lead"] = (
            f"{aufzaehlung(fett(escape(z['name'])) for z in erste)} teilen sich den Sieg mit "
            f"{fett(punkte_text(j, sieger['punkte']))} Punkten."
        )
    elif j.rang:
        t["lead"] = (
            f"{fett(escape(sieger['name']))} gewinnt mit {fett(punkte_text(j, sieger['punkte']))} Punkten, "
            f"{fett(punkte_text(j, sieger['punkte'] - zweiter['punkte']))} Punkte vor dem zweiten Platz. "
            f"Der Keks steht auf {fett(sieger['fans'])} der {n_boegen} Stimmzettel unter den ersten drei."
        )
    elif len(erste) > 1:
        t["lead"] = (
            f"{aufzaehlung(fett(escape(z['name'])) for z in erste)} teilen sich den Sieg mit im Schnitt "
            f"{fett(punkte_text(j, sieger['punkte']))} von {j.hoechstwert} Punkten. "
            f"9 oder 10 Punkte gab es dafür auf {aufzaehlung(str(z['fans']) for z in erste)} der {n_boegen} Bögen."
        )
    else:
        t["lead"] = (
            f"{fett(escape(sieger['name']))} gewinnt mit im Schnitt {fett(punkte_text(j, sieger['punkte']))} "
            f"von {j.hoechstwert} Punkten, {fett(de(sieger['punkte'] - zweiter['punkte'], 1))} Punkte vor dem zweiten Platz. "
            f"{sieger['fans']} der {n_boegen} Bögen gaben ihm 9 oder 10 Punkte."
        )

    # Rangliste
    if j.rang:
        oben = j.einstellung["punkte_platz_1"]
        saetze = [f"Jeder Stimmzettel vergibt {menge(oben, 'Punkt', 'Punkte')} für Platz 1 bis "
                  f"{menge(oben - j.n + 1, 'Punkt', 'Punkte')} für Platz {j.n}."]
    else:
        saetze = [f"Jeder Bogen gibt jedem Keks 1 bis {j.hoechstwert} Punkte. Es zählt der Durchschnitt."]
        fehlend = len(j.boegen) * j.n - len(j.wert)
        if fehlend:
            saetze.append(f"{menge(fehlend, 'Bewertung fehlt', 'Bewertungen fehlen')}.")
    for rang, zeilen in geteilt:
        namen = aufzaehlung(escape(z["name"]) for z in zeilen)
        saetze.append(f"Platz {rang} teilen sich {namen}.")
        if len(zeilen) == 2:
            vorn, hinten, gleich = j.duell(zeilen[0]["keks"], zeilen[1]["keks"])
            satz = (f"Im direkten Vergleich der beiden liegt der erste auf {fett(vorn)} Bögen vorn, "
                    f"der zweite auf {fett(hinten)}")
            gleich_text = f", {menge(gleich, 'Bogen bewertet', 'Bögen bewerten')} beide gleich."
            saetze.append(satz + (gleich_text if gleich else "."))
    if not geteilt:
        knapp = min(zip(rangliste, rangliste[1:]), key=lambda p: p[0]["punkte"] - p[1]["punkte"])
        abstand = knapp[0]["punkte"] - knapp[1]["punkte"]
        abstand_text = menge(abstand, "Punkt", "Punkte") if j.rang else f"{de(abstand, 1)} Punkte"
        saetze.append(f"Am knappsten ist es zwischen Platz {knapp[0]['rang']} und {knapp[1]['rang']}: "
                      f"{escape(knapp[0]['name'])} und {escape(knapp[1]['name'])} "
                      f"{'trennt' if abstand == 1 else 'trennen'} nur {abstand_text}.")
    t["rangliste"] = " ".join(saetze)

    # Streuung
    nach_streuung = sorted(rangliste, key=lambda z: z["streuung"])
    ruhig, wild = nach_streuung[0], nach_streuung[-1]
    wort = "Plätze" if j.rang else "Punkte"
    t["stimmen"] = (
        f"Am einigsten war sich die Runde bei {fett(escape(ruhig['name']))}: Die {wort} streuen nur um "
        f"{fett(de(ruhig['streuung'], 1))}. Am weitesten gingen die Meinungen bei {fett(escape(wild['name']))} "
        f"auseinander (Streuung {fett(de(wild['streuung'], 1))})."
    )
    if j.rang:
        zufall_streuung = ((j.n ** 2 - 1) / 12) ** 0.5
        t["stimmen"] += f" Bei rein zufällig verteilten Plätzen läge die Streuung bei {de(zufall_streuung, 1)}."
    t["legende_mittel"] = "mittlerer Platz" if j.rang else "Durchschnitt"
    t["legende_streuung"] = f"Zahl rechts: Streuung der {wort} (Standardabweichung)"

    # Fans
    was = "den Keks unter ihre ersten drei gewählt haben" if j.rang else "dem Keks 9 oder 10 Punkte gegeben haben"
    t["fans"] = f"Die Tabelle zeigt für die untere Hälfte der Rangliste, welche Bögen {was}."
    t["fans_punkte"] = "Punkte" if j.rang else "Ø Punkte"
    t["fans_wer"] = "Wer hat ihn in den Top 3?" if j.rang else "Wer gab 9 oder 10 Punkte?"

    # Karte
    gegen = sum(1 for k in karte if k["gruppe"] == "Gegenstimmen")
    wertung = "Ranglisten" if j.rang else "Bewertungen"
    t["karte"] = (f"Jeder Punkt ist ein Stimmzettel. Je näher zwei Punkte beieinanderliegen, "
                  f"desto ähnlicher sind die beiden {wertung}. ")
    if gegen == 0:
        t["karte"] += "Kein Bogen bewertet die Kekse umgekehrt als der Rest."
    elif gegen == 1:
        t["karte"] += "Der farblich abgesetzte Bogen bewertet die Kekse eher umgekehrt als der Rest."
    else:
        t["karte"] += f"Die {gegen} farblich abgesetzten Bögen bewerten die Kekse eher umgekehrt als der Rest."
    t["karte_hinweis"] = (
        f"Die Karte fasst die {j.n} {'Plätze' if j.rang else 'Bewertungen'} je Bogen auf zwei Achsen zusammen "
        f"(Hauptkomponentenanalyse). Die Achsen zeigen zusammen {de(achsen['anteil'] * 100)} % der Unterschiede "
        f"zwischen den Bögen."
    )

    # Paare
    if j.rang:
        t["paare"] = ("Die Matrix vergleicht je zwei Kekse über alle Bögen. Werte nahe +1 heißen: Wer den einen weit "
                      "vorn hat, hat auch den anderen weit vorn. Werte nahe −1 heißen: entweder der eine oder der andere. "
                      "Ein Klick auf ein Feld zeigt das Paar daneben im Detail.")
    else:
        t["paare"] = ("Die Matrix vergleicht je zwei Kekse über alle Bögen. Werte nahe +1 heißen: Wer dem einen viele "
                      "Punkte gibt, gibt auch dem anderen viele. Werte nahe −1 heißen: entweder der eine oder der andere. "
                      "Ein Klick auf ein Feld zeigt das Paar daneben im Detail.")

    # Einordnung
    sieger_menge = {z["keks"] for z in erste}
    kippt = sieg_ohne_einen_bogen(j, sieger_menge)
    if len(erste) > 1:
        absatz = "Den Sieg teilen sich mehrere Kekse. Ein einzelner Bogen mehr oder weniger hätte ihn entschieden."
    else:
        unterlegen = []
        for k in j.kekse:
            vorn, hinten, _ = j.duell(sieger["keks"], k)
            if k != sieger["keks"] and vorn <= hinten:
                unterlegen.append(k)
        if kippt:
            andere = sorted({k for kekse in kippt.values() for k in kekse})
            if len(kippt) <= 4:
                welche = " oder ".join(f"Bogen {b}" for b in sorted(kippt))
            else:
                welche = f"einen von {len(kippt)} bestimmten Bögen"
            absatz = (f"Der Sieg ist knapp: Ohne {welche} läge "
                      f"{' oder '.join(escape(j.name[k]) for k in andere)} vorn oder gleichauf.")
        elif unterlegen:
            absatz = (f"Der Sieg bleibt bestehen, egal welchen einzelnen Bogen man weglässt. Im direkten Vergleich "
                      f"schlägt der Sieger aber nicht jeden: Gegen {aufzaehlung(escape(j.name[k]) for k in unterlegen)} "
                      f"liegt er nicht auf der Mehrheit der Bögen vorn.")
        else:
            absatz = ("Der Sieg ist sicher: Er bleibt bestehen, egal welchen einzelnen Bogen man weglässt, "
                      "und der Sieger schlägt jeden anderen Keks auch im direkten Vergleich.")
        hinten = [rang for rang, _ in geteilt]
        if len(hinten) == 1:
            absatz += f" Der geteilte Platz {hinten[0]} ist dagegen ein Münzwurf, ein Bogen mehr hätte ihn entschieden."
        elif hinten:
            absatz += (f" Die geteilten Plätze {aufzaehlung(str(r) for r in hinten)} sind dagegen ein Münzwurf, "
                       f"ein Bogen mehr hätte sie entschieden.")
    gesichert = sum(1 for q in paare if q["p_korrigiert"] < 0.05)
    if gesichert == 0:
        bleibt = "bleibt keiner statistisch gesichert"
    else:
        bleibt = f"{'bleibt' if gesichert == 1 else 'bleiben'} nur {gesichert} von {len(paare)} Paaren statistisch gesichert"
    muster = (f"Die Zusammenhänge zwischen den Keksen sind Muster, kein Beweis. Bei so wenigen Stimmzetteln entstehen "
              f"ähnlich starke Werte auch durch Zufall, und nach der Korrektur für alle Paare {bleibt}. ")
    if j.rang:
        muster += (f"Weil jeder Bogen jeden Platz genau einmal vergibt, drückt ein Lieblingskeks die anderen automatisch "
                   f"nach hinten. Ohne jeden Zusammenhang läge der Wert deshalb leicht im Minus (bei {de(zufall_r, 2)}) "
                   f"und nicht bei null.")
    else:
        muster += ("Manche Bögen vergeben durchweg mehr Punkte als andere. Das allein lässt zwei Kekse schon leicht "
                   "zusammenhängen.")
    t["einordnung"] = f'<p class="kx-p">{absatz}</p><p class="kx-p">{muster}</p>'

    # Von Hand in jahr.json eingetragene Anmerkung zum Jahrgang, erscheint unter dem Text zur Rangliste.
    t["hinweis"] = escape(j.einstellung.get("hinweis", ""))

    monat = j.einstellung.get("monat")
    t["fuss"] = f"Grundlage: alle {n_boegen} Stimmzettel der Verkostung {f'im {escape(monat)} ' if monat else ''}{j.jahr}"
    return t


def werte_aus(j):
    rangliste = j.rangliste()
    for z in rangliste:
        fan_text = "-mal unter den ersten drei" if j.rang else "-mal 9 oder 10 Punkte"
        mittel_text = f"mittlerer Platz {de(z['mittel'], 1)}" if j.rang else f"Streuung {de(z['streuung'], 1)}"
        z["punkte_text"] = punkte_text(j, z["punkte"])
        z["tipp"] = (f"{z['name']}\n{z['punkte_text']} {'Punkte' if j.rang else 'Punkte im Schnitt'}, {mittel_text}\n"
                     f"{z['fans']}{fan_text}")
    fans = []
    for z in rangliste:
        if z["rang"] <= j.n / 2:
            continue
        treue = sorted((b for b in j.boegen if j.ist_fan(b, z["keks"])), key=lambda b: (-j.guete(b, z["keks"]), b))
        fans.append({
            "keks": z["keks"], "name": z["name"], "rang": z["rang"], "punkte_text": z["punkte_text"], "anzahl": len(treue),
            "fans": ", ".join(f"Bogen {b} ({j.wert_text(j.wert[(b, z['keks'])])})" for b in treue) or "niemand",
        })
    paare, zufall_r = berechne_paare(j)
    karte, achsen = berechne_karte(j, rangliste)
    return {
        "jahr": j.jahr,
        "art": j.art,
        "hoechstwert": j.hoechstwert,
        "zufall_r": round(zufall_r, 4),
        "kekse": [{"keks": k, "name": j.name[k]} for k in j.kekse],
        "stimmen": [{"bogen": b, "keks": k, "wert": w} for (b, k), w in sorted(j.wert.items())],
        "rangliste": rangliste,
        "fans": fans,
        "paare": paare,
        "karte": karte,
        "achsen": achsen,
        "texte": schreibe_texte(j, rangliste, fans, paare, karte, achsen, zufall_r),
    }


# ---------- Dateien schreiben ----------

def main():
    jahrgaenge = sorted((Jahrgang(p.parent) for p in ORDNER.glob("*/jahr.json")), key=lambda j: j.jahr)
    vorlage = (ORDNER / "vorlagen" / "jahr.html").read_text(encoding="utf-8")
    start = (ORDNER / "vorlagen" / "start.html").read_text(encoding="utf-8")
    eintraege = []
    for nr, j in enumerate(jahrgaenge):
        daten = werte_aus(j)
        text = json.dumps(daten, ensure_ascii=False, separators=(",", ":"))
        (j.ordner / "daten.js").write_text(
            f"// Erzeugt von auswertung.py, nicht von Hand ändern.\nconst DATEN = {text};\n", encoding="utf-8")
        nachbarn = []
        if nr > 0:
            nachbarn.append(f'<a href="../{jahrgaenge[nr - 1].jahr}/">← {jahrgaenge[nr - 1].jahr}</a>')
        nachbarn.append('<a href="../">Alle Jahre</a>')
        if nr + 1 < len(jahrgaenge):
            nachbarn.append(f'<a href="../{jahrgaenge[nr + 1].jahr}/">{jahrgaenge[nr + 1].jahr} →</a>')
        seite = vorlage.replace("{{jahr}}", str(j.jahr)).replace("{{navigation}}", " · ".join(nachbarn))
        (j.ordner / "index.html").write_text(seite, encoding="utf-8")
        erste = [escape(z["name"]) for z in daten["rangliste"] if z["rang"] == 1]
        eintraege.append(
            f'    <li><a href="{j.jahr}/"><span class="kx-jahr">{j.jahr}</span>'
            f'<span class="kx-sieger">{aufzaehlung(erste)}</span>'
            f'<span class="kx-umfang">{j.n} Kekse, {len(j.boegen)} Bögen</span></a></li>')
        print(f"{j.jahr}: {len(j.boegen)} Bögen, {j.n} Kekse, Sieger {aufzaehlung(erste)}")
    (ORDNER / "index.html").write_text(start.replace("{{jahre}}", "\n".join(reversed(eintraege))), encoding="utf-8")


if __name__ == "__main__":
    main()
