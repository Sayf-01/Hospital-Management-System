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
