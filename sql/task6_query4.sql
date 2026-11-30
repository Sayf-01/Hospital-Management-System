-- Task 6 Query 4 (LA-4): average completed admission length by continent
-- Run on hospital_phase2. Read-only: one SELECT statement.
--
-- Each admission keeps the source_code of the hospital it came from, and
-- source_systems gives that hospital's continent. Only completed admissions
-- count (discharge_datetime IS NOT NULL); open admissions have no length yet.
-- Both timestamps are TIMESTAMPTZ (UTC instants), so the difference is the real
-- time spent in hospital, even across a daylight-saving change. EXTRACT(EPOCH ...)
-- turns that interval into seconds; dividing by 86400 gives days.
SELECT  s.continent,
        COUNT(*) AS completed_admissions,
        ROUND(AVG(EXTRACT(EPOCH FROM (a.discharge_datetime - a.admission_datetime)) / 86400.0), 2)
            AS avg_length_days
FROM    admissions a
JOIN    source_systems s ON s.source_code = a.source_code
WHERE   a.discharge_datetime IS NOT NULL
GROUP BY s.continent
ORDER BY s.continent;
