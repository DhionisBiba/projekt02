"""Testet e cilësisë — Java 3.

Përdorin VETËM tests/fixtures/synthetic_quality_cases.csv (rekorde të sajuara, jo GBIF).
Testi i fundit kontrollon skedarët realë te data/raw/ kundrejt manifestit, nëse ekzistojnë.
"""
import csv
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from app.data_preview import for_app, map_layer  # noqa: E402
from quality.validate import assign_status, find_duplicate_candidates, flow_counts  # noqa: E402

FIXTURE = ROOT / "tests" / "fixtures" / "synthetic_quality_cases.csv"


@pytest.fixture
def rows():
    with open(FIXTURE, encoding="utf-8") as fh:
        data = list(csv.DictReader(fh))
    assert all(r["synthetic"] == "TRUE" for r in data)  # siguri: kurrë të dhëna reale këtu
    return data


@pytest.fixture
def checked(rows):
    return assign_status(rows)


def by_case(checked, text):
    return next(r for r in checked if text in r["case"])


# --- 1. Data e pavlefshme ------------------------------------------------------------
def test_invalid_dates(checked):
    assert by_case(checked, "muaji 13")["primary_exclusion_reason"] == "invalid_date"
    assert by_case(checked, "të ardhmen")["primary_exclusion_reason"] == "invalid_date"
    mism = by_case(checked, "eventDate (2020)")
    assert mism["validation_status"] == "warning" and "year_mismatch" in mism["review_flags"]


# --- 2. Koordinata bosh ose jashtë intervalit --------------------------------------------
def test_missing_and_out_of_range_coordinates(checked):
    assert by_case(checked, "koordinata bosh")["primary_exclusion_reason"] == "missing_coordinates"
    assert by_case(checked, "jashtë intervalit")["primary_exclusion_reason"] == "coordinates_out_of_range"
    zero = by_case(checked, "(0 0)")
    assert zero["primary_exclusion_reason"] == "zero_coordinate"
    assert "geospatial_issue" in zero["exclusion_reasons"]          # të gjithë flamujt ruhen
    assert by_case(checked, "gjeohapësinor")["primary_exclusion_reason"] == "geospatial_issue"
    # rekordet pa koordinata nuk hyjnë gabimisht në hartë
    import pandas as pd
    df = pd.DataFrame(checked)
    for c in ("lat", "lon", "year"):
        df[c] = pd.to_numeric(df[c], errors="coerce")
    assert df.loc[df["lat"].isna()].shape[0] > 0
    assert map_layer(for_app(df))["lat"].notna().all()


# --- 3. Dublikatë me të njëjtin ID ----------------------------------------------------------
def test_duplicate_same_id(checked):
    syn1 = [r for r in checked if r["gbif_id"] == "SYN-001"]
    assert len(syn1) == 2
    assert syn1[0]["validation_status"] == "ok"                     # shfaqja e parë mbahet
    assert syn1[1]["primary_exclusion_reason"] == "duplicate_id"    # e dyta përjashtohet


# --- 4. I njëjti emër + datë, ID të ndryshme → NUK bashkohen ---------------------------------
def test_same_name_date_different_ids_not_merged(rows, checked):
    a, b = by_case(checked, "si SYN-009"), by_case(checked, "si SYN-008")
    assert a["validation_status"] != "excluded" and b["validation_status"] != "excluded"
    assert "possible_duplicate" in a["review_flags"] and "possible_duplicate" in b["review_flags"]
    pairs = {(c["gbif_id_a"], c["gbif_id_b"]) for c in find_duplicate_candidates(rows)}
    assert ("SYN-008", "SYN-009") in pairs
    assert len(checked) == len(rows)                                # asnjë rresht nuk u hoq ose u bashkua


# --- Shtesë: flow_counts pa dyfishim dhe raw i pandryshuar ------------------------------------
def test_flow_counts_one_primary_reason(checked):
    multi = by_case(checked, "disa probleme")
    assert multi["primary_exclusion_reason"] == "invalid_date"
    assert "uncertainty_gt_max" in multi["exclusion_reasons"]       # arsyeja e dytë ruhet
    f = {(x["stage"], x["reason"]): x["n"] for x in flow_counts(checked)}
    n_raw, n_excl, n_ret = f[("1_raw", "all")], f[("2_excluded", "TOTAL")], f[("5_retained", "all")]
    assert n_raw == len(checked) == n_ret + n_excl
    assert f[("check", "N_raw == N_retained + N_excluded")] == 1
    assert n_excl == sum(v for (s, r), v in f.items() if s == "2_excluded" and r != "TOTAL")


def test_raw_files_match_manifest():
    manifest = ROOT / "data" / "raw" / "manifest.json"
    if not manifest.exists():
        pytest.skip("data/raw/manifest.json nuk ekziston ende (ekzekuto download.py)")
    m = json.loads(manifest.read_text(encoding="utf-8"))
    pages = [p for q in m["queries"] for p in q.get("pages", []) if p.get("status") == "ok"]
    assert pages
    for p in pages:
        assert hashlib.sha256((ROOT / p["file"]).read_bytes()).hexdigest() == p["sha256"], p["file"]
