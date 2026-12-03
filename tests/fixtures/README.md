# tests/fixtures — të dhëna SINTETIKE

⚠️ **Asnjë skedar në këtë dosje nuk është e dhënë reale e GBIF.**

| Skedari | Çfarë është |
|---|---|
| `sample_search_response.json` | Përgjigje e sajuar në formatin e GBIF Search (Java 1–2) |
| `synthetic_quality_cases.csv` | 15 rekorde krejtësisht të sajuara, me gabime të qëllimshme, për testet e cilësisë (Java 3) |

- ID-të fillojnë me `SYN-`, datasetet quhen `SYN-DATASET-A/B` dhe emrat e specieve janë të shpikur (`Testus exemplaris`, `Fictiva alata`, `Imaginaria colorata`).
- Kolona `synthetic` = `TRUE` në çdo rresht; kolona `case` përshkruan gabimin e qëllimshëm.
- **Nuk përdoren për pretendime shkencore ose për numërime reale.** Të dhënat reale janë vetëm te `data/raw/` (nga GBIF, me manifest).
