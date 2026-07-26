import sys
import requests
import pyhocon
import sqlglot
from sqlglot import exp

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

OPENMETADATA_URL = "http://localhost:8585/api/v1/lineage"

def extract_and_push_lineage(hocon_path: str):
    conf = pyhocon.ConfigFactory.parse_file(hocon_path)
    sql_query = conf.get("transform.Sql.query")

    parsed = sqlglot.parse_one(sql_query, read="postgres")

    # 抽取字段映射 (Simplified Mapping)
    column_lineage = []
    for select in parsed.find_all(exp.Select):
        for expr in select.expressions:
            target_col = expr.alias_or_name
            # 找到计算表达式中用到的源字段
            source_cols = [f"insurance_dw.pas_prod.t_policy.{col.name}" for col in expr.find_all(exp.Column)]

            if source_cols:
                column_lineage.append({
                    "fromColumns": source_cols,
                    "toColumn": f"insurance_dw.billing_db.t_invoice.{target_col}"
                })

    # 构造 OpenMetadata Lineage Payload
    payload = {
        "edge": {
            "fromEntity": {
                "type": "table",
                "fullyQualifiedName": "insurance_dw.pas_prod.t_policy"
            },
            "toEntity": {
                "type": "table",
                "fullyQualifiedName": "insurance_dw.billing_db.t_invoice"
            },
            "lineDetails": {
                "sqlQuery": sql_query,
                "columnsLineage": column_lineage
            }
        }
    }

    # 发送 HTTP PUT 请求给 OpenMetadata
    response = requests.put(OPENMETADATA_URL, json=payload)
    if response.ok:
        print("🚀 成功将字段级血缘推送至 OpenMetadata！")
    else:
        print(f"⚠️ 血缘推送失败: {response.text}")

if __name__ == "__main__":
    extract_and_push_lineage("seatunnel/jobs/pas_to_billing.hocon")
