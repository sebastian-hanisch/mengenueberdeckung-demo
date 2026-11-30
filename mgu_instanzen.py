"""Instanzfamilien der Mengenüberdeckung (nur numpy und der eigene Zufallsgenerator).

Eine Instanz ist das Paar (a, c): `a` ist eine 0/1-Matrix m x n (np.int8; vor jedem Zählen oder Matrixprodukt astype(np.int64)),
`a[i, j] = 1` heißt: Menge j enthält Element i. `c` sind ganzzahlige Kosten (np.int64, >= 1). Jede Zeile hat mindestens eine Eins.
Die Reihenfolge der Zufallsziehungen ist Teil der Schnittstelle: Gleicher Zufalls-Seed gibt auf jeder Plattform dieselbe Matrix."""

import itertools

import numpy as np

from mgu_rng import MASK, SplitMix64

_GAMMA = 0x9E3779B97F4A7C15
GITTER = 10000                       # Koordinaten liegen auf dem ganzzahligen Gitter 0..9999
SCHICHT_STUNDEN = 24
SCHICHT_LAENGEN = (4, 6, 8, 9)
STEINER_V = (9, 15, 27, 45)
HARMONISCH_L = 138600                # kleinstes gemeinsames Vielfaches von 1 bis 12 und 100: macht die Kosten der H(n)-Falle ganzzahlig

TEST_INSTANZEN = tuple(range(30))
ABSTIMM_INSTANZEN = tuple(range(100, 110))


def block_zufall(rng: SplitMix64, anzahl: int) -> np.ndarray:
    """`anzahl` Aufrufe von rng.random() auf einmal (numpy, gleiche Folge); der Zustand von `rng` wird mitgeführt."""
    schritte = np.arange(1, anzahl + 1, dtype=np.uint64) * np.uint64(_GAMMA)
    z = np.full(anzahl, rng.state, dtype=np.uint64) + schritte
    z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
    z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    z = z ^ (z >> np.uint64(31))
    rng.state = (rng.state + anzahl * _GAMMA) & MASK
    return (z >> np.uint64(11)).astype(np.float64) / float(1 << 53)


def zufall(seed: int, m: int, n: int, dichte: float, einheit: bool):
    """Zufallsmatrix: je (Menge, Element) eine Eins mit Wahrscheinlichkeit `dichte` (Menge außen, Element innen); danach bekommt jede leere
    Menge ein Element und jedes Element mindestens zwei Mengen; Kosten 1 (einheit) oder 1 bis 100."""
    rng = SplitMix64(seed)
    a = (block_zufall(rng, m * n).reshape(n, m).T < dichte).astype(np.int8)
    for j in np.flatnonzero(~a.any(axis=0)):
        a[rng.below(m), j] = 1
    for i in range(m):
        while int(a[i].sum()) < 2:
            a[i, rng.below(n)] = 1
    c = np.ones(n, dtype=np.int64) if einheit else np.array([1 + rng.below(100) for _ in range(n)], dtype=np.int64)
    return a, c


def kreise_mit_orten(seed: int, m: int, n: int, radius: int, einheit: bool):
    """Standorte und Kunden auf dem Gitter 0..9999; ein Standort deckt die Kunden mit Abstand <= radius (ganzzahlig über Abstandsquadrate).
    Kunden ohne Standort werden neu gezogen, Standorte ohne Kunden entfallen (die Zahl der Mengen kann kleiner als n sein); Kosten 1 oder 50 bis 150.
    Rückgabe: (a, c, orte, kunden)."""
    rng = SplitMix64(seed)
    orte = np.array([(rng.below(GITTER), rng.below(GITTER)) for _ in range(n)], dtype=np.int64)
    grenze = radius * radius
    kunden: list[tuple[int, int]] = []
    while len(kunden) < m:
        x, y = rng.below(GITTER), rng.below(GITTER)
        if (((orte - np.array((x, y), dtype=np.int64)) ** 2).sum(axis=1) <= grenze).any():
            kunden.append((x, y))
    kunden = np.array(kunden, dtype=np.int64)
    a = (((kunden[:, None, :] - orte[None, :, :]) ** 2).sum(axis=2) <= grenze).astype(np.int8)
    behalten = a.any(axis=0)
    a, orte = a[:, behalten], orte[behalten]
    k = a.shape[1]
    c = np.ones(k, dtype=np.int64) if einheit else np.array([50 + rng.below(101) for _ in range(k)], dtype=np.int64)
    return a, c, orte, kunden


def kreise(seed: int, m: int, n: int, radius: int, einheit: bool):
    """Wie `kreise_mit_orten`, nur die Instanz (a, c)."""
    return kreise_mit_orten(seed, m, n, radius, einheit)[:2]


def schichten(seed: int, zyklisch: bool, je_beginn: bool = False):
    """Menge = Schicht aus 4, 6, 8 oder 9 zusammenhängenden Stunden eines 24-Stunden-Tages (linear endet sie spätestens um 24 Uhr, zyklisch läuft sie
    über Mitternacht); Kosten Länge mal Stundensatz (80 bis 140). Ohne `je_beginn` wird der Satz je Schicht gezogen; mit `je_beginn` ein Satz je
    Beginnstunde, dann haben alle Längen mit gleichem Beginn dieselben Kosten je Stunde (viele exakte Gleichstände)."""
    rng = SplitMix64(seed)
    spalten, kosten = [], []
    for beginn in range(SCHICHT_STUNDEN):
        satz_beginn = 80 + rng.below(61) if je_beginn else None
        for laenge in SCHICHT_LAENGEN:
            if not zyklisch and beginn + laenge > SCHICHT_STUNDEN:
                continue
            satz = satz_beginn if je_beginn else 80 + rng.below(61)
            spalten.append([(beginn + k) % SCHICHT_STUNDEN for k in range(laenge)])
            kosten.append(laenge * satz)
    a = np.zeros((SCHICHT_STUNDEN, len(spalten)), dtype=np.int8)
    for j, stunden in enumerate(spalten):
        a[stunden, j] = 1
    return a, np.array(kosten, dtype=np.int64)


def _sts_binaer(d: int):
    """Steiner-Tripelsystem auf 2^d - 1 Punkten: die Tripel {x, y, x xor y} (projektive Geometrie über GF(2))."""
    tripel = {tuple(sorted((x - 1, y - 1, (x ^ y) - 1))) for x in range(1, 2**d) for y in range(x + 1, 2**d)}
    return 2**d - 1, sorted(tripel)


def _sts_verdreifachen(v: int, tripel):
    """Aus einem Steiner-Tripelsystem auf v Punkten eines auf 3v Punkten: drei Kopien, die senkrechten Tripel und je Tripel die sechs verdrehten."""
    neu = [tuple(x + i * v for x in t) for i in range(3) for t in tripel]
    neu += [(x, x + v, x + 2 * v) for x in range(v)]
    for t in tripel:
        neu += [(p, q + v, s + 2 * v) for p, q, s in itertools.permutations(t)]
    return 3 * v, neu


def sts(v: int):
    """Tripelliste eines Steiner-Tripelsystems auf v Punkten (v = 3, 7, 9, 15, 27, 45)."""
    if v == 3:
        return 3, [(0, 1, 2)]
    if v in (7, 15):
        return _sts_binaer(v.bit_length())
    if v in (9, 27, 45):
        return _sts_verdreifachen(*sts(v // 3))
    raise ValueError(f"für v = {v} ist hier kein System gebaut")


def steiner(v: int):
    """Element = Tripel, Menge = Punkt, Einheitskosten: gesucht sind möglichst wenige Punkte, die jedes Tripel treffen. Ohne Zufall."""
    v, tripel = sts(v)
    a = np.zeros((len(tripel), v), dtype=np.int8)
    for i, t in enumerate(tripel):
        a[i, list(t)] = 1
    return a, np.ones(v, dtype=np.int64)


def leiter(k: int):
    """Gebaute Falle für gierig: Spalte 0 = obere, Spalte 1 = untere Zeilenmenge (zusammen alles), Spalten 2 bis k+1 = C1 bis Ck mit 2^i Elementen,
    je zur Hälfte oben und unten. Gierig nimmt Ck, ..., C1 (k Mengen), zwei genügen. Einheitskosten."""
    if k < 1:
        raise ValueError("k muss mindestens 1 sein")
    spalten, oben_alle, unten_alle, nr = [], [], [], 0
    for i in range(1, k + 1):
        halb = 2 ** (i - 1)
        oben = list(range(nr, nr + halb))
        unten = list(range(nr + halb, nr + 2 * halb))
        nr += 2 * halb
        spalten.append(oben + unten)
        oben_alle += oben
        unten_alle += unten
    spalten = [oben_alle, unten_alle] + spalten
    a = np.zeros((nr, len(spalten)), dtype=np.int8)
    for j, elemente in enumerate(spalten):
        a[elemente, j] = 1
    return a, np.ones(len(spalten), dtype=np.int64)


def harmonisch_falle(n: int):
    """Gebaute Falle für die Garantie H(n), Kosten mit HARMONISCH_L ganzzahlig: Spalte k-1 deckt nur Element k-1 und kostet L/k (k = 1..n),
    Spalte n deckt alles und kostet 101 L/100. Gierig zahlt genau H(n) L, das Optimum ist 1,01 L."""
    if not 2 <= n <= 12:
        raise ValueError("n muss zwischen 2 und 12 liegen")
    a = np.zeros((n, n + 1), dtype=np.int8)
    for k in range(1, n + 1):
        a[k - 1, k - 1] = 1
    a[:, n] = 1
    c = np.array([HARMONISCH_L // k for k in range(1, n + 1)] + [101 * HARMONISCH_L // 100], dtype=np.int64)
    return a, c


# Messfamilien: Schlüssel -> Erzeuger mit der Instanznummer i
FAMILIEN = {
    "zufall_kosten": lambda i: zufall(i, 200, 1000, 0.02, False),
    "zufall_eins": lambda i: zufall(i, 100, 500, 0.04, True),
    "kreise_eins": lambda i: kreise(i, 300, 150, 1200, True),
    "kreise_kosten": lambda i: kreise(i, 300, 150, 1200, False),
    "schichten_linear": lambda i: schichten(i, False),
    "schichten_zyklisch": lambda i: schichten(i, True),
    "steiner": lambda i: steiner(STEINER_V[i]),
}
ZUSATZ = {
    "stundensatz_linear": lambda i: schichten(i, False, je_beginn=True),
    "stundensatz_zyklisch": lambda i: schichten(i, True, je_beginn=True),
}


def erzeuge(familie: str, i: int):
    """Instanz i der Familie (Messfamilie oder Zusatz)."""
    return (FAMILIEN if familie in FAMILIEN else ZUSATZ)[familie](i)


def test_instanzen(familie: str) -> tuple[int, ...]:
    """Nummern der Test-Instanzen: 0 bis 29, bei den Steiner-Systemen 0 bis 3 (v = 9, 15, 27, 45)."""
    return tuple(range(len(STEINER_V))) if familie == "steiner" else TEST_INSTANZEN


def abstimm_instanzen(familie: str) -> tuple[int, ...]:
    """Getrennte Instanzen zum Abstimmen von Einstellungen; für die Steiner-Systeme gibt es keine."""
    return () if familie == "steiner" else ABSTIMM_INSTANZEN


def laufseed(i: int, lauf: int) -> int:
    """Zufalls-Seed des Zufallslaufs `lauf` auf der Instanz i."""
    return 1_000_000 * (i + 1) + lauf
