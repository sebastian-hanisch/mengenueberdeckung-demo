"""Layout: fester Kopf, Schnellstart oben in der Seitenleiste, aktives Preset hervorgehoben, ausblendbare Regler.

Die Hervorhebung ist zustandslos (`aktives_preset` vergleicht jeden Regler aus SETTING_SPECS mit dem Preset). Der Test stellt sicher, dass wirklich jeder
Regler der App (Seitenleiste und Experimente) dort steht: sonst bliebe ein Preset trotz Änderung markiert. Ausnahme ist nur der Anzeigeregler "Schritt"."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import mgu_constants as C
import mgu_presets as P

APP = str(Path(__file__).resolve().parent.parent / "app.py")
REGLER_ARTEN = ("slider", "number_input", "select_slider", "selectbox", "radio", "toggle", "checkbox", "text_input")
ANZEIGEREGLER = {"schritt"}
# Regler, die erst in einer bestimmten Betriebsart erscheinen: Schlüssel -> Einstellungen davor
VORAUSSETZUNG = {
    "e1_v": {"e1_familie": "steiner"}, "e2_v": {"e2_familie": "steiner"}, "e3_v": {"e3_familie": "steiner"},
    "e2_laeufe": {"e2_regel": "zufall"}, "e2_seed": {"e2_regel": "zufall"}, "e4_n": {"e4_falle": "harmonisch"},
}
ANDERER_WERT = {
    "beispiel_select": "ueberzahlt", "e1_familie": "zufall_eins", "e1_v": 27, "e1_aus": False, "e2_familie": "zufall_eins", "e2_v": 27,
    "e2_regel": "zufall", "e3_familie": "zufall_eins", "e3_v": 27, "e3_preise": "anteil", "e4_falle": "harmonisch",
}


def _app(einstellungen=None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=300)
    at.run()
    assert not at.exception, [str(e) for e in at.exception]
    for key, wert in (einstellungen or {}).items():
        _regler(at, key).set_value(wert).run()
        assert not at.exception, [str(e) for e in at.exception]
    return at


def _typen(at) -> dict:
    return {b.label: b.proto.type for b in at.sidebar.button if b.label in C.PRESETS}


def _regler(at, key):
    for art in REGLER_ARTEN:
        try:
            return getattr(at, art)(key=key)
        except KeyError:
            continue
    raise AssertionError(f"Regler {key} wird nicht gezeichnet")


def test_presets_stehen_in_der_seitenleiste_und_nicht_im_hauptbereich():
    at = _app()
    assert [b.label for b in at.sidebar.button][: len(C.PRESETS)] == list(C.PRESETS)
    assert not [b for b in at.main.button if b.label in C.PRESETS]


def test_titel_steht_im_festen_kopf():
    at = _app()
    assert "st-key-kopf" in " ".join(h.proto.body for h in at.get("html"))
    assert at.title[0].value


def test_beim_start_ist_genau_das_standard_preset_hervorgehoben():
    assert [name for name, typ in _typen(_app()).items() if typ == "primary"] == [C.PRESET_NAMEN[0]]


@pytest.mark.parametrize("name", list(C.PRESETS))
def test_angeklicktes_preset_ist_hervorgehoben_und_bleibt_es(name):
    at = _app()
    at.sidebar.button(key=f"preset_{name}").click().run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]
    at.run()
    assert [n for n, typ in _typen(at).items() if typ == "primary"] == [name]


def _alle_regler_schluessel(at) -> set:
    return {w.key for art in REGLER_ARTEN for w in getattr(at, art) if w.key}


def test_jeder_regler_der_app_steht_in_setting_specs():
    schluessel = _alle_regler_schluessel(_app())
    for einstellungen in VORAUSSETZUNG.values():
        schluessel |= _alle_regler_schluessel(_app(einstellungen))
    schluessel |= _alle_regler_schluessel(_app({"beispiel_select": "vier"}))
    assert not schluessel - set(P.SETTING_SPECS) - ANZEIGEREGLER
    assert set(P.SETTING_SPECS) <= schluessel, "ein Eintrag in SETTING_SPECS hat keinen Regler"


@pytest.mark.parametrize("state_key", list(P.SETTING_SPECS))
def test_jede_aenderung_eines_reglers_hebt_die_hervorhebung_auf(state_key):
    at = _app(VORAUSSETZUNG.get(state_key))
    regler = _regler(at, state_key)
    spec = P.SETTING_SPECS[state_key]
    neu = ANDERER_WERT.get(state_key)
    if neu is None:
        neu = spec.hi if regler.value != spec.hi else spec.lo
    regler.set_value(neu).run()
    assert not at.exception
    assert "primary" not in _typen(at).values()
    at.sidebar.button(key=f"preset_{C.PRESET_NAMEN[0]}").click().run()
    assert _typen(at)[C.PRESET_NAMEN[0]] == "primary"


def test_ausgeblendete_regler_behalten_ihren_wert():
    """Kunden verstellen, auf ein festes Beispiel wechseln (Regler verschwinden), zurück: der Wert ist noch da."""
    at = _app({"kunden_slider": 55, "radius_slider": 30})
    _regler(at, "beispiel_select").set_value("vier").run()
    with pytest.raises(KeyError):
        at.slider(key="kunden_slider")
    _regler(at, "beispiel_select").set_value("bild").run()
    assert not at.exception
    assert at.slider(key="kunden_slider").value == 55 and at.slider(key="radius_slider").value == 30


def test_eckfaelle_aller_regler_der_seitenleiste_gemeinsam():
    for kante in ("lo", "hi"):
        at = _app({k: getattr(P.SETTING_SPECS[k], kante) for k in ("kunden_slider", "standorte_slider", "radius_slider", "seed_input")})
        assert not at.error
