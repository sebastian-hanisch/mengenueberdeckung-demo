"""Exakte Lösung der Mengenüberdeckung als ganzzahliges Programm mit HiGHS (`scipy.optimize.milp`).

`bewiesen` heißt: HiGHS meldet Status 0 bei `mip_rel_gap=0`, die gelieferte Auswahl deckt alle Elemente und ihr Wert passt zum Zielwert.
`wahl is None` heißt nur "keine Lösung geliefert", nie "unlösbar" (das wäre allein Status 2)."""

from dataclasses import dataclass

import numpy as np

from mgu_kern import kosten, pruefe_auswahl


@dataclass(frozen=True)
class Ergebnis:
    status: int
    bewiesen: bool
    wahl: list[int] | None
    wert: int | None
    schranke: float | None           # untere Schranke des Suchbaums, falls HiGHS sie meldet
    knoten: int | None


def exakt(a: np.ndarray, c: np.ndarray, zeitlimit: float | None = None, knotenlimit: int | None = None) -> Ergebnis:
    """Kleinste Kosten einer Überdeckung. Die Apps setzen kein Zeitlimit (nicht wiederholbar); nur Erzeugerskripte dürfen es."""
    from scipy import optimize, sparse

    optionen: dict = {"mip_rel_gap": 0.0}
    if zeitlimit is not None:
        optionen["time_limit"] = float(zeitlimit)
    if knotenlimit is not None:
        optionen["node_limit"] = int(knotenlimit)
    res = optimize.milp(c.astype(np.float64), constraints=optimize.LinearConstraint(sparse.csr_matrix(a.astype(np.float64)), lb=1.0),
                        integrality=np.ones(a.shape[1]), bounds=optimize.Bounds(0, 1), options=optionen)
    wahl, wert = None, None
    if res.x is not None:
        wahl = [int(j) for j in np.flatnonzero(res.x > 0.5)]
        if pruefe_auswahl(a, wahl):
            wert = kosten(c, wahl)
        else:
            wahl = None
    bewiesen = res.status == 0 and wert is not None and abs(float(res.fun) - wert) <= 0.5
    schranke = getattr(res, "mip_dual_bound", None)
    knoten = getattr(res, "mip_node_count", None)
    return Ergebnis(int(res.status), bool(bewiesen), wahl, wert, None if schranke is None else float(schranke), None if knoten is None else int(knoten))
