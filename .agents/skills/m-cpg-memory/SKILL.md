---
name: m-cpg-memory
description: Project-scoped memory management tool using m-cpg-go to index, search, and synchronize context for insurance-datapipeline.
---

# m-cpg-memory Skill Instructions

This skill provides workspace-isolated code graph indexing, hybrid vector search, and Memory Bank persistence for `d:\workspace\datapipeline`.

## Executable Location
`D:\workspace\m-cpg-go\m-cpg-go.exe`

## Core Commands

### 1. Index Project Codebase
Run code graph and vector indexing for the workspace:
```bash
& "D:\workspace\m-cpg-go\m-cpg-go.exe" index --project insurance-datapipeline d:\workspace\datapipeline
```

### 2. Search Memory & Code Structure
Search code entities and historical memory:
```bash
& "D:\workspace\m-cpg-go\m-cpg-go.exe" search "your query here"
```

### 3. Maintain Memory Bank Files
Keep `./memory-bank/` files synced:
- `projectbrief.md` - Core goals & capabilities
- `productContext.md` - Business & domain problem statement
- `systemPatterns.md` - Architecture, CaC, push-down computation, AST parsing
- `techContext.md` - Tech stack, dependencies & container endpoints
- `activeContext.md` - Immediate tasks & active state
- `progress.md` - Completed features & milestones
