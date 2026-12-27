SELECT
    CAST(date_format(d, 'yyyyMMdd') AS INT) AS date_key,
    d AS full_date,
    YEAR(d) AS year_num,
    MONTH(d) AS month_num,
    DATE_FORMAT(d, 'MMMM') AS month_name,
    DAY(d) AS day_of_month,
    DAYOFWEEK(d) AS day_of_week,
    CASE WHEN DAYOFWEEK(d) IN (1, 7) THEN TRUE ELSE FALSE END AS is_weekend
FROM (
    SELECT EXPLODE(SEQUENCE(DATE'2026-01-01', DATE'2028-12-31', INTERVAL 1 DAY)) AS d
)
