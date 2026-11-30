"""Das gierige Verfahren der Mengenüberdeckung (Chvátal-Regel: kleinste Kosten je neu gedecktem Element), in kleinen Einheiten.

Gleichstände werden exakt verglichen (ganzzahlig über Kreuz: c_j * k_b == c_b * k_j), nie über gerundete Quotienten. Zufall kommt nur aus einem
übergebenen Generator mit der Methode `below(n)`."""

from dataclasses import dataclass

import numpy as np

REGELN = ("index", "zufall", "selten")


@dataclass(frozen=True)
class Schritt:
    menge: int                       # gewählte Menge
    kandidaten: tuple[int, ...]      # alle Mengen mit dem kleinsten Quotienten (Gleichstand), aufsteigend
    neu: tuple[int, ...]             # in diesem Schritt neu gedeckte Elemente


@dataclass
class Lauf:
    wahl: list[int]                  # gewählte Mengen in der Reihenfolge der Wahl
    preise: np.ndarray               # (m,): Kosten je neu gedecktem Element in dem Schritt, der das Element deckt; sonst 0
    schritte: list[Schritt]
    gleichstaende: int               # Schritte mit mehr als einem Kandidaten


def kandidaten_mit_kleinstem_quotienten(zaehl: np.ndarray, c: np.ndarray, erlaubt: np.ndarray | None = None) -> np.ndarray:
    """Alle Mengen mit den kleinsten Kosten je neu gedecktem Element (zaehl = neue Elemente je Menge); exakter Gleichstand, aufsteigend."""
    gueltig = zaehl > 0
    if erlaubt is not None:
        gueltig = gueltig & erlaubt
    if not gueltig.any():
        return np.empty(0, dtype=np.int64)
    quotient = np.where(gueltig, c / np.maximum(zaehl, 1), np.inf)
    beste = int(np.argmin(quotient))
    return np.flatnonzero(gueltig & (c * zaehl[beste] == c[beste] * zaehl))


def seltenheit(a_ganz: np.ndarray, kandidaten: np.ndarray, offen: np.ndarray, grad: np.ndarray) -> np.ndarray:
    """Je Kandidat die Summe 1/Zeilengrad über seine neuen Elemente (auf 12 Stellen gerundet): groß heißt, er deckt seltene Elemente."""
    gewicht = offen / grad
    return np.round(a_ganz[:, kandidaten].T @ gewicht, 12)


def waehle(kandidaten: np.ndarray, regel: str, rng=None, werte: np.ndarray | None = None) -> int:
    """Gleichstandsregel: `index` kleinster Index, `zufall` gleichverteilt (zieht nur bei mehr als einem Kandidaten), `selten` größter Wert aus
    `seltenheit`, bei gleichen Werten der kleinste Index."""
    if regel not in REGELN:
        raise ValueError(f"unbekannte Regel {regel!r}")
    if len(kandidaten) == 1 or regel == "index":
        return int(kandidaten[0])
    if regel == "zufall":
        if rng is None:
            raise ValueError("die Regel 'zufall' braucht einen Zufallsgenerator")
        return int(kandidaten[rng.below(len(kandidaten))])
    return int(kandidaten[int(np.argmax(werte))])


def gierig_schritt(a_ganz, c, offen, zaehl, grad, regel, rng=None, erlaubt=None) -> Schritt:
    """Ein Schritt: Kandidaten bestimmen, nach der Regel einen wählen, seine neuen Elemente benennen. Ändert nichts an den Eingaben."""
    kandidaten = kandidaten_mit_kleinstem_quotienten(zaehl, c, erlaubt)
    if len(kandidaten) == 0:
        raise ValueError("mit den erlaubten Mengen sind nicht alle offenen Elemente deckbar")
    werte = seltenheit(a_ganz, kandidaten, offen, grad) if regel == "selten" and len(kandidaten) > 1 else None
    j = waehle(kandidaten, regel, rng, werte)
    neu = np.flatnonzero(a_ganz[:, j] * offen)
    return Schritt(j, tuple(int(k) for k in kandidaten), tuple(int(i) for i in neu))


def gierig(a: np.ndarray, c: np.ndarray, regel: str = "index", rng=None, erlaubt: np.ndarray | None = None, offen: np.ndarray | None = None) -> Lauf:
    """Wiederholt `gierig_schritt`, bis nichts mehr offen ist. `erlaubt`: nur diese Mengen; `offen`: nur diese Elemente müssen gedeckt werden
    (die Preise der übrigen bleiben 0). Sind offene Elemente nicht deckbar: ValueError."""
    if regel not in REGELN:
        raise ValueError(f"unbekannte Regel {regel!r}")
    a_ganz = a.astype(np.int64)
    m = a_ganz.shape[0]
    rest = np.ones(m, dtype=np.int64) if offen is None else np.asarray(offen).astype(np.int64)
    zaehl = a_ganz.T @ rest
    grad = np.maximum(a_ganz.sum(axis=1), 1)
    wahl, schritte, preise, gleich = [], [], np.zeros(m), 0
    while rest.any():
        s = gierig_schritt(a_ganz, c, rest, zaehl, grad, regel, rng, erlaubt)
        neu = list(s.neu)
        preise[neu] = int(c[s.menge]) / len(neu)
        rest[neu] = 0
        zaehl = zaehl - a_ganz[neu].sum(axis=0)
        gleich += len(s.kandidaten) > 1
        wahl.append(s.menge)
        schritte.append(s)
    return Lauf(wahl, preise, schritte, int(gleich))


def ueberfluessig(a: np.ndarray, zahl: np.ndarray, j: int) -> bool:
    """Ist Menge j entbehrlich? `zahl` = wie oft jedes Element in der aktuellen Auswahl (mit j) vorkommt."""
    return bool((zahl[np.flatnonzero(a[:, j])] >= 2).all())


def ausduennen(a: np.ndarray, c: np.ndarray, wahl, zweit=None) -> list[int]:
    """Entfernt überflüssige Mengen: teuerste zuerst, bei gleichen Kosten nach `zweit[j]` aufsteigend, dann nach dem Index. Rückgabe sortiert."""
    rest = sorted({int(j) for j in wahl})
    zahl = a[:, rest].astype(np.int64).sum(axis=1)
    folge = sorted(rest, key=lambda j: (-int(c[j]), 0 if zweit is None else zweit[j], j))
    behalten = set(rest)
    for j in folge:
        if ueberfluessig(a, zahl, j):
            zahl[np.flatnonzero(a[:, j])] -= 1
            behalten.remove(j)
    return sorted(behalten)


def kosten(c: np.ndarray, wahl) -> int:
    """Summe der Kosten der Auswahl."""
    return int(sum(int(c[int(j)]) for j in wahl))


def pruefe_auswahl(a: np.ndarray, wahl) -> bool:
    """Unabhängiger Prüfer mit Python-Mengen: lauter vorhandene, verschiedene Mengen, die zusammen jedes Element enthalten."""
    wahl = [int(j) for j in wahl]
    if len(set(wahl)) != len(wahl) or any(not 0 <= j < a.shape[1] for j in wahl):
        return False
    gedeckt: set[int] = set()
    for j in wahl:
        gedeckt |= {int(i) for i in np.flatnonzero(a[:, j])}
    return gedeckt == set(range(a.shape[0]))
