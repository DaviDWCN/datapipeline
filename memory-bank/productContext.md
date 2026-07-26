# Product Context

## Problem Statement
Insurance core systems (PAS, Billing, Sub-ledger, General Ledger) operate across decoupled database schemas. Changes in SQL transformation logic risk data discrepancy, untracked column lineage, and financial accounting mismatches.

## Target User / Business Goals
- **Data Engineers & Governance Teams**: Track column-level lineage automatically in OpenMetadata without manual documentation.
- **Financial & Audit Teams**: Ensure policy premiums mathematically match billing invoice totals across daily accounting dates (`BALANCED` status).
- **DevOps / CI/CD**: Prevent non-compliant or overly complex SQL scripts (`SELECT *` or >150 lines) from entering main branch.
