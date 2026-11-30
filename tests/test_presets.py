"""Presets: Vollständigkeit, gültige Werte, Instanzen nach der Median-Regel und je Preset die erwartete Verdikt-Zeile in der App."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mgu_constants as C
import mgu_evaluation as ev
import mgu_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def test_jedes_preset_hat_hilfe_und_bekannte_schluessel():
    assert tuple(C.PRESETS) == C.PRESET_NAMEN and set(C.PRESET_HELP) == set(C.PRESETS) and 5 <= len(C.PRESETS) <= 6
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert C.PRESET_HELP[name]
    assert set(C.PRESET_ZIEL) <= set(C.PRESETS)


def test_presetwerte_innerhalb_der_reglergrenzen():
    for name in C.PRESETS:
        for key, wert in P.preset_werte(name).items():
            spec = P.SETTING_SPECS[key]
            assert spec.caster("1" if wert is True else "0" if wert is False else str(wert)) == wert, (name, key)
            if spec.lo is not None:
                assert spec.lo <= wert <= spec.hi, (name, key, wert)


def test_standard_preset_ist_die_standardeinstellung():
    assert P.preset_werte(C.PRESET_NAMEN[0]) == {k: s.default for k, s in P.SETTING_SPECS.items()}


def test_alle_presets_sind_verschieden():
    werte = [tuple(sorted(P.preset_werte(n).items())) for n in C.PRESETS]
    assert len(set(werte)) == len(werte)


@pytest.mark.parametrize("familie", list(C.PRESET_INSTANZ))
def test_preset_instanzen_folgen_der_median_regel(tabellen, familie):
    assert C.PRESET_INSTANZ[familie] == ev.median_instanz(tabellen["instanzen"][familie])


def test_median_regel_bei_gleichstand_die_kleinste_nummer():
    rows = [{"i": i, "aus": a, "opt": 10} for i, a in enumerate([15, 12, 11, 12, 13])]
    assert ev.median_instanz(rows) == 1                    # Median 12 -> die erste Instanz mit Lücke 20 %


def _verdikte(at):
    return [e.value for art in ("success", "info", "warning", "error") for e in getattr(at, art)]


def _mit_preset(name):
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert not at.exception, [str(e) for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    return at


ERWARTET = {
    "Gierig Schritt für Schritt": ["Gierig trifft hier das Optimum (8)", "beweist aber nur „mindestens 7“"],
    "Vier Mengen, ein Gleichstand": ["Gierig liegt 50,0 % über dem Optimum (3 statt 2)"],
    "Die Leiter: 3 statt 2": ["3 Mengen statt 2: Faktor 1,5, bei nur 2^(3+1) − 2 = 14 Elementen", "k/α = 2 trifft hier genau das Optimum"],
    "Neustarts auf Einheitskosten": ["bringt die Auswahl gegenüber dem Median nichts"],
    "Die versteckte Regel der Liste": ["„seltene zuerst“ ist schlechter als der kleinste Index, 2.968 gegen 2.624", "Jedes Element liegt in 27 Mengen"],
    "Zertifikat über 2, Lösung nahe 1,1": ["höchstens das 2,27-Fache", "Tatsächlich ist es das 1,13-Fache", "Anteilsschranke ohne jeden Lauf ist hier besser als"],
}


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_je_preset_die_erwartete_verdikt_zeile(name):
    texte = " | ".join(_verdikte(_mit_preset(name)))
    for stueck in ERWARTET[name]:
        assert stueck in texte, (name, stueck, texte)


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_preset_mit_ziel_zeigt_den_sprung_hinweis(name):
    at = _mit_preset(name)
    hinweise = [e.value for e in at.info if "Dieses Beispiel stellt" in e.value]
    assert bool(hinweise) == (name in C.PRESET_ZIEL)
    if hinweise:
        assert f"(#{C.PRESET_ZIEL[name][0]})" in hinweise[0]
