# Active Context & Comprehensive Analysis Summary

## Current Status & Implemented Enhancements
- **Complete Decoupling of Domain Entities**: Refactored `push_lineage.py` and `run_reconciliation.py` so that all domain table names (`pas_prod`, `billing_db`, `t_policy`, `t_invoice`) and column names (`accounting_date`) are completely removed from core python logic.
- **Dynamic AST Lineage Parsing**: `push_lineage.py` now parses HOCON source and sink SQL using `sqlglot` to automatically derive source and target entities for any domain.
- **Configurable Date Partitioning**: `run_reconciliation.py` now supports configurable partition column names (`date_column`), making it generic for EBS, SAP, PAS, Billing, and GL schemas.
- **Documentation & Memory**: README.md and `./memory-bank/` synced with latest domain-decoupled architecture.
