# Progress & Milestone Log

## Completed Tasks
- [x] Initial project review & full README update.
- [x] Python dependencies setup (`sqlglot`, `pyhocon`, `psycopg2-binary`, `requests`).
- [x] Windows console UTF-8 stdout encoding fix for `sql_linter.py`, `push_lineage.py`, and `run_reconciliation.py`.
- [x] Git merge conflict resolution in `run_reconciliation.py` (combining Windows encoding fix and CaC dynamic config).
- [x] Docker Desktop launch & setup verification.
- [x] `m-cpg-go` project memory initialization (`init-bank` and `index`).
- [x] Workspace-scoped customizations creation (`.agents/AGENTS.md` and `.agents/skills/m-cpg-memory/SKILL.md`).
- [x] Comprehensive project architecture analysis & report generation.
- [x] Ad-Hoc zero-config auto-discovery reconciliation engine implementation (`run_reconciliation.py`).
- [x] Standard reconciliation SQL contract script creation (`sql/reconciliation/pas_to_billing_daily.sql`).
- [x] Multi-target directory Linter scanner implementation (`sql_linter.py`).
- [x] Airflow DAG update (`insurance_pipeline.py`).
- [x] Full codebase hardcoding self-audit & environment-variable refactoring.
- [x] Domain-entity decoupling refactoring (`push_lineage.py` & `run_reconciliation.py` dynamic table & column AST parsing).
- [x] Round 1 Code Review & Engineering Refactoring (SQL injection prevention, transaction rollback, standard logging, multi-dialect linter, CI/CD fail flags).
- [x] Round 2 Code Review & Deep Bug Fixing (Docker container mount deadlock fix, CI/CD linting scope expansion, DDL idempotency, Linter regex precision fix, SQL monetary rounding).
- [x] Round 3 Code Review & Standardization (Unified logging streams across all modules, Python 3.10+ type hints, Column lineage deduplication, Airflow python_bin override and fail-on-discrepancy integration).
- [x] Project code graph re-indexing into local `m_cpg.db` memory database.
