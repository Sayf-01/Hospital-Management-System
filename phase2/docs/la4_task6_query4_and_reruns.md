# LA-4: Task 6 query 4 and reruns of Q1, Q3, Q4 and Q17

Author: Lamees (LA-4) · November 30, 2026

The queries were run on `hospital_phase2`, built from the frozen full data by `run_all.py`
(32,187 rows, the same build as on Neon). The Phase 1 results come from the Phase 1 database
(`schema/schema.sql` and `data/data.sql`). Times are in UTC, the time zone of the Phase 2
database.

## Task 6 query 4: average completed admission length by continent

**SQL:** `sql/task6_query4.sql` · **CSV:** `reports/task6/la4/task6_q4.csv` ·
**Screenshot:** `reports/task6/la4/task6_q4.png`

```sql
SELECT  s.continent,
        COUNT(*) AS completed_admissions,
        ROUND(AVG(EXTRACT(EPOCH FROM (a.discharge_datetime - a.admission_datetime)) / 86400.0), 2)
            AS avg_length_days
FROM    admissions a
JOIN    source_systems s ON s.source_code = a.source_code
WHERE   a.discharge_datetime IS NOT NULL
GROUP BY s.continent
ORDER BY s.continent;
```

| Continent | Hospital | Completed admissions | Average length (days) |
| --- | --- | --: | --: |
| Asia | C, Sakura Bay Medical Center | 931 | 2.63 |
| Europe | B, Rhine Valley Klinikum | 988 | 2.61 |
| North America | A, Maple Ridge General | 903 | 2.68 |
| Oceania | D, Southern Cross Hospital | 979 | 2.59 |

**Explanation:** completed admissions last 2.59 to 2.68 days on average on every continent,
with North America the longest and Oceania the shortest. The 3,801 completed admissions are
counted; the 199 still open (no discharge time) are left out. Because both timestamps are
stored as UTC instants (`TIMESTAMPTZ`), the averages compare real time spent in hospital,
even for stays that cross a daylight-saving change or come from different time zones.

## Reruns: summary

All four queries ran unchanged: every table and column they use still exists in
`sql/schema_v2.sql`. The SQL is in `sql/phase1_queries_v2.sql`, and both sets of results are
in `reports/phase1_reruns/` (`qNN_phase1.csv`, `qNN_phase2.csv`).

| Query | What it asks | Phase 1 rows | Phase 2 rows | SQL changed? |
| --- | --- | --: | --: | --- |
| Q1 | Patients triaged as High-Priority Emergency, with admission date | 9 | 1,269 | No |
| Q3 | Discharged admissions with no surgical procedure | 84 | 3,277 | No |
| Q4 | Patients with a radiology exam and a surgery in the same admission | 14 | 208 | No |
| Q17 | Admissions with more than one distinct ICD-9 code | 33 | 1,954 | No |

Q1, Q3 and Q4 have no `ORDER BY`, as in Phase 1, so the row order in their CSVs is not
meaningful.

## Q1: High-Priority Emergency patients

**Result:** 1,269 rows (Phase 1: 9).

| Hospital | Rows | Patients |
| --- | --: | --: |
| A | 301 | 300 |
| B | 330 | 329 |
| C | 311 | 310 |
| D | 327 | 326 |
| **Total** | **1,269** | |

**Why:** each hospital used its own triage scale (A `1/3/5`, B `P1/P2/P3`, C
`Red/Yellow/Green`, D `1/2/3`). Cleaning mapped all of them to the three Phase 1 labels, so
the query's filter `priority_level = 'High-Priority Emergency'` finds the high-priority
triages from every hospital without any change to the SQL. Without that mapping it would
only have found exact matches of the label. There is one row per admission: the `IN`
subquery does not repeat an admission that has two High-Priority triages (in Phase 1,
admission 28 has two, which is why 10 triages gave 9 rows). In each hospital, one patient had
two High-Priority admissions, so rows exceed patients by one.

## Q3: discharged without surgery

**Result:** 3,277 admissions (Phase 1: 84): 780 from A, 852 from B, 802 from C, 843 from D.

**Why:** of the 3,753 admissions with status `Discharged`, 476 had a surgery, which leaves
3,277. The 48 `Deceased` admissions and the 199 still `Admitted` are correctly left out by
`admission_status = 'Discharged'`. `NOT IN` is safe here because `surgical_procedures.admission_id`
is `NOT NULL` in schema v2. A single null in that column would make `NOT IN` return no rows.
Each surgery points to its own hospital's admission through the global `admission_id`, so a
surgery in one hospital never removes an admission from another.

## Q4: radiology and surgery in the same admission

**Result:** 208 patients (Phase 1: 14): 48 from A only, 55 from B only, 51 from C only, 53
from D only, and 1 merged patient who qualifies through admissions in both A and B.

**Why:** the radiology exam is still linked to its admission through
exam → order → admission, and that chain now uses global IDs, so an exam cannot be matched to
an admission in a different hospital. The query requires both events in the same
`admission_id`. A merged patient with surgery in one hospital and radiology in another would
not qualify. Four patients in the result are merged across two hospitals (M1). Because the
query selects from `patients` with `IN`, each appears only once, even the patient who
qualifies in two hospitals.

## Q17: more than one distinct ICD-9 code in one admission

**Result:** 1,954 admissions (Phase 1: 33): 467 from A, 506 from B, 480 from C, 501 from D.
Every one has exactly 2 distinct codes.

**Why:** `COUNT(DISTINCT icd9_code)` counts codes, not diagnosis rows, so a repeated code
would count once. After cleaning removed exact duplicates, no admission lists the same code
twice. The codes compare correctly across hospitals because cleaning standardized the ICD-9
format: B could omit the dot (`0389`) and D could lose the leading zero (`38.9`). Both
were restored to the dictionary form `038.9`, and every diagnosis code now matches an
`icd9_dictionary` entry. The query groups by `admission_id`, and each admission belongs to one
hospital, so diagnoses from two hospitals are never combined, even for a merged patient.
