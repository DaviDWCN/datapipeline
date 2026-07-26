import sys
import os
import json
import logging
import argparse
from typing import Optional, List, Tuple
import psycopg2
import requests
import pyhocon
import sqlglot
from sqlglot import exp

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("LineageExtractor")

OPENMETADATA_URL = os.getenv("OPENMETADATA_URL", "http://localhost:8585/api/v1/lineage")
OPENMETADATA_JWT_TOKEN = os.getenv("OPENMETADATA_JWT_TOKEN", "")
DB_PREFIX = os.getenv("DB_PREFIX", "insurance_dw")

def get_openmetadata_jwt_token() -> str:
    """自动从本地 OpenMetadata 数据库提取 ingestion-bot 的有效 RS256 JWT Token"""
    token_str = OPENMETADATA_JWT_TOKEN
    if token_str:
        return token_str

    for db_port in [5433, 5432]:
        try:
            conn = psycopg2.connect(f"host=localhost port={db_port} dbname=insurance_dw user=admin password=adminpassword")
            with conn.cursor() as cur:
                cur.execute("SELECT json FROM user_entity WHERE name = 'ingestion-bot';")
                row = cur.fetchone()
                if row:
                    user_json = row[0] if isinstance(row[0], dict) else json.loads(row[0])
                    auth_mech = user_json.get("authenticationMechanism", {})
                    config = auth_mech.get("config", {})
                    token_str = config.get("JWTToken", "")
            conn.close()
            if token_str:
                break
        except Exception:
            pass
    return token_str

def resolve_table_info(fqn: str, headers: dict) -> Tuple[Optional[str], str]:
    """通过 OpenMetadata REST API 查询表的真实 UUID 及 4-Tier 完整 FQN"""
    base_api = OPENMETADATA_URL.replace("/lineage", "")
    candidates = [
        fqn,
        f"{DB_PREFIX}.{fqn}",
        f"{DB_PREFIX}.{DB_PREFIX}.{fqn}"
    ]
    for candidate in list(dict.fromkeys(candidates)):
        try:
            r = requests.get(f"{base_api}/tables/name/{candidate}", headers=headers, timeout=5)
            if r.ok:
                data = r.json()
                return data.get("id"), data.get("fullyQualifiedName", candidate)
        except Exception:
            pass
    return None, fqn

def extract_tables_from_sql(sql_query: str) -> List[str]:
    if not sql_query:
        return []
    try:
        parsed = sqlglot.parse_one(sql_query, read="postgres")
        tables = [table_expr.sql() for table_expr in parsed.find_all(exp.Table)]
        return list(dict.fromkeys(tables))
    except Exception:
        return []

def format_fqn(table_name: str, db_prefix: str) -> str:
    if not table_name:
        return ""
    if db_prefix and not table_name.startswith(f"{db_prefix}."):
        return f"{db_prefix}.{table_name}"
    return table_name

def extract_and_push_lineage(hocon_path: str, override_from: Optional[str] = None, override_to: Optional[str] = None) -> bool:
    if not os.path.exists(hocon_path):
        logger.error(f"❌ ERROR: HOCON 配置文件不存在: {hocon_path}")
        return False

    conf = pyhocon.ConfigFactory.parse_file(hocon_path)

    # 1. 动态提取 Transform SQL 语句
    sql_query = conf.get("transform.Sql.query", "")

    # 2. 从 Source JDBC Query 动态提取源表
    source_query = conf.get("source.Jdbc.query", "")
    source_tables = extract_tables_from_sql(source_query)
    raw_from_entity = override_from or (format_fqn(source_tables[0], DB_PREFIX) if source_tables else "unknown_source")

    # 3. 从 Sink JDBC Query 动态提取目标表
    sink_query = conf.get("sink.Jdbc.query", "")
    sink_tables = extract_tables_from_sql(sink_query)
    raw_to_entity = override_to or (format_fqn(sink_tables[0], DB_PREFIX) if sink_tables else "unknown_target")

    # 准备 请求头与 JWT Token
    jwt_token = get_openmetadata_jwt_token()
    headers = {"Content-Type": "application/json"}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"

    from_id, resolved_from_fqn = resolve_table_info(raw_from_entity, headers)
    to_id, resolved_to_fqn = resolve_table_info(raw_to_entity, headers)

    # 4. 基于 AST 提取顶层 Select 的字段级映射 (Column Lineage)
    column_lineage = []
    if sql_query:
        try:
            parsed_transform = sqlglot.parse_one(sql_query, read="postgres")
            top_select = parsed_transform if isinstance(parsed_transform, exp.Select) else parsed_transform.find(exp.Select)
            if top_select:
                for expr in top_select.expressions:
                    target_col = expr.alias_or_name
                    raw_source_cols = [f"{resolved_from_fqn}.{col.name}" for col in expr.find_all(exp.Column)]
                    source_cols = list(dict.fromkeys(raw_source_cols))
                    if source_cols:
                        column_lineage.append({
                            "fromColumns": source_cols,
                            "toColumn": f"{resolved_to_fqn}.{target_col}"
                        })
        except Exception as e:
            logger.warning(f"⚠️ Transform SQL AST 解析警告: {e}")

    from_node = {"type": "table", "id": from_id} if from_id else {"type": "table", "fullyQualifiedName": resolved_from_fqn}
    to_node = {"type": "table", "id": to_id} if to_id else {"type": "table", "fullyQualifiedName": resolved_to_fqn}

    # 5. 构造 OpenMetadata 1.3.0 标准 Lineage Payload
    payload = {
        "edge": {
            "fromEntity": from_node,
            "toEntity": to_node,
            "lineageDetails": {
                "sqlQuery": sql_query,
                "columnsLineage": column_lineage
            }
        }
    }

    try:
        response = requests.put(OPENMETADATA_URL, json=payload, headers=headers, timeout=10)
        if response.ok:
            logger.info(f"🚀 成功将字段级血缘动态推送至 OpenMetadata! ({resolved_from_fqn} -> {resolved_to_fqn})")
            return True
        else:
            logger.warning(f"⚠️ 血缘推送响应状态码 [{response.status_code}]: {response.text}")
            return False
    except Exception as e:
        logger.warning(f"⚠️ 无法连接到 OpenMetadata ({OPENMETADATA_URL}): {e}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Generic SeaTunnel HOCON Lineage Extractor")
    parser.add_argument("hocon_path", nargs="?", default="seatunnel/jobs/pas_to_billing.hocon", help="Path to HOCON job configuration file")
    parser.add_argument("--from-entity", help="Override source entity FQN")
    parser.add_argument("--to-entity", help="Override target entity FQN")
    args = parser.parse_args()

    extract_and_push_lineage(args.hocon_path, args.from_entity, args.to_entity)

if __name__ == "__main__":
    main()
