# Workspace Rules: Insurance Data Pipeline Memory System

This project uses the external memory engine `D:\workspace\m-cpg-go\m-cpg-go.exe` and local Memory Bank `./memory-bank/` for persistent context management strictly scoped to this workspace (`insurance-datapipeline`).

## Memory & Context Maintenance Rules

1. **Workspace Scope**: All graph nodes, embeddings, and context files MUST remain isolated within `d:\workspace\datapipeline` (`./m_cpg.db` and `./memory-bank/`).
2. **Context Retrieval**:
   - Before starting major feature implementations, refactoring, or bug fixes, consult `./memory-bank/` files (`activeContext.md`, `systemPatterns.md`, `techContext.md`) or run `D:\workspace\m-cpg-go\m-cpg-go.exe search "<query>"` to fetch structural context.
3. **Updating Memory Bank**:
   - When completing significant changes, architectural updates, or resolving merge conflicts, update the corresponding markdown files in `./memory-bank/`.
4. **Code Index Refresh**:
   - After creating or modifying Python / SQL / DAG files in `insurance-lineage-recon/`, re-run code indexing using:
     `D:\workspace\m-cpg-go\m-cpg-go.exe index --project insurance-datapipeline .`
