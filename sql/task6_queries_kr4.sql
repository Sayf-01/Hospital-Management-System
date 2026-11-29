-- SOEN 363 Phase 2 - KR-4 - Krish Patel
-- Task 6 queries 1, 2 and 3 for hospital_phase2.
-- These statements only read data. Run each numbered query separately in pgAdmin.
-- This file contains KR-4's contribution to the shared Task 6 query collection.

-- QUERY 1: Patient and admission counts by source and continent.
-- Count patient mappings and admissions independently to avoid multiplying
-- patient rows by admissions. Start from source_systems to include empty sources.
-- A mapping represents a retained source identity after within-source cleaning,
-- not an original raw CSV/XML/JSON record. COUNT(DISTINCT patient_id) counts
-- integrated patients represented in that source.
-- The ALL row counts distinct patients globally. A patient shared by two sources
-- appears in both source rows but is counted once in the global distinct count.
-- Admissions retain separate identities, so their two counts should agree.
WITH patient_counts AS (
    SELECT
        ss.source_code,
        COUNT(psm.patient_id) AS source_patient_records,
        COUNT(DISTINCT psm.patient_id) AS distinct_integrated_patients
    FROM public.source_systems AS ss
    LEFT JOIN public.patient_source_map AS psm
        ON psm.source_code = ss.source_code
    GROUP BY GROUPING SETS ((ss.source_code), ())
),
admission_counts AS (
    SELECT
        ss.source_code,
        COUNT(a.admission_id) AS source_admission_records,
        COUNT(DISTINCT a.admission_id) AS distinct_integrated_admissions
    FROM public.source_systems AS ss
    LEFT JOIN public.admissions AS a
        ON a.source_code = ss.source_code
    GROUP BY GROUPING SETS ((ss.source_code), ())
)
SELECT
    COALESCE(pc.source_code::text, 'ALL') AS source_code,
    COALESCE(ss.continent, 'All continents') AS continent,
    pc.source_patient_records,
    pc.distinct_integrated_patients,
    ac.source_admission_records,
    ac.distinct_integrated_admissions
FROM patient_counts AS pc
LEFT JOIN public.source_systems AS ss
    ON ss.source_code = pc.source_code
JOIN admission_counts AS ac
    ON ac.source_code IS NOT DISTINCT FROM pc.source_code
ORDER BY pc.source_code NULLS LAST;

-- QUERY 2: Standardized admission types across continents.
-- Derive the continent from each admission's source. A merged patient's
-- admissions can belong to different continents.
-- Each admission contributes once, grouped by its cleaned admission_type.
-- Only combinations with recorded admissions appear in the result.
SELECT
    ss.continent,
    a.admission_type,
    COUNT(*) AS admission_count
FROM public.admissions AS a
JOIN public.source_systems AS ss
    ON ss.source_code = a.source_code
GROUP BY ss.continent, a.admission_type
ORDER BY ss.continent, a.admission_type;

-- QUERY 3: Most frequently assigned primary ICD-9 diagnosis by continent.
-- Count primary diagnosis assignments, not distinct patients. Attribute each
-- diagnosis to the continent of its admission.
-- Rank by frequency only so equally frequent codes receive the same rank.
-- Keeping rank 1 returns all codes tied for the highest count in a continent.
-- Missing primary diagnoses contribute no assignment. This query neither fills
-- those gaps nor proves that all completed admissions have a primary diagnosis.
WITH primary_counts AS (
    SELECT
        ss.continent,
        d.icd9_code,
        COUNT(*) AS primary_diagnosis_count
    FROM public.diagnoses AS d
    JOIN public.admissions AS a
        ON a.admission_id = d.admission_id
    JOIN public.source_systems AS ss
        ON ss.source_code = a.source_code
    WHERE d.diagnosis_type = 'Primary'
    GROUP BY ss.continent, d.icd9_code
),
ranked_diagnoses AS (
    SELECT
        continent,
        icd9_code,
        primary_diagnosis_count,
        RANK() OVER (
            PARTITION BY continent
            ORDER BY primary_diagnosis_count DESC
        ) AS frequency_rank
    FROM primary_counts
)
SELECT
    ranked.continent,
    ranked.icd9_code,
    dict.official_title,
    ranked.primary_diagnosis_count
FROM ranked_diagnoses AS ranked
JOIN public.icd9_dictionary AS dict
    ON dict.icd9_code = ranked.icd9_code
WHERE ranked.frequency_rank = 1
ORDER BY ranked.continent, ranked.icd9_code;
