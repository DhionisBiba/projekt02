# Shënim për mbulimin e të dhënave dhe sampling bias — Java 3

**Burimi i shifrave:** `outputs/coverage_by_area_v0.csv` dhe `data/processed/preview_v0.csv`, të llogaritura nga kodi mbi 1 055 rekorde reale GBIF (03.12.2026). Parametrat: GBIF Occurrence Search, kuti përafruese (`configs/areas.json` v0.1-java1), vitet 2000–2025, `country=AL`, taksonet Lepidoptera dhe Odonata, pa filtër `hasCoordinate`/`hasGeospatialIssue` (`configs/etl_v0.json`).

> **Rekorde ≠ individë.** Numri i rekordeve tregon sa herë dikush dokumentoi një insekt dhe e publikoi. Nuk mat sa insekte ka, as ndikimin e turizmit.

## 1. Mbulimi sipas zonës

| Zona | Grupi | Rekorde | Vitet | Me koordinata | Me pasiguri | Me foto | Burimi kryesor | Të mbajtura |
|---|---|---|---|---|---|---|---|---|
| Dajti | Lepidoptera | 285 | 2007–2025 (12 vite) | 100% | 56% | 56% | Observation.org | 280 |
| Dajti | Odonata | 12 | 2023–2024 | 100% | 42% | 100% | iNaturalist | 12 |
| Divjakë-Karavasta | Lepidoptera | 289 | 2014–2025 (11) | 100% | 94% | 76% | iNaturalist | 281 |
| Divjakë-Karavasta | Odonata | 209 | 2016–2025 (8) | 100% | 94% | 79% | iNaturalist | 201 |
| Llogara | Lepidoptera | 239 | 2011–2025 (12) | 100% | 65% | 41% | Observation.org | 228 |
| Llogara | Odonata | 21 | 2018–2025 (5) | 100% | 95% | 76% | Observation.org | 19 |

“Me koordinata” është 100% sipas ndërtimit: kërkimi me poligon kthen vetëm rekorde me koordinata. Rekordet pa koordinata nuk shihen nga kjo metodë.

## 2. Pse numrat ndryshojnë: intensiteti i vrojtimit, jo biodiversiteti

**Intensiteti i vrojtimit dhe disa vrojtues shumë aktivë.** 1 055 rekordet vijnë nga 177 vrojtues (identifikuar me hash, jo me emër), por **një vrojtues i vetëm jep 24% të të gjitha rekordeve** dhe **48% të rekordeve të Divjakës** (248 rekorde iNaturalist, 239 prej tyre në Divjakë, kryesisht tetor–nëntor 2022–2023). Kjo përputhet me [L7]: pak përdorues japin shumicën e të dhënave. Nëse ky person nuk do të kishte vizituar Divjakën, “kulmi” i saj do të zhdukej.

**Koha: platformat, jo insektet.** 89% e rekordeve janë nga 2021–2025. Kjo pasqyron rritjen e iNaturalist dhe Observation.org, jo rritjen e insekteve. Zonat nuk krahasohen dot ndër vite pa e marrë parasysh këtë.

**Sezonaliteti.** Rekordet kulmojnë në qershor (269) dhe pothuajse mungojnë në dhjetor–mars (46 gjithsej), sepse fluturat dhe pilivesat janë më aktive në verë, por edhe sepse njerëzit dalin më shumë në natyrë. Kulmi i dytë në tetor (167) shpjegohet kryesisht nga një vrojtues i vetëm (44% e rekordeve të tetorit).

**Fundjava.** 39% e rekordeve janë në fundjavë, ndërsa 2 nga 7 ditë do të jepnin rreth 29%. Ky është i njëjti model si te [L7]: njerëzit vrojtojnë kur kanë kohë të lirë.

**Aksesueshmëria.** Dajti (afër Tiranës, me teleferik) ka rekordet më të vjetra (që nga 2007) dhe më shumë burime (8 datasete). Llogara, një ndalesë në rrugën turistike bregdetare, mbulohet kryesisht nga Observation.org dhe izeltlabuak.hu, platforma me bazë në Holandë dhe Hungari, gjë që sugjeron vrojtues të huaj në kalim (hipotezë, jo e verifikuar). Divjaka mbulohet kryesisht nga iNaturalist. Pra çdo zonë “shihet” nga platforma dhe vrojtues të ndryshëm.

**Saktësia e vendndodhjes ndryshon sipas zonës.** Vetëm 56% e rekordeve të Dajtit dhe 65% e Llogarasë kanë pasiguri koordinate, kundrejt 94% në Divjakë. Kjo lidhet me burimin, jo me zonën.

## 3. Çfarë do të thotë për projektin

- Numri i taksoneve të dokumentuara (Dajti 101, Llogara 93, Divjakë 85 pas filtrave) **nuk** është renditje e biodiversitetit. Dajti ka më shumë vite dhe më shumë burime vrojtimi.
- Krahasimet midis zonave raportohen bashkë me treguesit e përpjekjes: numri i vrojtuesve, ndarja sipas burimit dhe sipas viteve.
- Odonata mbetet e qëndrueshme vetëm në Divjakë (201 të mbajtura). Llogara (19) dhe Dajti (12) mbeten shumë të ulëta për analizë (D2, vendim në Javën 4).
- Aplikacioni duhet të shfaqë paralajmërimin “më shumë rekorde ≠ më shumë insekte” pranë çdo numri sipas zonës.
