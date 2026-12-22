"""Read the Education Counts workbooks into tidy tables.

The workbooks are formatted for people, not machines, so every reader checks the
layout it relies on and stops with a clear message if the Ministry changes it.
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .config import Settings
from .hierarchy import BOTTOM

LONG_SHEETS = {"headcount": "ENR.2", "efts": "EFT.1"}
LONG_COLUMNS = [
    "year",
    "domestic_public",
    "international_public",
    "total_public",
    "domestic_all",
    "international_all",
    "total_all",
]
AGE_GROUPS = ["Under 18 years", "18-19 years", "20-24 years", "25-39 years", "40 years & over"]


class LayoutError(ValueError):
    """The workbook does not have the layout this reader expects."""


def find_file(raw_dir: Path, pattern: str) -> Path:
    """Return the single file in raw_dir matching pattern, ignoring case."""
    hits = [p for p in Path(raw_dir).iterdir() if fnmatch.fnmatch(p.name.lower(), pattern)]
    if not hits:
        raise FileNotFoundError(
            f"No file matching '{pattern}' in {raw_dir}. See data/README.md for downloads."
        )
    if len(hits) > 1:
        names = ", ".join(sorted(p.name for p in hits))
        raise FileNotFoundError(f"More than one file matches '{pattern}': {names}")
    return hits[0]


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_long_table(path: Path, sheet: str) -> pd.DataFrame:
    """Read ENR.2 or EFT.1: one row per year, public providers and all providers."""
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    col1 = raw.iloc[:, 1].astype(str).str.strip()
    hits = col1.index[col1 == "Year"]
    if len(hits) == 0:
        raise LayoutError(f"{sheet}: no 'Year' header in column B")
    hdr = hits[0]

    labels = [str(x).strip().lower() for x in raw.iloc[hdr, 2:8]]
    if labels != ["domestic", "international", "total"] * 2:
        raise LayoutError(f"{sheet}: unexpected column headers {labels}")
    group = [str(x).strip().lower() for x in raw.iloc[hdr + 1, [2, 5]]]
    if not (group[0].startswith("public providers") and group[1].startswith("public and private")):
        raise LayoutError(f"{sheet}: unexpected provider groups {group}")

    body = raw.iloc[hdr + 2 :, 1:8].copy()
    body.columns = LONG_COLUMNS
    body["year"] = pd.to_numeric(body["year"], errors="coerce")
    body = body[body["year"].notna()].copy()
    body = body.apply(pd.to_numeric, errors="coerce")
    body["year"] = body["year"].astype(int)
    if body["year"].duplicated().any() or not body["year"].is_monotonic_increasing:
        raise LayoutError(f"{sheet}: years are not unique and increasing")
    return body.reset_index(drop=True)


def additivity(long: pd.DataFrame) -> dict[str, float]:
    """Largest gap between domestic + international and the published total.

    Counts are rounded to the nearest 5 independently, so gaps of up to 10 are expected.
    """
    d = long.dropna(subset=["domestic_public", "domestic_all"])
    gap_pub = (d.domestic_public + d.international_public - d.total_public).abs().max()
    gap_all = (d.domestic_all + d.international_all - d.total_all).abs().max()
    return {"public": float(gap_pub), "all": float(gap_all)}


def to_bottom(long: pd.DataFrame, first_year: int) -> pd.DataFrame:
    """The four bottom-level series: residency by provider type.

    Private training establishments (PTEs) are all providers minus public providers.
    Each input is rounded to the nearest 5, so a derived PTE value carries up to +/-5
    of rounding error.
    """
    d = long[long.year >= first_year].set_index("year")
    out = pd.DataFrame(
        {
            "domestic_public": d.domestic_public,
            "domestic_pte": d.domestic_all - d.domestic_public,
            "international_public": d.international_public,
            "international_pte": d.international_all - d.international_public,
        }
    )
    if out.isna().any().any():
        raise LayoutError("Missing values in the bottom-level series")
    if (out <= 0).any().any():
        raise LayoutError("Non-positive values in the bottom-level series")
    if list(out.columns) != list(BOTTOM):
        raise LayoutError("Bottom-level columns out of order")
    if not np.array_equal(out.index.values, np.arange(first_year, out.index.max() + 1)):
        raise LayoutError("Years are not consecutive")
    return out.astype(float)


def read_participation(path: Path) -> pd.DataFrame:
    """Domestic participation rates at tertiary providers, by age group, 2003 onwards.

    Uses 'Tertiary providers only' so the numerator matches the provider-based
    enrolment tables (the 'Total' subsector also counts workplace-based trainees).
    """
    raw = pd.read_excel(path, sheet_name="ppn rate 1", header=None)
    is_hdr = raw.apply(lambda r: "Subsector" in [str(v).strip() for v in r.values], axis=1)
    if not is_hdr.any():
        raise LayoutError("ppn rate 1: no 'Subsector' header row")
    hdr = is_hdr.idxmax()
    names = []
    for v in raw.iloc[hdr]:
        if isinstance(v, (int, float)) and not pd.isna(v):
            names.append(int(v))
        else:
            names.append(str(v).strip())
    df = raw.iloc[hdr + 1 :].copy()
    df.columns = names
    keep = (
        (df["Subsector"] == "Tertiary providers only")
        & (df["Level/type of study"] == "Total of formal qualifications")
        & (df["Ethnic group"] == "Total")
        & (df["Gender"] == "Total")
    )
    t = df[keep]
    missing = set(AGE_GROUPS + ["Total"]) - set(t["Age group"])
    if missing:
        raise LayoutError(f"ppn rate 1: missing age groups {sorted(missing)}")
    years = [c for c in names if isinstance(c, int)]
    long = t.melt(id_vars=["Age group"], value_vars=years, var_name="year", value_name="rate")
    long = long.rename(columns={"Age group": "age_group"})
    long["year"] = long["year"].astype(int)
    long["rate"] = pd.to_numeric(long["rate"], errors="coerce")
    return long.sort_values(["age_group", "year"]).reset_index(drop=True)


def ingest(settings: Settings) -> dict:
    """Read all workbooks, write tidy CSVs to data/processed and return a manifest."""
    files = {
        "headcount": find_file(settings.raw_dir, settings.enrolments_pattern),
        "efts": find_file(settings.raw_dir, settings.efts_pattern),
        "participation": find_file(settings.raw_dir, settings.participation_pattern),
    }
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    manifest: dict = {"files": {}, "additivity": {}, "years": {}}
    frames = []
    for measure, sheet in LONG_SHEETS.items():
        long = read_long_table(files[measure], sheet)
        long.to_csv(settings.processed_dir / f"{measure}_long.csv", index=False)
        bottom = to_bottom(long, settings.first_year)
        b = bottom.reset_index().melt(id_vars="year", var_name="series", value_name="value")
        b.insert(0, "measure", measure)
        frames.append(b)
        manifest["additivity"][measure] = additivity(long)
        manifest["years"][measure] = [int(bottom.index.min()), int(bottom.index.max())]
    pd.concat(frames).to_csv(settings.processed_dir / "bottom.csv", index=False)

    part = read_participation(files["participation"])
    part.to_csv(settings.processed_dir / "participation.csv", index=False)

    for key, path in files.items():
        manifest["files"][key] = {"name": path.name, "sha256": sha256(path)}
    (settings.processed_dir / "manifest.json").write_text(json.dumps(manifest, indent=2))
    return manifest


def load_bottom(settings: Settings) -> dict[str, pd.DataFrame]:
    """Bottom-level series per measure, years as the index."""
    path = settings.processed_dir / "bottom.csv"
    if not path.exists():
        raise FileNotFoundError("Run `efc ingest` first.")
    df = pd.read_csv(path)
    out = {}
    for measure, g in df.groupby("measure"):
        out[measure] = g.pivot(index="year", columns="series", values="value")[list(BOTTOM)]
    return out
