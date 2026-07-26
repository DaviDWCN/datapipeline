# System Patterns & Architecture Analysis

## Core Architectural Design Patterns
1. **Ad-Hoc Zero-Config Auto-Discovery Engine**:
   - `run_reconciliation.py` automatically scans `sql/reconciliation/*.sql` for declarative reconciliation scripts.
   - Eliminates manual updates to `recon_config.json` when adding new reconciliation checks.
   - CLI flags: `--file <path>` (single Ad-Hoc run), `--dir <path>` (directory batch discovery), fallback to `recon_config.json`.

2. **Reconciliation SQL Declarative Contract**:
   - Header metadata tags: `-- @job_id: <name>`, `-- @tolerance: 0.01`.
   - Templated `{check_date}` parameter.
   - Expected CTE contract structure (`src_agg`, `tgt_agg`) and mandatory result fields (`src_sum`, `tgt_sum`, `diff`, `status`).

3. **Push-down Computation**:
   - Heavy aggregation and difference calculation is pushed down to PostgreSQL DB layer to avoid Python OOM errors.

4. **Multi-Target AST Static Linter**:
   - `sql_linter.py`: Supports scanning both `.hocon` jobs and `.sql` script directories.
   - AST validation via `sqlglot` (max 150 lines, strictly forbids `SELECT *`, checks time partition filter).

5. **Workflow Orchestration**:
   - `insurance_pipeline.py` Airflow DAG automatically lints `sql/reconciliation/` and triggers auto-discovered reconciliation tasks.

6. **Cross-Platform UTF-8 Output Safeguard**:
   - All Python scripts reconfigure `sys.stdout` to UTF-8 with error replacement to guarantee clean execution across Windows GBK terminals.

7. **External Project Memory Integration**:
   - Integrated `m-cpg-go` (`D:\workspace\m-cpg-go\m-cpg-go.exe`) code graph and vector memory engine (`./m_cpg.db` & `./memory-bank/`) scoped strictly to this workspace.
