import numpy as np
import openpyxl
import pytest

from enrolfc import ingest
from enrolfc.hierarchy import BOTTOM


def test_long_table_round_trip(workbooks, bottom):
    path = ingest.find_file(workbooks, "provider-based-enrolments-*.xlsx")
    long = ingest.read_long_table(path, "ENR.2")
    assert long.year.tolist() == list(bottom.index)
    got = ingest.to_bottom(long, 1999)
    np.testing.assert_allclose(got.to_numpy(), bottom[list(BOTTOM)].to_numpy())


def test_find_file_ignores_case(workbooks):
    p = ingest.find_file(workbooks, "provider-based-equivalent-full-time-students-*.xlsx")
    assert p.name.startswith("Provider-based")


def test_find_file_missing(tmp_path):
    with pytest.raises(FileNotFoundError, match="data/README.md"):
        ingest.find_file(tmp_path, "nothing-*.xlsx")


def test_changed_layout_is_refused(workbooks):
    path = workbooks / "provider-based-enrolments-2018.xlsx"
    wb = openpyxl.load_workbook(path)
    wb["ENR.2"]["C2"] = "Students"
    wb.save(path)
    with pytest.raises(ingest.LayoutError, match="column headers"):
        ingest.read_long_table(path, "ENR.2")


def test_additivity_within_rounding(workbooks):
    long = ingest.read_long_table(workbooks / "provider-based-enrolments-2018.xlsx", "ENR.2")
    gaps = ingest.additivity(long)
    assert gaps["public"] == 0 and gaps["all"] == 0


def test_bottom_rejects_non_positive(workbooks):
    long = ingest.read_long_table(workbooks / "provider-based-enrolments-2018.xlsx", "ENR.2")
    long.loc[3, "domestic_all"] = long.loc[3, "domestic_public"]  # PTE would be zero
    with pytest.raises(ingest.LayoutError, match="Non-positive"):
        ingest.to_bottom(long, 1999)


def test_participation_uses_provider_rows(workbooks):
    p = ingest.read_participation(workbooks / "Participation-rates-2003-2018.xlsx")
    assert set(p.age_group) == set(ingest.AGE_GROUPS) | {"Total"}
    assert np.allclose(p.rate, 0.1)  # the 'Tertiary providers only' rows, not 'Total'


def test_ingest_writes_manifest(settings):
    m = ingest.ingest(settings)
    assert m["years"]["headcount"] == [1999, 2018]
    assert set(m["files"]) == {"headcount", "efts", "participation"}
    panel = ingest.load_bottom(settings)
    assert list(panel["efts"].columns) == list(BOTTOM)
