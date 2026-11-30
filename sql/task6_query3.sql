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
