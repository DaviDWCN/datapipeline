# Project Brief: Insurance Lineage & Reconciliation Data Pipeline

## Core Objective
Lightweight, enterprise-ready data pipeline, column-level lineage extraction, automated financial reconciliation, and Airflow orchestration for insurance core business systems.

## Key Features
- **Data Models**: Multi-schema PostgreSQL database (`pas_prod`, `billing_db`, `subledger_db`, `gl_db`).
- **AST Lineage Extraction**: Extract column-level lineage from SeaTunnel HOCON SQL queries using `sqlglot` and push to OpenMetadata via REST API.
- **Dynamic Reconciliation**: Config-driven (`recon_config.json`) push-down SQL computation comparing PAS policy premium logic against Billing invoice amounts.
- **Airflow Orchestration**: Integrated DAG (`insurance_pipeline.py`) managing `Linter -> Lineage -> Recon` workflow execution.
- **CI/CD Quality Gate**: GitHub Actions (`ci_sql_gate.yml`) enforcing SQL linter rules (no `SELECT *`, max 150 lines).
- **External Memory System**: Integrated `m-cpg-go` memory bank for project-scoped knowledge persistence.
