"""Paths and study settings, in one place so every number in the reports can be traced."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    raw_dir: Path = field(
        default_factory=lambda: Path(os.environ.get("EFC_RAW", ROOT / "data" / "raw"))
    )
    processed_dir: Path = ROOT / "data" / "processed"
    reports_dir: Path = ROOT / "reports"

    # File name patterns (case-insensitive), so a re-issued "-v2" workbook still matches.
    enrolments_pattern: str = "provider-based-enrolments-*.xlsx"
    efts_pattern: str = "provider-based-equivalent-full-time-students-*.xlsx"
    participation_pattern: str = "participation-rates-*.xlsx"

    # Private training establishments were first collected in 1999 (ENR.2 note 4),
    # so the full provider hierarchy starts then.
    first_year: int = 1999

    # Rolling-origin design: the first forecast origin leaves ten years for fitting.
    first_origin: int = 2008
    horizon: int = 5

    # Years affected by the COVID-19 border closure and its aftermath.
    covid_years: tuple[int, ...] = (2020, 2021, 2022)

    # An empirical interval needs at least this many past errors at a horizon.
    min_errors: int = 8

    levels: tuple[int, ...] = (80, 95)

    @property
    def figures_dir(self) -> Path:
        return self.reports_dir / "figures"


SETTINGS = Settings()
