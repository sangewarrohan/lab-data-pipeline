-- Report 2: Animal Type Summary with Clinic Join (JOIN + GROUP BY)
-- Join lab_results with a derived clinic summary to show per-animal-type stats per clinic

WITH clinic_stats AS (
    SELECT
        clinic,
        COUNT(DISTINCT animal_id) AS unique_animals,
        COUNT(*) AS total_tests
    FROM lab_results
    GROUP BY clinic
)
SELECT
    lr.animal_type,
    lr.clinic,
    cs.unique_animals,
    cs.total_tests,
    COUNT(*) AS animal_type_test_count,
    ROUND(AVG(lr.result_value)::numeric, 2) AS avg_result_value
FROM lab_results lr
JOIN clinic_stats cs ON lr.clinic = cs.clinic
GROUP BY lr.animal_type, lr.clinic, cs.unique_animals, cs.total_tests
ORDER BY lr.animal_type, lr.clinic;