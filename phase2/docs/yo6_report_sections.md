# YO-6 â€” Query reruns, reconciliation and validation

**Course** SOEN 363, Project Phase 2
**Contributor** Youssef (YO-6)
**Verification date** November 30, 2026
**Baseline** Merged commit `57015d3`

## Task 2 â€” Relationship and chronology checks (items 7â€“8)

The checker operates on cleaned records and resolves identifiers by source and local key. For example, a unit stay must resolve both its admission and hospital unit within its own source. A diagnosis must resolve its admission, patient and local ICD-9 dictionary code. The patient recorded on a diagnosis or diagnostic order must also agree with the patient on its admission.

A missing required parent causes quarantine. The checker distinguishes a reference to an already quarantined parent from a reference that could never be resolved. It checks parents before dependents, so a rejected examination can also invalidate its linked radiology examination and report. A clinical-note author, ordering physician, radiologist and surgeon are required. An unresolved optional staff reference, such as a triage nurse or a unit stayâ€™s responsible physician, is cleared and flagged while the valid row is retained.

The checker compares clinical timestamps in UTC. A completed admission must have a discharge strictly after admission, and an open admission cannot have a discharge timestamp. Admission must occur on or after birth and cannot begin after the recorded date of death. A deceased admission must refer to a deceased patient whose recorded death falls within the admission. Unit entry must fall within the admission. A supplied exit must be after entry and within the admission, or the optional exit is cleared and flagged. A later stay is quarantined if its entry precedes a known earlier exit in that admission. Touching endpoints are allowed, and an unknown exit cannot establish overlap.

Diagnoses, clinical notes, orders and surgery must fall within the admission. Examinations must also follow or coincide with their order. Triage may start up to 24 hours before admission and must occur by discharge where a discharge exists. Radiology examinations link to the timed diagnostic examination, and radiology reports must be dated at or after that examination. Reports can be finalized after discharge.

**Observed in the frozen data.** Source A admission 65 (global admission 65) was retained and flagged for no valid Primary diagnosis. YO-6 matched all 43 such flags to Rule 9 by source and local admission ID. The pipeline preserves the admission and its independently valid care records because a missing diagnosis supplies no evidence of what the correct code should be.

**Constructed test cases.** The relationship tests exercise a parent ID present only in a different source, an unresolved optional staff link, a rejected examination with dependent radiology records, overlapping and boundary-touching unit stays, and a death outside the admission window. The invalid-Primary test verifies that the admission and valid children survive. These cases exercise the checker independently of the frozen data. [Relationship tests](../../pipeline/test_check_relations.py)

## Task 4 â€” Python import into PostgreSQL

The importer uses psycopg with connection settings from `.env` and explicitly selects `hospital_phase2`. It checks that the integrated CSVs exist before loading. CSV headers are validated against insertable columns, fields are read as strings to preserve values such as ICD-9 codes with leading zeros, and empty fields are converted to SQL NULL. The load order puts source metadata, reference data and patients before admissions and their dependent records. Table and column identifiers are quoted through psycopg, and row values are supplied separately as parameters. For exported IDs in identity columns defined as GENERATED ALWAYS, the importer explicitly permits the supplied values.

The import installs the Schema v2 DDL and the repository trigger script within the import transaction. Batch inserts use savepoints. After a batch failure, diagnostic row replay runs in a rollback-only savepoint and identifies the failing CSV row and SQLSTATE where possible. A propagated failure rolls back the rebuild. Once loading succeeds, the importer discovers actual identity columns and restarts sequences beyond the loaded key range using the configured increment. Empty tables restart at the configured start.

The full runner checks the server database name before the rebuild and verifies exact table counts, quarantine audit counts and duplicates, and the next identity values before the outer transaction commits. The rebuild requires explicit authorization, and a repeat rebuild reloads the same data-derived inputs rather than appending rows. YO-4 implemented the rebuild and mock-based verification tests. The merged SA-5 report records an earlier live rebuild for its query reruns. YO-6 ran the data-only pipeline, repeated the non-destructive automated tests, and verified the existing database through read-only queries. [Importer](../../pipeline/import_db.py) Â· [Runner](../../run_all.py) Â· [Earlier SA-5 evidence](sa5_query_reruns.md)

## Tasks 5 and 6 â€” Validation and integrity summary

Task 5â€™s detail query returned 43 records, all in Rule 9. Task 6 Query 6 uses `UNION ALL` to combine one aggregate per rule. Each `COUNT(*)` returns zero for an empty rule result, so the output records which checks ran and passed even when no violation rows exist. Counts are per rule and may overlap in general. The two statements agreed on all 11 categories in the same read-only snapshot.

| Rule | Task 6 Query 6 check_name | violation_count |
| ---: | --- | ---: |
| 1 | Primary key uniqueness and presence | 0 |
| 2 | Foreign key references | 0 |
| 3 | Admissions with missing patients | 0 |
| 4 | Diagnoses with missing admissions or ICD-9 entries | 0 |
| 5 | Patient and admission consistency | 0 |
| 6 | Discharge after admission | 0 |
| 7 | Unit exit after entry | 0 |
| 8 | Examinations and procedures within admission | 0 |
| 9 | Completed admissions without Primary diagnosis | 43 |
| 10 | Discharge information and admission status | 0 |
| 11 | Required fields and valid categories | 0 |

The other ten categories passed. The missing Primary diagnosis is a documented data-quality limitation in the regenerated checker flags and the SQL validation results. Supplying a diagnosis would introduce unsupported clinical information, and deleting these admissions would remove independently valid care records. [Task 5 SQL](../../sql/validation.sql) Â· [Task 6 Query 6 SQL](../../sql/task6_queries.sql)

## Phase 1 query reruns

All four original SQL statements ran unchanged on `hospital_phase2`. The final SQL is in [phase1_queries_v2.sql](../../sql/phase1_queries_v2.sql). The comparison below uses the Phase 1 `COPY` records in the checked-in [data.sql](../../data/data.sql), evaluated offline with the original predicates, joins, distinct projections and rounding. As a baseline check, the dump reproduced every patient identifier, name and admission count in the teamâ€™s Phase 1 Q6 CSV. PostgreSQL reported that `hospital_management` does not exist on the configured server, so the Phase 1 column represents the repository snapshot.

| Query | What it asks | Phase 1 snapshot rows | Phase 2 live rows | SQL changed? |
| --- | --- | ---: | ---: | --- |
| Q5 | Completed ICU or CCU stays longer than seven days | 3 | [4](../../reports/phase1_reruns/q05_phase2.csv) | No |
| Q7 | Later ICU or CCU entry in an Emergency Department admission | 12 | [165](../../reports/phase1_reruns/q07_phase2.csv) | No |
| Q9 | Mean completed stay by critical care unit type | 4 | [4](../../reports/phase1_reruns/q09_phase2.csv) | No |
| Q12 | Discharge-summary notes containing recovery | 26 | [391](../../reports/phase1_reruns/q12_phase2.csv) | No |

**Q5.** The unchanged query returns four ICU stays, one per source, each lasting 7 days and 22 hours (7.92 days). The Phase 1 snapshot contains one ICU and two CCU stays at 8.00, 8.00 and 7.04 days. The datasets contain different qualifying stays, and the strict cutoff excludes four exactly-seven-day stays in Phase 2 and one in the Phase 1 snapshot.

**Q7.** The unchanged query returns 165 distinct output rows across 165 admissions and 152 patients, compared with 12 rows across nine admissions and six patients in the Phase 1 snapshot. The four-source dataset supplies more qualifying encounters, and the query still requires the same admission and a unit entry strictly later than admission.

**Q9.** The unchanged query returns all four unit types in both datasets. The completed-stay populations grew from 2â€“11 per unit in the Phase 1 snapshot to 345â€“351 per unit in Phase 2, with lower mean stays in all four units.

| Unit | Phase 1 completed stays | Phase 1 mean days | Phase 2 completed stays | Phase 2 mean days |
| --- | ---: | ---: | ---: | ---: |
| CCU | 5 | 4.01 | 346 | 2.44 |
| ICU | 11 | 2.98 | 351 | 2.78 |
| MICU | 2 | 3.00 | 345 | 2.39 |
| SICU | 2 | 5.50 | 348 | 2.52 |

**Q12.** The unchanged case-insensitive substring predicate returns 391 distinct output rows for 390 patients, compared with 26 rows for 24 patients in the Phase 1 snapshot. The integrated dataset contains more discharge summaries with matching text. All returned matches in both datasets also contain the standalone word, so preserving the original substring semantics adds no extra rows in either observed dataset.

### Q5 screenshot evidence

The Phase 1 reportâ€™s Q5 slot showed Q20 output according to the assignment correction. Replace it with a Data Output capture from the original Phase 1 database when that database is available. The repository snapshot indicates three rows, with durations 8.00, 8.00 and 7.04 days.

1. In pgAdmin, open Query Tool on `hospital_management`. Execute `BEGIN READ ONLY;` and then `SELECT current_database(), current_setting('transaction_read_only');` in that tab. Verify `hospital_management` and `on`.
2. Paste and execute the exact Q5 SQL below as a separate selection in the same tab. Capture the Data Output grid with the database context visible. Save it as `q05_phase1.png`, then execute `ROLLBACK;`.
3. Open a separate Query Tool on `hospital_phase2`. Execute `BEGIN READ ONLY;`, `SET LOCAL TIME ZONE 'UTC';`, and the same connection check. Execute the same Q5 SQL, capture all four rows as `q05_phase2.png`, and execute `ROLLBACK;`. Rows with equal durations may display in a different order.

**Phase 1 screenshot placeholder** â€” `q05_phase1.png`
**Phase 2 screenshot placeholder** â€” `q05_phase2.png`

## Reconciliation

The [reconciliation CSV](../../reports/reconciliation.csv) contains all 60 source/entity rows and five total rows. Raw counts include malformed instances. The loader yields 30,089 parsed rows from 30,091 raw instances, so the two broken lines are subtracted only once. The cleaning stage removes 126 exact duplicates, 47 within-source patient duplicates and 70 quarantine records. The corrected checker accepts all 29,846 cleaned rows and flags 43 admissions. Integration records zero rejections and zero unresolved optional links.

For patient attribution, each global patient ID is counted once under its earliest source and local ID in the live patient source map. This follows the integration ordering used to assign global IDs. Thirteen B records and twelve D records share an ID with an earlier source and are counted as merges. The attribution is for counting patients and can differ from the source used for a particular merged field. For ICD-9, the shared dictionary is attributed to A, the first source in integration order, and the 120 repeated codes in B, C and D are included in â€œDuplicates removed.â€ The live database has one row per code and one row per global patient ID.

| Source | Raw | Broken lines | Cleaning quarantines | Duplicates removed | Check quarantines | Patient merges | Final source-derived rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 7,144 | 1 | 15 | 35 | 0 | 0 | 7,093 |
| B | 7,840 | 1 | 20 | 104 | 0 | 13 | 7,702 |
| C | 7,366 | 0 | 15 | 77 | 0 | 0 | 7,274 |
| D | 7,741 | 0 | 20 | 77 | 0 | 12 | 7,632 |
| **Total** | **30,091** | **2** | **70** | **293** | **0** | **25** | **29,701** |

**Bridge to the database.** 29,846 accepted rows âˆ’ 120 shared ICD-9 copies âˆ’ 25 patient merges = 29,701 source-derived rows. Adding 4 source metadata rows, 2,400 patient mappings and 10 match candidates gives 32,115 integrated rows before the audit. Adding 72 audit rows (2 loader and 70 cleaning rejections) gives 32,187 rows across 19 tables. Integration rejections contribute zero. The audit and matching tables account for pipeline activity and are excluded from source-record totals. All 60 equations balance, and the database gap is zero.

### Exact PostgreSQL counts

| Table | Rows | Table | Rows |
| --- | ---: | --- | ---: |
| source_systems | 4 | healthcare_professionals | 201 |
| hospital_units | 32 | icd9_dictionary | 40 |
| patients | 2,375 | patient_source_map | 2,400 |
| patient_match_candidates | 10 | admissions | 4,000 |
| triage_assessments | 3,801 | unit_stays | 5,200 |
| diagnoses | 5,942 | clinical_notes | 1,566 |
| discharge_records | 3,801 | diagnostic_orders | 800 |
| diagnostic_examinations | 761 | radiology_examinations | 361 |
| radiology_reports | 340 | surgical_procedures | 481 |
| quarantine_records | 72 | **Total** | **32,187** |

## Known limitations and reproducibility evidence

- The checked-in checker counts and example report predate the YO-2 correction. Replaying the historical checker from `ce10439` against freshly cleaned data returned 43 rejected admissions and 221 rejected dependent rows. Every historical rejection key was found in the current accepted output. The regenerated counts and the live database support the corrected outcome. The existing reports were preserved.
- `python run_all.py --skip-import` regenerated the count reports, flags and integrated CSVs in a temporary directory and skipped both PostgreSQL stages. Exact live counts agreed by table and by source where the final table retains a source code. Patient mapping keys and rule labels, ICD-9 keys and audit entry identifiers and reasons also matched the integrated CSVs.
- The four unchanged statements were checked against independent SQL counts or aggregates, including the Q5 seven-day boundary and Q12 word boundaries. Task 5 and Task 6 Query 6 were executed in the same repeatable-read, read-only PostgreSQL transaction as the Phase 2 reruns. The Phase 1 snapshot comparison was computed from the tracked dump without restoring it to a database.
- `python -m pytest -q phase2 pipeline` passed 55 tests, including frozen-source checksum verification, relationship checks and mocked import/orchestration tests. Live rebuild and trigger-write tests were outside the YO-6 verification scope.
- The separate pgAdmin captures remain pending. Phase 1 live capture requires access to the original `hospital_management` database.

### Individual contribution and AI assistance

Youssef is responsible for the YO-6 deliverables. OpenAI Codex assisted with inspecting the merged implementation, executing the data-only pipeline and read-only checks, calculating reconciliation, exporting the query results and drafting this report. The command results and exports are from the assistantâ€™s verification session. The pgAdmin screenshots are reserved for manual capture.

## SQL used for the reruns

### Q5

```sql
-- Query 05
-- Find all ICU or CCU unit stays that lasted more than seven days. Display the patient name, unit type, unit entry time, unit exit time, and calculated length of stay.
--
-- Q5: Find ICU or CCU stays longer than 7 days.
-- Join patients, admissions, unit stays, and hospital units.
-- Only include completed stays lasting strictly more than 7 days.
SELECT
    p.first_name,
    p.last_name,
    hu.unit_type,
    us.entry_datetime,
    us.exit_datetime,
    ROUND(
        EXTRACT(EPOCH FROM
            (us.exit_datetime - us.entry_datetime)
        ) / 86400.0,
        2
    ) AS length_of_stay_days
FROM patients p
JOIN admissions a
    ON p.patient_id = a.patient_id
JOIN unit_stays us
    ON a.admission_id = us.admission_id
JOIN hospital_units hu
    ON us.unit_id = hu.unit_id
WHERE hu.unit_type IN ('ICU', 'CCU')
  AND us.exit_datetime IS NOT NULL
  AND us.exit_datetime - us.entry_datetime > INTERVAL '7 days'
ORDER BY length_of_stay_days DESC;
```

### Q7

```sql
-- Query 07
-- List all patients who entered the hospital through the Emergency Department and were later transferred to an ICU or CCU during the same admission.
--
-- Q7: Find patients admitted through the Emergency Department
-- who subsequently entered ICU or CCU during the same admission.
SELECT DISTINCT
    p.first_name,
    p.last_name,
    a.admission_id,
    a.admission_datetime,
    hu.unit_type,
    us.entry_datetime
FROM patients p
JOIN admissions a
    ON p.patient_id = a.patient_id
JOIN unit_stays us
    ON a.admission_id = us.admission_id
JOIN hospital_units hu
    ON us.unit_id = hu.unit_id
WHERE a.admission_source = 'Emergency Department'
  AND hu.unit_type IN ('ICU', 'CCU')
  AND us.entry_datetime > a.admission_datetime
ORDER BY a.admission_id, us.entry_datetime;
```

### Q9

```sql
-- Query 09
-- Calculate the average length of stay for each critical care unit type, such as MICU, SICU, ICU, and CCU. Display the unit type and its average length of stay.
--
-- Q9: Calculate the average length of stay for each
-- critical-care unit type: MICU, SICU, ICU, and CCU.
-- Include only completed stays.
SELECT
    hu.unit_type,
    ROUND(
        AVG(
            EXTRACT(EPOCH FROM (
                us.exit_datetime - us.entry_datetime
            )) / 86400.0
        ),
        2
    ) AS average_stay_days
FROM unit_stays us
JOIN hospital_units hu
    ON us.unit_id = hu.unit_id
WHERE hu.unit_type IN ('MICU', 'SICU', 'ICU', 'CCU')
  AND us.exit_datetime IS NOT NULL
GROUP BY hu.unit_type
ORDER BY hu.unit_type;
```

### Q12

```sql
-- Query 12
-- Find all patients whose discharge-summary clinical note contains the keyword â€œrecoveryâ€. The search should be case-insensitive.
--
-- Q12: Find patients whose discharge-summary clinical
-- notes contain "recovery", regardless of capitalization.
SELECT DISTINCT
    p.first_name,
    p.last_name,
    a.admission_id,
    cn.note_datetime,
    cn.note_contents
FROM patients p
JOIN admissions a
    ON p.patient_id = a.patient_id
JOIN clinical_notes cn
    ON a.admission_id = cn.admission_id
WHERE cn.note_type = 'Discharge Summary'
  AND cn.note_contents ILIKE '%recovery%'
ORDER BY p.last_name, p.first_name, a.admission_id;
```
