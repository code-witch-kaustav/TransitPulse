SELECT refund_status, COUNT(*) AS request_count, SUM(eligible_amount) AS total_eligible_amount
FROM {{ ref('fact_refunds') }} GROUP BY 1
