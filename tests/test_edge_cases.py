"""Randfälle: ein Element, eine Menge deckt alles, lauter gleiche Mengen, Regler an beiden Enden, eine Familie ohne Gleichstand."""

import numpy as np
import pytest

import mgu_constants as C
import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from conftest import matrix


def test_ein_element():
    a, c = matrix(1, [(0,)]), np.array([5], dtype=np.int64)
    lauf = K.gierig(a, c)
    assert lauf.wahl == [0] and K.ausduennen(a, c, lauf.wahl) == [0] and X.exakt(a, c).wert == 5
    assert all(v <= 5 + 1e-9 for v in ev.schranken(a, c, lauf).values())


def test_eine_menge_deckt_alles():
    a, c = matrix(3, [(0, 1, 2), (0,), (1,)]), np.array([2, 1, 1], dtype=np.int64)
    lauf = K.gierig(a, c)
    assert lauf.wahl == [0] and K.kosten(c, lauf.wahl) == 2


def test_lauter_gleiche_mengen():
    a, c = matrix(2, [(0, 1)] * 4), np.ones(4, dtype=np.int64)
    lauf = K.gierig(a, c)
    assert lauf.wahl == [0] and lauf.gleichstaende == 1
    assert ev.alle_gleichstandsfolgen(a, c) == {1: 1}


def test_disjunkte_mengen_alpha_eins_und_beweis():
    """Disjunkte Mengen: keine wird überzahlt, die Preise aus dem Lauf sind zulässig und beweisen die Lösung."""
    a, c = matrix(5, [(0, 1), (2, 3), (4,)]), np.array([4, 6, 3], dtype=np.int64)
    lauf = K.gierig(a, c)
    assert S.alpha(a, c, lauf.preise) == pytest.approx(1.0)
    assert ev.verdict_e3("alpha", S.alpha(a, c, lauf.preise), float(S.preise_geteilt(a, c, lauf.preise).sum()), 13, 13) == (
        "success", "Keine Menge ist überzahlt: Die Preise sind schon zulässig, die Lösung ist damit bewiesen optimal.")


@pytest.mark.parametrize("kunden,standorte,radius", [(C.KUNDEN_MIN, C.STANDORTE_MIN, 15), (C.KUNDEN_MAX, C.STANDORTE_MAX, 35), (20, 30, 35), (60, 10, 15)])
def test_bild_an_den_reglergrenzen(kunden, standorte, radius):
    for seed in (0, C.SEED_MAX):
        a, c, orte, k = I.kreise_mit_orten(seed, kunden, standorte, radius * 100, True)
        assert a.shape[0] == kunden and 1 <= a.shape[1] <= standorte
        lauf = K.gierig(a, c)
        assert K.pruefe_auswahl(a, lauf.wahl) and X.exakt(a, c).bewiesen


def test_nicht_deckbar_gibt_fehler():
    a = matrix(2, [(0,), (1,)])
    with pytest.raises(ValueError):
        K.gierig(a, np.ones(2, dtype=np.int64), erlaubt=np.array([True, False]))
    with pytest.raises(ValueError):
        I.leiter(0)
    with pytest.raises(ValueError):
        I.sts(21)


def test_nichts_offen_waehlt_nichts():
    a = matrix(2, [(0, 1)])
    assert K.gierig(a, np.ones(1, dtype=np.int64), offen=np.array([False, False])).wahl == []


def test_leiter_k_eins_und_alle_fallen_extreme():
    a, c = I.leiter(1)
    assert a.shape[0] == 2 and X.exakt(a, c).wert == 1          # C1 enthält beide Elemente
    for falle, p in (("leiter", C.LEITER_MIN), ("leiter", C.LEITER_MAX), ("harmonisch", C.HN_MIN), ("harmonisch", C.HN_MAX)):
        w = ev.fallen_werte(falle, p)
        assert X.exakt(w["a"], w["c"]).wert / w["teiler"] == pytest.approx(w["optimum"])
        assert ev.verdict_e4(falle, p, w)[1]


def test_instanz_ohne_gleichstand():
    """Es gibt Messinstanzen ohne einen einzigen Gleichstand; dort ändert die Regel nichts."""
    treffer = 0
    for i in I.test_instanzen("schichten_linear"):
        a, c = I.erzeuge("schichten_linear", i)
        lauf = K.gierig(a, c)
        if lauf.gleichstaende == 0:
            treffer += 1
            assert K.gierig(a, c, "selten").wahl == lauf.wahl
    assert treffer > 0
