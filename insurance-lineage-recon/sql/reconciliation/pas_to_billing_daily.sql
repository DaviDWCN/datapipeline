-- @job_id: pas_to_billing_daily
-- @tolerance: 0.01
-- @description: PAS保单端与Billing发票端每日实收保费核对

WITH src_agg AS (
    SELECT COALESCE(ROUND(SUM(premium * (1 - discount_rate)), 2), 0.00) AS src_sum
    FROM pas_prod.t_policy
    WHERE policy_status = 'ISSUED' AND accounting_date = '{check_date}'
),
tgt_agg AS (
    SELECT COALESCE(ROUND(SUM(amount), 2), 0.00) AS tgt_sum
    FROM billing_db.t_invoice
    WHERE accounting_date = '{check_date}'
)
SELECT
    'pas_to_billing_daily' AS job_id,
    src_sum,
    tgt_sum,
    (src_sum - tgt_sum) AS diff,
    CASE WHEN ABS(src_sum - tgt_sum) <= 0.01 THEN 'BALANCED' ELSE 'DISCREPANCY' END AS status
FROM src_agg, tgt_agg;
