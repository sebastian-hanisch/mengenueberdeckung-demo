"""Jede Zahl der README: die Tabellenzeilen werden aus mgu_tabellen.json nachgebaut und im README gesucht, die Sätze im Fließtext einzeln geprüft.
Dazu rechnet die Datei einen Teil der eingefrorenen Instanzzeilen neu (alle prüft tools/mgu_make_tables.py --check)."""

import itertools
import json
from fractions import Fraction
from pathlib import Path
from statistics import mean

import numpy as np
import pytest

import mgu_constants as C
import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_make_tables as M
import mgu_schranken as S

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
z = ev.zahl
FAM = C.FAMILIEN


def zeile(*zellen):
    return "| " + " | ".join(zellen) + " |"


def in_readme(text):
    assert text in README, text


@pytest.fixture(scope="module")
def familien(tabellen):
    return tabellen["familien"]


@pytest.fixture(scope="module")
def instanzen(tabellen):
    return tabellen["instanzen"]


# --- eingefrorene Datei ------------------------------------------------------------------------------------------------------------------------
def test_familienzeilen_sind_aus_den_instanzzeilen_berechnet(tabellen):
    assert M.vergleiche({f: ev.familienzeile(r) for f, r in tabellen["instanzen"].items()}, tabellen["familien"]) == []


def test_alle_instanzzeilen_halten_die_invarianten(tabellen):
    assert set(tabellen["instanzen"]) == set(C.FAMILIEN + C.ZUSATZ)
    anzahl = 0
    for familie, rows in tabellen["instanzen"].items():
        assert [r["i"] for r in rows] == list(I.test_instanzen(familie))
        for r in rows:
            ev.pruefe_zeile(r)
            a, c = I.erzeuge(familie, r["i"])
            assert (r["m"], r["n"]) == a.shape and K.pruefe_auswahl(a, r["wahl"]) and K.kosten(c, r["wahl"]) == r["opt"]
            assert len(r["laeufe"]) == 200
            anzahl += 1
    assert anzahl == 244


@pytest.mark.parametrize("familie", C.FAMILIEN + C.ZUSATZ)
def test_instanzzeilen_neu_gerechnet_stichprobe(tabellen, familie):
    """Gierig, seltene zuerst, 200 Zufallsläufe und Schranken: ganze Zahlen exakt, Gleitkomma mit rel=1e-9."""
    nummern = I.test_instanzen(familie)
    wahl = (0, len(nummern) - 1) if familie != "steiner" else (0, 1)
    if familie.startswith(("schichten", "stundensatz")):
        wahl = nummern
    for i in wahl:
        a, c = I.erzeuge(familie, i)
        neu = ev.messe_instanz(a, c, i)
        alt = tabellen["instanzen"][familie][i]
        assert M.vergleiche(neu, {k: alt[k] for k in neu}) == []


@pytest.mark.parametrize("familie", ["schichten_linear", "schichten_zyklisch", "stundensatz_linear", "stundensatz_zyklisch", "kreise_eins", "kreise_kosten", "zufall_kosten"])
def test_optima_neu_geloest_schnelle_familien(tabellen, familie):
    for i in range(0, 30, 3):
        a, c = I.erzeuge(familie, i)
        e = X.exakt(a, c)
        assert e.bewiesen and e.wert == tabellen["instanzen"][familie][i]["opt"]


def test_optima_steiner_bis_27_neu_geloest(tabellen):
    for i in range(3):
        e = X.exakt(*I.erzeuge("steiner", i))
        assert e.bewiesen and e.wert == tabellen["instanzen"]["steiner"][i]["opt"]


def test_lp_bezug_neu_geloest_mit_band(tabellen):
    for familie in C.FAMILIEN:
        a, c = I.erzeuge(familie, 1)
        assert M.lp_wert(a, c) == pytest.approx(tabellen["instanzen"][familie][1]["lp"], rel=1e-6)


def test_gegenprobe_findet_nichts_billigeres(instanzen):
    for familie, rows in instanzen.items():
        for r in rows:
            g = r["gegenprobe"]
            assert g["schranke"] <= r["opt"] and (g["wert"] is None or g["wert"] >= r["opt"])
            if g["status"] == "OPTIMAL":
                assert g["wert"] == r["opt"]


# --- Familientabelle und Familien -----------------------------------------------------------------------------------------------------------
def test_readme_familientabelle_groessen():
    a, _ = I.erzeuge("zufall_kosten", 0)
    assert a.shape == (200, 1000) and I.erzeuge("zufall_eins", 0)[0].shape == (100, 500)
    for fam in ("kreise_eins", "kreise_kosten"):
        shape = I.erzeuge(fam, 0)[0].shape
        assert shape[0] == 300 and shape[1] <= 150
    assert I.erzeuge("schichten_linear", 0)[0].shape == (24, 73) and I.erzeuge("schichten_zyklisch", 0)[0].shape == (24, 96)
    in_readme("| Zufall Kosten | 200 × 1000, Dichte 2 % |")
    in_readme("Test-Instanzen 0 bis 29, bei Steiner v = 9, 15, 27, 45")


# --- Abstand ----------------------------------------------------------------------------------------------------------------------------------
def test_readme_tabelle_abstand(familien):
    in_readme(zeile("ohne Ausdünnen", *[z(familien[f]["roh"]) for f in FAM]))
    in_readme(zeile("ausgedünnt (größte Instanz)", *[f"{z(familien[f]['aus'])} ({z(familien[f]['aus_max'])})" for f in FAM]))
    in_readme(zeile("optimal", *[f"{familien[f]['optimal']}/{familien[f]['n']}" for f in FAM]))


def test_readme_abstand_saetze(familien, instanzen):
    aus = [familien[f]["aus"] for f in FAM]
    in_readme(f"Ausgedünnt liegt das Familienmittel zwischen {z(min(aus))} und {z(max(aus))} %")
    groesste = max(familien[f]["aus_max"] for f in FAM)
    assert groesste == familien["schichten_linear"]["aus_max"]
    in_readme(f"einzelne Instanzen liegen bis {z(groesste)} % darüber (Schicht linear)")
    for f in ("zufall_eins", "steiner"):
        assert all(r["roh"] == r["aus"] for r in instanzen[f])
    in_readme("Ausdünnen ändert bei Zufall Einheit und Steiner nichts")
    zk = familien["zufall_kosten"]
    assert (zk["roh"] - zk["aus"]) / zk["roh"] > 0.5
    in_readme(f"mehr als die Hälfte des Abstands weg ({z(zk['roh'])} auf {z(zk['aus'])} %)")
    h = [familien[f]["garantie"] for f in FAM]
    in_readme(f"H(d) im Familienmittel {z(min(h))} bis {z(max(h))}.")


# --- Gleichstand ------------------------------------------------------------------------------------------------------------------------------
def test_readme_tabelle_gleichstand(familien):
    def spanne(f):
        return f"{z(familien[f]['zf_min'])} bis {z(familien[f]['zf_max'])}"

    def bloecke(f):
        lo, hi = z(familien[f]["best20_bloecke_min"]), z(familien[f]["best20_bloecke_max"])
        return lo if lo == hi else f"{lo} bis {hi}"

    in_readme(zeile("kleinster Index, ein Lauf", *[z(familien[f]["aus"]) for f in FAM]))
    in_readme(zeile("ein Zufallslauf (Median von 200 je Instanz)", *[z(familien[f]["zf_median"]) for f in FAM]))
    in_readme(zeile("Spanne je Instanz, Mittel von kleinstem bis größtem Lauf", *[spanne(f) for f in FAM]))
    in_readme(zeile("bestes von 20 (Läufe 0 bis 19)", *[z(familien[f]["best20"]) for f in FAM]))
    in_readme(zeile("bestes von 20: Familienmittel je Block, kleinster bis größter der 10 Blöcke", *[bloecke(f) for f in FAM]))
    in_readme(zeile("„seltene zuerst“, ein Lauf", *[z(familien[f]["selten"]) for f in FAM]))


def test_readme_median_unter_einem_punkt_vom_index(familien):
    assert max(abs(familien[f]["zf_median"] - familien[f]["aus"]) for f in FAM) < 1.0
    assert max(abs(familien[f]["zf_median"] - familien[f]["aus"]) for f in C.ZUSATZ) > 1.0
    in_readme("weniger als 1 Punkt vom kleinsten Index entfernt (beim Zusatz unten nicht)")


def test_readme_kreise_kosten_gleichstaende(familien):
    kk = familien["kreise_kosten"]
    in_readme(f"Nur {kk['gleich_schritte']} von {kk['schritte']} Schritten")
    in_readme(f"{kk['ein_wert']} von {kk['n']} Instanzen liefern in 200 Läufen immer denselben Wert")
    in_readme(f"von {z(kk['zf_median'])} (Median) auf {z(kk['best20'])} %")
    # Das gegenläufige Paar gilt für den Anteil: Steiner hat den größeren Anteil an Gleichständen und den kleineren Gewinn
    st, ke = familien["steiner"], familien["kreise_eins"]
    anteil = {f: 100 * x["gleich_schritte"] / x["schritte"] for f, x in (("st", st), ("ke", ke))}
    assert anteil["st"] > anteil["ke"] and st["zf_median"] - st["best20"] < ke["zf_median"] - ke["best20"] and z(st["best20"]) == "0,0"
    in_readme(f"Bei den Steiner-Systemen sind es {anteil['st']:.0f} %, bestes von 20 senkt das Mittel dort aber nur von {z(st['zf_median'])} (Median) auf {z(st['best20'])} %")
    in_readme(f"bei Kreise Einheit sind es {anteil['ke']:.0f} % und {z(ke['zf_median'])} auf {z(ke['best20'])} %")


def _gierig_meiste_neue(a, c):
    """Zweite Fassung ohne Seltenheit: bei Gleichstand die Menge mit den meisten neuen Elementen, dann der kleinste Index."""
    a_ganz = a.astype(np.int64)
    offen = np.ones(a.shape[0], dtype=np.int64)
    wahl = []
    while offen.any():
        neu = a_ganz.T @ offen
        kandidaten = K.kandidaten_mit_kleinstem_quotienten(neu, c)
        j = int(kandidaten[int(np.argmax(neu[kandidaten]))])
        offen[a_ganz[:, j] == 1] = 0
        wahl.append(j)
    return wahl


def test_gleich_viele_mengen_je_element_nur_in_den_zyklischen_familien_und_steiner():
    """Voraussetzung der Sätze zu "seltene zuerst": zyklisch liegt jede Stunde in 27 Schichten, bei Steiner jedes Tripel in 3 Mengen."""
    erwartet = {"schichten_zyklisch": 27, "stundensatz_zyklisch": 27, "steiner": 3}
    for familie in C.FAMILIEN + C.ZUSATZ:
        grade = {ev.gleich_haeufig(I.erzeuge(familie, i)[0]) for i in I.test_instanzen(familie)}
        assert grade == {erwartet.get(familie)}, (familie, grade)
    in_readme("in den zyklischen Schichtfamilien (jede Stunde in 27 Schichten) und bei den Steiner-Systemen (jedes Tripel in 3 Mengen")


@pytest.mark.parametrize("familie", ["schichten_zyklisch", "stundensatz_zyklisch", "steiner"])
def test_bei_gleich_haeufigen_elementen_ist_seltene_zuerst_die_regel_meiste_neue(familie):
    for i in I.test_instanzen(familie):
        a, c = I.erzeuge(familie, i)
        assert K.gierig(a, c, "selten").wahl == _gierig_meiste_neue(a, c), i
        if familie == "steiner":                                      # Einheitskosten: gleich viele neue Elemente, also der kleinste Index
            assert K.gierig(a, c, "selten").wahl == K.gierig(a, c).wahl


def test_readme_ursache_beim_zusatz(instanzen, familien):
    """Linear läuft "meiste neue" in 27 von 30 wie "seltene zuerst"; der kleinste Index auf der umgekehrten Liste kommt auch weit herunter."""
    gleich, mittel, umgekehrt = 0, [], {}
    for r in instanzen["stundensatz_linear"]:
        a, c = I.erzeuge("stundensatz_linear", r["i"])
        wahl = _gierig_meiste_neue(a, c)
        gleich += wahl == K.gierig(a, c, "selten").wahl
        mittel.append(ev.ueber(K.kosten(c, K.ausduennen(a, c, wahl)), r["opt"]))
    for familie in C.ZUSATZ:
        werte = []
        for r in instanzen[familie]:
            a, c = I.erzeuge(familie, r["i"])
            a, c = a[:, ::-1], c[::-1]
            werte.append(ev.ueber(K.kosten(c, K.ausduennen(a, c, K.gierig(a, c).wahl)), r["opt"]))
        umgekehrt[familie] = mean(werte)
    in_readme(f"Linear läuft diese einfache Regel in {gleich} von 30 Instanzen genauso und kommt im Mittel auf {z(mean(mittel))} statt "
              f"{z(familien['stundensatz_linear']['selten'])} %")
    in_readme(f"auf der umgekehrt sortierten Liste kommt auf {z(umgekehrt['stundensatz_linear'])} bzw. {z(umgekehrt['stundensatz_zyklisch'])} %")
    assert "mit Seltenheit hat das hier nichts zu tun: Jede Stunde liegt in 27 Schichten" in C.PRESET_HELP["Die versteckte Regel der Liste"]


def test_readme_zusatz_stundensatz(familien):
    l, y = familien["stundensatz_linear"], familien["stundensatz_zyklisch"]
    in_readme(f"{z(l['aus'])} % (linear) bzw. {z(y['aus'])} % (zyklisch) über dem Optimum")
    in_readme(f"ein Zufallslauf im Median {z(l['zf_median'])} bzw. {z(y['zf_median'])} %")
    in_readme(f"„seltene zuerst“ {z(l['selten'])} bzw. {z(y['selten'])} % (besser als der Index in {l['selten_besser']} bzw. {y['selten_besser']} von 30, "
              f"schlechter in {l['selten_schlechter']} bzw. {y['selten_schlechter']}), bestes von 20 {z(l['best20'])} bzw. {z(y['best20'])} %")


def test_readme_seltene_zuerst_auf_den_sieben_familien(familien):
    unterschiede = {f: familien[f]["aus"] - familien[f]["selten"] for f in FAM}     # positiv = seltene zuerst besser
    assert max(unterschiede, key=unterschiede.get) == "zufall_eins"
    schlechter = {f for f, d in unterschiede.items() if d < -0.05}
    assert schlechter == {"schichten_linear", "schichten_zyklisch"}
    assert all(z(-unterschiede[f]) == "0,7" for f in schlechter)
    in_readme(f"im Mittel höchstens {z(unterschiede['zufall_eins'])} Punkte besser als der Index (Zufall Einheit) und in Schicht linear und zyklisch 0,7 Punkte schlechter")


# --- Zertifikat ---------------------------------------------------------------------------------------------------------------------------------
def test_readme_tabelle_faktoren(familien):
    def mit_spanne(f, k):
        return f"{z(familien[f][k], 2)} ({z(familien[f][k + '_min'], 2)} bis {z(familien[f][k + '_max'], 2)})"

    in_readme(zeile("bewiesen mit Preisen durch α", *[mit_spanne(f, "beweis_faktor") for f in FAM]))
    in_readme(zeile("dasselbe mit aufgerundeter Schranke", *[z(familien[f]["beweis_faktor_auf"], 2) for f in FAM]))
    in_readme(zeile("tatsächlich", *[z(familien[f]["wahr_faktor"], 2) for f in FAM]))
    in_readme(zeile("Garantie H(d)", *[z(familien[f]["garantie"], 2) for f in FAM]))


def test_readme_tabelle_schranken(familien):
    for name, titel in (("garantie_h", "Kosten durch H(d)"), ("preis_alpha", "Preise durch α"), ("anteil", "Anteil ohne Lauf"),
                        ("einzeln", "einzeln geteilt (eigen)"), ("einzeln_auf", "einzeln + aufgefüllt (eigen)"), ("anteil_auf", "Anteil + aufgefüllt")):
        in_readme(zeile(titel, *[z(familien[f]["unter"][name]) for f in FAM]))
    in_readme(zeile("Bezug: LP-Wert", *[z(familien[f]["lp_unter"]) for f in FAM]))


def test_readme_einzeln_teilen_hilft_ausserhalb_steiner(familien):
    rest = [f for f in FAM if f != "steiner"]
    alpha = [familien[f]["unter"]["preis_alpha"] for f in rest]
    einzeln = [familien[f]["unter"]["einzeln"] for f in rest]
    assert all(e < a for e, a in zip(einzeln, alpha))
    s = familien["steiner"]["unter"]
    in_readme(f"von {z(min(alpha))} bis {z(max(alpha))} % auf {z(min(einzeln))} bis {z(max(einzeln))} % (Steiner: {z(s['preis_alpha'])} auf {z(s['einzeln'])} %)")


def test_readme_reihenfolge_beim_auffuellen_kann_die_schranke_aendern():
    """Element 0 liegt in allen drei Mengen: zuerst angehoben, blockiert es die beiden anderen (Summe 1 statt 2)."""
    from conftest import matrix

    a, c = matrix(3, [(0, 1), (0, 2), (0,)]), np.ones(3, dtype=np.int64)
    assert S.auffuellen(a, c).sum() == 1.0 and S.auffuellen(a[[1, 2, 0]], c).sum() == 2.0


def test_readme_nur_die_falle_kommt_nahe_an_die_garantie(instanzen):
    assert max(r["aus"] / r["opt"] / r["H"] for rows in instanzen.values() for r in rows) < 0.6
    for n in (4, 12):
        w = ev.fallen_werte("harmonisch", n)
        assert w["gierig"] / w["optimum"] / w["garantie"] > 0.98
    in_readme("Nahe an sie heran kommt gierig hier nur in der gebauten H(n)-Falle (Faktor H(n)/1,01)")


def test_readme_anteil_gegen_preise_durch_alpha(familien, instanzen):
    mit = [f for f in FAM if familien[f]["unter"]["anteil"] < familien[f]["unter"]["preis_alpha"]]
    assert len(mit) == 6 and "zufall_kosten" not in mit
    in_readme("In sechs der sieben Familien liegt im Mittel sogar die Anteilsschranke")
    zaehl = {f: familien[f]["anteil_schlaegt_alpha"] for f in FAM}
    assert [zaehl[f] for f in ("zufall_eins", "kreise_eins", "schichten_linear", "schichten_zyklisch")] == [30] * 4
    assert zaehl["kreise_kosten"] == 27 and zaehl["steiner"] == 4 and zaehl["zufall_kosten"] == 0
    in_readme("30/30 (Zufall Einheit, Kreise Einheit, Schicht linear, Schicht zyklisch), in 27/30 (Kreise Kosten), in 4/4 (Steiner) und in 0/30 (Zufall Kosten)")
    # Gegenbeispiel auf der Leiter
    a, c = I.leiter(3)
    w = ev.schranken(a, c, K.gierig(a, c))
    assert w["anteil"] < w["preis_alpha"]


def test_readme_einzeln_gegen_anteil_und_aufgefuellt(familien, instanzen):
    zaehl = {f: sum(r["schranken"]["einzeln"] < r["schranken"]["anteil"] - 1e-9 for r in instanzen[f]) for f in FAM}
    assert zaehl == {"zufall_kosten": 0, "zufall_eins": 20, "kreise_eins": 0, "kreise_kosten": 0, "schichten_linear": 21, "schichten_zyklisch": 30, "steiner": 4}
    in_readme("(Zufall Einheit 20/30, Schicht linear 21/30, Schicht zyklisch 30/30, Steiner 4/4)")
    gewinn = {f: familien[f]["unter"]["anteil_auf"] - familien[f]["unter"]["einzeln_auf"] for f in FAM}
    positiv = {f: g for f, g in gewinn.items() if f not in ("schichten_zyklisch", "steiner")}
    assert min(positiv, key=positiv.get) == "zufall_eins" and max(positiv, key=positiv.get) == "kreise_kosten"
    assert abs(gewinn["schichten_zyklisch"]) < 0.05 and gewinn["steiner"] == pytest.approx(-0.5, abs=0.05)
    in_readme(f"nur {z(positiv['zufall_eins'])} (Zufall Einheit) bis {z(positiv['kreise_kosten'])} Punkte (Kreise Kosten), in Schicht zyklisch nichts")
    in_readme("bei den Steiner-Systemen liegt Anteil + aufgefüllt 0,5 Punkte näher am Optimum")
    s = familien["steiner"]
    in_readme(f"verbessert die Reparatur wenig ({z(s['unter']['einzeln_auf'])} statt {z(s['unter']['preis_alpha'])} %), dort liegt auch der LP-Wert {z(s['lp_unter'])} % unter dem Optimum")


def test_readme_zertifikat_ueber_gleichstaende(familien):
    ze = familien["zufall_eins"]
    in_readme(f"{z(ze['zert_beste'])} bis {z(ze['zert_schlechteste'])} % unter dem Optimum")
    in_readme(f"ist wieder eine gültige Schranke ({z(ze['zert_best20'])} %)")


def test_readme_beweis_der_optimalitaet(instanzen, familien):
    rows = [(f, r) for f in FAM for r in instanzen[f]]
    assert len(rows) == 184
    optimal = [(f, r) for f, r in rows if r["aus"] == r["opt"]]
    assert len(optimal) == 5
    assert sum(f == "zufall_eins" for f, _ in optimal) == 2 and sum(f == "steiner" for f, _ in optimal) == 3
    assert all(not ev.beweisende_schranken(r["schranken"], r["aus"]) and S.aufgerundet(r["lp"]) < r["aus"] for _, r in optimal)
    assert sum(familien[f]["preise_beweisen"] + familien[f]["lp_beweist"] for f in FAM) == 0
    for satz in ("in **5** von 184 Instanzen (Zufall Einheit 2, Steiner 3)", "In den anderen 179 kann ihn keine gültige Schranke beweisen",
                 "In den 5 möglichen Fällen reicht keine der fünf Schranken und auch nicht der aufgerundete LP-Wert"):
        in_readme(satz)


# --- Fallen und kleine Fälle ------------------------------------------------------------------------------------------------------------------
def test_readme_fallen():
    for k in range(2, 8):
        w = ev.fallen_werte("leiter", k)
        assert w["optimum"] == 2 and w["gierig"] == k and w["zertifikat"] == pytest.approx(2.0)
        assert w["a"].shape[0] == 2 ** (k + 1) - 2
        assert X.exakt(w["a"], w["c"]).wert == 2
    for n in range(2, 13):
        w = ev.fallen_werte("harmonisch", n)
        assert w["gierig"] == pytest.approx(S.harmonisch(n)) and w["optimum"] == pytest.approx(1.01) and w["zertifikat"] == pytest.approx(1.01)
        assert X.exakt(w["a"], w["c"]).wert == 101 * I.HARMONISCH_L // 100
    in_readme("(k = 3 bis 7: Faktor k/2 bei 2^(k+1) − 2 Elementen; k = 2 ist noch optimal)")
    in_readme("gierig zahlt genau H(n), das Optimum ist 1,01 (n = 2 bis 12)")


def test_readme_kleine_faelle():
    a, c = ev.vier_mengen()
    assert len(K.gierig(a, c).wahl) == 3 and X.exakt(a, c).wert == 2
    assert ev.alle_gleichstandsfolgen(a, c) == {2: Fraction(3, 4), 3: Fraction(1, 4)}
    assert 1 - Fraction(1, 4) ** 5 == Fraction(1023, 1024)
    for satz in ("2 mit Wahrscheinlichkeit 3/4 und 3 mit 1/4", "mit 1023/1024"):
        in_readme(satz)
    a, c = ev.ueberzahlt_beispiel()
    w = ev.schranken(a, c, K.gierig(a, c))
    assert (len(K.gierig(a, c).wahl), X.exakt(a, c).wert) == (6, 5)
    assert w["preis_alpha"] == pytest.approx(4) and w["einzeln"] == pytest.approx(5) and w["anteil"] == pytest.approx(34 / 7)
    in_readme("Preise durch α ergeben 4 (eins zu wenig), einzeln geteilt 5, Anteil 34/7 (aufgerundet 5)")
    anzahl = sum(1 for maske in range(1, 1 << 15) if _familie(maske) is not None)
    assert anzahl == 4505
    in_readme("Auf allen 4505 Mengenfamilien über 4 Elemente mit höchstens 5 Mengen")


def _familie(maske):
    teile = [frozenset(s) for r in range(1, 5) for s in itertools.combinations(range(4), r)]
    gewaehlt = [teile[i] for i in range(15) if maske >> i & 1]
    if len(gewaehlt) > 5 or frozenset().union(*gewaehlt) != frozenset(range(4)):
        return None
    return gewaehlt


# --- Befunde und Korrekturen ----------------------------------------------------------------------------------------------------------------
def test_readme_korrektur_bloecke(familien, instanzen):
    """Die frühere Spanne 3,7 bis 6,6 ist das Mittel je Instanz besten bzw. schlechtesten Blöcke, nicht die Spanne der Familienmittel."""
    rows = instanzen["zufall_eins"]
    je_instanz = [[min(r["laeufe"][20 * b:20 * (b + 1)]) for b in range(10)] for r in rows]
    lo = mean(ev.ueber(min(b), r["opt"]) for b, r in zip(je_instanz, rows))
    hi = mean(ev.ueber(max(b), r["opt"]) for b, r in zip(je_instanz, rows))
    assert (z(lo), z(hi)) == ("3,7", "6,6")
    ze = familien["zufall_eins"]
    in_readme(f"Die Familienmittel je Block liegen zwischen {z(ze['best20_bloecke_min'])} und {z(ze['best20_bloecke_max'])} %")


def test_readme_beweisfaktoren_aufgerundet_sinken(familien):
    teile = [f"{z(familien[f]['beweis_faktor'], 2)} auf {z(familien[f]['beweis_faktor_auf'], 2)}" for f in ("zufall_eins", "kreise_eins", "steiner")]
    in_readme(f"sinken in Zufall Einheit, Kreise Einheit und Steiner etwas ({', '.join(teile)})")


def test_readme_beispielinstanz_ohne_gewinn(instanzen, familien):
    i = C.PRESET_INSTANZ["zufall_eins"]
    r = instanzen["zufall_eins"][i]
    erste = r["laeufe"][:20]
    assert i == 4 and min(erste) == 19 and sorted(erste)[9] == sorted(erste)[10] == 19 and r["opt"] == 18
    ze = familien["zufall_eins"]
    in_readme(f"(Instanz {i}) bringt „bestes von 20“ nichts (bester gleich Median: 19, Optimum 18), obwohl es im Familienmittel von {z(ze['zf_median'])} auf {z(ze['best20'])} % fällt")


def test_readme_gegenprobe_zahlen(instanzen, tabellen):
    teile = []
    for f in C.FAMILIEN + C.ZUSATZ:
        bewiesen = sum(r["gegenprobe"]["status"] == "OPTIMAL" for r in instanzen[f])
        teile.append((f, bewiesen, len(instanzen[f])))
    voll = [C.FAMILIE_KURZ[f] for f, b, n in teile if b == n]
    unvoll = [(C.FAMILIE_KURZ[f], b, n) for f, b, n in teile if b != n]
    gesamt = sum(b for _, b, _ in teile)
    in_readme(f"Im gespeicherten Lauf beweist CP-SAT {gesamt} der {sum(n for _, _, n in teile)} Optima selbst")
    for name, b, n in unvoll:
        in_readme(f"{name} {b} von {n}")
    assert unvoll and all(name == "Zufall Einheit" for name, _, _ in unvoll)
    assert tabellen["meta"]["cpsat"]["arbeiter"] == 8
    assert len(voll) == 8
    assert (gesamt, sum(n for _, _, n in teile)) == (238, 244)
    app = (ROOT / "app.py").read_text(encoding="utf-8")
    flach = " ".join(app.split())
    assert "bewies CP-SAT im gespeicherten Lauf 238 der 244 Werte selbst" in flach and "Bei 6 Instanzen der Familie Zufall mit Einheitskosten" in flach


def test_readme_beispielinstanz_versteckte_regel(instanzen, familien):
    i = C.PRESET_INSTANZ["stundensatz_zyklisch"]
    r = instanzen["stundensatz_zyklisch"][i]
    y = familien["stundensatz_zyklisch"]
    assert i == 6 and r["selten_aus"] > r["aus"] and y["selten_schlechter"] == 3 and y["selten_besser"] == 27
    in_readme(f"(6) ist eine der {y['selten_schlechter']} von 30, auf denen „seltene zuerst“ schlechter ist als der kleinste Index ({r['selten_aus']} gegen {r['aus']})")
    assert f"In {y['selten_besser']} von 30 ist seltene zuerst besser" in C.PRESET_HELP["Die versteckte Regel der Liste"]


# --- Kernbefund in der App ------------------------------------------------------------------------------------------------------------------
def test_kernbefund_text(familien):
    text = ev.kernbefund(familien)
    for teil in ("1,4 bis 18,7 % über dem bewiesenen Optimum", "das 2,8- bis 3,7-Fache", "„höchstens das 1,5- bis 2,3-Fache“",
                 "in sechs der sieben Familien", "3 bis 27 % unter dem Optimum statt 24 bis 51 %", "bei den Steiner-Systemen 42 statt 50 %",
                 "Anteilsschranke ohne jeden Lauf außerhalb der Steiner-Systeme im Familienmittel auf 5 bis 28 % (bei den Steiner-Systemen 42 %)"):
        assert teil in text, teil


def test_readme_testzahl_und_zeiten_belegt():
    """Die Rechenzeiten stehen in der README als ungefähre, rechnerabhängige Werte, nicht als Zusage."""
    in_readme("Ungefähre Werte, auf einem Windows-Rechner gemessen")
