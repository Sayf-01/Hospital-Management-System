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