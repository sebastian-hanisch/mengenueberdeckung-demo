"""Eigenschaftstests: Aussagen, die auf jeder Instanz gelten müssen (Ungleichungskette, Skalierung, doppelte Mengen, Ausdünnen)."""

import numpy as np
import pytest

import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from mgu_rng import SplitMix64
from test_oracle_gierig import kleine_instanzen, lp_wert


def instanzen():
    yield from kleine_instanzen(40, 9)
    for i in range(6):
        yield I.kreise(i, 60, 30, 1800, False)
        yield I.zufall(i, 40, 80, 0.06, False)


def test_kette_schranken_lp_optimum_ausgeduennt_roh_garantie():
    for a, c in instanzen():
        lauf = K.gierig(a, c)
        roh = K.kosten(c, lauf.wahl)
        duenn = K.ausduennen(a, c, lauf.wahl)
        werte = ev.schranken(a, c, lauf)
        lp = lp_wert(a, c)
        opt = X.exakt(a, c).wert
        d = ev.groesste_menge(a)
        assert max(werte.values()) <= lp + 1e-6 <= opt + 2e-6
        assert opt <= K.kosten(c, duenn) <= roh <= S.harmonisch(d) * lp + 1e-6
        assert lauf.preise.sum() == pytest.approx(roh)
        alpha = S.alpha(a, c, lauf.preise)
        assert 1 - 1e-9 <= alpha <= S.harmonisch(d) + 1e-9
        assert werte["einzeln"] >= werte["preis_alpha"] - 1e-9          # einzeln geteilt nie schlechter als durch alpha
        assert werte["einzeln_auf"] >= werte["einzeln"] - 1e-9          # Auffüllen senkt nie
        for y in ev.preise_je_art(a, c, lauf.preise).values():
            assert S.pruefe_dual(a, c, y)


def test_ausgeduennte_loesung_hat_keine_ueberfluessige_menge():
    for a, c in instanzen():
        for regel in K.REGELN:
            lauf = K.gierig(a, c, regel, rng=SplitMix64(3))
            duenn = K.ausduennen(a, c, lauf.wahl)
            assert K.pruefe_auswahl(a, duenn) and set(duenn) <= set(lauf.wahl)
            zahl = a[:, duenn].astype(np.int64).sum(axis=1)
            assert not any(K.ueberfluessig(a, zahl, j) for j in duenn)


def test_kosten_mal_sieben_skaliert_loesung_und_schranken():
    for a, c in instanzen():
        lauf, lauf7 = K.gierig(a, c), K.gierig(a, 7 * c)
        assert lauf.wahl == lauf7.wahl and S.alpha(a, 7 * c, lauf7.preise) == pytest.approx(S.alpha(a, c, lauf.preise))
        w, w7 = ev.schranken(a, c, lauf), ev.schranken(a, 7 * c, lauf7)
        assert all(w7[k] == pytest.approx(7 * w[k], rel=1e-9) for k in w)
        assert X.exakt(a, 7 * c).wert == 7 * X.exakt(a, c).wert


def test_doppelte_menge_aendert_das_optimum_nicht():
    for a, c in kleine_instanzen(40, 9):
        b = np.concatenate([a, a[:, :1]], axis=1)
        d = np.concatenate([c, c[:1]])
        assert X.exakt(b, d).wert == X.exakt(a, c).wert


def test_zeilen_umordnen_aendert_die_wahl_nicht():
    for a, c in instanzen():
        folge = np.arange(a.shape[0])[::-1]
        assert K.gierig(a[folge], c).wahl == K.gierig(a, c).wahl


def test_zufallsregel_ist_mit_gleichem_seed_gleich():
    a, c = I.erzeuge("zufall_eins", 3)
    x = K.gierig(a, c, "zufall", rng=SplitMix64(11)).wahl
    assert x == K.gierig(a, c, "zufall", rng=SplitMix64(11)).wahl
    assert any(x != K.gierig(a, c, "zufall", rng=SplitMix64(s)).wahl for s in range(12, 20))       # die Regel wirkt


def test_selten_weicht_auf_manchen_instanzen_von_index_ab(tabellen):
    """Zweig-Test: jede Regel verhält sich auf mindestens einer Messinstanz anders als die beiden anderen."""
    for fam in ("zufall_eins", "stundensatz_zyklisch"):
        rows = tabellen["instanzen"][fam]
        assert any(r["selten_aus"] != r["aus"] for r in rows)
        assert any(min(r["laeufe"]) != max(r["laeufe"]) for r in rows)
        assert any(r["roh"] != r["aus"] for r in tabellen["instanzen"]["kreise_kosten"])
