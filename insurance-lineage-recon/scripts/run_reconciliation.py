import sys
import json
import os
import re
import logging
import argparse
from datetime import datetime
import psycopg2
from psycopg2.extras import RealDictCursor

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("ReconciliationEngine")

def validate_date_format(date_str: str) -> str:
    """校验并清洗日期字符串，防止 SQL 注入风险"""
    date_str = date_str.strip()
    try:
        dt = datetime.strptime(date_str, "%Y-%m-%d")
        return dt.strftime("%Y-%m-%d")
    except ValueError:
        raise ValueError(f"❌ 非法的日期格式: '{date_str}', 必须为 YYYY-MM-DD 格式。")

def get_db_connection():
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5432")
    dbname = os.getenv("POSTGRES_DB", "insurance_dw")
    user = os.getenv("POSTGRES_USER", "admin")
    password = os.getenv("POSTGRES_PASSWORD", "adminpassword")

    dsn = f"host={host} port={port} dbname={dbname} user={user} password={password}"
    return psycopg2.connect(dsn)

def parse_sql_meta(sql_content: str) -> dict:
    meta = {"job_id": "adhoc_job", "tolerance": 0.01}
    for line in sql_content.split('\n'):
        line_str = line.strip()
        if line_str.startswith('-- @job_id:'):
            meta["job_id"] = line_str.split(':', 1)[1].strip()
        elif line_str.startswith('-- @tolerance:'):
            meta["tolerance"] = float(line_str.split(':', 1)[1].strip())
    return meta

def execute_recon_sql_script(conn, file_path: str, check_date: str) -> bool:
    clean_date = validate_date_format(check_date)
    job_id = os.path.splitext(os.path.basename(file_path))[0]
    with open(file_path, 'r', encoding='utf-8') as f:
        raw_sql = f.read()

    meta = parse_sql_meta(raw_sql)
    job_name = meta.get("job_id", job_id)
    exec_sql = raw_sql.format(check_date=clean_date)

    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            cur.execute(exec_sql)
            res = cur.fetchone()
            if not res:
                logger.warning(f"⚠️ 对账失败 [{job_name}]: 执行成功但无结果数据返回。")
                return False

            src_val = res.get('src_sum', res.get(list(res.keys())[0] if res else None))
            tgt_val = res.get('tgt_sum', res.get(list(res.keys())[1] if len(res.keys()) > 1 else None))
            diff_val = res.get('diff', 0.0)
            status_val = res.get('status', 'UNKNOWN')

            logger.info(f"📊 对账结果 [{job_name}] [{clean_date}]: 源端={src_val}, 目标端={tgt_val}, 差异={diff_val}, 状态={status_val}")
            return status_val == 'BALANCED'
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ 对账 SQL 执行异常 [{job_name}]: {e}")
        return False

def load_config(config_path="scripts/recon_config.json"):
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def build_recon_sql(job_config, check_date: str):
    clean_date = validate_date_format(check_date)
    src = job_config["source"]
    tgt = job_config["target"]
    tolerance = job_config.get("tolerance", 0.01)

    date_col = job_config.get("date_column", "accounting_date")
    src_date_filter = f"{src.get('date_column', date_col)} = '{clean_date}'"
    tgt_date_filter = f"{tgt.get('date_column', date_col)} = '{clean_date}'"

    src_where = f"WHERE {src['condition']} AND {src_date_filter}" if src.get("condition") else f"WHERE {src_date_filter}"
    tgt_where = f"WHERE {tgt['condition']} AND {tgt_date_filter}" if tgt.get("condition") else f"WHERE {tgt_date_filter}"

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

def run_config_reconciliation(conn, check_date: str) -> bool:
    clean_date = validate_date_format(check_date)
    config_path = os.path.join(os.path.dirname(__file__), "recon_config.json")
    if not os.path.exists(config_path):
        logger.warning(f"⚠️ 配置文件未找到: {config_path}")
        return False

    config = load_config(config_path)
    all_balanced = True
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cur:
            for job in config.get("reconciliation_jobs", []):
                recon_sql = build_recon_sql(job, clean_date)
                cur.execute(recon_sql)
                res = cur.fetchone()
                src_alias = job["source"]["alias"]
                tgt_alias = job["target"]["alias"]
                status = res.get('status', 'UNKNOWN')
                logger.info(f"📊 对账结果 [{job['job_id']}] [{clean_date}]: 源端={res[src_alias]}, 目标端={res[tgt_alias]}, 差异={res['diff']}, 状态={status}")
                if status != 'BALANCED':
                    all_balanced = False
    except Exception as e:
        conn.rollback()
        logger.error(f"❌ 配置模式对账 SQL 执行异常: {e}")
        return False
    return all_balanced

def main():
    default_date = os.getenv("RECON_CHECK_DATE", "2026-07-24")
    parser = argparse.ArgumentParser(description="Insurance Lineage Reconciliation Runner")
    parser.add_argument("--file", help="Path to single Ad-Hoc .sql file to run")
    parser.add_argument("--dir", help="Path to directory containing .sql reconciliation files for auto-discovery")
    parser.add_argument("--date", default=default_date, help=f"Accounting date (default: {default_date})")
    parser.add_argument("--fail-on-discrepancy", action="store_true", help="Exit with non-zero status if any job produces DISCREPANCY")
    args = parser.parse_args()

    conn = get_db_connection()
    success = True

    try:
        if args.file:
            logger.info(f"🚀 Ad-Hoc 模式: 运行单个对账脚本 -> {args.file}")
            success = execute_recon_sql_script(conn, args.file, args.date)
        elif args.dir:
            logger.info(f"🔍 自动发现模式: 扫描目录 -> {args.dir}")
            sql_files = [os.path.join(args.dir, f) for f in os.listdir(args.dir) if f.endswith('.sql')]
            if not sql_files:
                logger.warning(f"⚠️ 目录中未找到 .sql 文件: {args.dir}")
            for sql_file in sql_files:
                if not execute_recon_sql_script(conn, sql_file, args.date):
                    success = False
        else:
            default_dir = os.path.join(os.path.dirname(__file__), "..", "sql", "reconciliation")
            if os.path.exists(default_dir) and any(f.endswith('.sql') for f in os.listdir(default_dir)):
                logger.info(f"🔍 自动扫描默认对账目录: {default_dir}")
                for sql_file in [os.path.join(default_dir, f) for f in os.listdir(default_dir) if f.endswith('.sql')]:
                    if not execute_recon_sql_script(conn, sql_file, args.date):
                        success = False
            else:
                logger.info("📋 回退至 recon_config.json 配置文件模式")
                success = run_config_reconciliation(conn, args.date)
    finally:
        conn.close()

    if args.fail_on_discrepancy and not success:
        logger.error("❌ 对账任务存在 DISCREPANCY 差异或执行失败，触发卡点退出。")
        sys.exit(1)

if __name__ == "__main__":
    main()
