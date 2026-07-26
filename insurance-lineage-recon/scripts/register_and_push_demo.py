import sys
import os
import json
import logging
import psycopg2
import requests

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("OpenMetadataDemo")

BASE_URL = os.getenv("OPENMETADATA_URL", "http://localhost:8585/api/v1")
if BASE_URL.endswith("/lineage"):
    BASE_URL = BASE_URL.replace("/lineage", "")

def get_openmetadata_jwt_token() -> str:
    """自动从本地 OpenMetadata 数据库提取 ingestion-bot 的有效 RS256 JWT Token"""
    token_str = os.getenv("OPENMETADATA_JWT_TOKEN", "")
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
        except Exception as e:
            pass
    return token_str

def main():
    logger.info("🚀 正在自动注册元数据实体与字段级血缘...")

    jwt_token = get_openmetadata_jwt_token()
    headers = {"Content-Type": "application/json"}
    if jwt_token:
        headers["Authorization"] = f"Bearer {jwt_token}"

    # 1. 注册 PostgreSQL 数据服务 (Service)
    svc_payload = {
        "name": "insurance_dw",
        "serviceType": "Postgres",
        "connection": {
            "config": {
                "type": "Postgres",
                "hostPort": "postgres_db:5432",
                "username": "admin",
                "authType": {
                    "password": "adminpassword"
                }
            }
        }
    }
    r1 = requests.post(f"{BASE_URL}/services/databaseServices", json=svc_payload, headers=headers)
    logger.info(f"1. 注册数据服务 (insurance_dw): Status {r1.status_code}")

    # 2. 注册数据库 (Database)
    db_payload = {
        "name": "insurance_dw",
        "service": "insurance_dw"
    }
    r2 = requests.post(f"{BASE_URL}/databases", json=db_payload, headers=headers)
    logger.info(f"2. 注册数据库 (insurance_dw): Status {r2.status_code}")

    # 3. 注册 Schema
    r3_1 = requests.post(f"{BASE_URL}/databaseSchemas", json={"name": "pas_prod", "database": "insurance_dw.insurance_dw"}, headers=headers)
    r3_2 = requests.post(f"{BASE_URL}/databaseSchemas", json={"name": "billing_db", "database": "insurance_dw.insurance_dw"}, headers=headers)
    logger.info(f"3. 注册 Schema (pas_prod, billing_db): Status {r3_1.status_code}, {r3_2.status_code}")

    # 4. 注册保单表与发票表 (Tables)
    t1_payload = {
        "name": "t_policy",
        "databaseSchema": "insurance_dw.insurance_dw.pas_prod",
        "columns": [
            {"name": "policy_id", "dataType": "VARCHAR", "dataLength": 64, "dataTypeDisplay": "varchar(64)"},
            {"name": "premium", "dataType": "NUMERIC", "dataTypeDisplay": "numeric(18,2)"},
            {"name": "discount_rate", "dataType": "NUMERIC", "dataTypeDisplay": "numeric(4,2)"},
            {"name": "policy_status", "dataType": "VARCHAR", "dataLength": 20, "dataTypeDisplay": "varchar(20)"},
            {"name": "accounting_date", "dataType": "DATE", "dataTypeDisplay": "date"}
        ]
    }
    r4_1 = requests.post(f"{BASE_URL}/tables", json=t1_payload, headers=headers)

    t2_payload = {
        "name": "t_invoice",
        "databaseSchema": "insurance_dw.insurance_dw.billing_db",
        "columns": [
            {"name": "invoice_id", "dataType": "VARCHAR", "dataLength": 64, "dataTypeDisplay": "varchar(64)"},
            {"name": "amount", "dataType": "NUMERIC", "dataTypeDisplay": "numeric(18,2)"},
            {"name": "invoice_status", "dataType": "VARCHAR", "dataLength": 20, "dataTypeDisplay": "varchar(20)"},
            {"name": "accounting_date", "dataType": "DATE", "dataTypeDisplay": "date"}
        ]
    }
    r4_2 = requests.post(f"{BASE_URL}/tables", json=t2_payload, headers=headers)
    logger.info(f"4. 注册数据表实体结果: Status {r4_1.status_code}, {r4_2.status_code}")

    # 5. 推送字段级血缘
    from_fqn = "insurance_dw.insurance_dw.pas_prod.t_policy"
    to_fqn = "insurance_dw.insurance_dw.billing_db.t_invoice"
    lineage_payload = {
        "edge": {
            "fromEntity": { "type": "table", "fullyQualifiedName": from_fqn },
            "toEntity": { "type": "table", "fullyQualifiedName": to_fqn },
            "lineageDetails": {
                "sqlQuery": "WITH filtered_data AS (SELECT p.policy_id, p.premium, p.discount_rate, p.accounting_date FROM src_pas_policy p WHERE p.policy_status = 'ISSUED') SELECT f.policy_id AS invoice_id, f.premium * (1 - f.discount_rate) AS amount, 'ISSUED' AS invoice_status, f.accounting_date FROM filtered_data f",
                "columnsLineage": [
                    {
                        "fromColumns": [
                            f"{from_fqn}.premium",
                            f"{from_fqn}.discount_rate"
                        ],
                        "toColumn": f"{to_fqn}.amount"
                    },
                    {
                        "fromColumns": [
                            f"{from_fqn}.policy_id"
                        ],
                        "toColumn": f"{to_fqn}.invoice_id"
                    },
                    {
                        "fromColumns": [
                            f"{from_fqn}.accounting_date"
                        ],
                        "toColumn": f"{to_fqn}.accounting_date"
                    }
                ]
            }
        }
    }
    r5 = requests.put(f"{BASE_URL}/lineage", json=lineage_payload, headers=headers)
    logger.info(f"5. 推送字段级血缘图谱: Status Code {r5.status_code}")

    if r5.ok or r5.status_code == 200:
        logger.info("🎉🎉🎉 成功向 OpenMetadata 控制台注册元数据实体并发布字段级血缘图谱！")
        logger.info("👉 访问 http://localhost:8585 搜索 't_invoice' 点击 Lineage 选项卡即可查验图谱！")

if __name__ == "__main__":
    main()
