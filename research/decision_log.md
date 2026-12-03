# Decision log

Çdo vendim metodologjik regjistrohet këtu me alternativat dhe arsyen. Statusi: **paraprak** (mund të ndryshojë deri në Javën 4) ose **final**.

| ID | Data | Vendimi | Alternativat e shqyrtuara | Arsyeja / prova | Statusi | Rishikohet |
|---|---|---|---|---|---|---|
| D1 | 26.11.2026 | **Lepidoptera** grupi kryesor | Odonata si grup kryesor; Coleoptera; të gjitha insektet | 239–289 rekorde për zonë në të 3 zonat (`preview.json`); listë referencë kombëtare [L1] | Paraprak | Java 4 |
| D2 | 26.11.2026 | **Odonata** vetëm për Divjakë-Karavasta ose hiqet | Odonata në të 3 zonat; ngritje në nivel rendi | 209 rekorde në Divjakë, por 21 në Llogara dhe 12 në Dajti; fauna kombëtare pak e njohur [L5] | Paraprak | Java 4 |
| D3 | 26.11.2026 | Njësia e analizës = **rekordi GBIF (`gbifID`)** | Vrojtimi; individi; fotografia | Vetëm rekordi është i matshëm dhe i gjurmueshëm; individët nuk maten [L2] | Final | — |
| D4 | 26.11.2026 | Pragu i pasigurisë së koordinatës: **≤ 1 000 m**; bosh = mbahet me `warning` | 100 m; 5 000 m; përjashtim i rekordeve pa pasiguri | Mediana 7 m, max ~28 km; 48/233 pa vlerë. Pragu testohet me skenarë alternativë (PK3) | Paraprak | Java 3–4 |
| D5 | 26.11.2026 | Intervali i viteve: **2000–2025** | 2010–2025; vetëm 2020–2025 | Mostra është e njëanshme drejt rekordeve të reja (API kthen më të rejat së pari); duhet parë shpërndarja e plotë | Paraprak | Java 3 |
| D6 | 26.11.2026 | Issue flags **nuk përjashtojnë automatikisht**; ruhen dhe kontrollohen 20–30 manualisht | Përjashtim i çdo rekordi me flamur | 114/233 kanë ≥1 flamur, shumica informuese (p.sh. `CONTINENT_DERIVED_FROM_COORDINATES`); [L3] rekomandon kontroll rast pas rasti | Paraprak | Java 4 |
| D7 | 26.11.2026 | Deduplikim me **4 hapa**; kandidatët ndërburimorë shënohen, nuk fshihen | Bashkim sipas emrit + datës | Në një park turistik disa njerëz shohin të njëjtën specie në të njëjtën ditë; secili vrojtim është i vlefshëm | Paraprak | Java 3 |
| D8 | 26.11.2026 | Mostra me **API Search**; dataset-i final me **Occurrence Download + DOI** | Vetëm API Search me paginim | API Search nuk ka DOI dhe ka kufi paginimi [D1, D2] | Final | — |
| D9 | 26.11.2026 | `datasetName` plotësohet nga GBIF `/dataset/{key}` kur mungon | Lënie bosh | Mungon në 134/233 rekorde; e nevojshme për proveniencë dhe raportim sipas burimit | Final | — |
| D10 | 26.11.2026 | **BioCLIP** kandidati i parë AI; BioCLIP 2 si krahasim | Vetëm BioCLIP 2; model i trajnuar nga ne | Më i lehtë për CPU; i dokumentuar [L4]; projekti nuk trajnon modele | Paraprak | Java 4 |
| D11 | 26.11.2026 | Fotot e testimit zgjidhen sipas `ai/photo_criteria.md`; **nuk raportohet saktësi** në Javën 2 | Testim i menjëhershëm | Etiketat referencë dhe licencat duhet të përgatiten para çdo matjeje | Final | — |
| D12 | 26.11.2026 | Taksonet me status IUCN VU/EN/CR shfaqen të **agreguara** (≥ 1 km) | Pika të sakta për të gjitha | Mbrojtja e specieve të ndjeshme | Paraprak | Java 7 |

## Pyetje për mentorin (kontrolli i Javës 2)

1. A pranohet Lepidoptera si grup kryesor dhe Odonata vetëm për Divjakën (D1, D2)?
2. A është i arsyeshëm pragu 1 000 m për pasigurinë e koordinatës (D4)?
3. A duhet ruajtur zona e tretë (Dajti) si shembull i sampling bias, apo mjaftojnë 2 zona?
4. A ka akses grupi te burimet S1 (*Fluturat e Shqipërisë*) dhe S2 (listat e Odonata nga FShN)?

## Java 3 — vendime të reja (03.12.2026)

| ID | Data | Vendimi | Alternativat e shqyrtuara | Arsyeja / prova | Statusi | Rishikohet |
|---|---|---|---|---|---|---|
| D13 | 03.12.2026 | ETL v0 merr **të gjitha** rekordet me API Search (6 kërkime, 1 055 rekorde, të plota) | Vetëm mostër; Occurrence Download menjëherë | Vëllimi është i vogël (≤ 300 për kërkim, larg kufirit 100 000); Download me DOI mbetet për datasetin final | Paraprak | Java 4 |
| D14 | 03.12.2026 | ETL **nuk** dërgon `hasCoordinate`/`hasGeospatialIssue` te GBIF | Filtrim te API (si në Javën 1–2) | Problemet duhen numëruar te `flow_counts`, jo fshehur. Rezultati: 0 rekorde me probleme gjeohapësinore | Final | — |
| D15 | 03.12.2026 | Një **arsye kryesore** përjashtimi sipas prioritetit; të gjitha arsyet ruhen te `exclusion_reasons` | Numërim i çdo arsyeje | Shmang dyfishimin; `N_raw = N_retained + N_excluded` (1 055 = 1 021 + 34) | Final | — |
| D16 | 03.12.2026 | Flamujt informues të GBIF (`CONTINENT_DERIVED_FROM_COORDINATES`, `TAXON_ID_NOT_FOUND`, `GEODETIC_DATUM_ASSUMED_WGS84` etj.) **nuk** flamurojnë rekordin | Çdo flamur = shqyrtim | Janë plotësime/interpretime të GBIF, jo gabime; numërohen në profil. Efekti real është i vogël (9 rekorde kalojnë nga `warning` në `ok`), sepse shumica kanë edhe `COORDINATE_ROUNDED`, i cili mbetet për shqyrtim | Paraprak | Java 4 |
| D17 | 03.12.2026 | Dublikatat: **3 rregulla** (A, C me prioritet të lartë; B me prioritet të ulët); asnjë bashkim automatik | Bashkim sipas emrit + datës | Rregulli B (131 çifte) kap kryesisht disa individë të parë nga i njëjti vrojtues; rregulli C (8 çifte) kap të njëjtin vrojtim në iNaturalist + Observation.org | Paraprak | Java 4 |
| D18 | 03.12.2026 | `recordedBy` ruhet vetëm si **hash** (12 shenja) në `preview_v0.csv` | Emri i plotë; heqje e plotë | Duhet për dublikatat dhe për matjen e përqendrimit të vrojtuesve, pa kopjuar emra personash | Final | — |
| D19 | 03.12.2026 | Parseri i datave pranon vetëm formate të plota (YYYY, YYYY-MM, YYYY-MM-DD) | Lexim tolerant | Testi sintetik zbuloi që “2021-13-45” lexohej si viti 2021; u rregullua (edhe në kodin e Javës 1) | Final | — |
| D20 | 03.12.2026 | `data/raw/` ruhet në git (≈6 MB) | Vetëm manifesti | Dorëzim i Javës 3 dhe bazë e riprodhueshmërisë; rishikohet nëse Download del i madh | Paraprak | Java 4 |

## Kontrolli manual i 8 rreshtave (prova paraprake, Java 3)

Jo auditimi i plotë (ai vjen në Javët 4+). Rreshtat u zgjodhën për të mbuluar llojet e ndryshme të problemeve.

| gbif_id | Burimi | Çfarë u pa | Pasiguria / gjetja | Propozim |
|---|---|---|---|---|
| 5153768141 | iNaturalist | *Aglais io*, Divjakë, shkurt 2025 | Pasiguri **27 877 m**: rrethi është më i madh se vetë zona; vendndodhja ka gjasa të jetë fshehur qëllimisht nga vrojtuesi | Përjashtimi (>1 000 m) është i saktë |
| 4091797703 | iNaturalist | *Nymphalis antiopa*, Divjakë, prill 2023 | Pasiguri 4 491 m + `COORDINATE_ROUNDED` | Përjashtimi i saktë; të testohet pragu 5 000 m te PK3 |
| 5198678601 + 5234241535 | iNaturalist + Observation.org | *Lycaena phlaeas*, Divjakë, 31.05.2025, ~270 m larg njëri-tjetrit | Ka gjasa të jetë i njëjti vrojtim në dy platforma, por mund të jenë edhe dy vrojtues | Mbahen të dy me `possible_duplicate`; rregull për Javën 4: nëse konfirmohet, mbahet ai me pasiguri më të vogël (3 m) |
| 5104522799 | iNaturalist | *Colias croceus* me `TAXON_MATCH_FUZZY` | Emri i species përputhet; përputhja e përafërt duket se vjen nga autori i emrit, jo nga specia (e paverifikuar) | Propozim: pranohet nëse gjinia + specia përputhen saktë; kontroll i 67 rasteve fuzzy |
| 4913608881 | iBOL | “BOLD:ACE0451”, rank `UNRANKED` | Nuk është emër specieje, por grupim ADN-je (BIN) | Përjashtohet nga analizat në nivel specieje; mund të përdoret vetëm në nivel rendi |
| 3351533811 | INSDC Sequences | *Adscita mannii*, Llogara, 2014, ekzemplar muzeal | Koordinata me 2 shifra dhjetore (~1 km), pa pasiguri; mund të jetë jashtë parkut | Mbahet me `warning`; kontroll kur të vijnë poligonet zyrtare |
| 5157890578 | Observation.org | *Gonepteryx cleopatra*, Divjakë, prill 2025 | Rekord i pastër, pasiguri 4 m, pa foto | Shembull i rekordit “ok”; Observation.org ka shpesh 0 foto → ndikon te eksperimenti AI |

**Pasiguritë që mbeten:** a janë rregullat e dublikatave shumë të rrepta apo shumë të buta (pa verifikim manual të të 8 çifteve C); si të trajtohen BIN-et e ADN-së; a duhet pragu i pasigurisë 1 000 m apo 5 000 m.

## Çfarë mbetet të verifikohet para ngrirjes së protokollit (Java 4)

- **Kufijtë:** poligonet zyrtare WDPA/AKZM. Numrat e Javës 3 janë ende me kuti përafruese.
- **Grupi i insekteve:** Odonata vetëm për Divjakë (D2). Me të dhënat e plota: Divjakë 201, Llogara 19, Dajti 12 të mbajtura.
- **Periudha:** 89% e rekordeve janë 2021–2025 → të vendoset nëse intervali 2000–2025 mbahet apo raportohet veçmas para/pas 2021 (D5).
- **Filtrat:** pragu i pasigurisë (D4), trajtimi i 245 rekordeve pa pasiguri, BIN-et e ADN-së, rregullat e dublikatave (D17).
- **Komentet e mentorit nga Java 2:** të shënohen këtu kur të merren.
