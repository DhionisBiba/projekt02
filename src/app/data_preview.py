#!/usr/bin/env python3
"""Prova e shtresës së të dhënave për aplikacionin (Java 3).

Lexon data/processed/preview_v0.csv, kontrollon kolonat e kërkuara, shfaq numrat dhe
shpërndarjet elementare (zonë / vit / takson) dhe provon filtrat bazë.
NUK ndërton hartë apo grafikë (ato vijnë më vonë).

Rregulla që aplikacioni duhet t'i ruajë që tani:
  - rekordet "excluded" nuk shfaqen;
  - rekordet pa koordinata nuk hyjnë në shtresën e hartës;
  - taksonet e ndjeshme (IUCN VU/EN/CR) nuk shfaqen si pika të sakta (koordinatat rrumbullakosen ~1 km).

Përdorimi:
    python src/app/data_preview.py
    python src/app/data_preview.py --area llogara --year-from 2020 --order Lepidoptera
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]

REQUIRED_COLUMNS = [
    "gbif_id", "dataset_key", "scientific_name", "taxon_rank", "order", "event_date", "year",
    "lat", "lon", "coord_uncertainty_m", "area_id", "validation_status", "iucn_category",
]
SENSITIVE_IUCN = {"VU", "EN", "CR", "VULNERABLE", "ENDANGERED", "CRITICALLY_ENDANGERED"}


class MissingColumnsError(ValueError):
    pass


def load_preview(path: str | Path) -> pd.DataFrame:
    df = pd.read_csv(path, dtype={"gbif_id": "string", "occurrence_id": "string"})
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise MissingColumnsError(f"Mungojnë kolonat e kërkuara: {', '.join(missing)}")
    return df


def for_app(df: pd.DataFrame) -> pd.DataFrame:
    """Vetëm rekordet që mund të shfaqen (ok + warning). Kopje, jo pamje e df-së."""
    return df.loc[df["validation_status"] != "excluded"].copy()


def apply_filters(df: pd.DataFrame, area: str | None = None, year_from: int | None = None,
                  year_to: int | None = None, order: str | None = None) -> pd.DataFrame:
    m = pd.Series(True, index=df.index)
    if area:
        m &= df["area_id"] == area
    if year_from is not None:
        m &= df["year"] >= year_from
    if year_to is not None:
        m &= df["year"] <= year_to
    if order:
        m &= df["order"] == order
    return df.loc[m].copy()


def map_layer(df: pd.DataFrame) -> pd.DataFrame:
    """Pikat për hartë: pa rekorde pa koordinata; taksonet e ndjeshme me koordinata të përgjithësuara."""
    pts = df.dropna(subset=["lat", "lon"]).copy()
    sens = pts["iucn_category"].fillna("").str.upper().isin(SENSITIVE_IUCN)
    pts.loc[sens, "lat"] = pts.loc[sens, "lat"].round(2)
    pts.loc[sens, "lon"] = pts.loc[sens, "lon"].round(2)
    pts["generalized"] = sens
    return pts[["gbif_id", "scientific_name", "lat", "lon", "area_id", "year", "generalized"]]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default=str(ROOT / "data" / "processed" / "preview_v0.csv"))
    ap.add_argument("--area")
    ap.add_argument("--year-from", type=int)
    ap.add_argument("--year-to", type=int)
    ap.add_argument("--order")
    args = ap.parse_args()

    try:
        df = load_preview(args.input)
    except FileNotFoundError:
        print("Nuk u gjet preview_v0.csv. Ekzekuto: python src/ingest/download.py && python src/ingest/normalize.py")
        return 1
    except MissingColumnsError as e:
        print(f"GABIM: {e}")
        return 2

    app = for_app(df)
    print(f"Rreshta gjithsej: {len(df)} · për aplikacionin (pa 'excluded'): {len(app)}")
    print("\nTabelë e vogël:")
    print(app[["gbif_id", "scientific_name", "event_date", "area_id", "validation_status"]].head(5).to_string(index=False))
    print("\nSipas zonës × grupit:")
    print(app.groupby(["area_id", "order"]).size().unstack(fill_value=0).to_string())
    print("\nSipas vitit (5 vitet me më shumë rekorde):")
    print(app["year"].value_counts().head(5).to_string())

    print("\nProva e filtrave:")
    tests = [
        ("Llogara", dict(area="llogara")),
        ("Divjakë-Karavasta, Odonata", dict(area="divjake_karavasta", order="Odonata")),
        ("2020–2025", dict(year_from=2020, year_to=2025)),
        ("Theth (zonë që nuk ekziston → bosh)", dict(area="theth")),
        ("para 2000 (jashtë periudhës → bosh)", dict(year_to=1999)),
    ]
    if args.area or args.year_from or args.year_to or args.order:
        tests.insert(0, ("Filtri yt", dict(area=args.area, year_from=args.year_from, year_to=args.year_to, order=args.order)))
    for label, kw in tests:
        r = apply_filters(app, **kw)
        note = "  ⚠️ asnjë rezultat — aplikacioni duhet të tregojë mesazh, jo gabim" if r.empty else ""
        print(f"  {label}: {len(r)}{note}")

    pts = map_layer(app)
    print(f"\nPika për hartë: {len(pts)} (pa koordinata të përjashtuara: {len(app) - len(pts)};"
          f" të përgjithësuara si të ndjeshme: {int(pts['generalized'].sum())})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
