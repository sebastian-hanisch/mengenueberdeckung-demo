"""Je Einheit ein Mini-Instanz-Test mit Handrechnung."""

from fractions import Fraction

import numpy as np
import pytest

import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from conftest import matrix
from mgu_rng import SplitMix64


# --- Erzeuger -------------------------------------------------------------------------------------------------------------------------------
def test_block_ziehung_gleich_schleife():
    """Der vektorisierte Block liefert dieselbe Folge wie einzelne Aufrufe des Generators und hinterlässt denselben Zustand."""
    for seed in (0, 1, 7, 12345, 2**63):
        block, einzeln = SplitMix64(seed), SplitMix64(seed)
        werte = I.block_zufall(block, 257)
        assert werte.tolist() == [einzeln.random() for _ in range(257)]
        assert block.state == einzeln.state and block.next_u64() == einzeln.next_u64()


def zufall_als_schleife(seed, m, n, dichte, einheit):
    rng = SplitMix64(seed)
    a = np.zeros((m, n), dtype=np.int8)
    for j in range(n):
        for i in range(m):
            if rng.random() < dichte:
                a[i, j] = 1
    for j in range(n):
        if not a[:, j].any():
            a[rng.below(m), j] = 1
    for i in range(m):
        while int(a[i].sum()) < 2:
            a[i, rng.below(n)] = 1
    c = np.ones(n, dtype=np.int64) if einheit else np.array([1 + rng.below(100) for _ in range(n)], dtype=np.int64)
    return a, c


@pytest.mark.parametrize("einheit", [True, False])
def test_zufall_gleich_schleifenfassung(einheit):
    for seed in range(6):
        a, c = I.zufall(seed, 20, 30, 0.05, einheit)
        b, d = zufall_als_schleife(seed, 20, 30, 0.05, einheit)
        assert (a == b).all() and (c == d).all()
        assert (a.sum(axis=0) >= 1).all() and (a.sum(axis=1) >= 2).all()
        assert a.dtype == np.int8 and c.dtype == np.int64 and c.min() >= 1


def test_kreise_jeder_kunde_gedeckt_und_leere_standorte_entfallen():
    a, c, orte, kunden = I.kreise_mit_orten(5, 40, 25, 1500, True)
    assert a.shape == (40, len(orte)) and len(orte) <= 25
    assert a.any(axis=1).all() and a.any(axis=0).all()
    for i in range(40):
        for j in range(len(orte)):
            dx, dy = int(kunden[i, 0] - orte[j, 0]), int(kunden[i, 1] - orte[j, 1])
            assert a[i, j] == (dx * dx + dy * dy <= 1500 * 1500)
    assert I.kreise(5, 40, 25, 1500, True)[0].tolist() == a.tolist()
    kosten = I.kreise(5, 40, 25, 1500, False)[1]
    assert kosten.min() >= 50 and kosten.max() <= 150


def test_schichten_groessen_und_kosten():
    a, c = I.schichten(0, False)
    b, d = I.schichten(0, True)
    assert a.shape == (24, 73) and b.shape == (24, 96)
    assert sorted(set(a.sum(axis=0).tolist())) == [4, 6, 8, 9]
    stundensaetze = c / a.sum(axis=0)
    assert stundensaetze.min() >= 80 and stundensaetze.max() <= 140
    # Stundensatz je Beginn: alle Längen mit gleichem Beginn kosten je Stunde gleich viel
    a2, c2 = I.schichten(0, True, je_beginn=True)
    je = (c2 / a2.sum(axis=0)).reshape(24, 4)
    assert (je == je[:, :1]).all()


@pytest.mark.parametrize("v,tripel", [(9, 12), (15, 35), (27, 117), (45, 330)])
def test_steiner_jedes_punktepaar_genau_einmal(v, tripel):
    a, c = I.steiner(v)
    assert a.shape == (tripel, v) and (a.sum(axis=1) == 3).all() and (c == 1).all()
    gemeinsam = a.T.astype(int) @ a.astype(int)
    assert (gemeinsam[~np.eye(v, dtype=bool)] == 1).all()


def test_leiter_und_harmonisch_falle():
    a, c = I.leiter(3)
    assert a.shape == (14, 5) and a.sum(axis=0).tolist() == [7, 7, 2, 4, 8]
    assert (a[:, 0] + a[:, 1] == 1).all()          # R1 und R2 teilen alles auf
    a, c = I.harmonisch_falle(4)
    assert a.shape == (4, 5) and c.tolist() == [138600, 69300, 46200, 34650, 139986]
    assert a[:, 4].tolist() == [1, 1, 1, 1]
    for n in (1, 13):
        with pytest.raises(ValueError):
            I.harmonisch_falle(n)


def test_gleicher_seed_gleiche_matrix_und_andere_seeds_andere():
    for fam in list(I.FAMILIEN) + list(I.ZUSATZ):
        a, c = I.erzeuge(fam, 1)
        b, d = I.erzeuge(fam, 1)
        assert (a == b).all() and (c == d).all()
        if fam != "steiner":
            x, y = I.erzeuge(fam, 2)
            assert x.shape != a.shape or not (x == a).all() or not (y == c).all()


def test_instanzlisten_und_laufseed():
    assert I.test_instanzen("kreise_eins") == tuple(range(30)) and I.test_instanzen("steiner") == (0, 1, 2, 3)
    assert I.abstimm_instanzen("kreise_eins") == tuple(range(100, 110)) and I.abstimm_instanzen("steiner") == ()
    assert I.laufseed(0, 0) == 1_000_000 and I.laufseed(2, 7) == 3_000_007


# --- gierig ---------------------------------------------------------------------------------------------------------------------------------
def test_kandidaten_gleichstand_exakt():
    """2/4 und 1/2 sind gleich; 49/4 = 12,25 und 74/6 = 12,33 nicht; 1/3 und 2/6 sind gleich."""
    zaehl = np.array([4, 2, 0])
    assert K.kandidaten_mit_kleinstem_quotienten(zaehl, np.array([2, 1, 1])).tolist() == [0, 1]
    assert K.kandidaten_mit_kleinstem_quotienten(np.array([4, 6]), np.array([49, 74])).tolist() == [0]
    assert K.kandidaten_mit_kleinstem_quotienten(np.array([3, 6]), np.array([1, 2])).tolist() == [0, 1]
    assert K.kandidaten_mit_kleinstem_quotienten(np.array([3, 6]), np.array([1, 2]), erlaubt=np.array([False, True])).tolist() == [1]
    assert K.kandidaten_mit_kleinstem_quotienten(np.zeros(3, dtype=int), np.ones(3, dtype=int)).tolist() == []


def test_seltenheit_und_wahlregeln(mini):
    a, c = mini
    a_ganz = a.astype(np.int64)
    grad = a_ganz.sum(axis=1)                      # Elemente 0..3 liegen in 3, 2, 2, 1 Mengen
    assert grad.tolist() == [3, 2, 2, 1]
    kandidaten = np.array([0, 1, 2, 3])
    werte = K.seltenheit(a_ganz, kandidaten, np.ones(4, dtype=np.int64), grad)
    assert werte.tolist() == pytest.approx([1 / 3 + 1 / 2, 1 / 3 + 1 / 2, 1 / 3 + 1, 1 / 2 + 1 / 2])
    assert K.waehle(kandidaten, "index") == 0
    assert K.waehle(kandidaten, "selten", werte=werte) == 2           # {0,3} deckt das seltenste Element
    assert K.waehle(kandidaten, "selten", werte=np.array([1.0, 1.0, 0.5, 1.0])) == 0      # Gleichstand: kleinster Index
    assert K.waehle(kandidaten, "zufall", rng=SplitMix64(5)) == SplitMix64(5).below(4)
    with pytest.raises(ValueError):
        K.waehle(kandidaten, "unbekannt")
    with pytest.raises(ValueError):
        K.waehle(kandidaten, "zufall")


def test_zufall_zieht_nur_bei_gleichstand():
    class Zaehler:
        n = 0

        def below(self, k):
            self.n += 1
            return 0

    a = matrix(3, [(0, 1, 2), (0,), (1,)])
    z = Zaehler()
    K.gierig(a, np.ones(3, dtype=np.int64), "zufall", rng=z)
    assert z.n == 0


def test_gierig_schritt_aendert_nichts(mini):
    a, c = mini
    a_ganz = a.astype(np.int64)
    offen = np.ones(4, dtype=np.int64)
    zaehl = a_ganz.T @ offen
    s = K.gierig_schritt(a_ganz, c, offen, zaehl, a_ganz.sum(axis=1), "index")
    assert s == K.Schritt(0, (0, 1, 2, 3), (0, 1))
    assert offen.tolist() == [1, 1, 1, 1] and zaehl.tolist() == [2, 2, 2, 2]


def test_handbeispiel_vier_mengen(mini):
    """Kleinster Index: {0,1}, {0,2}, {0,3}, nichts überflüssig. Preise 1/2, 1/2, 1, 1."""
    a, c = mini
    lauf = K.gierig(a, c)
    assert lauf.wahl == [0, 1, 2] and lauf.preise.tolist() == [0.5, 0.5, 1.0, 1.0] and lauf.gleichstaende == 2
    assert K.ausduennen(a, c, lauf.wahl) == [0, 1, 2]
    assert K.ausduennen(a, c, [0, 2, 3]) == [2, 3]
    assert ev.alle_gleichstandsfolgen(a, c) == {2: Fraction(3, 4), 3: Fraction(1, 4)}
    assert 1 - (1 - Fraction(3, 4)) ** 5 == Fraction(1023, 1024)
    assert K.gierig(a, c, "selten").wahl == [2, 3]
    assert X.exakt(a, c).wert == 2


def test_erlaubt_und_offen(mini):
    a, c = mini
    lauf = K.gierig(a, c, erlaubt=np.array([False, False, True, True]))
    assert sorted(lauf.wahl) == [2, 3]
    teil = K.gierig(a, c, offen=np.array([False, False, True, False]))
    assert teil.wahl == [1] and teil.preise.tolist() == [0.0, 0.0, 1.0, 0.0]
    with pytest.raises(ValueError):
        K.gierig(a, c, erlaubt=np.array([True, False, False, False]))


def test_ueberfluessig_und_ausduennen_reihenfolge():
    """Teuerste zuerst, dann nach `zweit`, dann nach dem Index."""
    a = matrix(2, [(0,), (1,), (0, 1)])
    c = np.array([2, 2, 3], dtype=np.int64)
    zahl = a.astype(np.int64).sum(axis=1)
    assert K.ueberfluessig(a, zahl, 0) and K.ueberfluessig(a, zahl, 2)
    assert K.ausduennen(a, c, [0, 1, 2]) == [0, 1]                        # die teuerste (2) fällt zuerst
    gleich = np.array([1, 1, 2], dtype=np.int64)
    a2 = matrix(2, [(0,), (0,), (1,)])
    assert K.ausduennen(a2, gleich, [0, 1, 2]) == [1, 2]                  # bei gleichen Kosten zuerst Index 0
    assert K.ausduennen(a2, gleich, [0, 1, 2], zweit=np.array([0.9, 0.1, 0.0])) == [0, 2]   # zuerst der kleinste zweite Schlüssel (Menge 1)


def test_pruefe_auswahl_und_kosten(mini):
    a, c = mini
    assert K.pruefe_auswahl(a, [2, 3]) and not K.pruefe_auswahl(a, [0, 1]) and not K.pruefe_auswahl(a, [2, 2, 3])
    assert not K.pruefe_auswahl(a, [2, 3, 4]) and K.kosten(np.array([4, 5, 6]), [0, 2]) == 10


def test_leiter_spur_und_preise():
    a, c = I.leiter(3)
    lauf = K.gierig(a, c)
    assert lauf.wahl == [4, 3, 2] and lauf.gleichstaende == 0 and K.ausduennen(a, c, lauf.wahl) == [2, 3, 4]
    assert sorted(set(lauf.preise.tolist())) == [1 / 8, 1 / 4, 1 / 2]
    assert S.alpha(a, c, lauf.preise) == pytest.approx(1.5)
    assert S.ueberzahlung(a, c, lauf.preise)[0] == pytest.approx(1.5)
    assert len(lauf.wahl) / S.alpha(a, c, lauf.preise) == pytest.approx(2.0)


# --- Schranken ------------------------------------------------------------------------------------------------------------------------------
def test_ueberzahlte_menge_verdirbt_alle_preise():
    """Leiter k = 3 plus drei Elemente mit eigener Menge: gierig 6, Optimum 5; durch alpha 4, einzeln 5, Anteil 34/7."""
    a, c = ev.ueberzahlt_beispiel()
    lauf = K.gierig(a, c)
    assert len(lauf.wahl) == 6 and X.exakt(a, c).wert == 5
    assert S.alpha(a, c, lauf.preise) == pytest.approx(1.5)
    arten = ev.preise_je_art(a, c, lauf.preise)
    assert arten["alpha"].sum() == pytest.approx(4.0)
    assert arten["einzeln"].sum() == pytest.approx(5.0)
    assert arten["einzeln_auf"].sum() == pytest.approx(5.0)
    assert arten["anteil"].sum() == pytest.approx(34 / 7)
    assert S.aufgerundet(34 / 7) == 5
    werte = ev.schranken(a, c, lauf)
    assert werte["garantie_h"] == pytest.approx(6 / S.harmonisch(8))
    for y in arten.values():
        assert S.pruefe_dual(a, c, y)


def test_pruefe_dual_zulaessig_und_verletzt(mini):
    a, c = mini
    assert S.pruefe_dual(a, c, np.array([0.5, 0.5, 0.5, 0.5]))
    assert not S.pruefe_dual(a, c, np.array([0.6, 0.5, 0.0, 0.0]))        # Menge {0,1} billiger als ihre Preise
    assert not S.pruefe_dual(a, c, np.array([-0.1, 0.0, 0.0, 0.0]))


def test_auffuellen_von_null_und_anteil():
    """Element für Element anheben: in {0,1} mit Kosten 3 und {1} mit Kosten 1 und {0} mit Kosten 5 bekommt Element 0 zuerst 3, Element 1 dann 0."""
    a = matrix(2, [(0, 1), (1,), (0,)])
    c = np.array([3, 1, 5], dtype=np.int64)
    assert S.auffuellen(a, c).tolist() == [3.0, 0.0]
    assert S.anteil(a, c).tolist() == [1.5, 1.0]
    assert S.auffuellen(a, c, S.anteil(a, c)).tolist() == [2.0, 1.0]
    assert S.harmonisch(4) == pytest.approx(25 / 12)


def test_aufgerundet_mit_toleranz():
    assert S.aufgerundet(2.0) == 2 and S.aufgerundet(2.0000000001) == 2 and S.aufgerundet(2.001) == 3 and S.aufgerundet(4 + 1e-12) == 4


@pytest.mark.parametrize("n", range(2, 13))
def test_harmonisch_falle_gierig_zahlt_h_n(n):
    a, c = I.harmonisch_falle(n)
    lauf = K.gierig(a, c)
    assert K.kosten(c, lauf.wahl) == sum(I.HARMONISCH_L // k for k in range(1, n + 1))
    assert Fraction(K.kosten(c, lauf.wahl), I.HARMONISCH_L) == sum(Fraction(1, k) for k in range(1, n + 1))
    assert lauf.gleichstaende == 0 and K.ausduennen(a, c, lauf.wahl) == sorted(lauf.wahl)
    opt = X.exakt(a, c)
    assert opt.bewiesen and opt.wert == 101 * I.HARMONISCH_L // 100
    assert K.kosten(c, lauf.wahl) / S.alpha(a, c, lauf.preise) == pytest.approx(opt.wert, rel=1e-12)


@pytest.mark.parametrize("k", range(2, 8))
def test_leiter_k_mengen_statt_zwei(k):
    a, c = I.leiter(k)
    lauf = K.gierig(a, c)
    assert a.shape[0] == 2 ** (k + 1) - 2
    assert lauf.wahl == [2 + i for i in range(k - 1, -1, -1)] and lauf.gleichstaende == 0
    assert S.alpha(a, c, lauf.preise) == pytest.approx(max(1.0, k / 2))
    assert X.exakt(a, c).wert == 2 and K.pruefe_auswahl(a, [0, 1])
    assert k / S.alpha(a, c, lauf.preise) == pytest.approx(2.0)


# --- exakt ----------------------------------------------------------------------------------------------------------------------------------
def test_exakt_meldet_beweis_und_waehlt_zulaessig(mini):
    a, c = mini
    e = X.exakt(a, c)
    assert e.status == 0 and e.bewiesen and e.wert == 2 and K.pruefe_auswahl(a, e.wahl)


def test_exakt_ohne_loesung_ist_nicht_unloesbar(monkeypatch):
    """Ein Limit ohne Lösung meldet nur: keine Lösung geliefert, nichts bewiesen."""
    from scipy import optimize

    class Ersatz:
        status, x, fun, mip_dual_bound, mip_node_count = 1, None, None, None, None

    monkeypatch.setattr(optimize, "milp", lambda *args, **kwargs: Ersatz())
    e = X.exakt(np.eye(2, dtype=np.int8), np.ones(2, dtype=np.int64))
    assert e.status == 1 and not e.bewiesen and e.wahl is None and e.wert is None


def test_exakt_mit_loesung_aber_limit_ist_nicht_bewiesen(monkeypatch):
    from scipy import optimize

    class Ersatz:
        status, x, fun, mip_dual_bound, mip_node_count = 1, np.ones(2), 2.0, 1.0, 5

    monkeypatch.setattr(optimize, "milp", lambda *args, **kwargs: Ersatz())
    e = X.exakt(np.eye(2, dtype=np.int8), np.ones(2, dtype=np.int64))
    assert e.wert == 2 and not e.bewiesen


def test_exakt_verwirft_unzulaessige_loesung(monkeypatch):
    from scipy import optimize

    class Ersatz:
        status, x, fun, mip_dual_bound, mip_node_count = 0, np.array([1.0, 0.0]), 1.0, 1.0, 0

    monkeypatch.setattr(optimize, "milp", lambda *args, **kwargs: Ersatz())
    e = X.exakt(np.eye(2, dtype=np.int8), np.ones(2, dtype=np.int64))
    assert e.wahl is None and not e.bewiesen


def test_exakt_setzt_relative_luecke_null(monkeypatch):
    from scipy import optimize

    gesehen = {}
    echt = optimize.milp

    def spion(*args, **kwargs):
        gesehen.update(kwargs["options"])
        return echt(*args, **kwargs)

    monkeypatch.setattr(optimize, "milp", spion)
    X.exakt(np.eye(2, dtype=np.int8), np.ones(2, dtype=np.int64))
    assert gesehen == {"mip_rel_gap": 0.0}
