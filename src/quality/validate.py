#!/usr/bin/env python3
"""ETL v0 — kontrolli i cilësisë (Java 3).

Dy pjesë:
  1. Funksione të pastra (pa rrjet, pa skedarë) që përdoren nga normalize.py dhe nga testet:
     check_record(), assign_status(), find_duplicate_ids(), find_duplicate_candidates(), flow_counts().
  2. CLI që lexon data/processed/preview_v0.csv dhe shkruan:
     outputs/data_profile_v0.md, outputs/flow_counts_v0.csv,
     outputs/duplicate_candidates_v0.csv, outputs/coverage_by_area_v0.csv

Parimet:
  - Një GBIF issue flag sinjalizon nevojë për verifikim, jo përjashtim automatik
    (përveç flamujve gjeohapësorë të rëndë, sipas protocol_v0 R3).
  - Dy rekorde NUK bashkohen kurrë vetëm nga emri, data ose afërsia e koordinatave:
    ato vetëm listohen si kandidatë për shqyrtim.
  - Çdo rekord ka TË GJITHË flamujt e vet, por vetëm NJË arsye kryesore përjashtimi,
    që numërimet te flow_counts të mos dyfishohen.

Përdorimi:
    python src/quality/validate.py
"""
from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter, defaultdict
from datetime import date, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# ---------------------------------------------------------------- rregullat (protocol_v0, provizore)

# Arsyet e përjashtimit, sipas PRIORITETIT. E para që gjendet bëhet arsyeja kryesore.
EXCLUSION_PRIORITY = [
    "duplicate_id",              # i njëjti gbif_id shfaqet më herët në eksport
    "missing_id",
    "missing_taxon",
    "missing_coordinates",
    "coordinates_out_of_range",  # lat ∉ [-90, 90] ose lon ∉ [-180, 180]
    "zero_coordinate",           # (0, 0)
    "geospatial_issue",          # flamuj gjeohapësorë të rëndë të GBIF
    "invalid_date",              # mungon, nuk lexohet ose në të ardhmen
    "year_out_of_range",         # jashtë intervalit të protokollit
    "status_not_present",        # occurrenceStatus = ABSENT etj.
    "uncertainty_gt_max",        # coordinateUncertaintyInMeters > pragu (v0: 1 000 m)
]

# Flamuj vetëm për shqyrtim (rekordi mbahet me status "warning")
REVIEW_FLAGS = [
    "missing_uncertainty",
    "year_mismatch",             # viti te eventDate ≠ fusha year
    "taxon_match_issue",         # TAXON_MATCH_FUZZY / TAXON_MATCH_HIGHERRANK / TAXON_MATCH_NONE
    "rank_above_species",
    "gbif_issue_other",          # çdo flamur tjetër i GBIF që nuk është vetëm informues (p.sh. COORDINATE_ROUNDED)
    "possible_duplicate",        # kandidat dublikate (shtohet pas krahasimit midis rekordeve)
]

SEVERE_GEO_FLAGS = {
    "ZERO_COORDINATE",
    "COORDINATE_OUT_OF_RANGE",
    "COORDINATE_INVALID",
    "COUNTRY_COORDINATE_MISMATCH",
}
# Taksonomi që kërkon shqyrtim: emri u përputh vetëm përafërsisht ose në nivel më të lartë
TAXON_FLAGS = {"TAXON_MATCH_FUZZY", "TAXON_MATCH_HIGHERRANK", "TAXON_MATCH_NONE"}
# Flamuj vetëm informues: GBIF e plotësoi/interpretoi vetë fushën; numërohen në profil, nuk flamurojnë rekordin
INFO_FLAGS = {
    "CONTINENT_DERIVED_FROM_COORDINATES",
    "GEODETIC_DATUM_ASSUMED_WGS84",
    "TAXON_ID_NOT_FOUND",            # taxonID i burimit nuk u gjet, por emri u përputh
    "TAXON_CONCEPT_ID_NOT_FOUND",
    "OCCURRENCE_STATUS_INFERRED_FROM_INDIVIDUAL_COUNT",
    "NUCLEOTIDE_SEQUENCE_GAPS_REMOVED",
    "INSTITUTION_MATCH_NONE", "INSTITUTION_MATCH_FUZZY",
    "COLLECTION_MATCH_NONE", "COLLECTION_MATCH_FUZZY",
}
HIGHLIGHT_FLAGS = [
    "ZERO_COORDINATE",
    "COORDINATE_OUT_OF_RANGE",
    "COUNTRY_COORDINATE_MISMATCH",
    "RECORDED_DATE_INVALID",
    "RECORDED_DATE_MISMATCH",
]
SPECIES_OR_BELOW = {"SPECIES", "SUBSPECIES", "VARIETY", "FORM", "INFRASPECIFIC_NAME"}

DEFAULT_RULES = {
    "year_from": 2000,
    "year_to": 2025,
    "max_coord_uncertainty_m": 1000,
    "allowed_occurrence_status": {"PRESENT", "DETECTED"},
}

# ---------------------------------------------------------------- ndihmës


def _empty(v) -> bool:
    return v is None or (isinstance(v, str) and v.strip() == "") or (isinstance(v, float) and v != v)


def _num(v):
    if _empty(v):
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def parse_event_date(value) -> date | None:
    """Pranon YYYY, YYYY-MM, YYYY-MM-DD, me ose pa orë, dhe intervale 'a/b' (merret fillimi)."""
    if _empty(value):
        return None
    s = str(value).strip().split("/")[0]
    if "T" in s:  # datë me orë: mjafton që pjesa e datës të jetë e vlefshme
        s = s.split("T")[0]
    # Formati zgjidhet sipas gjatësisë së SAKTË — "2021-13-45" nuk "shpëton" duke u lexuar si "2021"
    fmt = {10: "%Y-%m-%d", 7: "%Y-%m", 4: "%Y"}.get(len(s))
    if fmt is None:
        return None
    try:
        return datetime.strptime(s, fmt).date()
    except ValueError:
        return None


def split_list(v) -> list[str]:
    return [x for x in str(v).split(";") if x] if not _empty(v) else []


# ---------------------------------------------------------------- kontrolli i një rekordi


def check_record(row: dict, rules: dict | None = None, today: date | None = None) -> tuple[list[str], list[str]]:
    """Kthen (arsyet_e_përjashtimit, flamujt_për_shqyrtim) për një rresht të sheshtë.

    Nuk kontrollon dublikatat: ato varen nga rreshtat e tjerë (shih assign_status).
    """
    r = {**DEFAULT_RULES, **(rules or {})}
    today = today or date.today()
    excl: list[str] = []
    review: list[str] = []
    issues = set(split_list(row.get("issues")))

    if _empty(row.get("gbif_id")):
        excl.append("missing_id")
    if _empty(row.get("scientific_name")):
        excl.append("missing_taxon")

    lat, lon = _num(row.get("lat")), _num(row.get("lon"))
    if lat is None or lon is None:
        excl.append("missing_coordinates")
    else:
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            excl.append("coordinates_out_of_range")
        elif lat == 0 and lon == 0:
            excl.append("zero_coordinate")
    if issues & SEVERE_GEO_FLAGS:
        excl.append("geospatial_issue")

    d = parse_event_date(row.get("event_date"))
    if d is None or d > today:
        excl.append("invalid_date")
    year = _num(row.get("year"))
    eff_year = d.year if d else (int(year) if year is not None else None)
    if eff_year is not None and not (r["year_from"] <= eff_year <= r["year_to"]):
        excl.append("year_out_of_range")
    if d is not None and year is not None and int(year) != d.year:
        review.append("year_mismatch")

    status = row.get("occurrence_status")
    if not _empty(status) and str(status).upper() not in r["allowed_occurrence_status"]:
        excl.append("status_not_present")

    unc = _num(row.get("coord_uncertainty_m"))
    if unc is None:
        review.append("missing_uncertainty")
    elif unc > r["max_coord_uncertainty_m"]:
        excl.append("uncertainty_gt_max")

    if issues & TAXON_FLAGS:
        review.append("taxon_match_issue")
    rank = row.get("taxon_rank")
    if not _empty(rank) and str(rank).upper() not in SPECIES_OR_BELOW:
        review.append("rank_above_species")
    if issues - SEVERE_GEO_FLAGS - TAXON_FLAGS - INFO_FLAGS:
        review.append("gbif_issue_other")

    excl = sorted(set(excl), key=EXCLUSION_PRIORITY.index)
    review = sorted(set(review), key=REVIEW_FLAGS.index)
    return excl, review


# ---------------------------------------------------------------- dublikatat


def find_duplicate_ids(rows: list[dict], id_field: str = "gbif_id") -> set[int]:
    """Indekset e rreshtave që përsërisin një ID të parë më herët (shfaqja e parë mbahet)."""
    seen: set[str] = set()
    dups: set[int] = set()
    for i, row in enumerate(rows):
        rid = row.get(id_field)
        if _empty(rid):
            continue
        rid = str(rid)
        if rid in seen:
            dups.add(i)
        seen.add(rid)
    return dups


def find_duplicate_candidates(rows: list[dict], coord_decimals: int = 3) -> list[dict]:
    """Lista e çifteve për SHQYRTIM MANUAL. Asnjë rekord nuk bashkohet ose fshihet.

    Rregullat (secila jep vetëm kandidatë):
      A. i njëjti dataset_key + occurrence_id, por gbif_id të ndryshëm
         → prioritet I LARTË (i njëjti rekord burimor i publikuar dy herë)
      C. i njëjti emër + e njëjta ditë + vend i afërt (≈1 km), në DATASETE TË NDRYSHME
         → prioritet I LARTË (i njëjti vrojtim i ngarkuar në dy platforma, p.sh. iNaturalist + Observation.org)
      B. i njëjti emër + e njëjta ditë + i njëjti vend (≈100 m) + i njëjti vrojtues, në të njëjtin dataset
         → prioritet I ULËT: shpesh janë disa individë të parë bashkë, jo dublikata
    """
    out: list[dict] = []
    by_occ: dict[tuple, list[int]] = defaultdict(list)
    by_obs: dict[tuple, list[int]] = defaultdict(list)
    by_cross: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(rows):
        if not _empty(r.get("occurrence_id")) and not _empty(r.get("dataset_key")):
            by_occ[(r["dataset_key"], str(r["occurrence_id"]))].append(i)
        d = parse_event_date(r.get("event_date"))
        lat, lon = _num(r.get("lat")), _num(r.get("lon"))
        if not _empty(r.get("scientific_name")) and d and lat is not None and lon is not None:
            by_obs[(r["scientific_name"], d.isoformat(), round(lat, coord_decimals), round(lon, coord_decimals),
                    r.get("recorded_by_hash") or "", r.get("dataset_key") or "")].append(i)
            by_cross[(r["scientific_name"], d.isoformat(), round(lat, 2), round(lon, 2))].append(i)

    def add(groups, rule, priority, need_different_dataset=False):
        for idxs in groups.values():
            if len(idxs) < 2:
                continue
            for a in range(len(idxs)):
                for b in range(a + 1, len(idxs)):
                    ra, rb = rows[idxs[a]], rows[idxs[b]]
                    if str(ra.get("gbif_id")) == str(rb.get("gbif_id")):
                        continue
                    if need_different_dataset and ra.get("dataset_key") == rb.get("dataset_key"):
                        continue
                    out.append({
                        "rule": rule, "priority": priority,
                        "gbif_id_a": ra.get("gbif_id"), "gbif_id_b": rb.get("gbif_id"),
                        "dataset_a": ra.get("dataset_name") or ra.get("dataset_key"),
                        "dataset_b": rb.get("dataset_name") or rb.get("dataset_key"),
                        "scientific_name": ra.get("scientific_name"), "event_date": ra.get("event_date"),
                        "decision": "për shqyrtim manual — mos bashko automatikisht",
                    })

    add(by_occ, "A_same_dataset_occurrenceID", "e lartë")
    add(by_cross, "C_cross_dataset_same_name_day_place", "e lartë", need_different_dataset=True)
    add(by_obs, "B_same_observer_name_day_place", "e ulët")
    return out


# ---------------------------------------------------------------- statusi për çdo rresht


def assign_status(rows: list[dict], rules: dict | None = None, today: date | None = None) -> list[dict]:
    """Shton te çdo rresht: validation_status, primary_exclusion_reason, exclusion_reasons, review_flags.

    Kthen rreshta të rinj (kopje); listën origjinale nuk e ndryshon.
    """
    dup_idx = find_duplicate_ids(rows)
    cand_ids: set[str] = set()
    for c in find_duplicate_candidates(rows):
        if c["priority"] == "e lartë":  # rregulli B (prioritet i ulët) vetëm listohet, nuk flamurohet
            cand_ids.update({str(c["gbif_id_a"]), str(c["gbif_id_b"])})

    out = []
    for i, row in enumerate(rows):
        excl, review = check_record(row, rules, today)
        if i in dup_idx:
            excl = ["duplicate_id"] + excl
        if str(row.get("gbif_id")) in cand_ids:
            review = sorted(set(review) | {"possible_duplicate"}, key=REVIEW_FLAGS.index)
        new = dict(row)
        new["exclusion_reasons"] = ";".join(excl)
        new["review_flags"] = ";".join(review)
        new["primary_exclusion_reason"] = excl[0] if excl else ""
        new["validation_status"] = "excluded" if excl else ("warning" if review else "ok")
        out.append(new)
    return out


def flow_counts(rows: list[dict]) -> list[dict]:
    """Numërimet N_raw → përjashtime sipas arsyes kryesore → N_retained, pa dyfishim."""
    n_raw = len(rows)
    prim = Counter(r["primary_exclusion_reason"] for r in rows if r["validation_status"] == "excluded")
    n_excl = sum(prim.values())
    n_ret = n_raw - n_excl
    n_warn = sum(1 for r in rows if r["validation_status"] == "warning")
    flag_counts = Counter(f for r in rows if r["validation_status"] == "warning" for f in split_list(r["review_flags"]))

    out = [{"stage": "1_raw", "reason": "all", "n": n_raw, "note": "rekorde nga data/raw (një rresht = një rekord GBIF)"}]
    for reason in EXCLUSION_PRIORITY:
        out.append({"stage": "2_excluded", "reason": reason, "n": prim.get(reason, 0), "note": "arsyeja kryesore"})
    out.append({"stage": "2_excluded", "reason": "TOTAL", "n": n_excl, "note": "N_excluded"})
    out.append({"stage": "3_after_checks", "reason": "all", "n": n_ret, "note": "N_pas_kontrolleve"})
    out.append({"stage": "4_flagged_for_review", "reason": "TOTAL", "n": n_warn,
                "note": "të mbajtur, por me ≥1 flamur për shqyrtim"})
    for f in REVIEW_FLAGS:
        out.append({"stage": "4_flagged_for_review", "reason": f, "n": flag_counts.get(f, 0),
                    "note": "një rekord mund të ketë disa flamuj"})
    out.append({"stage": "5_retained", "reason": "all", "n": n_ret, "note": "N_retained (ok + warning)"})
    out.append({"stage": "check", "reason": "N_raw == N_retained + N_excluded", "n": int(n_raw == n_ret + n_excl),
                "note": "1 = e saktë"})
    return out


# ---------------------------------------------------------------- CLI: profili dhe skedarët e daljes


def _md_table(header: list[str], rows: list[list]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    lines += ["| " + " | ".join("" if v is None else str(v) for v in r) + " |" for r in rows]
    return "\n".join(lines)


def _pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "—"


def coverage_table(rows: list[dict]) -> list[dict]:
    groups: dict[tuple, list[dict]] = defaultdict(list)
    for r in rows:
        groups[(r.get("area_id"), r.get("taxon_query"))].append(r)
    out = []
    for (area, taxon), rs in sorted(groups.items()):
        years = [int(float(r["year"])) for r in rs if _num(r.get("year")) is not None]
        n = len(rs)
        ds = Counter(r.get("dataset_name") or r.get("dataset_key") for r in rs)
        missing = [f for f in ("occurrence_id", "coord_uncertainty_m", "family", "dataset_name")
                   if any(_empty(r.get(f)) for r in rs)]
        out.append({
            "area_id": area, "taxon": taxon, "n_records": n,
            "year_min": min(years) if years else "", "year_max": max(years) if years else "",
            "n_distinct_years": len(set(years)),
            "pct_with_coordinates": _pct(sum(1 for r in rs if _num(r.get("lat")) is not None and _num(r.get("lon")) is not None), n),
            "pct_with_uncertainty": _pct(sum(1 for r in rs if _num(r.get("coord_uncertainty_m")) is not None), n),
            "pct_with_media": _pct(sum(1 for r in rs if (_num(r.get("n_media")) or 0) > 0), n),
            "n_datasets": len(ds), "top_dataset": ds.most_common(1)[0][0] if ds else "",
            "fields_with_gaps": ";".join(missing),
            "n_retained": sum(1 for r in rs if r.get("validation_status") != "excluded"),
        })
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as fh:
        if not rows:
            fh.write("")
            return
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def build_profile(rows: list[dict], flows: list[dict], cands: list[dict], cov: list[dict], src: str) -> str:
    import pandas as pd  # vetëm për tipat e kolonave

    n = len(rows)
    df = pd.read_csv(ROOT / src, dtype={"gbif_id": "string", "occurrence_id": "string"}) if (ROOT / src).exists() else pd.DataFrame(rows)
    issues = Counter(f for r in rows for f in split_list(r.get("issues")))
    unc = sorted(_num(r.get("coord_uncertainty_m")) for r in rows if _num(r.get("coord_uncertainty_m")) is not None)
    dates_bad = sum(1 for r in rows if parse_event_date(r.get("event_date")) is None)
    year_mis = sum(1 for r in rows if "year_mismatch" in split_list(r.get("review_flags")))
    no_coord = sum(1 for r in rows if _num(r.get("lat")) is None or _num(r.get("lon")) is None)
    oor = sum(1 for r in rows if "coordinates_out_of_range" in split_list(r.get("exclusion_reasons")))
    dup_ids = sum(1 for r in rows if "duplicate_id" in split_list(r.get("exclusion_reasons")))
    status = Counter(r["validation_status"] for r in rows)

    def q(p):
        return unc[min(len(unc) - 1, int(p * (len(unc) - 1)))] if unc else None

    buckets = [("≤ 10 m", 0, 10), ("11–100 m", 10, 100), ("101–1 000 m", 100, 1000), ("> 1 000 m", 1000, float("inf"))]
    bucket_rows = [[b, sum(1 for u in unc if lo < u <= hi or (lo == 0 and u == 0))] for b, lo, hi in buckets]
    bucket_rows.append(["mungon", n - len(unc)])

    parts = [
        "# Profili i cilësisë së të dhënave — v0 (Java 3)",
        "",
        f"Burimi: `{src}` · gjeneruar nga `src/quality/validate.py` · {datetime.now().strftime('%d.%m.%Y %H:%M')}",
        "",
        "> Të gjitha shifrat më poshtë janë llogaritur nga kodi mbi rekordet reale të GBIF. "
        "Një rresht = një rekord GBIF, jo një insekt. Zonat janë ende kuti përafruese.",
        "",
        "## 1. Përmbledhje",
        "",
        _md_table(["Tregues", "Vlera"], [
            ["Rekorde (N_raw)", n],
            ["ok", status.get("ok", 0)],
            ["warning (mbahen, për shqyrtim)", status.get("warning", 0)],
            ["excluded", status.get("excluded", 0)],
            ["N_retained", n - status.get("excluded", 0)],
            ["Kolona", df.shape[1]],
        ]),
        "",
        "## 2. Tipat e kolonave dhe vlerat bosh",
        "",
        _md_table(["Kolona", "Tipi (pandas)", "Bosh", "%"],
                  [[c, str(df[c].dtype), int(df[c].isna().sum()), _pct(int(df[c].isna().sum()), n)] for c in df.columns]),
        "",
        "## 3. Datat",
        "",
        _md_table(["Kontrolli", "Rekorde"], [
            ["eventDate mungon ose nuk lexohet", dates_bad],
            ["viti te eventDate ≠ fusha year", year_mis],
            ["jashtë intervalit të viteve", sum(1 for r in rows if "year_out_of_range" in split_list(r.get("exclusion_reasons")))],
        ]),
        "",
        "## 4. Koordinatat dhe pasiguria",
        "",
        _md_table(["Kontrolli", "Rekorde"], [
            ["pa koordinata", no_coord],
            ["koordinata jashtë intervalit", oor],
            ["(0, 0)", sum(1 for r in rows if "zero_coordinate" in split_list(r.get("exclusion_reasons")))],
            ["me pasiguri", len(unc)],
            ["pasiguria: min / mediana / p90 / max (m)", f"{q(0)} / {q(0.5)} / {q(0.9)} / {q(1)}" if unc else "—"],
        ]),
        "",
        _md_table(["Pasiguria e koordinatës", "Rekorde"], bucket_rows),
        "",
        "> Shënim: kërkimi bëhet me poligon (`geometry`), prandaj GBIF kthen vetëm rekorde **me** koordinata. "
        "Rekordet pa koordinata nuk shihen fare nga ky kërkim; kjo është kufizim i metodës, jo provë që nuk ekzistojnë.",
        "",
        "## 5. GBIF issue flags",
        "",
        "Flamujt e theksuar në detyrën e Javës 3 (0 = nuk u gjet asnjë):",
        "",
        _md_table(["Flamuri", "Rekorde"], [[f, issues.get(f, 0)] for f in HIGHLIGHT_FLAGS]),
        "",
        "Të gjithë flamujt e gjetur:",
        "",
        _md_table(["Flamuri", "Rekorde", "Trajtimi"],
                  [[f, c, "përjashtim (gjeohapësinor i rëndë)" if f in SEVERE_GEO_FLAGS
                    else ("shqyrtim (taksonomi)" if f in TAXON_FLAGS
                          else ("vetëm informues" if f in INFO_FLAGS else "shqyrtim"))]
                   for f, c in issues.most_common()] or [["—", 0, ""]]),
        "",
        "## 6. Dublikatat",
        "",
        _md_table(["Kontrolli", "Vlera"], [
            ["gbif_id i përsëritur brenda eksportit", dup_ids],
            ["çifte kandidate për shqyrtim manual", len(cands)],
            ["  A — i njëjti dataset + occurrenceID (prioritet i lartë)", sum(1 for c in cands if c["rule"].startswith("A"))],
            ["  C — dataset të ndryshëm, i njëjti emër + ditë + vend ≈1 km (prioritet i lartë)", sum(1 for c in cands if c["rule"].startswith("C"))],
            ["  B — i njëjti vrojtues, emër, ditë, vend ≈100 m (prioritet i ulët: shpesh disa individë)", sum(1 for c in cands if c["rule"].startswith("B"))],
            ["rekorde të flamuruara `possible_duplicate` (vetëm A dhe C)", sum(1 for r in rows if "possible_duplicate" in split_list(r.get("review_flags")))],
        ]),
        "",
        "Kandidatët janë te `outputs/duplicate_candidates_v0.csv`. **Asnjë rekord nuk është bashkuar ose fshirë.**",
        "",
        "## 7. Flow counts",
        "",
        _md_table(["Faza", "Arsyeja", "N"], [[f["stage"], f["reason"], f["n"]] for f in flows if f["n"] or f["stage"] != "2_excluded" or f["reason"] == "TOTAL"]),
        "",
        "Arsyet me 0 rekorde nuk shfaqen këtu, por janë te `outputs/flow_counts_v0.csv`.",
        "",
        "## 8. Mbulimi sipas zonës dhe taksonit",
        "",
        _md_table(list(cov[0].keys()), [list(c.values()) for c in cov]) if cov else "_bosh_",
    ]
    return "\n".join(parts) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", default="data/processed/preview_v0.csv")
    ap.add_argument("--outdir", default="outputs")
    args = ap.parse_args()

    path = ROOT / args.input
    if not path.exists():
        print(f"Nuk u gjet {args.input}. Ekzekuto më parë: python src/ingest/normalize.py")
        return 1
    with open(path, encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))

    flows = flow_counts(rows)
    cands = find_duplicate_candidates(rows)
    cov = coverage_table(rows)
    outdir = ROOT / args.outdir
    write_csv(outdir / "flow_counts_v0.csv", flows)
    write_csv(outdir / "duplicate_candidates_v0.csv", cands or [{"rule": "", "priority": "", "gbif_id_a": "", "gbif_id_b": "",
                                                                 "dataset_a": "", "dataset_b": "", "scientific_name": "",
                                                                 "event_date": "", "decision": "asnjë kandidat"}])
    write_csv(outdir / "coverage_by_area_v0.csv", cov)
    (outdir / "data_profile_v0.md").write_text(build_profile(rows, flows, cands, cov, args.input), encoding="utf-8")

    f = {(x["stage"], x["reason"]): x["n"] for x in flows}
    print(f"N_raw={f[('1_raw', 'all')]}  N_excluded={f[('2_excluded', 'TOTAL')]}  "
          f"N_retained={f[('5_retained', 'all')]}  për shqyrtim={f[('4_flagged_for_review', 'TOTAL')]}  "
          f"kontrolli={'OK' if f[('check', 'N_raw == N_retained + N_excluded')] else 'GABIM'}")
    print(f"Kandidatë dublikatash: {len(cands)}")
    print("Skedarët: outputs/data_profile_v0.md, flow_counts_v0.csv, duplicate_candidates_v0.csv, coverage_by_area_v0.csv")
    return 0


if __name__ == "__main__":
    sys.exit(main())
