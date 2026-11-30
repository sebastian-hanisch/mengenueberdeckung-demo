"""Untere Schranken ohne LP-Löser: Preise je Element, die dual zulässig sind.

Preise y (je Element) sind dual zulässig, wenn y >= 0 ist und keine Menge billiger ist als die Preise ihrer Elemente zusammen. Dann ist die Summe
der Preise höchstens so groß wie die Kosten jeder Überdeckung (schwache Dualität), und man kann das Menge für Menge nachzählen."""

import math

import numpy as np


def ueberzahlung(a: np.ndarray, c: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Je Menge die Preissumme ihrer Elemente geteilt durch ihre Kosten (über 1: die Menge wird überzahlt)."""
    return (a.astype(np.float64).T @ y) / c


def alpha(a: np.ndarray, c: np.ndarray, y: np.ndarray) -> float:
    """Größte Überzahlung."""
    return float(ueberzahlung(a, c, y).max())


def pruefe_dual(a: np.ndarray, c: np.ndarray, y: np.ndarray, tol: float = 1e-9) -> bool:
    """Unabhängiger Prüfer: y >= 0 und jede Menge mindestens so teuer wie ihre Preise."""
    if (np.asarray(y) < -tol).any():
        return False
    return bool((a.astype(np.float64).T @ y <= c + tol).all())


def preise_geteilt(a: np.ndarray, c: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Lehrbuchfassung (Dual Fitting): alle Preise durch dieselbe Zahl alpha teilen."""
    return y / alpha(a, c, y)


def preise_einzeln(a: np.ndarray, c: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Eigene Fassung: jeden Preis nur durch die größte Überzahlung (mindestens 1) der Mengen teilen, in denen sein Element liegt."""
    beta = np.maximum(1.0, ueberzahlung(a, c, y))
    teiler = np.where(a > 0, beta[None, :], 1.0).max(axis=1)
    return y / teiler


def auffuellen(a: np.ndarray, c: np.ndarray, y: np.ndarray | None = None) -> np.ndarray:
    """Der Reihe nach (Element-Index) jeden Preis anheben, bis eine seiner Mengen dicht ist (Spielraum 0). Von lauter Nullen aus."""
    m = a.shape[0]
    y = np.zeros(m) if y is None else np.array(y, dtype=np.float64)
    spielraum = c - a.astype(np.float64).T @ y
    for i in range(m):
        spalten = np.flatnonzero(a[i])
        d = spielraum[spalten].min()
        if d > 0:
            y[i] += d
            spielraum[spalten] -= d
    return y


def anteil(a: np.ndarray, c: np.ndarray) -> np.ndarray:
    """Anteilsschranke ohne jedes Verfahren: jedes Element bekommt die kleinsten 'Kosten je Element' unter seinen Mengen."""
    groesse = a.astype(np.int64).sum(axis=0)
    quotient = c / np.maximum(groesse, 1)
    return np.where(a > 0, quotient[None, :], np.inf).min(axis=1)


def harmonisch(d: int) -> float:
    """H(d) = 1 + 1/2 + ... + 1/d."""
    return sum(1.0 / k for k in range(1, int(d) + 1))


def aufgerundet(s: float) -> int:
    """Bei ganzzahligen Kosten darf eine Schranke aufgerundet werden. Einzige Stelle, an der 'die Schranke erreicht den Wert' entschieden wird."""
    return math.ceil(s - 1e-6)
