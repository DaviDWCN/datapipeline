# System Patterns & Architecture Analysis

## Core Architectural Design Patterns
1. **Configuration as Code (CaC)**:
   - Reconciliation rules defined declaratively in `insurance-lineage-recon/scripts/recon_config.json`.
   - Core engine `run_reconciliation.py` dynamically builds push-down SQL queries from JSON jobs without hardcoding.

2. **Push-down Computation**:
   - Heavy aggregation and difference calculation is pushed down to PostgreSQL DB layer to avoid Python OOM errors.
   - Formula: `diff = SUM(premium * (1 - discount_rate)) - SUM(amount)`, with `ABS(diff) <= tolerance` determining `BALANCED` vs `DISCREPANCY`.

3. **AST-Based Static Analysis & Lineage Extraction**:
   - `sql_linter.py`: Parses SQL AST using `sqlglot` to enforce coding constraints (max 150 lines, strictly forbids `SELECT *`).
   - `push_lineage.py`: Parses SQL SELECT expressions and column AST nodes to extract column-level lineage and pushes to OpenMetadata via REST API (`PUT /api/v1/lineage`).

4. **Workflow Orchestration**:
   - `insurance_pipeline.py` Airflow DAG enforces execution order: `lint_sql -> push_lineage -> run_reconciliation` with retries and parameterized repo path.

5. **Cross-Platform UTF-8 Output Safeguard**:
   - All Python scripts reconfigure `sys.stdout` to UTF-8 with error replacement to guarantee clean execution across Windows GBK terminals.

6. **External Project Memory Integration**:
   - Integrated `m-cpg-go` (`D:\workspace\m-cpg-go\m-cpg-go.exe`) code graph and vector memory engine (`./m_cpg.db` & `./memory-bank/`) scoped strictly to this workspace.
