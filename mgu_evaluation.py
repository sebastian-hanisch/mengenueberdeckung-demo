"""Kennzahlen, Messung je Instanz, Familienzeilen und Verdikte (reine Funktionen, ohne Streamlit).

Drei Begriffe stehen nie in einer Spalte: **Garantie** (vorab, H(d)), **Zertifikat** (diese Instanz: Lösung geteilt durch eine bewiesene untere
Schranke) und **Messung** (Lösung geteilt durch das bewiesene Optimum)."""

from __future__ import annotations

import json
from fractions import Fraction
from pathlib import Path
from statistics import mean, median

import numpy as np

import mgu_constants as C
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from mgu_rng import SplitMix64

TABELLEN_PFAD = Path(__file__).resolve().parent / "mgu_tabellen.json"
LAEUFE_TABELLE = 200
BLOCK = 20
ALPHA_TOL = 1e-9


# --- Zahlen schreiben (deutsches Komma) -----------------------------------------------------------------------------------------------------
def zahl(x: float, stellen: int = 1) -> str:
    return f"{x:.{stellen}f}".replace(".", ",")


def ganz(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


def schranke_text(x: float) -> str:
    """Schrankenwert mit bis zu zwei Nachkommastellen, ganze Werte ohne Komma."""
    return ganz(round(x)) if abs(x - round(x)) <= 1e-9 else zahl(x, 2)


# --- eine Instanz ---------------------------------------------------------------------------------------------------------------------------
def groesste_menge(a: np.ndarray) -> int:
    return int(a.astype(np.int64).sum(axis=0).max())


def preise_je_art(a, c, preise: np.ndarray) -> dict:
    """Die Preisvektoren der vier Arten aus E3, aus den Preisen eines gierigen Laufs."""
    einzeln = S.preise_einzeln(a, c, preise)
    return {
        "alpha": S.preise_geteilt(a, c, preise),
        "einzeln": einzeln,
        "einzeln_auf": S.auffuellen(a, c, einzeln),
        "anteil": S.anteil(a, c),
    }


def schranken(a, c, lauf: K.Lauf) -> dict:
    """Die fünf Schranken ohne LP-Löser (Summen zulässiger Preise). 'Kosten durch H(d)' ist die Summe der Preise geteilt durch H(d)."""
    arten = preise_je_art(a, c, lauf.preise)
    return {
        "garantie_h": float(lauf.preise.sum() / S.harmonisch(groesste_menge(a))),
        "preis_alpha": float(arten["alpha"].sum()),
        "einzeln": float(arten["einzeln"].sum()),
        "einzeln_auf": float(arten["einzeln_auf"].sum()),
        "anteil": float(arten["anteil"].sum()),
    }


def staerkste_schranke(werte: dict) -> tuple[str, float]:
    """Die größte der Schranken (bei Gleichstand die erste in der Reihenfolge C.SCHRANKEN)."""
    name = max(C.SCHRANKEN, key=lambda s: (werte[s], -C.SCHRANKEN.index(s)))
    return name, werte[name]


def beweisende_schranken(werte: dict, loesung: int) -> list[str]:
    """Schranken, die aufgerundet den Lösungswert erreichen (und damit die Optimalität beweisen)."""
    return [s for s in C.SCHRANKEN if S.aufgerundet(werte[s]) >= loesung]


def messe_instanz(a, c, i: int, laeufe: int = LAEUFE_TABELLE) -> dict:
    """Alles, was die eingefrorene Zeile ohne Löser braucht: gierig (Index, seltene zuerst), Zufallsläufe, Schranken."""
    lauf = K.gierig(a, c)
    roh = K.kosten(c, lauf.wahl)
    aus = K.kosten(c, K.ausduennen(a, c, lauf.wahl))
    selten = K.gierig(a, c, "selten")
    werte, zertifikate = [], []
    for j in range(laeufe):
        z = K.gierig(a, c, "zufall", rng=SplitMix64(I.laufseed(i, j)))
        werte.append(K.kosten(c, K.ausduennen(a, c, z.wahl)))
        zertifikate.append(K.kosten(c, z.wahl) / S.alpha(a, c, z.preise))
    s = schranken(a, c, lauf)
    s["anteil_auf"] = float(S.auffuellen(a, c, S.anteil(a, c)).sum())
    return {
        "i": i, "m": int(a.shape[0]), "n": int(a.shape[1]), "d": groesste_menge(a), "H": S.harmonisch(groesste_menge(a)),
        "roh": roh, "aus": aus, "gleich_schritte": lauf.gleichstaende, "schritte": len(lauf.wahl), "alpha": S.alpha(a, c, lauf.preise),
        "selten_aus": K.kosten(c, K.ausduennen(a, c, selten.wahl)),
        "laeufe": werte,
        "zert_min": min(zertifikate), "zert_median": float(median(zertifikate)), "zert_max": max(zertifikate), "zert_best20": max(zertifikate[:BLOCK]),
        "schranken": s,
    }


def pruefe_zeile(zeile: dict) -> None:
    """Invarianten einer vollständigen Tabellenzeile (Optimum und LP stammen aus dem Erzeugerskript)."""
    opt, lp = zeile["opt"], zeile["lp"]
    assert zeile["status"] == 0, (zeile["i"], "Optimum nicht bewiesen")
    assert opt <= zeile["aus"] <= zeile["roh"], zeile["i"]
    assert min(zeile["laeufe"]) >= opt and zeile["selten_aus"] >= opt
    assert zeile["zert_max"] <= lp + 1e-6
    for name, wert in zeile["schranken"].items():
        assert wert <= lp + 1e-6, (zeile["i"], name)
    assert lp <= opt + 1e-6
    assert zeile["roh"] <= zeile["H"] * lp + 1e-6


# --- Familienzeilen -------------------------------------------------------------------------------------------------------------------------
def ueber(wert: float, opt: int) -> float:
    """Prozent über dem Optimum."""
    return 100.0 * (wert - opt) / opt


def unter(schranke: float, opt: int) -> float:
    """Prozent unter dem Optimum."""
    return 100.0 * (opt - schranke) / opt


def familienzeile(rows: list[dict]) -> dict:
    """Mittelwerte und Zählungen einer Familie, ausschließlich aus den Instanzzeilen berechnet."""
    n = len(rows)
    bloecke = len(rows[0]["laeufe"]) // BLOCK
    block_mittel = [mean(ueber(min(r["laeufe"][BLOCK * b:BLOCK * (b + 1)]), r["opt"]) for r in rows) for b in range(bloecke)]
    unter_mittel = {name: mean(unter(r["schranken"][name], r["opt"]) for r in rows) for name in rows[0]["schranken"]}
    beh = [r["aus"] / r["schranken"]["preis_alpha"] for r in rows]
    beh_auf = [r["aus"] / S.aufgerundet(r["schranken"]["preis_alpha"]) for r in rows]
    wahr = [r["aus"] / r["opt"] for r in rows]
    return {
        "n": n,
        "roh": mean(ueber(r["roh"], r["opt"]) for r in rows),
        "aus": mean(ueber(r["aus"], r["opt"]) for r in rows),
        "aus_max": max(ueber(r["aus"], r["opt"]) for r in rows),
        "optimal": sum(r["aus"] == r["opt"] for r in rows),
        "zf_median": mean(ueber(median(r["laeufe"]), r["opt"]) for r in rows),
        "zf_min": mean(ueber(min(r["laeufe"]), r["opt"]) for r in rows),
        "zf_max": mean(ueber(max(r["laeufe"]), r["opt"]) for r in rows),
        "best20": block_mittel[0],
        "best20_bloecke_min": min(block_mittel),
        "best20_bloecke_max": max(block_mittel),
        "best20_optimal": sum(min(r["laeufe"][:BLOCK]) == r["opt"] for r in rows),
        "selten": mean(ueber(r["selten_aus"], r["opt"]) for r in rows),
        "selten_besser": sum(r["selten_aus"] < r["aus"] for r in rows),
        "selten_schlechter": sum(r["selten_aus"] > r["aus"] for r in rows),
        "gleich_schritte": sum(r["gleich_schritte"] for r in rows),
        "schritte": sum(r["schritte"] for r in rows),
        "ohne_gleichstand": sum(r["gleich_schritte"] == 0 for r in rows),
        "ein_wert": sum(len(set(r["laeufe"])) == 1 for r in rows),
        "beweis_faktor": mean(beh), "beweis_faktor_min": min(beh), "beweis_faktor_max": max(beh),
        "beweis_faktor_auf": mean(beh_auf),
        "wahr_faktor": mean(wahr), "wahr_faktor_min": min(wahr), "wahr_faktor_max": max(wahr),
        "garantie": mean(r["H"] for r in rows), "garantie_min": min(r["H"] for r in rows), "garantie_max": max(r["H"] for r in rows),
        "unter": unter_mittel,
        "lp_unter": mean(unter(r["lp"], r["opt"]) for r in rows),
        "anteil_schlaegt_alpha": sum(r["schranken"]["anteil"] > r["schranken"]["preis_alpha"] + 1e-9 for r in rows),
        "alpha_schlaegt_anteil": sum(r["schranken"]["preis_alpha"] > r["schranken"]["anteil"] + 1e-9 for r in rows),
        "zert_beste": mean(unter(r["zert_max"], r["opt"]) for r in rows),
        "zert_mittlere": mean(unter(r["zert_median"], r["opt"]) for r in rows),
        "zert_schlechteste": mean(unter(r["zert_min"], r["opt"]) for r in rows),
        "zert_best20": mean(unter(r["zert_best20"], r["opt"]) for r in rows),
        "preise_beweisen": sum(bool(beweisende_schranken(r["schranken"], r["aus"])) for r in rows),
        "lp_beweist": sum(S.aufgerundet(r["lp"]) >= r["aus"] for r in rows),
    }


def lade_tabellen(pfad: Path = TABELLEN_PFAD) -> dict:
    return json.loads(Path(pfad).read_text(encoding="utf-8"))


def zeile(tabellen: dict, familie: str, i: int) -> dict:
    r = tabellen["instanzen"][familie][i]
    assert r["i"] == i
    return r


def median_instanz(rows: list[dict]) -> int:
    """Die Instanz, deren Lücke (gierig ausgedünnt gegen Optimum) dem Median ihrer Familie am nächsten liegt; bei Gleichstand die kleinste Nummer."""
    luecken = [Fraction(r["aus"] - r["opt"], r["opt"]) for r in rows]
    mitte = median(luecken)
    return min(range(len(rows)), key=lambda k: (abs(luecken[k] - mitte), rows[k]["i"]))


ZAHLWORT = {0: "keiner", 1: "einer", 2: "zwei", 3: "drei", 4: "vier", 5: "fünf", 6: "sechs", 7: "sieben"}


def _vielfaches(werte) -> str:
    return f"{zahl(min(werte))}- bis {zahl(max(werte))}-Fache"


def kernbefund(familien: dict) -> str:
    """Der Befund über alle sieben Messfamilien, jede Zahl aus den vorgerechneten Familienzeilen."""
    zeilen = [familien[f] for f in C.FAMILIEN]
    mit_anteil = [f for f in C.FAMILIEN if familien[f]["unter"]["anteil"] < familien[f]["unter"]["preis_alpha"]]
    naeher = [f for f in C.FAMILIEN if f != "steiner"]
    steiner = familien["steiner"]["unter"]
    return (
        "Gierig wählt immer die Menge mit den kleinsten Kosten je neu gedecktem Element. Auf sieben Instanzfamilien (je 30 Instanzen, bei den "
        "Steiner-Systemen vier Größen; ein Lauf, Gleichstand nach kleinstem Index, danach ausgedünnt) lag es im Familienmittel "
        f"{zahl(min(z['aus'] for z in zeilen))} bis {zahl(max(z['aus'] for z in zeilen))} % über dem bewiesenen Optimum; vorab zugesagt ist nur ein "
        f"Vielfaches, im Mittel das {_vielfaches([z['garantie'] for z in zeilen])}. Was man aus den Preisen des Laufs über diese eine Lösung beweisen kann, hängt davon ab, "
        "wie man die Preise repariert: Teilt man alle durch dieselbe Zahl α, bleibt im Mittel nur „höchstens das "
        f"{_vielfaches([z['beweis_faktor'] for z in zeilen])}“ (Schranke nicht aufgerundet), und in {ZAHLWORT[len(mit_anteil)]} der sieben Familien liegt im Mittel "
        "selbst eine Schranke ohne jeden Lauf näher am Optimum. Teilt man jeden Preis einzeln und füllt auf (eigene Fassung), liegt die Schranke "
        f"außerhalb der Steiner-Systeme im Familienmittel {zahl(min(familien[f]['unter']['einzeln_auf'] for f in naeher), 0)} bis "
        f"{zahl(max(familien[f]['unter']['einzeln_auf'] for f in naeher), 0)} % unter dem Optimum statt "
        f"{zahl(min(familien[f]['unter']['preis_alpha'] for f in naeher), 0)} bis {zahl(max(familien[f]['unter']['preis_alpha'] for f in naeher), 0)} %; "
        f"bei den Steiner-Systemen {zahl(steiner['einzeln_auf'], 0)} statt {zahl(steiner['preis_alpha'], 0)} %. Zum Vergleich: Ebenso aufgefüllt "
        "kommt auch die Anteilsschranke ohne jeden Lauf außerhalb der Steiner-Systeme im Familienmittel auf "
        f"{zahl(min(familien[f]['unter']['anteil_auf'] for f in naeher), 0)} bis {zahl(max(familien[f]['unter']['anteil_auf'] for f in naeher), 0)} % "
        f"(bei den Steiner-Systemen {zahl(steiner['anteil_auf'], 0)} %)."
    )


# --- Zufallsläufe der App und alle Gleichstandsfolgen ------------------------------------------------------------------------------------------
def zufallslaeufe(a, c, i: int, seed: int, k: int) -> list[int]:
    """k Läufe mit gewürfeltem Gleichstand (ausgedünnt). Lauf j nutzt SplitMix64(laufseed(i, 1000 seed + j)); seed 0 sind die Tabellenläufe."""
    werte = []
    for j in range(k):
        lauf = K.gierig(a, c, "zufall", rng=SplitMix64(I.laufseed(i, 1000 * seed + j)))
        werte.append(K.kosten(c, K.ausduennen(a, c, lauf.wahl)))
    return werte


def alle_gleichstandsfolgen(a, c, grenze: int = 5000) -> dict:
    """Wahrscheinlichkeit jedes ausgedünnten Werts bei gleichverteiltem Gleichstand: vollständige Aufzählung aller Folgen (nur für winzige Fälle)."""
    mengen = [frozenset(int(i) for i in np.flatnonzero(a[:, j])) for j in range(a.shape[1])]
    verteilung: dict[int, Fraction] = {}
    zaehler = [0]

    def ab(offen, wahl, p):
        if not offen:
            wert = K.kosten(c, K.ausduennen(a, c, wahl))
            verteilung[wert] = verteilung.get(wert, Fraction(0)) + p
            zaehler[0] += 1
            if zaehler[0] > grenze:
                raise ValueError("zu viele Gleichstandsfolgen")
            return
        quotient = {j: Fraction(int(c[j]), len(m & offen)) for j, m in enumerate(mengen) if m & offen}
        beste = min(quotient.values())
        kandidaten = [j for j, q in quotient.items() if q == beste]
        for j in kandidaten:
            ab(offen - mengen[j], wahl + [j], p / len(kandidaten))

    ab(frozenset(range(a.shape[0])), [], Fraction(1))
    return dict(sorted(verteilung.items()))


def ueberzahlt_beispiel():
    """Leiter mit k = 3 und drei zusätzliche Elemente mit je einer eigenen Menge (Einheitskosten)."""
    a, c = I.leiter(3)
    m, n = a.shape
    neu = np.zeros((m + 3, n + 3), dtype=np.int8)
    neu[:m, :n] = a
    for t in range(3):
        neu[m + t, n + t] = 1
    return neu, np.ones(n + 3, dtype=np.int64)


def vier_mengen():
    """Elemente 1 bis 4 (Index 0 bis 3), Mengen {1,2}, {1,3}, {1,4}, {2,3}, Einheitskosten."""
    a = np.zeros((4, 4), dtype=np.int8)
    for j, elemente in enumerate(((0, 1), (0, 2), (0, 3), (1, 2))):
        a[list(elemente), j] = 1
    return a, np.ones(4, dtype=np.int64)


# --- Verdikte -------------------------------------------------------------------------------------------------------------------------------
def verdict_kernfrage(loesung: int, optimum: int, optimum_bewiesen: bool, werte: dict) -> tuple[str, str]:
    """Primäransicht: beweist eine der fünf geprüften Schranken die Lösung, oder trifft gierig nur das Optimum, oder bleibt eine Lücke?
    Der Text spricht nur über diese fünf: Andere Reparaturen derselben Preise oder das LP können mehr beweisen. Eine der fünf (Anteil ohne Lauf)
    stammt nicht aus den Preisen des Laufs."""
    name, wert = staerkste_schranke(werte)
    mindestens = S.aufgerundet(wert)
    if mindestens >= loesung:
        return "success", (f"Bewiesen optimal: Die Schranke „{C.SCHRANKE_NAMEN[name]}“ ergibt aufgerundet {ganz(mindestens)}, "
                           f"so viel kostet die Lösung. Dafür braucht es keinen Löser.")
    nur = f"Die stärkste der fünf geprüften Schranken („{C.SCHRANKE_NAMEN[name]}“) beweist"
    mehr = "andere Reparaturen oder das LP können mehr beweisen"
    if not optimum_bewiesen:
        return "warning", (f"Gierig kostet {ganz(loesung)}. {nur} nur „mindestens {ganz(mindestens)}“; {mehr}. "
                           f"Das Optimum ist hier nicht bewiesen (bestes Gefundenes: {ganz(optimum)}).")
    if loesung == optimum:
        return "info", (f"Gierig trifft hier das Optimum ({ganz(optimum)}). {nur} aber nur „mindestens {ganz(mindestens)}“ ({mehr}). "
                        "Dass die Lösung optimal ist, weiß man hier aus dem exakten Löser.")
    return "warning", (f"Gierig liegt {zahl(ueber(loesung, optimum))} % über dem Optimum ({ganz(loesung)} statt {ganz(optimum)}). "
                       f"{nur} nur „mindestens {ganz(mindestens)}“; {mehr}.")


def verdict_e1(loesung: int, optimum: int, familie_mittel: float, garantie: float, werte: dict, ausgeduennt: bool) -> tuple[str, str]:
    """E1: Abstand zum bewiesenen Optimum; im Fall ohne Lücke, ob eine der gezeigten Preis-Schranken ihn beweist."""
    wie = "ausgedünnt" if ausgeduennt else "ohne Ausdünnen"
    if loesung > optimum:
        return "info", (f"Hier {zahl(ueber(loesung, optimum))} % über dem bewiesenen Optimum ({wie}; Familie im Mittel {zahl(familie_mittel)} %). "
                        f"Zugesagt war vorab nur: höchstens das {zahl(garantie, 2)}-Fache.")
    beweisend = beweisende_schranken(werte, loesung)
    if beweisend:
        name = max(beweisend, key=lambda s: (werte[s], -C.SCHRANKEN.index(s)))
        return "success", f"Hier trifft gierig das Optimum, und die Schranke „{C.SCHRANKE_NAMEN[name]}“ aus Preisen beweist es auch."
    return "info", ("Hier trifft gierig das Optimum. Das weiß man, weil das Optimum anders bewiesen wurde; die hier gezeigten Preis-Schranken "
                    "reichen dafür nicht.")


def verdict_e2_zufall(werte: list[int], optimum: int) -> tuple[str, str]:
    """E2 bei gewürfeltem Gleichstand: Median eines Laufs gegen das beste von k Läufen."""
    k = len(werte)
    if k == 1:
        return "info", (f"Mit einem Lauf gibt es nichts auszuwählen: Er liegt {zahl(ueber(werte[0], optimum))} % über dem Optimum. "
                        "Mehr Läufe zeigen, wie weit ein anderer Gleichstand das Ergebnis verschiebt.")
    if min(werte) == max(werte):
        return "info", f"Alle {k} Läufe liefern denselben Wert: In diesen {k} Läufen ändert der Gleichstand hier nichts."
    mitte, beste = median(werte), min(werte)
    if beste == mitte:
        return "info", (f"Ein Zufallslauf liegt hier im Median bei {zahl(ueber(mitte, optimum))} %, und das ist auch der beste Wert der {k} Läufe: "
                        "In diesen Läufen bringt die Auswahl gegenüber dem Median nichts.")
    return "success", (f"Ein Zufallslauf liegt hier im Median bei {zahl(ueber(mitte, optimum))} %, das beste von {k} Läufen bei "
                       f"{zahl(ueber(beste, optimum))} %. Der Gewinn kommt aus {k} Versuchen mit Auswahl.")


def gleich_haeufig(a: np.ndarray) -> int | None:
    """Liegt jedes Element in gleich vielen Mengen, diese Zahl, sonst None. Dann ist „seltene zuerst“ nur „bei Gleichstand die meisten neuen
    Elemente, dann der kleinste Index“ (zyklische Schichten, Steiner-Systeme)."""
    grade = a.astype(np.int64).sum(axis=1)
    return int(grade[0]) if (grade == grade[0]).all() else None


def verdict_e2_je_ein_lauf(selten: int, index: int, optimum: int, grad: int | None = None) -> tuple[str, str]:
    """E2 bei den beiden festen Regeln: je ein Lauf. `grad`: Zahl der Mengen je Element, wenn sie für alle gleich ist (siehe `gleich_haeufig`)."""
    if selten < index:
        wie, art = "besser", "success"
    elif selten > index:
        wie, art = "schlechter", "info"
    else:
        wie, art = "gleich gut", "info"
    text = (f"Je ein Lauf: „seltene zuerst“ ist {wie} als der kleinste Index, {ganz(selten)} gegen {ganz(index)} "
            f"({zahl(ueber(selten, optimum))} % gegen {zahl(ueber(index, optimum))} % über dem Optimum).")
    if grad is not None:
        text += (f" Mit Seltenheit hat das hier nichts zu tun: Jedes Element liegt in {grad} Mengen, die Regel nimmt also bei Gleichstand die Menge mit "
                 "den meisten neuen Elementen, dann den kleinsten Index.")
    return art, text


def verdict_e3(art: str, alpha_wert: float, schranke: float, loesung: int, optimum: int) -> tuple[str, str]:
    """E3: Was beweist die gewählte Preisart über diese eine Lösung, und wie weit ist sie wirklich weg?"""
    if art != "anteil" and abs(alpha_wert - 1.0) <= ALPHA_TOL:
        return "success", "Keine Menge ist überzahlt: Die Preise sind schon zulässig, die Lösung ist damit bewiesen optimal."
    if S.aufgerundet(schranke) >= loesung:
        return "success", (f"Diese Preise beweisen die Lösung: Schranke {schranke_text(schranke)}, aufgerundet {ganz(S.aufgerundet(schranke))}, "
                           f"und die Lösung kostet {ganz(loesung)}.")
    return "info", (f"Bewiesen: höchstens das {zahl(loesung / schranke, 2)}-Fache des Optimums. Tatsächlich ist es das {zahl(loesung / optimum, 2)}-Fache. "
                    "Der bewiesene Faktor ist eine Obergrenze, kein Abstand.")


def verdict_e3_anteil(anteil: float, preis_alpha: float) -> tuple[str, str]:
    """E3, zweite Zeile: die Schranke ohne jeden Lauf gegen Preise durch α."""
    if anteil > preis_alpha + 1e-9:
        wie = "besser als"
    elif anteil < preis_alpha - 1e-9:
        wie = "schlechter als"
    else:
        wie = "gleich gut wie"
    return "info", (f"Die Anteilsschranke ohne jeden Lauf ist hier {wie} Preise durch α ({schranke_text(anteil)} gegen {schranke_text(preis_alpha)}).")


def fallen_werte(falle: str, parameter: int) -> dict:
    """E4: gierig auf der gebauten Falle, mit Optimum, α und Zertifikat (Kosten der H(n)-Falle durch HARMONISCH_L geteilt)."""
    a, c = I.leiter(parameter) if falle == "leiter" else I.harmonisch_falle(parameter)
    teiler = 1 if falle == "leiter" else I.HARMONISCH_L
    lauf = K.gierig(a, c)
    kosten_gierig = K.kosten(c, lauf.wahl)
    ausgeduennt = K.kosten(c, K.ausduennen(a, c, lauf.wahl))
    a_w = S.alpha(a, c, lauf.preise)
    # Optimum durch die Bauart: die beiden Zeilenmengen (Leiter) bzw. die volle Menge (H(n)); ein Test prüft es durch Aufzählen
    optimum = K.kosten(c, [0, 1] if falle == "leiter" else [a.shape[1] - 1])
    return {
        "a": a, "c": c, "lauf": lauf, "teiler": teiler, "gierig": kosten_gierig / teiler, "ausgeduennt": ausgeduennt / teiler,
        "optimum": optimum / teiler, "alpha": a_w, "zertifikat": kosten_gierig / a_w / teiler, "d": groesste_menge(a),
        "garantie": S.harmonisch(groesste_menge(a)),
    }


def verdict_e4(falle: str, parameter: int, werte: dict) -> tuple[str, str]:
    """E4: die beiden gebauten Fallen."""
    g, o, z = werte["gierig"], werte["optimum"], werte["zertifikat"]
    genau = abs(z - o) <= 1e-9 * max(1.0, o)
    if falle == "leiter":
        if g <= o:
            return "info", "Hier ist gierig noch optimal."
        text = (f"{int(g)} Mengen statt {int(o)}: Faktor {zahl(g / o, 1)}, bei nur 2^({parameter}+1) − 2 = {ganz(2 ** (parameter + 1) - 2)} Elementen.")
        if genau:
            text += f" Die Schranke k/α = {schranke_text(z)} trifft hier genau das Optimum."
        return "warning", text
    if g <= o:
        return "info", "Hier ist gierig noch optimal."
    text = f"Gierig zahlt genau H({parameter}) = {zahl(g, 4)}, das Optimum ist {zahl(o, 2)}."
    if genau:
        text += f" Die Schranke Kosten/α = {zahl(z, 2)} ist hier genau das Optimum."
    return "warning", text
