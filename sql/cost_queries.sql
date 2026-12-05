-- Example Athena queries for a table named cloudpulse_usage.
-- Expected columns: date, service, region, usage_amount, cost_usd,
-- pipeline_name, pipeline_status.

-- 1. Total cloud cost
SELECT ROUND(SUM(cost_usd), 2) AS total_cost_usd
FROM cloudpulse_usage;

-- 2. Cost grouped by AWS service
SELECT service, ROUND(SUM(cost_usd), 2) AS total_cost_usd
FROM cloudpulse_usage
GROUP BY service
ORDER BY total_cost_usd DESC;

-- 3. Daily cost trend
SELECT CAST(date AS DATE) AS usage_date, ROUND(SUM(cost_usd), 2) AS daily_cost_usd
FROM cloudpulse_usage
GROUP BY CAST(date AS DATE)
ORDER BY usage_date;

-- 4. Five most expensive services
SELECT service, ROUND(SUM(cost_usd), 2) AS total_cost_usd
FROM cloudpulse_usage
GROUP BY service
ORDER BY total_cost_usd DESC
LIMIT 5;

-- 5. Failed pipeline records
SELECT date, pipeline_name, region, cost_usd
FROM cloudpulse_usage
WHERE LOWER(pipeline_status) = 'failed'
ORDER BY date DESC;

-- 6. Duplicate records (rows with the same values in every data column)
SELECT date, service, region, usage_amount, cost_usd, pipeline_name,
       pipeline_status, COUNT(*) AS copies
FROM cloudpulse_usage
GROUP BY date, service, region, usage_amount, cost_usd, pipeline_name,
         pipeline_status
HAVING COUNT(*) > 1
ORDER BY copies DESC;

-- 7. Daily cost anomalies: more than 1.8 times the median daily cost
WITH daily_costs AS (
    SELECT CAST(date AS DATE) AS usage_date, SUM(cost_usd) AS daily_cost_usd
    FROM cloudpulse_usage
    GROUP BY CAST(date AS DATE)
), baseline AS (
    SELECT approx_percentile(daily_cost_usd, 0.5) AS median_daily_cost
    FROM daily_costs
)
SELECT daily_costs.usage_date, ROUND(daily_costs.daily_cost_usd, 2) AS daily_cost_usd,
       ROUND(baseline.median_daily_cost * 1.8, 2) AS alert_threshold_usd
FROM daily_costs
CROSS JOIN baseline
WHERE daily_costs.daily_cost_usd > baseline.median_daily_cost * 1.8
ORDER BY daily_costs.daily_cost_usd DESC;