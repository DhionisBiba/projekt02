# Profili i cilësisë së të dhënave — v0 (Java 3)

Burimi: `data/processed/preview_v0.csv` · gjeneruar nga `src/quality/validate.py` · 03.12.2026 16:15

> Të gjitha shifrat më poshtë janë llogaritur nga kodi mbi rekordet reale të GBIF. Një rresht = një rekord GBIF, jo një insekt. Zonat janë ende kuti përafruese.

## 1. Përmbledhje

| Tregues | Vlera |
|---|---|
| Rekorde (N_raw) | 1055 |
| ok | 310 |
| warning (mbahen, për shqyrtim) | 711 |
| excluded | 34 |
| N_retained | 1021 |
| Kolona | 32 |

## 2. Tipat e kolonave dhe vlerat bosh

| Kolona | Tipi (pandas) | Bosh | % |
|---|---|---|---|
| gbif_id | string | 0 | 0% |
| occurrence_id | string | 32 | 3% |
| dataset_key | object | 0 | 0% |
| dataset_name | object | 0 | 0% |
| dataset_name_source | object | 0 | 0% |
| basis_of_record | object | 0 | 0% |
| occurrence_status | object | 0 | 0% |
| scientific_name | object | 0 | 0% |
| taxon_rank | object | 0 | 0% |
| order | object | 0 | 0% |
| family | object | 1 | 0% |
| genus | object | 8 | 1% |
| iucn_category | object | 0 | 0% |
| event_date | object | 0 | 0% |
| year | int64 | 0 | 0% |
| month | int64 | 0 | 0% |
| lat | float64 | 0 | 0% |
| lon | float64 | 0 | 0% |
| coord_uncertainty_m | float64 | 245 | 23% |
| country_code | object | 0 | 0% |
| issues | object | 353 | 33% |
| record_license | object | 0 | 0% |
| n_media | int64 | 0 | 0% |
| media_licenses | object | 385 | 36% |
| recorded_by_hash | object | 0 | 0% |
| area_id | object | 0 | 0% |
| taxon_query | object | 0 | 0% |
| source_file | object | 0 | 0% |
| validation_status | object | 0 | 0% |
| primary_exclusion_reason | object | 1021 | 97% |
| exclusion_reasons | object | 1021 | 97% |
| review_flags | object | 312 | 30% |

## 3. Datat

| Kontrolli | Rekorde |
|---|---|
| eventDate mungon ose nuk lexohet | 0 |
| viti te eventDate ≠ fusha year | 0 |
| jashtë intervalit të viteve | 0 |

## 4. Koordinatat dhe pasiguria

| Kontrolli | Rekorde |
|---|---|
| pa koordinata | 0 |
| koordinata jashtë intervalit | 0 |
| (0, 0) | 0 |
| me pasiguri | 810 |
| pasiguria: min / mediana / p90 / max (m) | 1.0 / 5.0 / 250.0 / 27877.0 |

| Pasiguria e koordinatës | Rekorde |
|---|---|
| ≤ 10 m | 540 |
| 11–100 m | 142 |
| 101–1 000 m | 94 |
| > 1 000 m | 34 |
| mungon | 245 |

> Shënim: kërkimi bëhet me poligon (`geometry`), prandaj GBIF kthen vetëm rekorde **me** koordinata. Rekordet pa koordinata nuk shihen fare nga ky kërkim; kjo është kufizim i metodës, jo provë që nuk ekzistojnë.

## 5. GBIF issue flags

Flamujt e theksuar në detyrën e Javës 3 (0 = nuk u gjet asnjë):

| Flamuri | Rekorde |
|---|---|
| ZERO_COORDINATE | 0 |
| COORDINATE_OUT_OF_RANGE | 0 |
| COUNTRY_COORDINATE_MISMATCH | 0 |
| RECORDED_DATE_INVALID | 0 |
| RECORDED_DATE_MISMATCH | 0 |

Të gjithë flamujt e gjetur:

| Flamuri | Rekorde | Trajtimi |
|---|---|---|
| CONTINENT_DERIVED_FROM_COORDINATES | 665 | vetëm informues |
| TAXON_ID_NOT_FOUND | 590 | vetëm informues |
| COORDINATE_ROUNDED | 523 | shqyrtim |
| GEODETIC_DATUM_ASSUMED_WGS84 | 98 | vetëm informues |
| TAXON_MATCH_FUZZY | 67 | shqyrtim (taksonomi) |
| TAXON_CONCEPT_ID_NOT_FOUND | 48 | vetëm informues |
| INSTITUTION_MATCH_NONE | 23 | vetëm informues |
| OCCURRENCE_STATUS_INFERRED_FROM_INDIVIDUAL_COUNT | 17 | vetëm informues |
| NUCLEOTIDE_SEQUENCE_GAPS_REMOVED | 9 | vetëm informues |
| COLLECTION_MATCH_NONE | 7 | vetëm informues |
| INSTITUTION_MATCH_FUZZY | 7 | vetëm informues |
| TAXON_MATCH_HIGHERRANK | 6 | shqyrtim (taksonomi) |

## 6. Dublikatat

| Kontrolli | Vlera |
|---|---|
| gbif_id i përsëritur brenda eksportit | 0 |
| çifte kandidate për shqyrtim manual | 139 |
|   A — i njëjti dataset + occurrenceID (prioritet i lartë) | 0 |
|   C — dataset të ndryshëm, i njëjti emër + ditë + vend ≈1 km (prioritet i lartë) | 8 |
|   B — i njëjti vrojtues, emër, ditë, vend ≈100 m (prioritet i ulët: shpesh disa individë) | 131 |
| rekorde të flamuruara `possible_duplicate` (vetëm A dhe C) | 16 |

Kandidatët janë te `outputs/duplicate_candidates_v0.csv`. **Asnjë rekord nuk është bashkuar ose fshirë.**

## 7. Flow counts

| Faza | Arsyeja | N |
|---|---|---|
| 1_raw | all | 1055 |
| 2_excluded | uncertainty_gt_max | 34 |
| 2_excluded | TOTAL | 34 |
| 3_after_checks | all | 1021 |
| 4_flagged_for_review | TOTAL | 711 |
| 4_flagged_for_review | missing_uncertainty | 245 |
| 4_flagged_for_review | year_mismatch | 0 |
| 4_flagged_for_review | taxon_match_issue | 72 |
| 4_flagged_for_review | rank_above_species | 55 |
| 4_flagged_for_review | gbif_issue_other | 491 |
| 4_flagged_for_review | possible_duplicate | 15 |
| 5_retained | all | 1021 |
| check | N_raw == N_retained + N_excluded | 1 |

Arsyet me 0 rekorde nuk shfaqen këtu, por janë te `outputs/flow_counts_v0.csv`.

## 8. Mbulimi sipas zonës dhe taksonit

| area_id | taxon | n_records | year_min | year_max | n_distinct_years | pct_with_coordinates | pct_with_uncertainty | pct_with_media | n_datasets | top_dataset | fields_with_gaps | n_retained |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dajti | Lepidoptera | 285 | 2007 | 2025 | 12 | 100% | 56% | 56% | 8 | Observation.org, Nature data from around the World | occurrence_id;coord_uncertainty_m | 280 |
| dajti | Odonata | 12 | 2023 | 2024 | 2 | 100% | 42% | 100% | 2 | iNaturalist research-grade observations | coord_uncertainty_m | 12 |
| divjake_karavasta | Lepidoptera | 289 | 2014 | 2025 | 11 | 100% | 94% | 76% | 4 | iNaturalist research-grade observations | occurrence_id;coord_uncertainty_m | 281 |
| divjake_karavasta | Odonata | 209 | 2016 | 2025 | 8 | 100% | 94% | 79% | 4 | iNaturalist research-grade observations | occurrence_id;coord_uncertainty_m | 201 |
| llogara | Lepidoptera | 239 | 2011 | 2025 | 12 | 100% | 65% | 41% | 7 | Observation.org, Nature data from around the World | occurrence_id;coord_uncertainty_m | 228 |
| llogara | Odonata | 21 | 2018 | 2025 | 5 | 100% | 95% | 76% | 4 | Observation.org, Nature data from around the World | occurrence_id;coord_uncertainty_m;family | 19 |
