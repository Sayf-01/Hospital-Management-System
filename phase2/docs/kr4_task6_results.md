# KR-4: Task 6 queries 1–3

**Contributor:** Krish Patel  
**Database:** hospital_phase2, shared Neon database  
**Execution date:** November 29, 2026

All three queries were executed through the Python runner and independently in
pgAdmin. The outputs provided by Krish agree. The Python runner used a read-only
transaction and exported the results without changing database records.

## Query 1: Patient and admission counts by source and continent

| Source | Continent | Source patient identities | Distinct integrated patients | Source admissions | Distinct integrated admissions |
|---|---|---:|---:|---:|---:|
| A | North America | 570 | 570 | 950 | 950 |
| B | Europe | 624 | 624 | 1,040 | 1,040 |
| C | Asia | 588 | 588 | 980 | 980 |
| D | Oceania | 618 | 618 | 1,030 | 1,030 |
| ALL | All continents | 2,400 | 2,375 | 4,000 | 4,000 |

The 2,400 retained source patient identities represent 2,375 distinct integrated
patients after 25 cross-source patient merges. All 4,000 admissions retain their
own identities.

Source patient identities come from patient_source_map after within-source
cleaning, not from the original raw record counts. A merged patient can appear
in two source rows, so their distinct-patient counts cannot be added to obtain
the global distinct total. Patient and admission counts are aggregated separately
to avoid multiplying rows through a direct join.

SQL: sql/task6_query1.sql  
CSV: reports/task6/kr4/task6_q1.csv  
Screenshot: reports/task6/kr4/task6_q1.png

## Query 2: Standardized admission types across continents

| Continent | Elective | Emergency | Outpatient | Urgent | Total |
|---|---:|---:|---:|---:|---:|
| Asia | 250 | 220 | 270 | 240 | 980 |
| Europe | 248 | 259 | 274 | 259 | 1,040 |
| North America | 264 | 223 | 232 | 231 | 950 |
| Oceania | 243 | 236 | 274 | 277 | 1,030 |
| Total | 1,005 | 938 | 1,050 | 1,007 | 4,000 |

The query returns 16 continent/type combinations accounting for all 4,000
admissions. The most common type is Outpatient in Asia and Europe, Elective
in North America, and Urgent in Oceania.

The table above presents the 16 output rows as a comparison table. Continent is
determined from the admission's source, because a merged patient can have
admissions in different hospitals. Types with no recorded admissions, such as
Newborn in this dataset, do not appear in the query output.

SQL: sql/task6_query2.sql  
CSV: reports/task6/kr4/task6_q2.csv  
Screenshot: reports/task6/kr4/task6_q2.png

## Query 3: Most frequent primary ICD-9 diagnosis by continent

| Continent | ICD-9 code | Official title | Primary assignments |
|---|---|---|---:|
| Asia | 410.91 | Acute myocardial infarction of unspecified site, initial episode of care | 35 |
| Europe | 715.90 | Osteoarthrosis, unspecified whether generalized or localized, site unspecified | 36 |
| North America | 038.9 | Unspecified septicemia | 32 |
| Oceania | 401.9 | Unspecified essential hypertension | 32 |

Each continent has one most frequent primary code in these results. The query
uses RANK ordered by assignment count so that all first-place ties would be
returned if present.

Counts represent primary diagnosis assignments, not distinct patients or all
admissions. An admission without a valid Primary diagnosis contributes no
assignment, so this result does not establish complete primary-diagnosis
coverage. Continent is derived from the admission's source.

SQL: sql/task6_query3.sql  
CSV: reports/task6/kr4/task6_q3.csv  
Screenshot: reports/task6/kr4/task6_q3.png

## Supporting files and validation scope

- sql/task6_queries_kr4.sql contains the three queries with explanatory comments.
- phase2/run_kr4.py executes that combined file and exports three CSV results.
- The separate SQL files support individual pgAdmin execution and screenshots.
- The connection count check returned 32,187 rows across 19 tables, including
  2,375 patients, 4,000 admissions and 72 quarantine records.
- Query 1 totals and the sum of Query 2 counts agree with the admission count.
- These queries demonstrate integration. Task 5 integrity validation is a
  separate team deliverable.

The SQL and runner were drafted with ChatGPT assistance. Krish executed them
against the shared database, supplied the outputs and repeated each query in
pgAdmin. Before handoff, save the three screenshots at the paths listed above.
