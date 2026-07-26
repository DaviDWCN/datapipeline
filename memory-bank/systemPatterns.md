# System Patterns & Architecture Analysis

## Core Architectural Design Patterns
1. **Generic Domain-Agnostic Engine Design (完全泛化解耦架构)**:
   - Core Python tools (`push_lineage.py`, `run_reconciliation.py`, `sql_linter.py`) contain ZERO hardcoded domain tables, schemas (such as PAS, Billing, EBS), or hardcoded date columns.
   - Domain table structures (e.g. `pas_prod.t_policy`, `billing_db.t_invoice`) are strictly isolated as **configuration samples / test instances (样例配置)** rather than embedded inside core python tool code.

2. **Idempotent Infrastructure & OpenMetadata Bootstrap Pattern**:
   - `docker-compose.yml` includes an `openmetadata-init` container executing `./bootstrap/bootstrap_storage.sh migrate-all` prior to Web server startup.
   - Ensures `DATABASE_CHANGE_LOG` and metadata schema tables are created automatically on fresh PostgreSQL installations before `openmetadata-server` boots.
   - Precisely mounts DDL scripts (`01_init_db_schemas.sql` & `02_setup_postgres_fdw.sql`) into `/docker-entrypoint-initdb.d/`, isolating templated reconciliation SQL files (`sql/reconciliation/*.sql`).

3. **AST-Driven Generic Lineage Extraction & Automatic Entity Resolution**:
   - `push_lineage.py` uses `sqlglot` to dynamically inspect HOCON source & sink JDBC queries, automatically extracting source and target table entities without pre-configured entity names.
   - **4-Tier FQN & Top-Level AST Filter**: Automatically resolves entity UUIDs via OpenMetadata REST API (`get_table_info`), filters top-level `exp.Select` expressions to avoid CTE alias pollution, and pushes valid `lineageDetails` payload under RS256 JWT Bearer Authentication.

4. **Enterprise Production Engineering Standard (生产级工程化设计)**:
   - **Unified Logging Architecture**: Project-wide standardized `logging.StreamHandler(sys.stdout)` with module-specific loggers (`LineageExtractor`, `ReconciliationEngine`, `SQLLinter`) and type hints across all Python tools.
   - **SQL Injection Prevention**: Strict Regex and `datetime.strptime` validation on input dates before string interpolation in reconciliation SQL generation.
   - **Transaction Rollback Safety**: Automatic `conn.rollback()` handling on psycopg2 execution errors to prevent deadlocks and aborted transaction blocks.
   - **Airflow & CI/CD Quality Gate Alerts**: `--fail-on-discrepancy` command-line flag allowing reconciliation failures to return exit code `1` to break build pipelines and Airflow DAG runs.
   - **Multi-Dialect AST Parsing**: `--dialect` support in `sql_linter.py` (Postgres, MySQL, Oracle, Spark SQL, ClickHouse).

5. **Config-Driven & Ad-Hoc Auto-Discovery Reconciliation**:
   - `run_reconciliation.py` parses SQL header tags (`-- @job_id:`, `-- @tolerance:`) and supports configurable partition column names (`date_column`), supporting any financial / transactional system (PAS, Billing, EBS, SAP, GL).

6. **Environment-Driven Infrastructure Configuration**:
   - Database connection parameters (`POSTGRES_*`), OpenMetadata URL (`OPENMETADATA_URL`), Linter thresholds (`MAX_SQL_LINES`), and Dialects (`SQL_DIALECT`) are fully configurable via environment variables with sensible defaults.

7. **Cross-Platform UTF-8 Output Safeguard**:
   - All Python scripts reconfigure `sys.stdout` to UTF-8 with error replacement to guarantee clean execution across Windows GBK terminals.

8. **External Project Memory Integration**:
   - Integrated `m-cpg-go` (`D:\workspace\m-cpg-go\m-cpg-go.exe`) code graph and vector memory engine (`./m_cpg.db` & `./memory-bank/`) scoped strictly to this workspace.
