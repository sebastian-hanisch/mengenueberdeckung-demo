"""Gierig wählen: Mengenüberdeckung - interaktive Konzept-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Gierig wählt wiederholt die Menge mit den kleinsten Kosten je neu gedecktem Element. Die Demo trennt drei Aussagen darüber, wie gut das ist: die
Garantie vorab, das Zertifikat aus den Preisen des Laufs (ohne LP-Löser) und die Messung gegen das bewiesene Optimum.

Lauffähig mit: streamlit run app.py
"""
# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
from statistics import median

import streamlit as st

import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import mgu_charts as V
import mgu_constants as C
import mgu_evaluation as ev
import mgu_exakt as X
import mgu_instanzen as I
import mgu_kern as K
import mgu_schranken as S
from mgu_layout import dunkles_design, kopf_css
from mgu_pdf import build_pdf
from mgu_presets import (
    KEPT,
    aktives_preset,
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    merke,
    randomize_seed,
    seed_widget,
    sidebar_presets,
    sync_query_params,
    wert,
)
from mgu_rng import SplitMix64

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Gierig wählen – Sebastian Hanisch", layout="wide")


@st.cache_data(show_spinner=False)
def _tabellen():
    return ev.lade_tabellen()


@st.cache_data(show_spinner=False)
def _instanz(familie: str, i: int):
    return I.erzeuge(familie, i)


@st.cache_data(show_spinner=False)
def _lauf_daten(familie: str, i: int):
    """Gieriger Lauf (kleinster Index), ausgedünnte Wahl, Preise je Art, Schranken, seltene zuerst."""
    a, c = _instanz(familie, i)
    lauf = K.gierig(a, c)
    selten = K.gierig(a, c, "selten")
    return {
        "lauf": lauf, "duenn": K.ausduennen(a, c, lauf.wahl), "schranken": ev.schranken(a, c, lauf), "preise": ev.preise_je_art(a, c, lauf.preise),
        "alpha": S.alpha(a, c, lauf.preise), "selten": K.ausduennen(a, c, selten.wahl),
    }


@st.cache_data(show_spinner=False)
def _zufall(familie: str, i: int, tie_seed: int, k: int):
    a, c = _instanz(familie, i)
    return ev.zufallslaeufe(a, c, i, tie_seed, k)


@st.cache_data(show_spinner=False)
def _bild(kunden: int, standorte: int, radius: int, seed: int):
    return I.kreise_mit_orten(seed, kunden, standorte, radius, True)


@st.cache_data(show_spinner=False)
def _beispiel(name: str, kunden: int, standorte: int, radius: int, seed: int):
    orte = kunden_orte = None
    if name == "bild":
        a, c, orte, kunden_orte = _bild(kunden, standorte, radius, seed)
    elif name == "vier":
        a, c = ev.vier_mengen()
    elif name == "leiter":
        a, c = I.leiter(3)
    else:
        a, c = ev.ueberzahlt_beispiel()
    lauf = K.gierig(a, c)
    optimum = X.exakt(a, c)
    return {"a": a, "c": c, "orte": orte, "kunden": kunden_orte, "lauf": lauf, "duenn": K.ausduennen(a, c, lauf.wahl), "optimum": optimum,
            "schranken": ev.schranken(a, c, lauf), "alpha": S.alpha(a, c, lauf.preise)}


def _menge_text(a, j: int) -> str:
    return "{" + ", ".join(str(i + 1) for i in a[:, j].nonzero()[0]) + "}"


def _prozent(x: float) -> str:
    return f"{ev.zahl(x)} %"


def _familie_instanz(prefix: str, mit_zusatz: bool = False):
    """Familie und Instanz eines Experiments; die Steiner-Systeme haben v statt einer Nummer."""
    spalten = st.columns([3, 2])
    with spalten[0]:
        familie = st.selectbox("Familie", C.FAMILIEN + (C.ZUSATZ if mit_zusatz else ()), format_func=C.FAMILIE_NAMEN.get, key=f"{prefix}_familie",
                               help="Messfamilie, deren eingefrorene Instanzen betrachtet werden.")
        st.caption(C.FAMILIE_HILFE[familie])
    with spalten[1]:
        if familie == "steiner":
            schluessel = f"{prefix}_v"
            seed_widget(schluessel)
            v = st.selectbox("Größe v (Zahl der Punkte)", C.STEINER_V, key=schluessel)
            merke(schluessel, v)
            i = C.STEINER_V.index(v)
        else:
            schluessel = f"{prefix}_inst"
            seed_widget(schluessel)
            i = st.slider("Instanz", *bounds(schluessel), key=schluessel, help="Nummer der Test-Instanz (zugleich Zufalls-Seed des Erzeugers).")
            merke(schluessel, i)
    return familie, int(i)


# Fester Kopf: nur der Titel bleibt beim Scrollen oben (Stylesheet in mgu_layout.py).
st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧺 Gierig wählen: Mengenüberdeckung")
st.markdown(
    """
Gesucht ist die billigste Auswahl von **Mengen**, in der jedes **Element mindestens einmal** vorkommt (**Mengenüberdeckung**). Im Bild: Welche
**Standorte** wählt man, damit jeder **Kunde** im Umkreis eines gewählten Standorts liegt? Das **gierige Verfahren** nimmt immer die Menge mit den
kleinsten Kosten je neu gedecktem Element. Wie nah kommt das ans Optimum, und woher weiß man das? Wer **genau** einmal decken muss, hat ein anderes
Problem ([Set Partitioning](https://github.com/sebastian-hanisch/gewichtete-ueberdeckung-demo)).

Weiter unten: vier Experimente, **🚧 Wo die Annahmen enden** und der Expander **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ueberdeckung-gierig-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Gesucht ist eine möglichst billige Auswahl von **Standorten**, bei der jeder **Kunde** mindestens einmal erreicht wird. Die **gierige Regel** nimmt in jedem Schritt den Standort mit den kleinsten Kosten je neu erreichtem Kunden. Das muss nicht zum besten Plan führen. Wie weit man höchstens daneben liegt, lässt sich mit **Preisen** an den Kunden nachzählen: Kostet jeder Standort mindestens so viel wie die Preise seiner Kunden zusammen, dann kostet jeder vollständige Plan mindestens so viel wie alle Preise zusammen. Mit so einer Untergrenze sieht man, wie groß der Abstand höchstens ist, nicht wie groß er ist. Alle Aufgaben der Demo sind selbst erzeugt oder gebaut.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/ueberdeckung-gierig-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert gierig", expanded=True):
    st.markdown(
        """
1. Offen sind anfangs alle Elemente. Für jede Menge zählt man ihre **neu** gedeckten (noch offenen) Elemente.
2. Gewählt wird die Menge mit den **kleinsten Kosten je neu gedecktem Element**. Sind mehrere gleich gut (**Gleichstand**), entscheidet eine Regel;
   Standard ist der kleinste Index.
3. Jedes neu gedeckte Element bekommt als **Preis** genau diese Kosten je Element. Die Preise zusammen sind die Kosten der gewählten Mengen.
4. Zum Schluss kann man **ausdünnen**: Mengen, ohne die immer noch alles gedeckt ist, fallen weg (teuerste zuerst). Die Seite sagt jeweils dazu, ob.
5. Aus den Preisen lässt sich eine **untere Schranke** bauen: Ist keine Menge billiger als die Preise ihrer Elemente zusammen, kostet jede Überdeckung
   mindestens die Summe aller Preise. Das kann man Menge für Menge nachzählen.
"""
    )

with st.expander("Gleichstandsregeln und Preisarten: wer macht was?", expanded=True):
    va, vc = ev.vier_mengen()
    zeilen = []
    for regel in C.REGELN:
        lauf = K.gierig(va, vc, regel, rng=SplitMix64(I.laufseed(0, 0)))
        spur = ", ".join(_menge_text(va, j) for j in lauf.wahl)
        zeilen.append({"Gleichstandsregel": C.REGEL_NAMEN[regel], "Was sie tut": C.REGEL_HILFE[regel],
                       "Beispielspur auf den vier Mengen": f"{spur} ({len(lauf.wahl)} Mengen)" + (" (ein Wurf, Zufalls-Seed 0)" if regel == "zufall" else "")})
    st.table(zeilen)
    ua, uc = ev.ueberzahlt_beispiel()
    ulauf = K.gierig(ua, uc)
    ws = ev.schranken(ua, uc, ulauf)
    st.table([{"Schranke ohne LP-Löser": C.SCHRANKE_NAMEN[s], "Was sie tut": C.SCHRANKE_HILFE[s],
               "auf „Leiter und drei Einzelelemente“ (gierig 6, Optimum 5)": ev.schranke_text(ws[s])} for s in C.SCHRANKEN])
    st.caption("**Zulässige Preise** (dual zulässig) heißen so, weil keine Menge billiger ist als die Preise ihrer Elemente zusammen. **Überzahlung** einer Menge ist "
               "die Preissumme ihrer Elemente geteilt durch ihre Kosten, **α** die größte Überzahlung.")

load_permalink_settings()
init_session_state_defaults()

with st.sidebar:
    sidebar_presets()
    st.header("⚙️ Einstellungen")
    st.markdown("**Beispiel zum Mitverfolgen**")
    beispiel = st.selectbox("Beispiel", C.BEISPIELE, format_func=C.BEISPIEL_NAMEN.get, key="beispiel_select")
    st.caption(C.BEISPIEL_HILFE[beispiel])
    if beispiel == "bild":
        for schluessel in ("kunden_slider", "standorte_slider", "radius_slider", "seed_input"):
            seed_widget(schluessel)
        kunden = st.slider("Kunden", *bounds("kunden_slider"), key="kunden_slider", help="Zahl der Kunden (Elemente) im Bild.")
        standorte = st.slider("Standorte", *bounds("standorte_slider"), key="standorte_slider",
                              help="Zahl der gewürfelten Standorte (Mengen); Standorte ohne Kunden entfallen.")
        radius_prozent = st.slider("Radius (% der Kartenbreite)", *bounds("radius_slider"), key="radius_slider", help="Reichweite eines Standorts.")
        seed = st.number_input("Zufalls-Seed", *bounds("seed_input"), key="seed_input", step=1)
        for schluessel, w in (("kunden_slider", kunden), ("standorte_slider", standorte), ("radius_slider", radius_prozent), ("seed_input", seed)):
            merke(schluessel, w)
        st.button("🎲 Neues Bild würfeln", width="stretch", on_click=randomize_seed)
    else:
        kunden, standorte = wert("kunden_slider"), wert("standorte_slider")
        radius_prozent, seed = wert("radius_slider"), wert("seed_input")

tabellen = _tabellen()

aktiv = aktives_preset()
if aktiv in C.PRESET_ZIEL:
    anker, titel = C.PRESET_ZIEL[aktiv]
    st.info(f"Dieses Beispiel stellt einen Abschnitt weiter unten ein: [{titel}](#{anker}).")

# --- Primäransicht ------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🧺 Gierig Schritt für Schritt")
d = _beispiel(beispiel, int(kunden), int(standorte), int(radius_prozent) * 100, int(seed))
a, c, lauf, duenn = d["a"], d["c"], d["lauf"], d["duenn"]
opt = d["optimum"]
if not (K.pruefe_auswahl(a, lauf.wahl) and K.pruefe_auswahl(a, duenn)):
    st.error("Prüfung fehlgeschlagen: Die gierige Auswahl deckt nicht jedes Element.")
if opt.wahl is None:
    st.error("Der exakte Löser hat hier keine Lösung geliefert; die Angaben zum Optimum fehlen.")
    st.stop()
einheit_wort = "Standorte" if beispiel == "bild" else "Mengen"
element_wort = "Kunde" if beispiel == "bild" else "Element"

m1, m2, m3, m4 = st.columns(4)
m1.metric("Gierig (vor dem Ausdünnen)", f"{K.kosten(c, lauf.wahl)} {einheit_wort}")
m2.metric("Gierig ausgedünnt", f"{K.kosten(c, duenn)} {einheit_wort}")
m3.metric("Optimum" if opt.bewiesen else "Beste gefundene Lösung", f"{opt.wert} {einheit_wort}",
          help="Mit HiGHS als ganzzahliges Programm gelöst (relative Lücke 0)." if opt.bewiesen else "HiGHS hat die Optimalität nicht bewiesen.")
m4.metric("Schritte mit Gleichstand", f"{lauf.gleichstaende} von {len(lauf.schritte)}")
if beispiel == "bild":
    st.caption(f"{a.shape[0]} Kunden, {a.shape[1]} Standorte mit mindestens einem Kunden (von {standorte} gewürfelten). Alle Standorte kosten 1, "
               "es zählt also die Anzahl. Regel bei Gleichstand: kleinster Index.")

anzahl = len(lauf.schritte)
signatur = (beispiel, int(kunden), int(standorte), int(radius_prozent), int(seed))
if st.session_state.get("_schritt_signatur") != signatur or st.session_state.get("schritt", anzahl) > anzahl:
    st.session_state["schritt"] = anzahl
    st.session_state["_schritt_signatur"] = signatur
if anzahl > 1:
    bis = st.slider("Schritt", 1, anzahl, key="schritt", help="Zeigt den Stand nach diesem Schritt.")
else:
    bis = 1
entfernt = set(lauf.wahl) - set(duenn)

links, rechts = st.columns([3, 2])
with links:
    if beispiel == "bild":
        st.plotly_chart(V.build_karte(d["orte"], d["kunden"], a, lauf.schritte, bis, lauf.preise, entfernt, int(radius_prozent) * 100), width="stretch", key="karte")
        st.caption("Quadrate sind Standorte, Punkte Kunden. Orange ist der aktuelle Schritt; im letzten Schritt sind ausgedünnte Standorte mit × markiert. "
                   "Ein Kunde zeigt beim Darüberfahren seinen Preis.")
    else:
        st.plotly_chart(V.build_matrix(a, lauf.schritte[:bis], entfernt if bis == anzahl else (), element_wort,
                                       [_menge_text(a, j) if a.shape[0] <= 4 else f"M{j + 1}" for j in range(a.shape[1])]), width="stretch", key="matrix")
        st.caption("Spalten sind Mengen, Zeilen Elemente; grau heißt „enthält“. Farbig sind die bis zu diesem Schritt gewählten Mengen (Schritt in Klammern); "
                   "orange: im letzten Schritt ausgedünnt.")
with rechts:
    schritt = lauf.schritte[bis - 1]
    st.markdown(f"**Schritt {bis}: Kosten je neu gedecktem Element**")
    offen_vor = set(range(a.shape[0])) - {i for s in lauf.schritte[:bis - 1] for i in s.neu}
    kandidaten = []
    for j in range(a.shape[1]):
        neu = sum(1 for i in offen_vor if a[i, j])
        if neu:
            kandidaten.append((int(c[j]) / neu, j, neu))
    kandidaten.sort()
    zeigen = [k for k in kandidaten if k[1] in schritt.kandidaten] + [k for k in kandidaten if k[1] not in schritt.kandidaten]
    zeilen = []
    for q, j, neu in zeigen[: max(8, len(schritt.kandidaten))]:
        status = "gewählt" if j == schritt.menge else ("Gleichstand" if j in schritt.kandidaten else "")
        zeilen.append({"Menge": f"{j + 1}", "neu gedeckt": neu, "Kosten": int(c[j]), "je Element": ev.zahl(q, 3), "": status})
    st.table(zeilen)
    if len(schritt.kandidaten) > 1:
        st.caption(f"Gleichstand zwischen {len(schritt.kandidaten)} Mengen: Der kleinste Index gewinnt.")
    st.caption(f"Preis je neu gedecktem {element_wort}: {ev.zahl(int(c[schritt.menge]) / len(schritt.neu), 3)} (gedeckt werden {len(schritt.neu)}).")
if beispiel != "bild":
    gedeckt_bis = {i for s in lauf.schritte[:bis] for i in s.neu}
    st.markdown("**Preise je Element:** " + ", ".join(f"E{i + 1}: {ev.zahl(lauf.preise[i], 3)}" if i in gedeckt_bis else f"E{i + 1}: offen" for i in range(a.shape[0])))
if beispiel == "vier":
    verteilung = ev.alle_gleichstandsfolgen(a, c)
    st.caption("Würfelt man jeden Gleichstand gleichverteilt, liefert die ausgedünnte Lösung (vollständig aufgezählt): "
               + ", ".join(f"{w} Mengen mit Wahrscheinlichkeit {p.numerator}/{p.denominator}" for w, p in verteilung.items()) + ".")

if st.button("📄 PDF zu diesem Lauf erstellen"):
    zeilen_pdf = [(k + 1, f"{element_wort[0]}-Menge {s.menge + 1}", int(c[s.menge]), len(s.neu), ev.zahl(int(c[s.menge]) / len(s.neu), 3),
                   "entfernt" if s.menge in entfernt else "") for k, s in enumerate(lauf.schritte)]
    zusammen = (f"Gierig (kleinster Index): {K.kosten(c, lauf.wahl)}, ausgedünnt {K.kosten(c, duenn)}. "
                f"{'Optimum' if opt.bewiesen else 'Beste gefundene Lösung'}: {opt.wert}.")
    titel_pdf = "Gierig wählen: " + C.BEISPIEL_NAMEN[beispiel]
    instanz_pdf = (f"{a.shape[0]} Elemente, {a.shape[1]} Mengen" + (f", Radius {radius_prozent} %, Zufalls-Seed {seed}" if beispiel == "bild" else ""))
    st.download_button("PDF herunterladen", build_pdf(titel_pdf, instanz_pdf, zusammen, zeilen_pdf), file_name="gierig_wahl.pdf", mime="application/pdf")

# --- Kernfrage ----------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Wie nah, und woher weiß man das?")
loesung = K.kosten(c, duenn)
d_max = ev.groesste_menge(a)
name_beste, beste = ev.staerkste_schranke(d["schranken"])
k1, k2, k3 = st.columns(3)
k1.metric("Garantie (vorab)", f"höchstens {ev.zahl(S.harmonisch(d_max), 2)}-fach")
k1.caption(f"H(d) mit der größten Menge d = {d_max}: Gierig kostet nie mehr als so viel mal das Optimum, auf jeder Instanz.")
k2.metric("Zertifikat (diese Instanz)", f"höchstens {ev.zahl(loesung / S.aufgerundet(beste), 2)}-fach")
k2.caption(f"Lösung {loesung} durch die stärkste der fünf geprüften Schranken ohne LP-Löser ({C.SCHRANKE_NAMEN[name_beste]}: {ev.schranke_text(beste)}, aufgerundet {S.aufgerundet(beste)}).")
k3.metric("Messung" if opt.bewiesen else "Gegen die beste gefundene Lösung", f"{ev.zahl(loesung / opt.wert, 2)}-fach")
k3.caption(f"Lösung {loesung} durch " + ("das bewiesene Optimum " if opt.bewiesen else "die beste gefundene Lösung ") + f"{opt.wert}. Dafür braucht es einen exakten Löser (hier HiGHS).")
art, text = ev.verdict_kernfrage(loesung, opt.wert, opt.bewiesen, d["schranken"])
getattr(st, art)(text)
st.markdown("**Über alle Messfamilien** (vorgerechnet): " + ev.kernbefund(tabellen["familien"]))
with st.expander("Alle fünf Schranken ohne LP-Löser zu diesem Beispiel"):
    st.table([{"Schranke": C.SCHRANKE_NAMEN[s], "Wert": ev.schranke_text(d["schranken"][s]), "aufgerundet": S.aufgerundet(d["schranken"][s])} for s in C.SCHRANKEN])
st.caption("Ein Zertifikat ist eine Obergrenze für den Abstand, nicht der Abstand. Es gilt für das Modell (Mengen, Kosten, Bedarf 1), nicht für die Welt dahinter.")

st.markdown("---")

# --- E1 -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 1: Wie weit liegt gierig vom Optimum?", anchor="e1")
st.caption("Die Optima der Messinstanzen sind vorgerechnet (HiGHS, relative Lücke 0, Status 0) und eingefroren; gierig rechnet live.")
familie1, i1 = _familie_instanz("e1")
ausduennen = st.toggle("Ausdünnen", key="e1_aus", help="Entfernt nach dem Lauf überflüssige Mengen, teuerste zuerst.")
z1 = ev.zeile(tabellen, familie1, i1)
l1 = _lauf_daten(familie1, i1)
a1, c1 = _instanz(familie1, i1)
wahl1 = l1["duenn"] if ausduennen else l1["lauf"].wahl
kosten1 = K.kosten(c1, wahl1)
if not K.pruefe_auswahl(a1, wahl1) or K.kosten(c1, z1["wahl"]) != z1["opt"] or not K.pruefe_auswahl(a1, z1["wahl"]):
    st.error("Prüfung fehlgeschlagen: gierige Wahl oder eingefrorenes Optimum passt nicht zur Instanz.")
zf1 = tabellen["familien"][familie1]
m1, m2, m3, m4 = st.columns(4)
m1.metric("Gierig" + (" ausgedünnt" if ausduennen else " ohne Ausdünnen"), ev.ganz(kosten1))
m2.metric("Optimum (bewiesen)", ev.ganz(z1["opt"]))
m3.metric("Abstand", _prozent(ev.ueber(kosten1, z1["opt"])))
m4.metric("Garantie vorab H(d)", f"{ev.zahl(z1['H'], 2)}-fach", help=f"d = {z1['d']} ist die größte Menge dieser Instanz.")
schluessel1 = "aus" if ausduennen else "roh"
rows1 = tabellen["instanzen"][familie1]
luecken = [ev.ueber(r[schluessel1], r["opt"]) for r in rows1]
namen = [str(C.STEINER_V[r["i"]]) if familie1 == "steiner" else str(r["i"]) for r in rows1]
st.plotly_chart(V.build_streifen(luecken, i1, namen), width="stretch", key="e1_streifen")
st.caption(("Je Steiner-System (v auf der Achse)" if familie1 == "steiner" else "Alle 30 Instanzen der Familie") + " (vorgerechnet), die gewählte orange.")
art, text = ev.verdict_e1(kosten1, z1["opt"], zf1[schluessel1], z1["H"], l1["schranken"], ausduennen)
getattr(st, art)(text)
bewiesen_cp = sum(r.get("gegenprobe", {}).get("status") == "OPTIMAL" for r in rows1)
if bewiesen_cp < len(rows1):
    st.caption(f"Zweitprüfung mit CP-SAT: Im gespeicherten Lauf bewies es in dieser Familie {bewiesen_cp} von {len(rows1)} Optima; bei den übrigen fand es "
               "nichts Billigeres, der Beweis stammt dort allein von HiGHS.")
st.markdown("**Schranken dieser Instanz** (der Anteil ohne Lauf braucht keinen Lauf, die übrigen vier stammen aus den Preisen dieses Laufs; bei "
            "ganzzahligen Kosten darf man aufrunden)")
st.table([{"Schranke": C.SCHRANKE_NAMEN[s], "Wert": ev.schranke_text(l1["schranken"][s]), "% unter dem Optimum": ev.zahl(ev.unter(l1["schranken"][s], z1["opt"]))}
          for s in C.SCHRANKEN])
with st.expander("Familienzeilen: Abstand zum Optimum (alle Familien, vorgerechnet)"):
    st.table([{"Familie": C.FAMILIE_KURZ[f], "ohne Ausdünnen (%)": ev.zahl(tabellen["familien"][f]["roh"]),
               "ausgedünnt (%)": ev.zahl(tabellen["familien"][f]["aus"]), "größte Instanz (%)": ev.zahl(tabellen["familien"][f]["aus_max"]),
               "optimal": f"{tabellen['familien'][f]['optimal']}/{tabellen['familien'][f]['n']}"} for f in C.FAMILIEN])
    st.caption("Mittel über die Test-Instanzen 0 bis 29 (Steiner: v = 9, 15, 27, 45); Gleichstand nach kleinstem Index.")

st.markdown("---")

# --- E2 -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 2: Wer gewinnt den Gleichstand?", anchor="e2")
st.caption("Nur beim Gleichstand wird anders entschieden; sonst ist das Verfahren dasselbe. Alle Lösungen sind ausgedünnt. Einen Lauf gegen das beste "
           "von vielen zu stellen, wäre unfair: Beides steht deshalb in getrennten Zeilen.")
familie2, i2 = _familie_instanz("e2", mit_zusatz=True)
regel = st.radio("Gleichstandsregel", C.REGELN, format_func=C.REGEL_NAMEN.get, key="e2_regel", horizontal=True)
st.caption(C.REGEL_HILFE[regel])
if regel == "zufall":
    s1, s2 = st.columns(2)
    with s1:
        seed_widget("e2_laeufe")
        laeufe_k = st.slider("Läufe k", *bounds("e2_laeufe"), key="e2_laeufe", help="Zahl der Läufe mit gewürfeltem Gleichstand; der beste zählt.")
        merke("e2_laeufe", laeufe_k)
    with s2:
        seed_widget("e2_seed")
        tie_seed = st.number_input("Zufalls-Seed des Gleichstands", *bounds("e2_seed"), key="e2_seed", step=1,
                                   help="Seed 0 sind die Läufe der vorgerechneten Familienzeile.")
        merke("e2_seed", tie_seed)
z2 = ev.zeile(tabellen, familie2, i2)
l2 = _lauf_daten(familie2, i2)
a2, c2 = _instanz(familie2, i2)
index_wert, selten_wert = K.kosten(c2, l2["duenn"]), K.kosten(c2, l2["selten"])
st.markdown("**Je ein Lauf** (diese Instanz)")
m1, m2, m3, m4 = st.columns(4)
m1.metric("kleinster Index", ev.ganz(index_wert), _prozent(ev.ueber(index_wert, z2["opt"])), delta_color="off")
m2.metric("seltene zuerst", ev.ganz(selten_wert), _prozent(ev.ueber(selten_wert, z2["opt"])), delta_color="off")
med200 = median(z2["laeufe"])
m3.metric("Zufallslauf, Median", ev.zahl(med200, 1) if med200 != int(med200) else ev.ganz(med200), _prozent(ev.ueber(med200, z2["opt"])),
          delta_color="off", help="Median von 200 vorgerechneten Zufallsläufen.")
m4.metric("Optimum (bewiesen)", ev.ganz(z2["opt"]))
st.caption(f"Schritte mit Gleichstand im Lauf mit kleinstem Index: {z2['gleich_schritte']} von {z2['schritte']}. "
           "Prozent: so viel liegt der Wert über dem bewiesenen Optimum.")
grad2 = ev.gleich_haeufig(a2)
if grad2 is not None:
    st.caption(f"In dieser Instanz liegt jedes Element in {grad2} Mengen. „Seltene zuerst“ heißt hier deshalb nur: bei Gleichstand die Menge mit den "
               "meisten neu gedeckten Elementen, dann der kleinste Index.")
if regel == "zufall":
    werte2 = _zufall(familie2, i2, int(tie_seed), int(laeufe_k))
    st.markdown(f"**Bestes von {laeufe_k} Zufallsläufen**")
    n1, n2, n3 = st.columns(3)
    med = median(werte2)
    n1.metric("Median der Läufe", ev.zahl(med, 1) if med != int(med) else ev.ganz(med), _prozent(ev.ueber(med, z2["opt"])), delta_color="off")
    n2.metric("bester Lauf", ev.ganz(min(werte2)), _prozent(ev.ueber(min(werte2), z2["opt"])), delta_color="off")
    n3.metric("schlechtester Lauf", ev.ganz(max(werte2)), _prozent(ev.ueber(max(werte2), z2["opt"])), delta_color="off")
    st.plotly_chart(V.build_verteilung(werte2, z2["opt"], index_wert, selten_wert), width="stretch", key="e2_verteilung")
    art, text = ev.verdict_e2_zufall(werte2, z2["opt"])
else:
    art, text = ev.verdict_e2_je_ein_lauf(selten_wert, index_wert, z2["opt"], grad2)
getattr(st, art)(text)
f2 = tabellen["familien"][familie2]
st.markdown(f"**Familienzeile {C.FAMILIE_KURZ[familie2]}** (vorgerechnet, Mittel % über dem Optimum, {f2['n']} Instanzen)")
st.table([{"kleinster Index": ev.zahl(f2["aus"]), "Zufallslauf (Median)": ev.zahl(f2["zf_median"]), "bestes von 20 (Lauf 0 bis 19)": ev.zahl(f2["best20"]),
           "seltene zuerst": ev.zahl(f2["selten"]), "seltene besser / schlechter als Index": f"{f2['selten_besser']} / {f2['selten_schlechter']}",
           "Instanzen mit nur einem Wert in 200 Läufen": f"{f2['ein_wert']} von {f2['n']}"}])
with st.expander("Alle Familien und Zusätze (vorgerechnet)"):
    st.table([{"Familie": C.FAMILIE_KURZ[f], "Index": ev.zahl(t["aus"]), "Zufall Median": ev.zahl(t["zf_median"]),
               "Spanne je Instanz (Mittel min bis max)": f"{ev.zahl(t['zf_min'])} bis {ev.zahl(t['zf_max'])}",
               "bestes von 20 (Spanne der 10 Blöcke)": f"{ev.zahl(t['best20'])} ({ev.zahl(t['best20_bloecke_min'])} bis {ev.zahl(t['best20_bloecke_max'])})",
               "seltene zuerst": ev.zahl(t["selten"])} for f in C.FAMILIEN + C.ZUSATZ for t in [tabellen["familien"][f]]])
    st.caption("200 Läufe mit gewürfeltem Gleichstand je Instanz, in zehn Blöcken zu 20: je Block das Familienmittel des besten Laufs. In den zyklischen "
               "Schichtfamilien liegt jede Stunde in 27 Schichten, bei den Steiner-Systemen jedes Tripel in 3 Mengen: Dort heißt „seltene zuerst“ nur "
               "„bei Gleichstand die meisten neuen Elemente, dann der kleinste Index“ (bei Steiner mit Einheitskosten ist das der kleinste Index).")

st.markdown("---")

# --- E3 -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 3: Was kann gierig über sich selbst beweisen?", anchor="e3")
st.caption("Falle: α als Abstand zum Optimum lesen. Die Preise des Laufs überzahlen manche Mengen; erst nach einer Reparatur sind sie zulässig, "
           "und dann ist ihre Summe eine untere Schranke.")
familie3, i3 = _familie_instanz("e3")
preisart = st.radio("Preise", C.PREISARTEN, format_func=C.PREIS_NAMEN.get, key="e3_preise", horizontal=True)
kurz_preis = {"alpha": C.SCHRANKE_HILFE["preis_alpha"], "einzeln": C.SCHRANKE_HILFE["einzeln"], "einzeln_auf": C.SCHRANKE_HILFE["einzeln_auf"],
              "anteil": C.SCHRANKE_HILFE["anteil"]}
st.caption(kurz_preis[preisart])
z3 = ev.zeile(tabellen, familie3, i3)
l3 = _lauf_daten(familie3, i3)
a3, c3 = _instanz(familie3, i3)
y = l3["preise"][preisart]
if not S.pruefe_dual(a3, c3, y):
    st.error("Prüfung fehlgeschlagen: Die gewählten Preise sind nicht zulässig (eine Menge ist billiger als ihre Preise).")
schranke3 = float(y.sum())
loesung3 = K.kosten(c3, l3["duenn"])
m1, m2, m3, m4 = st.columns(4)
m1.metric("Schranke aus diesen Preisen", ev.schranke_text(schranke3))
m2.metric("Gierig ausgedünnt", ev.ganz(loesung3))
m3.metric("Optimum (bewiesen)", ev.ganz(z3["opt"]))
m4.metric("α (größte Überzahlung)", ev.zahl(l3["alpha"], 2), help="Aus den Preisen des gierigen Laufs.")
vorher = S.ueberzahlung(a3, c3, l3["lauf"].preise)
nachher = S.ueberzahlung(a3, c3, y)
st.plotly_chart(V.build_ueberzahlung(vorher, nachher, f"nach „{C.PREIS_NAMEN[preisart]}“"), width="stretch", key="e3_ueberzahlung")
st.caption(f"{int((vorher > 1 + 1e-9).sum())} von {len(vorher)} Mengen werden von den gierigen Preisen überzahlt (rot). Nach der Reparatur liegt keine "
           "über 1; das prüft die Seite Menge für Menge.")
st.plotly_chart(V.build_schranke(schranke3, loesung3, z3["opt"], z3["lp"]), width="stretch", key="e3_schranke")
st.caption(f"LP-Wert {ev.zahl(z3['lp'], 2)} nur als vorgerechneter Bezug: So viel kann ein Satz zulässiger Preise höchstens ergeben. "
           "Wie man die besten Preise ausrechnet, zeigt [die Schranke von unten](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo).")
art, text = ev.verdict_e3(preisart, l3["alpha"], schranke3, loesung3, z3["opt"])
getattr(st, art)(text)
art, text = ev.verdict_e3_anteil(l3["schranken"]["anteil"], l3["schranken"]["preis_alpha"])
getattr(st, art)(text)
st.markdown("**Bewiesen gegen wahr** (vorgerechnet, kleinster Index, ausgedünnt; Faktor = Lösung durch Schranke bzw. durch das Optimum, Schranke nicht aufgerundet)")
st.table([{"Familie": C.FAMILIE_KURZ[f], "bewiesen mit Preisen durch α": f"{ev.zahl(t['beweis_faktor'], 2)} ({ev.zahl(t['beweis_faktor_min'], 2)} bis {ev.zahl(t['beweis_faktor_max'], 2)})",
           "tatsächlich": f"{ev.zahl(t['wahr_faktor'], 2)} ({ev.zahl(t['wahr_faktor_min'], 2)} bis {ev.zahl(t['wahr_faktor_max'], 2)})",
           "Garantie H(d)": ev.zahl(t["garantie"], 2), "bewiesen, Schranke aufgerundet": ev.zahl(t["beweis_faktor_auf"], 2)}
          for f in C.FAMILIEN for t in [tabellen["familien"][f]]])
st.markdown("**Die Schranken ohne LP-Löser** (Mittel, % unter dem Optimum; kleiner ist besser)")
st.table([dict({"Schranke": name}, **{C.FAMILIE_KURZ[f]: ev.zahl(tabellen["familien"][f]["unter"][s] if s != "lp" else tabellen["familien"][f]["lp_unter"]) for f in C.FAMILIEN})
          for s, name in [(s, C.SCHRANKE_NAMEN[s]) for s in C.SCHRANKEN] + [("anteil_auf", "Anteil + aufgefüllt"), ("lp", "Bezug: LP-Wert")]])

st.markdown("---")

# --- E4 -----------------------------------------------------------------------------------------------------------------------------------

st.subheader("🔬 Experiment 4: Wo gierig wirklich schlecht wird", anchor="e4")
st.caption("Zwei gebaute Instanzfamilien ohne jeden Gleichstand: Mit wachsendem k bzw. n landet gierig immer weiter vom Optimum.")
falle = st.radio("Falle", C.FALLEN, format_func=C.FALLE_NAMEN.get, key="e4_falle", horizontal=True)
if falle == "leiter":
    seed_widget("e4_k")
    parameter = st.slider("k (Zahl der Stufen)", *bounds("e4_k"), key="e4_k", help="Die Leiter hat 2^(k+1) − 2 Elemente.")
    merke("e4_k", parameter)
    st.caption("Zwei Zeilenmengen decken alles. Daneben liegen C1 bis Ck mit 2, 4, ..., 2^k Elementen, je zur Hälfte in jeder Zeilenmenge.")
else:
    seed_widget("e4_n")
    parameter = st.slider("n (Zahl der Elemente)", *bounds("e4_n"), key="e4_n", help="Je Element eine eigene Menge und eine Menge mit allem.")
    merke("e4_n", parameter)
    st.caption(f"Einzelmengen kosten 1/1, 1/2, ..., 1/n (Menge k kostet 1/k), die volle Menge 1,01. Intern mit {ev.ganz(I.HARMONISCH_L)} multipliziert, "
               "damit alle Kosten ganze Zahlen sind.")
w4 = ev.fallen_werte(falle, int(parameter))
m1, m2, m3, m4 = st.columns(4)
m1.metric("Gierig", str(int(w4["gierig"])) if falle == "leiter" else ev.zahl(w4["gierig"], 4))
m2.metric("Optimum", str(int(w4["optimum"])) if falle == "leiter" else ev.zahl(w4["optimum"], 2))
m3.metric("Faktor", f"{ev.zahl(w4['gierig'] / w4['optimum'], 2)}-fach", help="Gierige Kosten durch Optimum.")
m4.metric("Schranke Kosten/α", ev.schranke_text(w4["zertifikat"]), help=f"α = {ev.zahl(w4['alpha'], 3)}; H(d) = {ev.zahl(w4['garantie'], 2)} mit d = {w4['d']}.")
a4, c4, lauf4 = w4["a"], w4["c"], w4["lauf"]
namen4 = (["R1", "R2"] + [f"C{k}" for k in range(1, a4.shape[1] - 1)]) if falle == "leiter" else [f"M{j + 1}" for j in range(a4.shape[1] - 1)] + ["alle"]
st.plotly_chart(V.build_matrix(a4, lauf4.schritte, (), "Element", namen4), width="stretch", key="e4_matrix")
st.table([{"Schritt": k + 1, "gewählt": namen4[s.menge], "neu gedeckt": len(s.neu), "Preis je Element": ev.zahl(int(c4[s.menge]) / len(s.neu) / w4["teiler"], 4),
           "Gleichstand": "ja" if len(s.kandidaten) > 1 else "nein"} for k, s in enumerate(lauf4.schritte)])
art, text = ev.verdict_e4(falle, int(parameter), w4)
getattr(st, art)(text)

st.markdown("---")

# --- Grenzen ------------------------------------------------------------------------------------------------------------------------------

st.subheader("🚧 Wo die Annahmen enden")
st.markdown(
    """
| Annahme | Was passiert, wenn sie verletzt ist | Wer setzt an |
|---|---|---|
| **Jedes Element mindestens einmal** (Bedarf 1) | Braucht ein Element mehrere Deckungen, ist es ein anderes Modell. | [Schichtplanung](https://github.com/sebastian-hanisch/shift-demo) (Mehrfachbedarf) |
| **Genau einmal** ist nicht verlangt | Soll jedes Element in genau einer gewählten Menge liegen, ist es ein anderes Problem; das Verfahren hier prüft das nicht. | [Set Partitioning](https://github.com/sebastian-hanisch/gewichtete-ueberdeckung-demo) |
| **Alle Mengen stehen in der Liste** | Entstehen sie erst beim Rechnen (Touren, Dienste), braucht es eine eigene Erzeugung. Die Garantie gilt nur, wenn gierig unter allen wählt. | [Crew Pairing](https://github.com/sebastian-hanisch/crew-pairing-demo) |
| **Alles muss gedeckt sein** | Darf man nur k Mengen wählen und soll möglichst viel decken, ist es eine andere Frage mit einer anderen Garantie (1 − 1/e bei Höchstzahl). | [Submodularität](https://github.com/sebastian-hanisch/submodularitaet-demo) |
| **Preise aus dem Lauf sind genug** | Die besten zulässigen Preise liefert erst das duale LP. | [Die Schranke von unten](https://github.com/sebastian-hanisch/mengenueberdeckung-schranke-demo) |
| **Ein Lauf genügt** | Länger suchen heißt, eine Lösung schrittweise zu verbessern; gierig tut das nicht. | [Lokalsuche zur Mengenüberdeckung](https://github.com/sebastian-hanisch/mengenueberdeckung-lokalsuche-demo) |
"""
)
st.markdown(
    "Verwandt: [Knotenüberdeckung](https://github.com/sebastian-hanisch/vertex-cover-demo) ist ein Spezialfall; "
    "[GRASP](https://github.com/sebastian-hanisch/grasp-demo) würfelt die gierige Wahl selbst, hier wird nur der Gleichstand gewürfelt; "
    "[Greedy und Tausch](https://github.com/sebastian-hanisch/greedy-austausch-demo) zeigt, wann eine gierige Regel exakt ist."
)

with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        """
**Annahmen:** ganzzahlige Kosten von mindestens 1; jedes Element liegt in mindestens einer Menge; alle Mengen sind aufgezählt; Bedarf 1.

**Grenzen:** Alle Instanzen sind selbst erzeugt (nicht die OR-Library); jede Familie ist nur in einer Größe gemessen (Steiner: vier Größen). Die
Abstände gelten für diese Familien und den genannten Gleichstand, nicht für Mengenüberdeckung allgemein. Nahe an die Garantie H(d) heran kommt gierig hier nur
in der gebauten H(n)-Falle. „Einzeln geteilt“ und „aufgefüllt“ sind eigene Fassungen; ob sie veröffentlicht sind, wurde nicht gesucht.

**Bekannte Probleme und Unsicherheiten:** Die Optima sind mit HiGHS bestimmt; als zweiter Löser bewies CP-SAT im gespeicherten Lauf 238 der 244 Werte
selbst (die Zahl kann je Lauf abweichen). Bei 6 Instanzen der Familie Zufall mit Einheitskosten sind sie dort **nur mit HiGHS bewiesen** (CP-SAT fand
nichts Billigeres, bewies es aber nicht).
Die LP-Bezugswerte sind Gleitkommazahlen. Die Messungen
über 200 Zufallsläufe sind Stichproben aller möglichen Gleichstandsfolgen.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ueberdeckung-gierig-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind Elemente (Kunden) und Mengen (Standorte) mit ganzzahligen Kosten. Gesucht ist die billigste Auswahl von Mengen, in der jedes Element mindestens einmal vorkommt.

| Symbol | Bedeutung |
|---|---|
| $S_j$, $c_j$ | Menge $j$ und ihre Kosten |
| $x_j$ | 1, wenn Menge $j$ gewählt ist |
| $R$ | noch offene Elemente |
| $y_i$ | Preis des Elements $i$ |
| $\alpha$ | größte Überzahlung einer Menge |
| $H(d)$ | $1 + 1/2 + \dots + 1/d$ mit $d$ als Größe der größten Menge |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/ueberdeckung-gierig-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        r"""
**Gegeben:** Elemente $i = 1, \dots, m$, Mengen $S_j$ mit ganzzahligen Kosten $c_j \ge 1$. $a_{ij} = 1$, wenn Element $i$ in $S_j$ liegt.

**Gesucht:**

$$\min \sum_j c_j x_j \quad \text{mit} \quad \sum_j a_{ij} x_j \ge 1 \;\; \text{für alle } i, \quad x_j \in \{0, 1\}.$$

**Gierig.** Ist $R$ die Menge der offenen Elemente, wird gewählt:

$$j^* \in \arg\min_{j:\, |S_j \cap R| > 0} \frac{c_j}{|S_j \cap R|}.$$

Jedes Element $i \in S_{j^*} \cap R$ bekommt den Preis $y_i = c_{j^*} / |S_{j^*} \cap R|$.

**Zulässige Preise** sind $y \ge 0$ mit

$$\sum_{i \in S_j} y_i \le c_j \quad \text{für alle } j.$$

Dann gilt für jede Überdeckung $T$ (schwache Dualität):

$$\sum_i y_i \le \sum_{j \in T} \sum_{i \in S_j} y_i \le \sum_{j \in T} c_j.$$

**Überzahlung und α** aus den gierigen Preisen:

$$\alpha = \max_j \frac{\sum_{i \in S_j} y_i}{c_j}.$$

$y / \alpha$ ist zulässig. **Garantie** mit der größten Menge $d$ und $H(d) = 1 + \tfrac12 + \dots + \tfrac1d$:

$$\sum_i y_i \le H(d) \cdot \mathrm{LP} \le H(d) \cdot \mathrm{OPT}.$$

Dabei ist LP der Wert der Relaxation $0 \le x_j$. Wegen $\alpha \le H(d)$ ist $y / H(d)$ ebenfalls zulässig.

**Einzeln geteilt** (eigene Fassung): $\beta_j = \max(1, \sum_{i \in S_j} y_i / c_j)$ und

$$y'_i = \frac{y_i}{\max_{j:\, i \in S_j} \beta_j}.$$

Wegen $y'_i \ge y_i / \alpha$ ist die Schranke nie schlechter als mit $y / \alpha$. **Auffüllen:** der Reihe nach $y'_i$ anheben, bis eine Menge mit $i$ dicht ist.

**Anteilsschranke:**

$$y_i = \min_{j:\, i \in S_j} \frac{c_j}{|S_j|}.$$

**Literatur** (Fundstellen; Zahlen und Instanzen dieser Demo sind selbst gerechnet bzw. gebaut): die Garantie gierig ≤ H(d) · LP steht in Williamson
und Shmoys, *The Design of Approximation Algorithms*, Theorem 1.12; das Beispiel der H(n)-Falle in Vazirani, *Approximation Algorithms*, Beispiel 2.5;
die Leiter in C. Chekuris Vorlesungsnotizen zur Überdeckung (CS 583), Abschnitt 2.2. In der Demo ist die H(n)-Falle mit ganzzahligen Kosten gebaut.
"""
    )

sync_query_params()

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
