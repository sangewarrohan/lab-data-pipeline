-- Report 4: Data Quality Summary with Window Functions
-- Uses window functions for percentile calculations and quality metrics
-- PostgreSQL PERCENTILE_CONT is an ordered-set aggregate, not a window function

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
        -- Row number for deduplication in final select (one row per test_type)
        ROW_NUMBER() OVER (PARTITION BY test_type ORDER BY clinic) AS rn
    FROM lab_results
    GROUP BY test_type, clinic
),
quality_per_clinic AS (
    SELECT
        test_type,
        clinic,
        total_samples,
        non_null_results,
        ROUND(min_val::numeric, 2) AS min_val,
        ROUND(max_val::numeric, 2) AS max_val,
        ROUND(avg_val::numeric, 2) AS avg_val,
        ROUND(stddev_val::numeric, 2) AS stddev_val,
        rn
    FROM quality_base
),
percentiles AS (
    -- Percentile calculations as ordered-set aggregates (per test_type)
    SELECT
        test_type,
        ROUND(PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY result_value)::numeric, 2) AS p25,
        ROUND(PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY result_value)::numeric, 2) AS p50,
        ROUND(PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY result_value)::numeric, 2) AS p75
    FROM lab_results
    WHERE result_value IS NOT NULL
    GROUP BY test_type
),
quality_final AS (
    SELECT
        qpc.test_type,
        qpc.clinic,
        qpc.total_samples,
        qpc.non_null_results,
        qpc.min_val,
        qpc.max_val,
        qpc.avg_val,
        qpc.stddev_val,
        p.p25,
        p.p50,
        p.p75,
        -- IQR for outlier detection
        ROUND((p.p75 - p.p25)::numeric, 2) AS iqr,
        ROUND((p.p25 - 1.5 * (p.p75 - p.p25))::numeric, 2) AS lower_fence,
        ROUND((p.p75 + 1.5 * (p.p75 - p.p25))::numeric, 2) AS upper_fence
    FROM quality_per_clinic qpc
    JOIN percentiles p ON qpc.test_type = p.test_type
    WHERE qpc.rn = 1  -- One row per test_type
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