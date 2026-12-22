"""The grouped hierarchy: residency crossed with provider type.

    total
    |-- domestic        = domestic_public + domestic_pte
    |-- international   = international_public + international_pte
    |-- public          = domestic_public + international_public
    |-- pte             = domestic_pte + international_pte
    `-- four bottom-level series

The structure is grouped rather than strictly nested: the same bottom series add up
along two paths, so forecasts must agree with both.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

BOTTOM = ("domestic_public", "domestic_pte", "international_public", "international_pte")
AGGREGATES = ("total", "domestic", "international", "public", "pte")
SERIES = AGGREGATES + BOTTOM

LABELS = {
    "total": "Total",
    "domestic": "Domestic",
    "international": "International",
    "public": "Public providers",
    "pte": "Private training establishments",
    "domestic_public": "Domestic, public",
    "domestic_pte": "Domestic, PTE",
    "international_public": "International, public",
    "international_pte": "International, PTE",
}

_ROWS = {
    "total": (1, 1, 1, 1),
    "domestic": (1, 1, 0, 0),
    "international": (0, 0, 1, 1),
    "public": (1, 0, 1, 0),
    "pte": (0, 1, 0, 1),
}


def summing_matrix() -> np.ndarray:
    """S such that all series = S @ bottom series, rows in SERIES order."""
    top = np.array([_ROWS[a] for a in AGGREGATES], dtype=float)
    return np.vstack([top, np.eye(len(BOTTOM))])


def aggregate(bottom: pd.DataFrame) -> pd.DataFrame:
    """All nine series from the four bottom series (years as the index)."""
    s = summing_matrix()
    values = bottom[list(BOTTOM)].to_numpy() @ s.T
    return pd.DataFrame(values, index=bottom.index, columns=list(SERIES))
