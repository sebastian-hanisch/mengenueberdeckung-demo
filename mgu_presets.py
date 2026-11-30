"""Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste) und Zufalls-Seed-Button (Standardmuster des Portfolios)."""

import random
from dataclasses import dataclass
from typing import Callable

import streamlit as st

import mgu_constants as C


@dataclass(frozen=True)
class SettingSpec:
    url_param: str
    caster: Callable
    default: object
    lo: float | None = None
    hi: float | None = None


def _wahl(optionen):
    def cast(wert):
        wert = str(wert)
        if wert not in optionen:
            raise ValueError(wert)
        return wert
    return cast


def _wahl_zahl(optionen):
    def cast(wert):
        wert = int(wert)
        if wert not in optionen:
            raise ValueError(wert)
        return wert
    return cast


def _schalter(wert):
    if str(wert) not in ("0", "1"):
        raise ValueError(wert)
    return str(wert) == "1"


def _ganz(lo, hi, standard, url):
    return SettingSpec(url, int, standard, lo, hi)


SETTING_SPECS = {
    "beispiel_select": SettingSpec("beispiel", _wahl(C.BEISPIELE), "bild"),
    "kunden_slider": _ganz(C.KUNDEN_MIN, C.KUNDEN_MAX, C.KUNDEN_DEFAULT, "kunden"),
    "standorte_slider": _ganz(C.STANDORTE_MIN, C.STANDORTE_MAX, C.STANDORTE_DEFAULT, "standorte"),
    "radius_slider": _ganz(int(round(C.RADIUS_MIN * 100)), int(round(C.RADIUS_MAX * 100)), int(round(C.RADIUS_DEFAULT * 100)), "radius"),
    "seed_input": _ganz(0, C.SEED_MAX, C.SEED_DEFAULT, "seed"),
    "e1_familie": SettingSpec("e1f", _wahl(C.FAMILIEN), C.E1_FAMILIE),
    "e1_inst": _ganz(C.INSTANZ_MIN, C.INSTANZ_MAX, 0, "e1i"),
    "e1_v": SettingSpec("e1v", _wahl_zahl(C.STEINER_V), C.STEINER_V[0]),
    "e1_aus": SettingSpec("e1a", _schalter, True),
    "e2_familie": SettingSpec("e2f", _wahl(C.FAMILIEN + C.ZUSATZ), C.E2_FAMILIE),
    "e2_inst": _ganz(C.INSTANZ_MIN, C.INSTANZ_MAX, 0, "e2i"),
    "e2_v": SettingSpec("e2v", _wahl_zahl(C.STEINER_V), C.STEINER_V[0]),
    "e2_regel": SettingSpec("e2r", _wahl(C.REGELN), "index"),
    "e2_laeufe": _ganz(C.LAEUFE_MIN, C.LAEUFE_MAX, C.LAEUFE_DEFAULT, "e2k"),
    "e2_seed": _ganz(0, C.TIESEED_MAX, 0, "e2s"),
    "e3_familie": SettingSpec("e3f", _wahl(C.FAMILIEN), C.E3_FAMILIE),
    "e3_inst": _ganz(C.INSTANZ_MIN, C.INSTANZ_MAX, 0, "e3i"),
    "e3_v": SettingSpec("e3v", _wahl_zahl(C.STEINER_V), C.STEINER_V[0]),
    "e3_preise": SettingSpec("e3p", _wahl(C.PREISARTEN), "alpha"),
    "e4_falle": SettingSpec("e4f", _wahl(C.FALLEN), "leiter"),
    "e4_k": _ganz(C.LEITER_MIN, C.LEITER_MAX, C.LEITER_DEFAULT, "e4k"),
    "e4_n": _ganz(C.HN_MIN, C.HN_MAX, C.HN_DEFAULT, "e4n"),
}
# Preset-Schlüssel -> Zustandsschlüssel; was ein Preset nicht nennt, setzt es auf den Standard
PRESET_KEYS = {
    "beispiel": "beispiel_select", "e2_familie": "e2_familie", "e2_inst": "e2_inst", "e2_regel": "e2_regel", "e2_laeufe": "e2_laeufe",
    "e2_seed": "e2_seed", "e3_familie": "e3_familie", "e3_inst": "e3_inst", "e3_preise": "e3_preise", "e4_falle": "e4_falle", "e4_k": "e4_k",
}
# Ausblendbare Regler: Streamlit löscht ihren Zustand, sobald sie nicht gezeichnet werden; der zuletzt gewählte Wert bleibt hier erhalten
KEPT = {
    key: f"_kept_{key}"
    for key in ("kunden_slider", "standorte_slider", "radius_slider", "seed_input", "e1_inst", "e1_v", "e2_inst", "e2_v", "e2_laeufe", "e2_seed",
                "e3_inst", "e3_v", "e4_k", "e4_n")
}


def init_session_state_defaults():
    for state_key, spec in SETTING_SPECS.items():
        if state_key not in KEPT and state_key not in st.session_state:       # ausblendbare Regler: siehe seed_widget
            st.session_state[state_key] = spec.default


def wert(state_key):
    """Aktueller Wert eines Reglers, auch wenn er gerade ausgeblendet ist."""
    spec = SETTING_SPECS[state_key]
    if state_key in KEPT:
        return st.session_state.get(state_key, st.session_state.get(KEPT[state_key], spec.default))
    return st.session_state.get(state_key, spec.default)


def seed_widget(state_key):
    """Vor dem Zeichnen eines ausblendbaren Reglers: fehlt sein Zustand, kommt der zuletzt gewählte (oder der Standard-)Wert hinein."""
    if state_key not in st.session_state:
        st.session_state[state_key] = st.session_state.get(KEPT[state_key], SETTING_SPECS[state_key].default)


def merke(state_key, value):
    st.session_state[KEPT[state_key]] = value


def stash_kept_widget_state():
    """Permalink und Preset legen den Wert eines ausblendbaren Reglers nur in KEPT ab (der Regler holt ihn sich mit `seed_widget`)."""
    for state_key, kept in KEPT.items():
        if state_key in st.session_state:
            st.session_state[kept] = st.session_state.pop(state_key)


def bounds(state_key):
    spec = SETTING_SPECS[state_key]
    return spec.lo, spec.hi


def load_permalink_settings():
    """Einmal je Sitzung: Werte aus der Adresszeile übernehmen, auf die Reglergrenzen begrenzt."""
    if "permalink_loaded" in st.session_state:
        return
    qp = st.query_params
    for state_key, spec in SETTING_SPECS.items():
        if spec.url_param in qp:
            try:
                value = spec.caster(qp[spec.url_param])
            except (ValueError, TypeError):
                continue
            if spec.lo is not None:
                value = max(spec.lo, value)
            if spec.hi is not None:
                value = min(spec.hi, value)
            st.session_state[state_key] = value
    stash_kept_widget_state()
    st.session_state["permalink_loaded"] = True


def sync_query_params():
    """Die Adresszeile spiegelt die Konfiguration."""
    try:
        for state_key, spec in SETTING_SPECS.items():
            value = wert(state_key)
            st.query_params[spec.url_param] = ("1" if value else "0") if isinstance(value, bool) else str(value)
    except Exception:
        pass


def preset_werte(name):
    """Alle Reglerwerte eines Presets (Standard, wo es nichts nennt)."""
    preset_key_of = {state_key: key for key, state_key in PRESET_KEYS.items()}
    preset = C.PRESETS[name]
    return {state_key: preset.get(preset_key_of.get(state_key), spec.default) for state_key, spec in SETTING_SPECS.items()}


def apply_preset(name):
    for state_key, value in preset_werte(name).items():
        st.session_state[state_key] = value
        if state_key in KEPT:
            st.session_state[KEPT[state_key]] = value
    stash_kept_widget_state()


def aktives_preset():
    """Name des Presets, dessen Werte genau den aktuellen Einstellungen entsprechen, sonst None (jeder Regler aus SETTING_SPECS zählt)."""
    for name in C.PRESETS:
        if all(wert(state_key) == soll for state_key, soll in preset_werte(name).items()):
            return name
    return None


def sidebar_presets():
    """Schnellstart oben in der Seitenleiste; das aktive Preset ist hervorgehoben (`type="primary"`)."""
    st.header("🎯 Schnellstart")
    st.caption("Ein Beispielszenario laden:")
    aktiv = aktives_preset()
    for name in C.PRESETS:
        st.button(name, width="stretch", on_click=apply_preset, args=(name,), help=C.PRESET_HELP.get(name, ""), key=f"preset_{name}",
                  type="primary" if aktiv == name else "secondary")


def randomize_seed():
    neu = random.randint(0, C.SEED_MAX)
    st.session_state["seed_input"] = neu
    st.session_state[KEPT["seed_input"]] = neu
