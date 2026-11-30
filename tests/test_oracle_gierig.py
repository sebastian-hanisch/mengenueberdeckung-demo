"""Orakel: ein zweiter Rechenweg mit Python-Mengen und exakten Brüchen, vollständige Aufzählung an winzigen Fällen und der LP-Wert aus HiGHS.

Nichts davon benutzt die Einheiten des Kerns; verglichen werden Wahlfolge, Preise, Ausdünnen, alle fünf Schranken und die Optima."""

import itertools
from fractions import Fraction as F

import numpy as np
import pytest
from scipy import optimize

import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from mgu_rng import SplitMix64


def als_mengen(a, c):
    return [frozenset(int(i) for i in np.flatnonzero(a[:, j])) for j in range(a.shape[1])], [int(x) for x in c], set(range(a.shape[0]))


def orakel_gierig(mengen, kosten, elemente, wahlfunktion=min):
    offen, wahl, preise = set(elemente), [], {}
    while offen:
        quot = {j: F(kosten[j], len(m & offen)) for j, m in enumerate(mengen) if m & offen}
        beste = min(quot.values())
        kandidaten = sorted(j for j, q in quot.items() if q == beste)
        j = wahlfunktion(kandidaten)
        neu = mengen[j] & offen
        preise.update({i: beste for i in neu})
        offen -= neu
        wahl.append(j)
    return wahl, preise


def orakel_selten(mengen, kosten, elemente):
    grad = {i: sum(i in m for m in mengen) for i in elemente}
    offen, wahl = set(elemente), []
    while offen:
        quot = {j: F(kosten[j], len(m & offen)) for j, m in enumerate(mengen) if m & offen}
        beste = min(quot.values())
        kandidaten = sorted(j for j, q in quot.items() if q == beste)
        werte = [sum(F(1, grad[i]) for i in mengen[j] & offen) for j in kandidaten]
        j = kandidaten[werte.index(max(werte))]
        offen -= mengen[j]
        wahl.append(j)
    return wahl


def orakel_ausduennen(mengen, kosten, elemente, wahl):
    rest = set(wahl)
    for j in sorted(wahl, key=lambda j: (-kosten[j], j)):
        if set().union(*[mengen[k] for k in rest - {j}], set()) >= elemente:
            rest.remove(j)
    return sorted(rest)


def orakel_optimum(mengen, kosten, elemente):
    beste = None
    for k in range(1, len(mengen) + 1):
        for wahl in itertools.combinations(range(len(mengen)), k):
            if set().union(*[mengen[j] for j in wahl]) >= elemente:
                w = sum(kosten[j] for j in wahl)
                beste = w if beste is None else min(beste, w)
    return beste


def ladung(mengen, y, j):
    return sum((y[i] for i in mengen[j]), F(0))


def orakel_schranken(mengen, kosten, elemente, preise):
    d = max(len(m) for m in mengen)
    h = sum(F(1, k) for k in range(1, d + 1))
    alpha = max(ladung(mengen, preise, j) / kosten[j] for j in range(len(mengen)))
    beta = [max(F(1), ladung(mengen, preise, j) / kosten[j]) for j in range(len(mengen))]
    einzeln = {i: preise[i] / max(beta[j] for j in range(len(mengen)) if i in mengen[j]) for i in elemente}
    voll = dict(einzeln)
    for i in sorted(elemente):
        spielraum = min(kosten[j] - ladung(mengen, voll, j) for j in range(len(mengen)) if i in mengen[j])
        voll[i] += max(F(0), spielraum)
    anteil = {i: min(F(kosten[j], len(mengen[j])) for j in range(len(mengen)) if i in mengen[j]) for i in elemente}
    return {"garantie_h": sum(preise.values()) / h, "preis_alpha": sum(preise.values()) / alpha, "einzeln": sum(einzeln.values()),
            "einzeln_auf": sum(voll.values()), "anteil": sum(anteil.values())}, alpha, [einzeln, voll, anteil]


def kleine_instanzen(anzahl, kosten_bis=7):
    """Zufällige kleine Instanzen: jedes Element in mindestens einer Menge, jede Menge nichtleer."""
    rng = SplitMix64(991)
    faelle = 0
    while faelle < anzahl:
        m, n = 3 + rng.below(5), 3 + rng.below(6)
        a = np.zeros((m, n), dtype=np.int8)
        for j in range(n):
            for i in range(m):
                a[i, j] = 1 if rng.below(3) == 0 else 0
            if not a[:, j].any():
                a[rng.below(m), j] = 1
        for i in range(m):
            if not a[i].any():
                a[i, rng.below(n)] = 1
        c = np.array([1 + rng.below(kosten_bis) for _ in range(n)], dtype=np.int64)
        faelle += 1
        yield a, c


def lp_wert(a, c):
    r = optimize.linprog(c.astype(float), A_ub=-a.astype(float), b_ub=-np.ones(a.shape[0]), bounds=(0, None), method="highs")
    assert r.status == 0
    return r.fun


@pytest.mark.parametrize("kosten_bis", [1, 3, 12])
def test_gierig_ausduennen_schranken_und_optimum_gegen_orakel(kosten_bis):
    for a, c in kleine_instanzen(120, kosten_bis):
        mengen, kosten, elemente = als_mengen(a, c)
        lauf = K.gierig(a, c)
        wahl, preise = orakel_gierig(mengen, kosten, elemente)
        assert lauf.wahl == wahl
        assert lauf.preise.tolist() == pytest.approx([float(preise[i]) for i in sorted(elemente)], rel=1e-12)
        assert K.ausduennen(a, c, lauf.wahl) == orakel_ausduennen(mengen, kosten, elemente, wahl)
        assert K.gierig(a, c, "selten").wahl == orakel_selten(mengen, kosten, elemente)
        werte = ev.schranken(a, c, lauf)
        soll, alpha, vektoren = orakel_schranken(mengen, kosten, elemente, preise)
        for name in soll:
            assert werte[name] == pytest.approx(float(soll[name]), rel=1e-9), name
        assert S.alpha(a, c, lauf.preise) == pytest.approx(float(alpha))
        optimum = orakel_optimum(mengen, kosten, elemente)
        e = X.exakt(a, c)
        assert e.bewiesen and e.wert == optimum
        lp = lp_wert(a, c)
        assert max(werte.values()) <= lp + 1e-7 and lp <= optimum + 1e-7
        for y in vektoren:
            assert all(ladung(mengen, y, j) <= kosten[j] for j in range(len(mengen)))
        # Garantie: gierig <= H(d) * LP
        assert sum(kosten[j] for j in wahl) <= S.harmonisch(max(len(m) for m in mengen)) * lp + 1e-7


def test_alle_gleichstandsfolgen_enthalten_jeden_zufallslauf():
    """Jeder gewürfelte Lauf ist eine der vollständig aufgezählten Folgen; die Wahrscheinlichkeiten summieren zu 1."""
    for a, c in kleine_instanzen(80, 2):
        mengen, kosten, elemente = als_mengen(a, c)
        folgen = []

        def ab(offen, wahl):
            if not offen:
                folgen.append(tuple(wahl))
                return
            quot = {j: F(kosten[j], len(m & offen)) for j, m in enumerate(mengen) if m & offen}
            beste = min(quot.values())
            for j in sorted(j for j, q in quot.items() if q == beste):
                ab(offen - mengen[j], wahl + [j])

        ab(frozenset(elemente), [])
        for seed in range(15):
            lauf = K.gierig(a, c, "zufall", rng=SplitMix64(seed))
            assert tuple(lauf.wahl) in folgen
        verteilung = ev.alle_gleichstandsfolgen(a, c)
        assert sum(verteilung.values()) == 1
        werte = {sum(kosten[j] for j in orakel_ausduennen(mengen, kosten, elemente, list(w))) for w in folgen}
        assert set(verteilung) == werte


def test_vollstaendig_auf_allen_kleinen_mengenfamilien():
    """Alle Familien mit höchstens 5 Mengen über 4 Elementen (Einheitskosten): alpha <= H(d), jede Schranke zulässig und höchstens das Optimum."""
    teile = [frozenset(s) for r in range(1, 5) for s in itertools.combinations(range(4), r)]
    familien = 0
    for maske in range(1, 1 << len(teile)):
        gewaehlt = [teile[i] for i in range(len(teile)) if maske >> i & 1]
        if len(gewaehlt) > 5 or frozenset().union(*gewaehlt) != frozenset(range(4)):
            continue
        familien += 1
        kosten, elemente = [1] * len(gewaehlt), set(range(4))
        wahl, preise = orakel_gierig(gewaehlt, kosten, elemente)
        soll, alpha, vektoren = orakel_schranken(gewaehlt, kosten, elemente, preise)
        optimum = orakel_optimum(gewaehlt, kosten, elemente)
        d = max(map(len, gewaehlt))
        assert alpha <= sum(F(1, k) for k in range(1, d + 1))
        assert all(v <= optimum for v in soll.values()) and soll["einzeln"] >= soll["preis_alpha"]
        assert len(wahl) <= sum(F(1, k) for k in range(1, d + 1)) * optimum
        for y in vektoren:
            assert all(ladung(gewaehlt, y, j) <= 1 for j in range(len(gewaehlt)))
        if familien % 15 == 0:                      # jede 15. Familie auch durch den Kern
            a = np.zeros((4, len(gewaehlt)), dtype=np.int8)
            for j, m in enumerate(gewaehlt):
                a[list(m), j] = 1
            c = np.ones(len(gewaehlt), dtype=np.int64)
            assert K.gierig(a, c).wahl == wahl and X.exakt(a, c).wert == optimum
    assert familien == 4505


@pytest.mark.parametrize("fam", ["schichten_linear", "schichten_zyklisch", "kreise_eins", "kreise_kosten", "stundensatz_linear", "stundensatz_zyklisch", "zufall_kosten"])
def test_messfamilien_gierig_gegen_orakel(fam):
    for i in (0, 7):
        a, c = I.erzeuge(fam, i)
        mengen, kosten, elemente = als_mengen(a, c)
        wahl, preise = orakel_gierig(mengen, kosten, elemente)
        lauf = K.gierig(a, c)
        assert lauf.wahl == wahl
        assert K.ausduennen(a, c, wahl) == orakel_ausduennen(mengen, kosten, elemente, wahl)
        soll, _, _ = orakel_schranken(mengen, kosten, elemente, preise) if fam.startswith(("schichten", "stundensatz")) else (None, None, None)
        if soll:
            werte = ev.schranken(a, c, lauf)
            assert all(werte[k] == pytest.approx(float(soll[k]), rel=1e-9) for k in soll)


def test_steiner_optimum_klein_gegen_aufzaehlung(tabellen):
    """v = 9 und 15: das eingefrorene Optimum gegen vollständige Aufzählung (keine Auswahl mit einer Menge weniger deckt)."""
    for i in (0, 1):
        a, c = I.erzeuge("steiner", i)
        opt = tabellen["instanzen"]["steiner"][i]["opt"]
        mengen, _, elemente = als_mengen(a, c)
        assert not any(set().union(*[mengen[j] for j in w]) >= elemente for w in itertools.combinations(range(len(mengen)), opt - 1))
        assert any(set().union(*[mengen[j] for j in w]) >= elemente for w in itertools.combinations(range(len(mengen)), opt))
