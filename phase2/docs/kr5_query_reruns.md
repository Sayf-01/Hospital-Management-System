# KR-5: Phase 1 queries rerun on the integrated Phase 2 database

**Contributor:** Krish Patel

**Execution date:** November 29, 2026

**Phase 2 database:** hospital_phase2, shared Neon database

## Results and execution

Q11, Q13, Q15 and Q20 were executed against the shared Phase 2 database using
the read-only Python runner. Krish then executed the queries in pgAdmin and
reported saving all four screenshots. Complete Phase 2 results are preserved
as CSV files rather than relying on screenshots to display thousands of rows.

The Phase 1 row counts below come from the original PostgreSQL outputs shared
during Phase 1. Phase 2 uses a larger synthetic dataset from four independent
hospitals. Patient and admission IDs were regenerated during integration and
must not be treated as matching IDs across the two phases.

| Query | Purpose | Phase 1 result rows | Phase 2 result rows | SQL adaptation |
|---|---|---:|---:|---|
| Q11 | Radiology examinations per patient, including zero | 50 | 2,375 | Query logic unchanged |
| Q13 | Admissions with radiology but no ICU/CCU stay in that admission | 50 | 177 | Query logic unchanged |
| Q15 | Unit transfers per patient across admissions | 50 | 2,375 | Query logic unchanged |
| Q20 | Surgery and radiology on the same day within one admission | 32 | 270 | Explicit UTC calendar-date comparison |

## Q11: Radiology examinations per patient

The query returns all 2,375 integrated patients, compared with 50 patients in
Phase 1. Their examination counts sum to 361, matching the number of radiology
examinations in the database. Of these patients, 2,163 have no radiology
examinations and 212 have at least one.

The larger result reflects the four-hospital patient population after identity
matching. LEFT JOIN retains patients without examinations, while counting the
radiology identifier produces zero for an unmatched patient. For merged
patients, the count includes examinations from admissions in either source.
Grouping by the integrated patient ID keeps different patients with the same
name separate.

- SQL: sql/kr5/query11.sql
- Complete Phase 2 result: reports/phase1_reruns/q11_phase2.csv
- Phase 2 screenshot: reports/phase1_reruns/q11_phase2.png

## Q13: Radiology admissions without an ICU or CCU stay

The query returns 177 admissions in Phase 2, compared with 50 in Phase 1.
Each admission has at least one radiology examination and no recorded stay in
a unit whose type is ICU or CCU during that same admission.

EXISTS prevents multiple examinations from duplicating an admission, and
NOT EXISTS applies the exclusion to that admission rather than the patient's
entire history. As in Phase 1, MICU and SICU are not excluded by this particular
query. The increase reflects the larger four-source admission population and
its generated workflow. These figures are result counts, not a clinical-rate
comparison between real populations.

- SQL: sql/kr5/query13.sql
- Complete Phase 2 result: reports/phase1_reruns/q13_phase2.csv
- Phase 2 screenshot: reports/phase1_reruns/q13_phase2.png

## Q15: Unit transfers per patient

The query returns one row for each of the 2,375 integrated patients, compared
with 50 rows in Phase 1. Phase 2 contains 1,395 counted transfers: 1,534 patients
have zero and 841 have at least one.

Transfers are calculated separately for each admission as the number of unit
placements minus one, with a minimum of zero. This excludes the first placement
in every admission and avoids counting a patient's later admission as a
transfer. The admission-level values are then summed per integrated patient,
including admissions from both hospitals when a patient was merged. LEFT JOIN
also retains patients without admissions or placements.

- SQL: sql/kr5/query15.sql
- Complete Phase 2 result: reports/phase1_reruns/q15_phase2.csv
- Phase 2 screenshot: reports/phase1_reruns/q15_phase2.png

## Q20: Same-day surgery and radiology

The query returns 270 matching surgery/examination pairs in Phase 2, compared
with 32 in Phase 1. A pair qualifies only when the surgery and radiology
examination belong to the same admission and have the same UTC calendar date.
This is a count of event pairs, not necessarily 270 patients or 270 distinct
surgical procedures. Multiple events on one day can produce several pairs.

Phase 1 used DATE casts on timestamps without time zones. Phase 2 stores
TIMESTAMPTZ values, so the rerun applies AT TIME ZONE 'UTC' before each DATE
cast. This follows the team's Phase 2 UTC convention and makes the same-day
comparison independent of the client's session time zone. It does not compare
hospital-local calendar dates. DISTINCT is omitted to preserve separate event
pairs even when their displayed procedure and examination types are identical.

- SQL: sql/kr5/query20.sql
- Complete Phase 2 result: reports/phase1_reruns/q20_phase2.csv
- Phase 2 screenshot: reports/phase1_reruns/q20_phase2.png

## Reproduction and evidence

Run the following command from the repository root, with the shared database
connection configured in the local .env:

    python phase2/run_kr5.py

The runner uses a read-only repeatable-read transaction and displays timestamps
in UTC. It writes the four full result CSVs and reports/phase1_reruns/kr5_summary.csv.
Existing result files are not overwritten. To keep a second run, supply a new
output directory:

    python phase2/run_kr5.py --output-dir reports/phase1_reruns/kr5_repeat

The files in sql/kr5/ support individual pgAdmin execution. Phase 2 screenshots
show representative result rows with column headings and, where available, the
result row count. Complete results are in the CSV files.

The original Phase 1 Q11 screenshot also needs to be checked or retaken so the
radiology count column is visible. A Phase 2 Q11 screenshot does not replace
that Phase 1 evidence requirement.
