#!/usr/bin/env python3
"""ETL v0 — hapi 2: nga data/raw te data/processed/preview_v0.csv (Java 3).

Çfarë bën:
  1. Lexon data/raw/manifest.json dhe kontrollon SHA-256 e çdo skedari raw.
     Nëse një skedar raw është ndryshuar, ndalon (raw nuk prekej kurrë).
  2. Rrafshon çdo rekord GBIF në një rresht sipas data_contract.md.
  3. Shton statusin e validimit nga src/quality/validate.py.
  4. Shkruan VETËM kopjen e punës: data/processed/preview_v0.csv
     + data/processed/preview_v0.meta.json (transformimet, burimi, fushat jo të disponueshme).

Transformimet (të gjitha të dokumentuara edhe te meta.json):
  - riemërtim fushash (p.sh. gbifID → gbif_id, decimalLatitude → lat)
  - issues (listë) → tekst me ";"
  - media (listë) → n_media (numri) + media_licenses (";")
  - datasetName që mungon → plotësohet nga manifest["datasets"] (burimi shënohet te dataset_name_source)
  - recordedBy → recorded_by_hash (12 shenjat e para të SHA-256), që emrat e vrojtuesve të mos
    kopjohen në skedarin e punës, por dublikatat ndërburimore të mund të krahasohen
  - shtohen: area_id, taxon_query, source_file, validation_status, primary_exclusion_reason,
    exclusion_reasons, review_flags
  - asnjë vlerë nuk korrigjohet ose nuk sajohet; ajo që mungon mbetet bosh.

Përdorimi:
    python src/ingest/normalize.py
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from quality.validate import assign_status  # noqa: E402

PREVIEW_COLUMNS = [
    "gbif_id", "occurrence_id", "dataset_key", "dataset_name", "dataset_name_source",
    "basis_of_record", "occurrence_status",
    "scientific_name", "taxon_rank", "order", "family", "genus", "iucn_category",
    "event_date", "year", "month",
    "lat", "lon", "coord_uncertainty_m", "country_code",
    "issues", "record_license", "n_media", "media_licenses", "recorded_by_hash",
    "area_id", "taxon_query", "source_file",
    "validation_status", "primary_exclusion_reason", "exclusion_reasons", "review_flags",
]

RENAMES = {
    "gbifID": "gbif_id", "occurrenceID": "occurrence_id", "datasetKey": "dataset_key",
    "datasetName": "dataset_name", "basisOfRecord": "basis_of_record", "occurrenceStatus": "occurrence_status",
    "scientificName": "scientific_name", "taxonRank": "taxon_rank", "order": "order", "family": "family",
    "genus": "genus", "iucnRedListCategory": "iucn_category", "eventDate": "event_date", "year": "year",
    "month": "month", "decimalLatitude": "lat", "decimalLongitude": "lon",
    "coordinateUncertaintyInMeters": "coord_uncertainty_m", "countryCode": "country_code", "license": "record_license",
}


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def flatten(rec: dict, area_id: str, taxon: str, source_file: str, datasets: dict) -> dict:
    row = {new: rec.get(old) for old, new in RENAMES.items()}
    if row["gbif_id"] is None and rec.get("key") is not None:
        row["gbif_id"] = rec.get("key")
    row["dataset_name_source"] = "record" if row.get("dataset_name") else ""
    if not row.get("dataset_name") and row.get("dataset_key") in datasets:
        title = datasets[row["dataset_key"]].get("title")
        if title:
            row["dataset_name"], row["dataset_name_source"] = title, "gbif_dataset_api"
    row["issues"] = ";".join(rec.get("issues") or [])
    media = rec.get("media") or []
    row["n_media"] = len(media)
    row["media_licenses"] = ";".join(sorted({m.get("license") for m in media if m.get("license")}))
    rb = rec.get("recordedBy")
    row["recorded_by_hash"] = hashlib.sha256(str(rb).strip().lower().encode()).hexdigest()[:12] if rb else ""
    row.update({"area_id": area_id, "taxon_query": taxon, "source_file": source_file})
    return row


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", default="data/raw")
    ap.add_argument("--out", default="data/processed/preview_v0.csv")
    args = ap.parse_args()

    raw_dir = ROOT / args.raw
    mpath = raw_dir / "manifest.json"
    if not mpath.exists():
        print("Nuk u gjet data/raw/manifest.json. Ekzekuto më parë: python src/ingest/download.py")
        return 1
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    datasets = manifest.get("datasets", {})

    rows: list[dict] = []
    checked = 0
    for q in manifest["queries"]:
        for page in q.get("pages", []):
            if page.get("status") != "ok":
                continue
            f = ROOT / page["file"]
            if sha256_file(f) != page["sha256"]:
                print(f"GABIM: {page['file']} nuk përputhet me hash-in e manifestit. Raw është ndryshuar — ndalova.")
                return 2
            checked += 1
            payload = json.loads(f.read_text(encoding="utf-8"))
            for rec in payload.get("results") or []:
                rows.append(flatten(rec, q["area_id"], q["taxon"], page["file"], datasets))

    rows = assign_status(rows, rules=None)
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=PREVIEW_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    unavailable = {c: sum(1 for r in rows if r.get(c) in (None, "")) for c in PREVIEW_COLUMNS}
    meta = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "script": "src/ingest/normalize.py",
        "source_manifest": "data/raw/manifest.json",
        "source_manifest_sha256": sha256_file(mpath),
        "raw_files_hash_checked": checked,
        "n_rows": len(rows),
        "output": args.out,
        "output_sha256": sha256_file(out),
        "transformations": [
            "riemërtim fushash sipas data_contract.md (gbifID→gbif_id, decimalLatitude→lat, …)",
            "issues: listë → tekst me ';'",
            "media: listë → n_media + media_licenses",
            "dataset_name: nga rekordi; nëse mungon, nga GBIF /dataset/{key} (dataset_name_source)",
            "recordedBy → recorded_by_hash (SHA-256, 12 shenja); emri nuk kopjohet",
            "shtohen area_id, taxon_query, source_file",
            "shtohen validation_status, primary_exclusion_reason, exclusion_reasons, review_flags (src/quality/validate.py)",
            "asnjë vlerë nuk korrigjohet; vlerat që mungojnë mbeten bosh",
        ],
        "empty_values_per_column": unavailable,
        "validation_status_counts": dict(Counter(r["validation_status"] for r in rows)),
    }
    out.with_suffix(".meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    s = meta["validation_status_counts"]
    print(f"U shkrua: {args.out}  ({len(rows)} rreshta; {checked} skedarë raw të kontrolluar me hash)")
    print(f"  ok={s.get('ok', 0)}  warning={s.get('warning', 0)}  excluded={s.get('excluded', 0)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
