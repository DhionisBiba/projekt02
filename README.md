# Projekti 02 — Biodiversiteti i insekteve në zonat e turizmit natyror në Shqipëri

Studim retrospektiv kompjuterik i vrojtimeve historike të insekteve (GBIF) në zona pilote të Shqipërisë, me një eksperiment të kontrolluar AI dhe një aplikacion edukativ interaktiv. Projekt i pavarur nga Projekti 01.

> **Rekordet ≠ insekte.** Projekti tregon çfarë është *dokumentuar*, jo sa insekte jetojnë realisht në një zonë.

**Statusi:** Java 3: ETL v0 (1 055 rekorde reale nga GBIF), profili i cilësisë, flow counts dhe prova e leximit për aplikacionin. Zonat, filtrat dhe modeli AI mbeten provizore deri në vendimin e Javës 4. Ende nuk ka DOI, model AI apo hartë.

## Instalimi

Kërkon Python ≥ 3.10. Varësitë: `pytest`, `pandas` (`requirements.txt`). Interneti nevojitet vetëm për `download.py` dhe skriptet `gbif_*`.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Ekzekutimi i provës GBIF

```bash
python scripts/gbif_probe.py
```

- Parametrat (zonat, taksonet, vitet, filtrat) janë te `configs/areas.json`.
- Rezultati ruhet te `outputs/preview.json`: parametrat, URL-të, koha e kërkimit, `count` nga GBIF, mbulimi i fushave në mostër dhe çdo gabim.
- Skripti ka nevojë për internet (`api.gbif.org`). Pa lidhje, gabimet ruhen te `preview.json` dhe skripti kthen kodin 1.
- Nuk kërkohet llogari GBIF për API Search. Për shkarkimin final (Java 2–3) do të nevojitet llogari, por **asnjë kredencial nuk ruhet në repo**.

## Java 2: mostra dhe leximi i saj

```bash
python scripts/gbif_sample.py     # → data/sample/sample_data.csv, raw/*.json, manifest.json
python scripts/read_sample.py     # → outputs/sample_report.md (leximi me pandas + filtrat)
```

- `gbif_sample.py` merr deri në 50 rekorde për çdo zonë × takson dhe ruan përgjigjet origjinale **të pandryshuara** te `data/sample/raw/`. Manifesti ruan burimin, parametrat, URL-të, kohën dhe SHA-256 e çdo skedari.
- `read_sample.py` lexon CSV-në me pandas, provon 6 filtra (përfshirë 2 që duhet të kthejnë bosh) dhe kontrollon që skedari origjinal nuk ndryshoi.
- Mostra është provë: **nuk ka DOI** dhe nuk është e rastësishme (API kthen së pari rekordet më të reja). Shkarkimi final me DOI bëhet në Javën 3.

## Java 3: ETL v0 — nga GBIF te preview (riprodhimi hap pas hapi)

```bash
python src/ingest/download.py      # 1. GBIF → data/raw/*.json (të pandryshuara) + data/raw/manifest.json
python src/ingest/normalize.py     # 2. raw → data/processed/preview_v0.csv (+ .meta.json); kontrollon hash-et e raw
python src/quality/validate.py     # 3. preview → outputs/data_profile_v0.md, flow_counts_v0.csv,
                                   #    duplicate_candidates_v0.csv, coverage_by_area_v0.csv
python src/app/data_preview.py     # 4. prova e leximit dhe e filtrave për aplikacionin
python -m pytest -v                # 5. testet (18)
```

Filtër shembull: `python src/app/data_preview.py --area llogara --year-from 2020 --order Lepidoptera`

**Konfigurimi** (`configs/etl_v0.json`, shembull i shkurtuar):

```json
{
  "areas_file": "configs/areas.json",
  "taxa": ["Lepidoptera", "Odonata"],
  "years": {"from": 2000, "to": 2025},
  "search_filters": {"country": "AL", "hasCoordinate": null, "hasGeospatialIssue": null},
  "paging": {"page_size": 300, "max_records_per_query": 5000},
  "http": {"timeout_s": 30, "retries": 3, "pause_between_requests_s": 0.5},
  "rules": {"max_coord_uncertainty_m": 1000}
}
```

- `null` te `search_filters` = filtri nuk dërgohet te GBIF, që problemet të numërohen te `flow_counts`, jo të fshihen.
- GBIF Search: max 300 rekorde për faqe dhe 100 000 për kërkim. Për më shumë → Occurrence Download (me DOI). **API Search nuk ka DOI.**
- `data/raw/` nuk ndryshohet kurrë; `normalize.py` ndalon nëse një skedar raw nuk përputhet me hash-in e manifestit.
- `flow_counts_v0.csv` llogaritet nga kodi: `N_raw = N_retained + N_excluded`, me një arsye kryesore për rekord.

**Koordinatat e ndjeshme — mos i publikoni:**
- Taksonet me IUCN VU/EN/CR shfaqen në aplikacion vetëm me koordinata të përgjithësuara (~1 km, `map_layer()` te `src/app/data_preview.py`).
- Rekordet me `dataGeneralizations`/`informationWithheld` nga burimi nuk “rindërtohen”.
- `recordedBy` nuk kopjohet në `data/processed/`; ruhet vetëm si hash.
- Mos ngarkoni pika individuale të taksoneve të ndjeshme në asnjë hartë publike, screenshot ose prezantim.

## Testet

```bash
python -m pytest -v
```

18 teste automatike mbi të dhëna **sintetike** (`tests/fixtures/`, shih README-në e asaj dosjeje): 8 nga Java 1, 4 nga Java 2 dhe 6 nga Java 3 (`tests/test_quality.py`: data e pavlefshme, koordinata bosh/jashtë intervalit, ID e përsëritur, i njëjti emër + datë me ID të ndryshme që NUK bashkohen, flow counts pa dyfishim, raw i pandryshuar kundrejt manifestit). Rezultati i Javës 3: `outputs/test_results_java3.txt`. Prova e kalimit ruhet te `outputs/test_results.txt`.

## Rrjedha e të dhënave (skema e thjeshtë)

```
 GBIF API / Download ──► data/raw + manifest ──► kontroll i të dhënave ──► data/processed ──► analizë ──► aplikacion
   (src/ingest)           (i pandryshuar)      (src/quality: validim,     (dataset analitik   (src/analysis) (src/app,
                                               dedup, flow counts)         i versionuar)                    Streamlit)
                                                                                    │
                                                                    auditimi AI (ai/) ──┘
```

## Struktura

```
projekt02/
├── README.md            ← ky skedar
├── requirements.txt
├── data_contract.md     ← fushat e pritshme (draft v0)
├── roles.md · risk_log.md
├── configs/areas.json   ← zonat (kuti përafruese), taksonet, vitet, filtrat
├── research/            ← brief, glossary, literatura (matrix, citations, review), candidate_areas,
│                           protocol_v0, decision_log
├── scripts/             ← gbif_probe.py (J1), gbif_sample.py, read_sample.py (J2)
├── src/ingest/          ← download.py, normalize.py (J3) + funksionet e J1–J2
├── src/quality/         ← validate.py: kontrollet, dublikatat, flow counts, profili (J3)
├── src/app/             ← data_preview.py: prova e shtresës së të dhënave (J3)
├── src/analysis/        ← leximi i mostrës me pandas (J2)
├── configs/             ← areas.json (zonat), etl_v0.json (ETL)
├── data/sample/         ← mostra e Javës 2
├── data/raw/            ← përgjigjet origjinale të GBIF + manifest.json (J3, mos i ndryshoni)
├── data/processed/      ← preview_v0.csv + preview_v0.meta.json (kopje pune, J3)
├── ai/                  ← model_shortlist.md, photo_criteria.md
├── tests/               ← teste (18) + fixtures/ SINTETIKE (jo GBIF)
├── outputs/             ← preview.json, sample_report.md (J1–2); data_profile_v0.md, flow_counts_v0.csv,
│                           duplicate_candidates_v0.csv, coverage_by_area_v0.csv, test_results_java3.txt (J3)
├── docs/                ← demo_java1–3.md, ditari_java1.md, komandat_demo.md
└── report/
```

## Kufizimet kryesore

Shih `research/research_brief.md`, seksioni 4. Pa abundancë, pa trende popullatash, pa ndikim shkakësor të turizmit, pa punë të re në terren.
