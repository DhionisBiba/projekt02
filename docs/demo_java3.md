# Demonstrimi i Javës 3 — përmbledhje (10 minuta)

| Minuta | Pjesa | Çfarë tregohet |
|---|---|---|
| 0–1 | Qëllimi | Nga mostra e Javës 2 te një ETL i riprodhueshëm: raw → processed → profil → preview |
| 1–3 | **Marrja nga GBIF** | `python src/ingest/download.py` live → 6 kërkime, 1 055 rekorde, “plotë=po”. Hap `data/raw/manifest.json`: URL, parametrat, ora UTC, datasetKey, SHA-256, `"doi": null` |
| 3–4 | Normalizimi | `python src/ingest/normalize.py` → `preview_v0.csv`; trego `preview_v0.meta.json` (transformimet, kontrolli i hash-eve të raw) |
| 4–6 | **Raporti i cilësisë** | `python src/quality/validate.py` → `outputs/data_profile_v0.md` (bosh, data, koordinata, pasiguria, issue flags, dublikatat) dhe `flow_counts_v0.csv`: **1 055 = 1 021 + 34** |
| 6–7 | **Test me rast sintetik** | `python -m pytest tests/test_quality.py -v`; hap `synthetic_quality_cases.csv` dhe trego rastin “2021-13-45”, që zbuloi një gabim real në kod |
| 7–8 | Preview për aplikacionin | `python src/app/data_preview.py --area llogara`; filtrat bosh dhe rekordet pa koordinata jashtë hartës |
| 8–10 | Mbulimi dhe Java 4 | `research/data_coverage_note.md` (1 vrojtues = 48% e Divjakës; 39% në fundjavë); `decision_log.md` D13–D20 + kontrolli manual; `risk_log.md` R14–R18 |

## Shifrat kryesore (03.12.2026)

| | Vlera |
|---|---|
| N_raw | 1 055 |
| N_excluded | 34 (të gjitha: pasiguri > 1 000 m) |
| N_retained | 1 021 (310 ok + 711 për shqyrtim) |
| Pa pasiguri koordinate | 245 |
| Kandidatë dublikatash | 8 me prioritet të lartë (dy platforma) + 131 me prioritet të ulët |
| ID të përsëritura | 0 |
| Flamujt e kërkuar (ZERO_COORDINATE, COORDINATE_OUT_OF_RANGE, COUNTRY_COORDINATE_MISMATCH, RECORDED_DATE_INVALID, RECORDED_DATE_MISMATCH) | 0 secili |
| Teste | 18 kalojnë |

## Pyetje të hapura për vendimin e Javës 4

1. Zonat: 2 apo 3? Poligonet zyrtare WDPA/AKZM para shkarkimit me DOI.
2. Odonata: vetëm Divjakë (201) apo hiqet?
3. Pragu i pasigurisë: 1 000 m apo 5 000 m? Çfarë bëhet me 245 rekordet pa pasiguri?
4. 8 çiftet ndërplatformë: rregulli për cilin rekord mbahet.
5. BIN-et e ADN-së (27): përjashtohen nga analizat në nivel specieje?
