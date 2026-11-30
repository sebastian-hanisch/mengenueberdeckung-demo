"""Gemeinsame Fixtures: Mini-Instanzen, an denen jede Einheit von Hand geprüft wird."""

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))


def matrix(m, mengen):
    """a (m x n, int8) aus einer Liste von Element-Mengen (Elemente ab 0)."""
    a = np.zeros((m, len(mengen)), dtype=np.int8)
    for j, elemente in enumerate(mengen):
        a[list(elemente), j] = 1
    return a


@pytest.fixture
def mini():
    """Elemente 0..3, Mengen {0,1}, {0,2}, {0,3}, {1,2}, Kosten 1 (vier Mengen mit Gleichstand; Optimum 2)."""
    return matrix(4, [(0, 1), (0, 2), (0, 3), (1, 2)]), np.ones(4, dtype=np.int64)


@pytest.fixture(scope="session")
def tabellen():
    import mgu_evaluation as ev

    return ev.lade_tabellen()
