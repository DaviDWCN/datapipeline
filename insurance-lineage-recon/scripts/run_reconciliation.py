import sys
import psycopg2
from psycopg2.extras import RealDictCursor

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def run_auto_reconciliation(check_date: str):
    # 动态生成的对账 SQL
    recon_sql = f"""
    WITH src_agg AS (
        SELECT COALESCE(SUM(premium * (1 - discount_rate)), 0) AS src_sum
        FROM pas_prod.t_policy
        WHERE policy_status = 'ISSUED' AND accounting_date = '{check_date}'
    ),
    tgt_agg AS (
        SELECT COALESCE(SUM(amount), 0) AS tgt_sum
        FROM billing_db.t_invoice
        WHERE accounting_date = '{check_date}'
    )
    SELECT
        src_sum,
        tgt_sum,
        (src_sum - tgt_sum) AS diff,
        CASE WHEN ABS(src_sum - tgt_sum) < 0.01 THEN 'BALANCED' ELSE 'DISCREPANCY' END AS status
    FROM src_agg, tgt_agg;
    """

    conn = psycopg2.connect("host=localhost dbname=insurance_dw user=admin password=adminpassword")
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(recon_sql)
        res = cur.fetchone()
        print(f"📊 对账结果 [{check_date}]: 源端={res['src_sum']}, 目标端={res['tgt_sum']}, 差异={res['diff']}, 状态={res['status']}")

    conn.close()

if __name__ == "__main__":
    run_auto_reconciliation("2026-07-24")
