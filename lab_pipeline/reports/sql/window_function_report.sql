-- Report 3: Window Function - Rank results per animal
-- Uses ROW_NUMBER() to find each animal's first/last test per test_type
-- Also shows LAG to compare consecutive results

WITH ranked_results AS (
    SELECT
        sample_id,
        animal_id,
        animal_type,
        test_type,
        result_value,
        unit,
        collected_date,
        clinic,
        ROW_NUMBER() OVER (PARTITION BY animal_id, test_type ORDER BY collected_date) AS test_sequence,
        ROW_NUMBER() OVER (PARTITION BY animal_id, test_type ORDER BY collected_date DESC) AS test_sequence_desc,
        LAG(result_value) OVER (PARTITION BY animal_id, test_type ORDER BY collected_date) AS prev_result_value,
        LAG(collected_date) OVER (PARTITION BY animal_id, test_type ORDER BY collected_date) AS prev_collected_date
    FROM lab_results
)
SELECT
    animal_id,
    animal_type,
    test_type,
    test_sequence,
    collected_date,
    result_value,
    unit,
    prev_result_value,
    prev_collected_date,
    CASE
        WHEN prev_result_value IS NOT NULL
        THEN ROUND((result_value - prev_result_value)::numeric, 2)
        ELSE NULL
    END AS change_from_previous,
    clinic
FROM ranked_results
WHERE test_sequence <= 5  -- Show first 5 tests per animal per test_type
ORDER BY animal_id, test_type, test_sequence;