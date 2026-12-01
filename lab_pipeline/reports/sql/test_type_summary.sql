-- Report 1: Test Type Summary with Aggregations (GROUP BY)
-- Shows count, avg, min, max result_value per test_type

SELECT
    test_type,
    unit,
    COUNT(*) AS sample_count,
    ROUND(AVG(result_value)::numeric, 2) AS avg_result,
    ROUND(MIN(result_value)::numeric, 2) AS min_result,
    ROUND(MAX(result_value)::numeric, 2) AS max_result,
    ROUND(STDDEV(result_value)::numeric, 2) AS stddev_result
FROM lab_results
GROUP BY test_type, unit
ORDER BY test_type;