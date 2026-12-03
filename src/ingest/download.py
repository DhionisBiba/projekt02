#!/usr/bin/env python3
"""ETL v0 — hapi 1: marrja e rekordeve nga GBIF Occurrence Search (Java 3).

Çfarë bën:
  - Lexon konfigurimin nga configs/etl_v0.json (zonat, taksonet, vitet, filtrat, paginimi).
  - Për çdo zonë × takson merr TË GJITHA faqet (300 rekorde/faqe) deri në fund ose deri
    te max_records_per_query. Kufiri i GBIF për Search është 100 000 rekorde.
  - Ruan çdo faqe si përgjigje origjinale të PANDRYSHUAR te data/raw/<zona>__<takson>__pNNN.json.
  - Shkruan data/raw/manifest.json: URL, parametrat, koha UTC, statusi, numri i rekordeve,
    datasetKey-t, emri i skedarit dhe SHA-256 për çdo faqe.

Çfarë NUK bën: nuk krijon DOI. DOI vjen vetëm nga GBIF Occurrence Download (shih README).

Përdorimi (nga dosja kryesore e projektit):
    python src/ingest/download.py
    python src/ingest/download.py --config configs/etl_v0.json --out data/raw
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from ingest.gbif_probe_lib import GBIF_API, bbox_to_wkt  # noqa: E402

USER_AGENT = "projekt02-etl/0.1 (student project)"
SEARCH_HARD_LIMIT = 100_000  # kufiri i GBIF Occurrence Search (offset + limit)


def now_utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def http_get(url: str, timeout: float, retries: int) -> bytes:
    """GET me timeout dhe riprovime (backoff 2s, 4s…). Kthen bajtet origjinale."""
    last: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code < 500 and e.code != 429:
                break
        except (urllib.error.URLError, TimeoutError) as e:
            last = e
        if attempt < retries:
            time.sleep(2 ** attempt)
    assert last is not None
    raise last


def err_dict(e: Exception) -> dict:
    if isinstance(e, urllib.error.HTTPError):
        return {"type": "HTTPError", "status": e.code, "message": str(e.reason)}
    if isinstance(e, urllib.error.URLError):
        return {"type": "URLError", "message": str(e.reason)}
    return {"type": type(e).__name__, "message": str(e)}


def match_taxon(name: str, http: dict) -> dict:
    url = f"{GBIF_API}/species/match?" + urlencode({"name": name, "kingdom": "Animalia", "strict": "true"})
    try:
        d = json.loads(http_get(url, http["timeout_s"], http["retries"]))
        ok = d.get("usageKey") is not None and d.get("matchType") != "NONE"
        return {"name": name, "taxonKey": d.get("usageKey"), "rank": d.get("rank"), "ok": ok, "url": url}
    except Exception as e:  # noqa: BLE001
        return {"name": name, "ok": False, "url": url, "error": err_dict(e)}


def build_params(taxon_key: int, wkt: str, cfg: dict, offset: int, limit: int) -> dict:
    p = {
        "taxonKey": taxon_key,
        "geometry": wkt,
        "year": f"{cfg['years']['from']},{cfg['years']['to']}",
        "limit": limit,
        "offset": offset,
    }
    for k, v in cfg.get("search_filters", {}).items():
        if v is None:
            continue
        p[k] = str(v).lower() if isinstance(v, bool) else v
    return p


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default=str(ROOT / "configs" / "etl_v0.json"))
    ap.add_argument("--out", default=str(ROOT / "data" / "raw"))
    args = ap.parse_args()

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    areas = json.loads((ROOT / cfg["areas_file"]).read_text(encoding="utf-8"))["areas"]
    http = cfg["http"]
    page_size = min(int(cfg["paging"]["page_size"]), 300)
    cap = min(int(cfg["paging"]["max_records_per_query"]), SEARCH_HARD_LIMIT)

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*__p*.json"):  # pastrim i ekzekutimit të mëparshëm, që manifesti të përputhet me skedarët
        old.unlink()

    manifest: dict = {
        "description": "ETL v0 — përgjigje origjinale nga GBIF Occurrence Search, të pandryshuara.",
        "doi": None,
        "doi_note": "API Search nuk krijon DOI. DOI regjistrohet vetëm për GBIF Occurrence Download.",
        "source": "GBIF.org",
        "endpoint": f"{GBIF_API}/occurrence/search",
        "config_file": "configs/etl_v0.json",
        "config_version": cfg.get("version"),
        "areas_version": json.loads((ROOT / cfg["areas_file"]).read_text(encoding="utf-8")).get("version"),
        "started_at_utc": now_utc(),
        "taxa": [],
        "queries": [],
    }

    taxa = [match_taxon(t, http) for t in cfg["taxa"]]
    manifest["taxa"] = taxa
    total = 0

    for area in areas:
        b = area["bbox"]
        wkt = bbox_to_wkt(b["min_lon"], b["min_lat"], b["max_lon"], b["max_lat"])
        for t in taxa:
            q: dict = {"area_id": area["id"], "taxon": t["name"], "pages": []}
            if not t.get("ok"):
                q.update({"status": "skipped", "reason": "taxonKey nuk u gjet"})
                manifest["queries"].append(q)
                continue
            offset, n_saved, count_reported = 0, 0, None
            while True:
                limit = min(page_size, cap - offset)
                if limit <= 0:
                    q["truncated_at_cap"] = True
                    break
                params = build_params(t["taxonKey"], wkt, cfg, offset, limit)
                url = f"{GBIF_API}/occurrence/search?{urlencode(params)}"
                page: dict = {"offset": offset, "url": url, "params": params, "requested_at_utc": now_utc()}
                try:
                    raw = http_get(url, http["timeout_s"], http["retries"])
                    payload = json.loads(raw)
                    fname = f"{area['id']}__{t['name']}__p{offset // page_size:03d}.json"
                    (out / fname).write_bytes(raw)  # bajtet origjinale, pa asnjë ndryshim
                    results = payload.get("results") or []
                    count_reported = payload.get("count")
                    page.update({
                        "status": "ok",
                        "file": f"data/raw/{fname}",
                        "sha256": sha256_bytes(raw),
                        "bytes": len(raw),
                        "n_records": len(results),
                        "end_of_records": payload.get("endOfRecords"),
                        "dataset_keys": sorted({r.get("datasetKey") for r in results if r.get("datasetKey")}),
                    })
                    q["pages"].append(page)
                    n_saved += len(results)
                    if payload.get("endOfRecords") or not results:
                        break
                    offset += len(results)
                except Exception as e:  # noqa: BLE001
                    page.update({"status": "error", "error": err_dict(e)})
                    q["pages"].append(page)
                    break
                time.sleep(http["pause_between_requests_s"])
            q.update({
                "status": "ok" if q["pages"] and all(p["status"] == "ok" for p in q["pages"]) else "error",
                "count_reported_by_gbif": count_reported,
                "n_records_saved": n_saved,
                "complete": count_reported is not None and n_saved == count_reported,
            })
            total += n_saved
            manifest["queries"].append(q)

    # Emrat e dataseteve (datasetName shpesh mungon te rekordi) — metadata, jo ndryshim i të dhënave
    keys = sorted({k for q in manifest["queries"] for p in q["pages"] for k in p.get("dataset_keys", [])})
    datasets = {}
    for k in keys:
        try:
            d = json.loads(http_get(f"{GBIF_API}/dataset/{k}", http["timeout_s"], http["retries"]))
            datasets[k] = {"title": d.get("title"), "license": d.get("license"), "publisher_key": d.get("publishingOrganizationKey")}
        except Exception as e:  # noqa: BLE001
            datasets[k] = {"title": None, "error": err_dict(e)}
        time.sleep(http["pause_between_requests_s"])
    manifest["datasets"] = datasets

    manifest.update({"finished_at_utc": now_utc(), "n_records_total": total})
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Manifesti: {out / 'manifest.json'}  ·  rekorde gjithsej: {total}")
    for q in manifest["queries"]:
        mark = "✓" if q["status"] == "ok" else "✗"
        print(f"  {mark} {q['area_id']:<20} {q['taxon']:<12} faqe={len(q['pages']):<3} ruajtur={q.get('n_records_saved', 0):<5}"
              f" count={q.get('count_reported_by_gbif')}  plotë={'po' if q.get('complete') else 'JO'}")
    return 0 if all(q["status"] == "ok" for q in manifest["queries"]) else 1


if __name__ == "__main__":
    sys.exit(main())
