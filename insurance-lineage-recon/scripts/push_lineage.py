import sys
import os
import logging
import argparse
from typing import Optional, List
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
DB_PREFIX = os.getenv("DB_PREFIX", "insurance_dw")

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
    from_entity = override_from or (format_fqn(source_tables[0], DB_PREFIX) if source_tables else "unknown_source")

    # 3. 从 Sink JDBC Query 动态提取目标表
    sink_query = conf.get("sink.Jdbc.query", "")
    sink_tables = extract_tables_from_sql(sink_query)
    to_entity = override_to or (format_fqn(sink_tables[0], DB_PREFIX) if sink_tables else "unknown_target")

    # 4. 基于 AST 提取字段级映射 (Column Lineage)
    column_lineage = []
    if sql_query:
        try:
            parsed_transform = sqlglot.parse_one(sql_query, read="postgres")
            for select in parsed_transform.find_all(exp.Select):
                for expr in select.expressions:
                    target_col = expr.alias_or_name
                    raw_source_cols = [f"{from_entity}.{col.name}" for col in expr.find_all(exp.Column)]
                    source_cols = list(dict.fromkeys(raw_source_cols))
                    if source_cols:
                        column_lineage.append({
                            "fromColumns": source_cols,
                            "toColumn": f"{to_entity}.{target_col}"
                        })
        except Exception as e:
            logger.warning(f"⚠️ Transform SQL AST 解析警告: {e}")

    # 5. 构造通用 OpenMetadata Lineage Payload
    payload = {
        "edge": {
            "fromEntity": {
                "type": "table",
                "fullyQualifiedName": from_entity
            },
            "toEntity": {
                "type": "table",
                "fullyQualifiedName": to_entity
            },
            "lineDetails": {
                "sqlQuery": sql_query,
                "columnsLineage": column_lineage
            }
        }
    }

    # 6. 推送至 OpenMetadata API
    try:
        response = requests.put(OPENMETADATA_URL, json=payload, timeout=10)
        if response.ok:
            logger.info(f"🚀 成功将字段级血缘动态推送至 OpenMetadata! ({from_entity} -> {to_entity})")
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
