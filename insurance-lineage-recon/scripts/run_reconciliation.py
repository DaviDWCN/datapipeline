import sys
import json
import os
import psycopg2
from psycopg2.extras import RealDictCursor

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

def load_config(config_path="scripts/recon_config.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_recon_sql(job_config, check_date: str):
    src = job_config["source"]
    tgt = job_config["target"]
    tolerance = job_config.get("tolerance", 0.01)

    src_where = f"WHERE {src['condition']} AND accounting_date = '{check_date}'" if src.get("condition") else f"WHERE accounting_date = '{check_date}'"
    tgt_where = f"WHERE {tgt['condition']} AND accounting_date = '{check_date}'" if tgt.get("condition") else f"WHERE accounting_date = '{check_date}'"

    return f"""
    WITH src_agg AS (
        SELECT {src['metric_expr']} AS {src['alias']}
        FROM {src['table']}
        {src_where}
    ),
    tgt_agg AS (
        SELECT {tgt['metric_expr']} AS {tgt['alias']}
        FROM {tgt['table']}
        {tgt_where}
    )
    SELECT
        {src['alias']},
        {tgt['alias']},
        ({src['alias']} - {tgt['alias']}) AS diff,
        CASE WHEN ABS({src['alias']} - {tgt['alias']}) <= {tolerance} THEN 'BALANCED' ELSE 'DISCREPANCY' END AS status
    FROM src_agg, tgt_agg;
    """

def run_auto_reconciliation(check_date: str):
    # Load Configuration
    config_path = os.path.join(os.path.dirname(__file__), "recon_config.json")
    config = load_config(config_path)

    conn = psycopg2.connect("host=localhost dbname=insurance_dw user=admin password=adminpassword")

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        for job in config.get("reconciliation_jobs", []):
            recon_sql = build_recon_sql(job, check_date)
            cur.execute(recon_sql)
            res = cur.fetchone()

            src_alias = job["source"]["alias"]
            tgt_alias = job["target"]["alias"]

            print(f"📊 对账结果 [{job['job_id']}] [{check_date}]: 源端={res[src_alias]}, 目标端={res[tgt_alias]}, 差异={res['diff']}, 状态={res['status']}")

    conn.close()

if __name__ == "__main__":
    run_auto_reconciliation("2026-07-24")
