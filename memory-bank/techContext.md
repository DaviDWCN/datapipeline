# Technical Context

## Environment & Dependencies
- **OS**: Windows
- **Python**: 3.10+ (Dependencies: `sqlglot>=20.0.0`, `pyhocon>=0.3.60`, `requests>=2.31.0`, `psycopg2-binary>=2.9.9`)
- **Containers**: Docker Compose running PostgreSQL 15 (`localhost:5432`, `insurance_dw`) and OpenMetadata Server 1.3.0 (`localhost:8585`).
- **Orchestration**: Apache Airflow DAG (`dags/insurance_pipeline.py`).
- **CI/CD**: GitHub Actions (`.github/workflows/ci_sql_gate.yml`).
- **Memory Engine**: `D:\workspace\m-cpg-go\m-cpg-go.exe` (Local SQLite graph database `./m_cpg.db` + `./memory-bank/`).
