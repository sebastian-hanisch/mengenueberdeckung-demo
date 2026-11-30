"""Verdikte an von Hand gesetzten Werten: jeder Zweig, jede genannte Zahl und jede Schwelle."""

import pytest

import mgu_constants as C
import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S

W = {"garantie_h": 3.2, "preis_alpha": 4.0, "einzeln": 5.0, "einzeln_auf": 5.0, "anteil": 4.857}


def test_kernfrage_bewiesen_wenn_aufgerundete_schranke_die_loesung_erreicht():
    art, text = ev.verdict_kernfrage(5, 5, True, W)
    assert art == "success" and "einzeln geteilt" in text and "aufgerundet 5" in text
    art, text = ev.verdict_kernfrage(5, 5, True, dict(W, einzeln=4.2, einzeln_auf=4.2, anteil=4.0000001))
    assert art == "success" and "aufgerundet 5" in text                     # 4,2 wird auf 5 aufgerundet


def test_kernfrage_optimal_ohne_beweis():
    art, text = ev.verdict_kernfrage(6, 6, True, W)
    assert art == "info" and "trifft hier das Optimum (6)" in text and "mindestens 5" in text and "exakten Löser" in text


def test_kernfrage_luecke():
    art, text = ev.verdict_kernfrage(6, 5, True, W)
    assert art == "warning" and "20,0 %" in text and "(6 statt 5)" in text and "mindestens 5" in text and "einzeln geteilt" in text


def test_kernfrage_ohne_bewiesenes_optimum():
    art, text = ev.verdict_kernfrage(6, 6, False, W)
    assert art == "warning" and "nicht bewiesen" in text and "trifft" not in text and "stärkste der fünf geprüften Schranken" in text


@pytest.mark.parametrize("loesung,optimum,bewiesen", [(6, 6, True), (6, 5, True), (6, 6, False)])
def test_kernfrage_ohne_beweis_spricht_nur_ueber_die_geprueften_schranken(loesung, optimum, bewiesen):
    """In allen Zweigen ohne Beweis: nur die fünf geprüften Schranken, und nichts über "die Preise" allgemein. Die stärkste kann der Anteil sein,
    der nicht aus den Preisen des Laufs stammt."""
    text = ev.verdict_kernfrage(loesung, optimum, bewiesen, dict(W, einzeln=4.2, einzeln_auf=4.2, anteil=4.9))[1]
    assert "Die stärkste der fünf geprüften Schranken („Anteil ohne Lauf“) beweist" in text and "andere Reparaturen oder das LP können mehr beweisen" in text
    assert "seinen Preisen" not in text and "die Preise beweisen" not in text and "Die Preis-Schranken" not in text


def test_kernfrage_gegenbeispiel_andere_reparatur_derselben_preise_beweist_mehr():
    """Kunden 27, Standorte 30, Radius 27 %, Zufalls-Seed 919: gierig 7, Optimum 6, die fünf Schranken beweisen höchstens 5. Dieselben gierigen
    Preise, einzeln geteilt und in umgekehrter Elementfolge aufgefüllt, sind zulässig und beweisen 6. Das Verdikt darf also nicht sagen, aus den
    Preisen lasse sich nur 5 beweisen."""
    a, c, *_ = I.kreise_mit_orten(919, 27, 30, 2700, True)
    lauf = K.gierig(a, c)
    optimum = X.exakt(a, c)
    werte = ev.schranken(a, c, lauf)
    assert K.kosten(c, K.ausduennen(a, c, lauf.wahl)) == 7 and optimum.bewiesen and optimum.wert == 6
    assert max(S.aufgerundet(werte[s]) for s in C.SCHRANKEN) == 5
    umgekehrt = S.auffuellen(a[::-1], c, S.preise_einzeln(a, c, lauf.preise)[::-1])[::-1]
    assert S.pruefe_dual(a, c, umgekehrt) and (umgekehrt >= 0).all()
    assert umgekehrt.sum() == pytest.approx(5.0197, abs=1e-3) and S.aufgerundet(umgekehrt.sum()) == 6
    art, text = ev.verdict_kernfrage(7, 6, True, werte)
    assert art == "warning" and "(7 statt 6)" in text
    assert "Die stärkste der fünf geprüften Schranken („einzeln + aufgefüllt“) beweist nur „mindestens 5“; andere Reparaturen oder das LP können mehr beweisen." in text
    assert "seinen Preisen" not in text and "lässt sich nur" not in text


def test_staerkste_schranke_bei_gleichstand_die_erste():
    assert ev.staerkste_schranke(W) == ("einzeln", 5.0)
    assert ev.beweisende_schranken(W, 5) == ["einzeln", "einzeln_auf", "anteil"]
    assert ev.beweisende_schranken(W, 6) == []


def test_e1_luecke_nennt_zahlen_und_ausduenn_zustand():
    art, text = ev.verdict_e1(34, 30, 12.82, 3.6, W, True)
    assert art == "info" and "13,3 %" in text and "ausgedünnt" in text and "12,8 %" in text and "3,60-Fache" in text
    assert "ohne Ausdünnen" in ev.verdict_e1(34, 30, 16.14, 3.6, W, False)[1]


def test_e1_ohne_luecke_beweist_eine_schranke():
    art, text = ev.verdict_e1(5, 5, 1.4, 2.8, W, True)
    assert art == "success" and "beweist es auch" in text and "einzeln geteilt" in text


def test_e1_ohne_luecke_ohne_beweis():
    art, text = ev.verdict_e1(6, 6, 1.4, 2.8, W, True)
    assert art == "info" and "anders bewiesen" in text and "reichen dafür nicht" in text
    assert "gierig selbst kann es nicht" not in text


def test_e2_zufall_gewinn_aus_k_versuchen():
    art, text = ev.verdict_e2_zufall([22, 21, 20, 22, 21], 18)
    assert art == "success" and "Median bei 16,7 %" in text and "beste von 5 Läufen bei 11,1 %" in text and "5 Versuchen mit Auswahl" in text


def test_e2_zufall_ohne_effekt():
    art, text = ev.verdict_e2_zufall([7, 7, 7], 5)
    assert art == "info" and text.startswith("Alle 3 Läufe liefern denselben Wert") and "ändert der Gleichstand hier nichts" in text


def test_e2_zufall_median_ist_bester():
    art, text = ev.verdict_e2_zufall([19, 19, 19, 20], 18)
    assert art == "info" and "bringt die Auswahl gegenüber dem Median nichts" in text and "Gewinn" not in text


def test_e2_zufall_ein_lauf():
    art, text = ev.verdict_e2_zufall([20], 18)
    assert art == "info" and "Mit einem Lauf gibt es nichts auszuwählen" in text and "11,1 %" in text


@pytest.mark.parametrize("selten,index,wort,art", [(10, 12, "besser", "success"), (12, 10, "schlechter", "info"), (11, 11, "gleich gut", "info")])
def test_e2_je_ein_lauf(selten, index, wort, art):
    got_art, text = ev.verdict_e2_je_ein_lauf(selten, index, 10)
    assert got_art == art and wort in text and f"{selten} gegen {index}" in text and "Seltenheit" not in text
    mit_grad = ev.verdict_e2_je_ein_lauf(selten, index, 10, 27)[1]
    assert mit_grad.startswith(text) and "Jedes Element liegt in 27 Mengen" in mit_grad and "meisten neuen Elementen, dann den kleinsten Index" in mit_grad


def test_e3_alpha_eins_beweist_optimal():
    art, text = ev.verdict_e3("alpha", 1.0 + 1e-10, 7.0, 7, 7)
    assert art == "success" and text == "Keine Menge ist überzahlt: Die Preise sind schon zulässig, die Lösung ist damit bewiesen optimal."
    assert "Keine Menge ist überzahlt" not in ev.verdict_e3("alpha", 1.0 + 1e-6, 6.9999, 7, 7)[1]
    assert "Keine Menge ist überzahlt" not in ev.verdict_e3("anteil", 1.0, 3.0, 7, 7)[1]     # die Anteilsschranke braucht keinen Lauf


def test_e3_faktoren_sind_obergrenze():
    art, text = ev.verdict_e3("alpha", 2.0, 15.0, 34, 30)
    assert art == "info" and "höchstens das 2,27-Fache" in text and "Tatsächlich ist es das 1,13-Fache" in text
    assert "Der bewiesene Faktor ist eine Obergrenze, kein Abstand." in text


def test_e3_schranke_beweist_die_loesung():
    art, text = ev.verdict_e3("einzeln", 1.5, 4.857142857, 5, 5)
    assert art == "success" and "aufgerundet 5" in text and "4,86" in text


@pytest.mark.parametrize("anteil,preise,wort", [(5.0, 4.0, "besser als"), (4.0, 5.0, "schlechter als"), (4.0, 4.0 + 1e-12, "gleich gut wie")])
def test_e3_anteil_zeile(anteil, preise, wort):
    art, text = ev.verdict_e3_anteil(anteil, preise)
    assert art == "info" and wort in text and "Preise durch α" in text


def test_e4_leiter_und_harmonisch():
    for k in range(C.LEITER_MIN, C.LEITER_MAX + 1):
        art, text = ev.verdict_e4("leiter", k, ev.fallen_werte("leiter", k))
        if k == 2:
            assert (art, text) == ("info", "Hier ist gierig noch optimal.")
        else:
            assert art == "warning" and f"{k} Mengen statt 2" in text and f"= {2 ** (k + 1) - 2} Elementen" in text
            assert "trifft hier genau das Optimum" in text and "k/α = 2" in text
    art, text = ev.verdict_e4("harmonisch", 4, ev.fallen_werte("harmonisch", 4))
    assert art == "warning" and "H(4) = 2,0833" in text and "Optimum ist 1,01" in text and "Die Schranke Kosten/α = 1,01" in text


def test_e4_ohne_genaues_zertifikat_wird_es_nicht_behauptet():
    werte = dict(ev.fallen_werte("leiter", 3), zertifikat=1.5)
    assert "trifft hier genau das Optimum" not in ev.verdict_e4("leiter", 3, werte)[1]
    werte = dict(ev.fallen_werte("harmonisch", 4), zertifikat=0.9)
    assert "genau das Optimum" not in ev.verdict_e4("harmonisch", 4, werte)[1]
    assert ev.verdict_e4("harmonisch", 4, dict(ev.fallen_werte("harmonisch", 4), gierig=1.0))[1] == "Hier ist gierig noch optimal."


def test_zahlen_mit_komma_und_tausenderpunkt():
    assert ev.zahl(3.14159, 2) == "3,14" and ev.ganz(138600) == "138.600" and ev.schranke_text(4.0) == "4" and ev.schranke_text(4.857) == "4,86"
