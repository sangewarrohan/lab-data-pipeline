-- Report 4: Data Quality Summary with Window Functions
-- Uses window functions for percentile calculations and quality metrics

WITH quality_base AS (
    SELECT
        test_type,
        clinic,
        COUNT(*) AS total_samples,
        COUNT(*) FILTER (WHERE result_value IS NOT NULL) AS non_null_results,
        MIN(result_value) AS min_val,
        MAX(result_value) AS max_val,
        AVG(result_value) AS avg_val,
        STDDEV(result_value) AS stddev_val,
        -- Percentile calculations using window functions
        PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY result_value) OVER (PARTITION BY test_type) AS p25,
        PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY result_value) OVER (PARTITION BY test_type) AS p50,
        PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY result_value) OVER (PARTITION BY test_type) AS p75,
        -- Row number for deduplication in final select
        ROW_NUMBER() OVER (PARTITION BY test_type ORDER BY clinic) AS rn
    FROM lab_results
    GROUP BY test_type, clinic
),
quality_final AS (
    SELECT
        test_type,
        clinic,
        total_samples,
        non_null_results,
        ROUND(min_val::numeric, 2) AS min_val,
        ROUND(max_val::numeric, 2) AS max_val,
        ROUND(avg_val::numeric, 2) AS avg_val,
        ROUND(stddev_val::numeric, 2) AS stddev_val,
        ROUND(p25::numeric, 2) AS p25,
        ROUND(p50::numeric, 2) AS p50,
        ROUND(p75::numeric, 2) AS p75,
        -- IQR for outlier detection
        ROUND((p75 - p25)::numeric, 2) AS iqr,
        ROUND((p25 - 1.5 * (p75 - p25))::numeric, 2) AS lower_fence,
        ROUND((p75 + 1.5 * (p75 - p25))::numeric, 2) AS upper_fence
    FROM quality_base
    WHERE rn = 1  -- One row per test_type (percentiles are same across clinics)
)
SELECT
    test_type,
    SUM(total_samples) AS total_samples,
    SUM(non_null_results) AS non_null_results,
    ROUND(AVG(min_val)::numeric, 2) AS overall_min,
    ROUND(AVG(max_val)::numeric, 2) AS overall_max,
    ROUND(AVG(avg_val)::numeric, 2) AS overall_avg,
    ROUND(AVG(stddev_val)::numeric, 2) AS overall_stddev,
    AVG(p25) AS p25,
    AVG(p50) AS p50,
    AVG(p75) AS p75,
    AVG(iqr) AS iqr,
    AVG(lower_fence) AS lower_fence,
    AVG(upper_fence) AS upper_fence
FROM quality_final
GROUP BY test_type
ORDER BY test_type;