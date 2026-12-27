SELECT COALESCE(payment_method, 'UNSPECIFIED') AS payment_method,
       COUNT(*) AS total_payments,
       SUM(CASE WHEN payment_status IN ('SUCCESS','PARTIALLY_REFUNDED','REFUNDED') THEN 1 ELSE 0 END) AS successful_payments,
       {{ safe_divide("SUM(CASE WHEN payment_status IN ('SUCCESS','PARTIALLY_REFUNDED','REFUNDED') THEN 1 ELSE 0 END)", "COUNT(*)") }} AS success_rate
FROM {{ ref('fact_payments') }} GROUP BY 1
