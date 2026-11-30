"""Erzeugt und prüft mgu_tabellen.json (eingefrorene Optima, LP-Bezugswerte, Messzeilen je Instanz, Familienzeilen).

    python tools/mgu_make_tables.py                 # neu rechnen (Optima mit HiGHS, LP, 200 Zufallsläufe je Instanz); behält vorhandene Gegenproben
    python tools/mgu_make_tables.py --gegenprobe    # zweites Verfahren: CP-SAT (nur requirements-dev.txt) für jedes eingefrorene Optimum
    python tools/mgu_make_tables.py --check         # gespeicherte Datei gegen eine Neurechnung prüfen (ohne CP-SAT)

Höchstens vier Teilprozesse. Zeitgrenzen gibt es nur bei CP-SAT in diesem Werkzeug; die App und die Tests setzen keine."""

import argparse
import json
import math
import platform
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402

import mgu_constants as C  # noqa: E402
import mgu_evaluation as ev  # noqa: E402
import mgu_exakt as X  # noqa: E402
import mgu_instanzen as I  # noqa: E402
import mgu_kern as K  # noqa: E402

PROZESSE = 4
CPSAT_SEKUNDEN = 20.0
CPSAT_ARBEITER = 8       # Threads eines einzigen Prozesses; mit nur zwei Arbeitern fehlt CP-SAT die LP-Schranke
ALLE_FAMILIEN = C.FAMILIEN + C.ZUSATZ


def lp_wert(a, c) -> float:
    """LP-Relaxation nur als Bezugszahl (die App rechnet kein LP)."""
    from scipy import optimize, sparse

    res = optimize.linprog(c.astype(float), A_ub=-sparse.csr_matrix(a.astype(float)), b_ub=-np.ones(a.shape[0]), bounds=(0, None), method="highs")
    assert res.status == 0, res.message
    return float(res.fun)


def auftraege():
    return [(f, i) for f in ALLE_FAMILIEN for i in I.test_instanzen(f)]


def rechne(auftrag):
    familie, i = auftrag
    a, c = I.erzeuge(familie, i)
    e = X.exakt(a, c)
    assert e.bewiesen, (familie, i, e.status)
    zeile = ev.messe_instanz(a, c, i)
    zeile.update({"opt": e.wert, "wahl": e.wahl, "status": e.status, "lp": lp_wert(a, c)})
    ev.pruefe_zeile(zeile)
    return familie, zeile


def cpsat(auftrag):
    """Zweitprüfung eines Optimums mit CP-SAT: findet es nichts Billigeres, und beweist es den Wert?"""
    familie, i, opt = auftrag
    from ortools.sat.python import cp_model

    a, c = I.erzeuge(familie, i)
    modell = cp_model.CpModel()
    x = [modell.new_bool_var(f"x{j}") for j in range(a.shape[1])]
    for z in range(a.shape[0]):
        modell.add_bool_or([x[j] for j in np.flatnonzero(a[z])])
    modell.minimize(sum(int(c[j]) * x[j] for j in range(a.shape[1])))
    loeser = cp_model.CpSolver()
    loeser.parameters.max_time_in_seconds = CPSAT_SEKUNDEN
    loeser.parameters.num_workers = CPSAT_ARBEITER
    status = loeser.status_name(loeser.solve(modell))
    wert = None
    if status in ("OPTIMAL", "FEASIBLE"):
        wahl = [j for j in range(a.shape[1]) if loeser.boolean_value(x[j])]
        assert K.pruefe_auswahl(a, wahl)
        wert = K.kosten(c, wahl)
        assert wert >= opt, (familie, i, "CP-SAT findet etwas Billigeres als das eingefrorene Optimum", wert, opt)
    schranke = int(math.ceil(loeser.best_objective_bound - 1e-6))
    assert schranke <= opt, (familie, i, "CP-SAT-Schranke über dem eingefrorenen Optimum", schranke, opt)
    if status == "OPTIMAL":
        assert wert == opt, (familie, i, wert, opt)
    return familie, i, {"status": status, "wert": wert, "schranke": schranke}


def familienzeilen(instanzen: dict) -> dict:
    return {f: ev.familienzeile(rows) for f, rows in instanzen.items()}


def schreibe(daten: dict) -> None:
    ev.TABELLEN_PFAD.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")


def erzeuge() -> None:
    import scipy

    alt = ev.lade_tabellen() if ev.TABELLEN_PFAD.exists() else None
    instanzen: dict[str, list] = {f: [None] * len(I.test_instanzen(f)) for f in ALLE_FAMILIEN}
    with ProcessPoolExecutor(max_workers=PROZESSE) as pool:
        for familie, zeile in pool.map(rechne, auftraege()):
            if alt:
                vorher = alt["instanzen"].get(familie, [])
                if len(vorher) > zeile["i"] and vorher[zeile["i"]].get("gegenprobe") and vorher[zeile["i"]]["opt"] == zeile["opt"]:
                    zeile["gegenprobe"] = vorher[zeile["i"]]["gegenprobe"]
            instanzen[familie][zeile["i"]] = zeile
            print(familie, zeile["i"], zeile["opt"], flush=True)
    meta = {"erzeugt_auf": platform.system(), "python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__,
            "laeufe": ev.LAEUFE_TABELLE}
    if alt and "cpsat" in alt.get("meta", {}):
        meta["cpsat"] = alt["meta"]["cpsat"]
    schreibe({"meta": meta, "instanzen": instanzen, "familien": familienzeilen(instanzen)})
    print("geschrieben:", ev.TABELLEN_PFAD.name)


def gegenprobe() -> None:
    import ortools

    daten = ev.lade_tabellen()
    liste = [(f, z["i"], z["opt"]) for f, rows in daten["instanzen"].items() for z in rows]
    for familie, i, ergebnis in map(cpsat, liste):      # ein Prozess nach dem anderen
        daten["instanzen"][familie][i]["gegenprobe"] = ergebnis
        print(familie, i, ergebnis, flush=True)
    daten["meta"]["cpsat"] = {"ortools": ortools.__version__, "sekunden_je_instanz": CPSAT_SEKUNDEN, "arbeiter": CPSAT_ARBEITER}
    schreibe(daten)
    for f, rows in daten["instanzen"].items():
        bewiesen = sum(z["gegenprobe"]["status"] == "OPTIMAL" for z in rows)
        print(f"{f}: CP-SAT beweist {bewiesen} von {len(rows)} Optima; nichts Billigeres in allen")


def naehe(a, b, rel=1e-9) -> bool:
    return math.isclose(a, b, rel_tol=rel, abs_tol=rel)


def vergleiche(neu, alt, pfad="", rel=1e-9) -> list[str]:
    """Rekursiv: ganze Zahlen, Texte und Struktur exakt, Gleitkomma mit relativer Toleranz."""
    if isinstance(neu, dict):
        if set(neu) != set(alt):
            return [f"{pfad}: andere Schlüssel {sorted(set(neu) ^ set(alt))}"]
        return [m for k in neu for m in vergleiche(neu[k], alt[k], f"{pfad}.{k}", rel)]
    if isinstance(neu, list):
        if len(neu) != len(alt):
            return [f"{pfad}: Länge {len(neu)} gegen {len(alt)}"]
        return [m for k, (x, y) in enumerate(zip(neu, alt)) for m in vergleiche(x, y, f"{pfad}[{k}]", rel)]
    if isinstance(neu, float) or isinstance(alt, float):
        return [] if naehe(float(neu), float(alt), rel) else [f"{pfad}: {neu} gegen {alt}"]
    return [] if neu == alt else [f"{pfad}: {neu!r} gegen {alt!r}"]


def pruefe() -> int:
    daten = ev.lade_tabellen()
    fehler: list[str] = []
    with ProcessPoolExecutor(max_workers=PROZESSE) as pool:
        for familie, neu in pool.map(rechne, auftraege()):
            alt = daten["instanzen"][familie][neu["i"]]
            a, c = I.erzeuge(familie, neu["i"])
            if not (K.pruefe_auswahl(a, alt["wahl"]) and K.kosten(c, alt["wahl"]) == alt["opt"]):
                fehler.append(f"{familie}[{neu['i']}]: gespeicherte Auswahl deckt nicht oder hat nicht den Wert")
            if neu["opt"] != alt["opt"]:
                fehler.append(f"{familie}[{neu['i']}]: Optimum {neu['opt']} gegen {alt['opt']}")
            if not naehe(neu["lp"], alt["lp"], 1e-6):
                fehler.append(f"{familie}[{neu['i']}]: LP {neu['lp']} gegen {alt['lp']}")
            if "gegenprobe" in alt:
                g = alt["gegenprobe"]
                if g["schranke"] > alt["opt"] or (g["wert"] is not None and g["wert"] < alt["opt"]) or (g["status"] == "OPTIMAL" and g["wert"] != alt["opt"]):
                    fehler.append(f"{familie}[{neu['i']}]: Gegenprobe widerspricht")
            schluessel = [k for k in neu if k not in ("opt", "wahl", "lp")]       # mehrere optimale Auswahlen sind möglich
            fehler += vergleiche({k: neu[k] for k in schluessel}, {k: alt[k] for k in schluessel}, f"{familie}[{neu['i']}]")
    fehler += vergleiche(familienzeilen(daten["instanzen"]), daten["familien"], "familien")
    for f in fehler[:40]:
        print(f)
    print(f"--check: {len(auftraege())} Instanzen, {len(fehler)} Abweichungen")
    return 1 if fehler else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    gruppe = parser.add_mutually_exclusive_group()
    gruppe.add_argument("--check", action="store_true")
    gruppe.add_argument("--gegenprobe", action="store_true")
    argumente = parser.parse_args()
    if argumente.check:
        sys.exit(pruefe())
    gegenprobe() if argumente.gegenprobe else erzeuge()
