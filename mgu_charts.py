"""Plotly-Abbildungen. Alle Achsen sind gesperrt (fixedrange), damit Touch-Geräte beim Scrollen nicht am Diagramm hängen bleiben."""

import numpy as np
import plotly.graph_objects as go

import mgu_constants as C


def _basis(fig, hoehe=360, legende=True):
    fig.update_layout(height=hoehe, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="rgba(0,0,0,0)", separators=",.",
                      showlegend=legende, legend=dict(orientation="h", yanchor="top", y=-0.18, x=0))
    fig.update_xaxes(fixedrange=True)
    fig.update_yaxes(fixedrange=True)
    return fig


def build_karte(orte, kunden, a, schritte, bis: int, preise, entfernt, radius: int):
    """Das Bild: Standorte als Quadrate, Kunden als Punkte, die Kreise der bis zum Schritt `bis` gewählten Standorte. `entfernt` (Ausdünnen) sind
    die nachträglich gestrichenen Standorte; sie werden erst im letzten Schritt als solche gezeichnet."""
    gewaehlt = [s.menge for s in schritte[:bis]]
    neu = set(schritte[bis - 1].neu) if bis else set()
    gedeckt = {i for s in schritte[:bis] for i in s.neu}
    letzter = bis == len(schritte)
    fig = go.Figure()
    for j in gewaehlt:
        x, y = float(orte[j, 0]), float(orte[j, 1])
        gestrichen = letzter and j in entfernt
        farbe = C.FARBE_GRAU if gestrichen else (C.FARBE_NEU if j == schritte[bis - 1].menge else C.FARBE_GEWAEHLT)
        fig.add_shape(type="circle", x0=x - radius, x1=x + radius, y0=y - radius, y1=y + radius, line=dict(color=farbe, width=1.5, dash="dot" if gestrichen else "solid"),
                      fillcolor="rgba(0,0,0,0)")
    gruppen = (
        ("in diesem Schritt gedeckt", [i for i in sorted(neu)], C.FARBE_NEU),
        ("früher gedeckt", [i for i in sorted(gedeckt - neu)], C.FARBE_GEWAEHLT),
        ("offen", [i for i in range(a.shape[0]) if i not in gedeckt], C.FARBE_OFFEN),
    )
    for name, nummern, farbe in gruppen:
        text = [f"Kunde {i + 1}" + (f"<br>Preis {preise[i]:.3f}".replace(".", ",") if i in gedeckt else "<br>noch offen") for i in nummern]
        fig.add_trace(go.Scatter(x=[float(kunden[i, 0]) for i in nummern], y=[float(kunden[i, 1]) for i in nummern], mode="markers", name=name,
                                 marker=dict(color=farbe, size=8), text=text, hoverinfo="text"))
    farben, symbole = [], []
    for j in range(orte.shape[0]):
        if letzter and j in entfernt:
            farben.append(C.FARBE_GRAU)
            symbole.append("x")
        elif j in gewaehlt:
            farben.append(C.FARBE_NEU if bis and j == schritte[bis - 1].menge else C.FARBE_GEWAEHLT)
            symbole.append("square")
        else:
            farben.append(C.FARBE_GRAU)
            symbole.append("square-open")
    fig.add_trace(go.Scatter(x=orte[:, 0], y=orte[:, 1], mode="markers+text", name="Standorte", marker=dict(color=farben, size=12, symbol=symbole, line=dict(width=1.5, color=farben)),
                             text=[str(j + 1) for j in range(orte.shape[0])], textposition="top center", textfont=dict(size=10),
                             hovertext=[f"Standort {j + 1}: {int(a[:, j].sum())} Kunden" for j in range(orte.shape[0])], hoverinfo="text"))
    # unsichtbare Eckpunkte halten den Ausschnitt fest (gleicher Maßstab verlangt automatische Achsenbereiche)
    fig.add_trace(go.Scatter(x=[-radius, 10000 + radius], y=[-radius, 10000 + radius], mode="markers", marker=dict(opacity=0), hoverinfo="skip", showlegend=False))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False, scaleanchor="x", scaleratio=1)
    return _basis(fig, hoehe=560)


def build_matrix(a, schritte, entfernt=(), element_wort="Element", menge_namen=None):
    """Mengen (Spalten) und Elemente (Zeilen): grau enthalten, farbig die gewählten Mengen; über der Spalte der Schritt, in dem gierig sie wählt."""
    m, n = a.shape
    reihenfolge = {s.menge: k + 1 for k, s in enumerate(schritte)}
    z = np.where(a > 0, 1.0, 0.0)
    for j, nr in reihenfolge.items():
        z[:, j] = np.where(a[:, j] > 0, 3.0 if j in entfernt else 2.0, 0.0)
    namen = menge_namen or [f"M{j + 1}" for j in range(n)]
    x = [f"{namen[j]} ({reihenfolge[j]}.)" if j in reihenfolge else namen[j] for j in range(n)]
    farben = [[0.0, "rgba(128,128,128,0.08)"], [0.25, "rgba(128,128,128,0.08)"], [0.25, "rgba(150,150,150,0.65)"], [0.5, "rgba(150,150,150,0.65)"],
              [0.5, C.FARBE_GEWAEHLT], [0.75, C.FARBE_GEWAEHLT], [0.75, C.FARBE_NEU], [1.0, C.FARBE_NEU]]
    fig = go.Figure(go.Heatmap(z=z, x=x, y=[f"{element_wort[0]}{i + 1}" for i in range(m)], zmin=0, zmax=3, colorscale=farben, showscale=False,
                               xgap=2, ygap=1 if m <= 40 else 0, hovertemplate="%{x}, %{y}<extra></extra>"))
    fig.update_yaxes(autorange="reversed", showticklabels=m <= 40)
    fig.update_xaxes(side="top")
    return _basis(fig, hoehe=min(520, 120 + 18 * min(m, 22)), legende=False)


def build_streifen(luecken, aktuell: int, namen):
    """Alle Instanzen einer Familie: Lücke zum bewiesenen Optimum, die gewählte hervorgehoben."""
    farben = [C.FARBE_NEU if k == aktuell else C.FARBE_BLAU for k in range(len(luecken))]
    fig = go.Figure(go.Bar(x=namen, y=luecken, marker_color=farben, hovertemplate="Instanz %{x}: %{y:.1f} %<extra></extra>"))
    mittel = float(np.mean(luecken))
    fig.add_hline(y=mittel, line_dash="dash", line_color="gray", annotation_text=f"Mittel {mittel:.1f} %".replace(".", ","), annotation_position="top left")
    fig.update_xaxes(title_text="Instanz", type="category")
    fig.update_yaxes(title_text="% über dem Optimum", rangemode="tozero")
    return _basis(fig, hoehe=300, legende=False)


def build_verteilung(werte, optimum: int, index: int, selten: int):
    """Verteilung der Werte der Zufallsläufe; senkrechte Marken für Optimum, kleinsten Index und seltene zuerst."""
    stufen = sorted(set(werte) | {optimum, index, selten})
    zaehlung = [werte.count(v) for v in stufen]
    x = [str(v) for v in stufen]
    fig = go.Figure(go.Bar(x=x, y=zaehlung, marker_color=C.FARBE_BLAU, name="Zufallsläufe", hovertemplate="Wert %{x}: %{y} Läufe<extra></extra>"))
    hoch = max(zaehlung + [1])
    marken = [("Optimum", optimum, "star", C.FARBE_GEWAEHLT), ("kleinster Index", index, "diamond", C.FARBE_NEU), ("seltene zuerst", selten, "triangle-down", C.FARBE_OFFEN)]
    for nr, (name, v, symbol, farbe) in enumerate(marken):
        fig.add_trace(go.Scatter(x=[str(v)], y=[hoch * (1.08 + 0.1 * nr)], mode="markers", name=f"{name}: {v}", marker=dict(symbol=symbol, size=13, color=farbe),
                                 hovertemplate=f"{name}: {v}<extra></extra>"))
    fig.update_xaxes(title_text="Wert der ausgedünnten Lösung", type="category", categoryorder="array", categoryarray=x)
    fig.update_yaxes(title_text="Zahl der Läufe")
    return _basis(fig, hoehe=340)


def build_ueberzahlung(vorher, nachher, name_nachher: str):
    """Überzahlung je Menge (Preissumme durch Kosten), nach der Überzahlung vor der Reparatur sortiert: über 1 ist rot."""
    folge = np.argsort(-vorher, kind="stable")
    x = np.arange(1, len(vorher) + 1)
    v, n = vorher[folge], nachher[folge]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=x, y=np.round(v, 4), mode="markers", name="gierige Preise", marker=dict(size=5, color=[C.FARBE_OFFEN if w > 1 + 1e-9 else C.FARBE_GRAU for w in v]),
                             hovertemplate="Menge Rang %{x}: %{y:.2f}<extra></extra>"))
    fig.add_trace(go.Scatter(x=x, y=np.round(n, 4), mode="markers", name=name_nachher, marker=dict(size=4, color=C.FARBE_GEWAEHLT, symbol="x-thin", line=dict(width=1.5, color=C.FARBE_GEWAEHLT)),
                             hovertemplate="Menge Rang %{x}: %{y:.2f}<extra></extra>"))
    fig.add_hline(y=1.0, line_color="gray", line_dash="dash")
    fig.update_xaxes(title_text="Mengen, nach der Überzahlung sortiert")
    fig.update_yaxes(title_text="Preissumme / Kosten", rangemode="tozero")
    return _basis(fig, hoehe=330)


def build_schranke(schranke: float, loesung: int, optimum: int, lp: float):
    """Die gewählte Schranke neben Optimum und Lösung, dazu der LP-Wert als Bezugsstrich."""
    namen = ["Schranke aus Preisen", "Optimum", "gierige Lösung"]
    werte = [schranke, optimum, loesung]
    fig = go.Figure(go.Bar(y=namen, x=werte, orientation="h", marker_color=[C.FARBE_BLAU, C.FARBE_GEWAEHLT, C.FARBE_NEU],
                           text=[f"{w:.2f}".replace(".", ",") if abs(w - round(w)) > 1e-9 else str(int(round(w))) for w in werte], textposition="auto",
                           hovertemplate="%{y}: %{x:.2f}<extra></extra>"))
    fig.add_vline(x=lp, line_dash="dot", line_color="gray", annotation_text="LP (Bezug)", annotation_position="bottom right")
    fig.update_yaxes(autorange="reversed")
    fig.update_xaxes(rangemode="tozero")
    return _basis(fig, hoehe=210, legende=False)
