# Architecture

## End-to-End Pipeline

```text
European Soccer SQLite Database
              |
              v
        Python Ingestion
              |
              v
        MySQL Raw Layer
              |
              v
         Staging Layer
              |
              v
       Data Quality Checks
              |
              v
    Dimensional Data Warehouse
              |
              v
       Analytics / Marts
```

## Execution order

| Step | Files | Purpose |
|---|---|---|
| Source | `python/load_raw.py` | Read SQLite in batches and verify each MySQL raw count. |
| Inspection | SQL 01, 02, 06 | Optional interactive exploration and schema review. |
| Staging | SQL 03–05 | Recreate staging, refresh seven tables, then compare counts. |
| Warehouse | SQL 07–11 | Create five dimensions and one fact table, inspect schema, load and reconcile keys and measures. |
| Analytics | SQL 12–15 | Create eleven views and validate coverage, standings and probabilities. |

The runner executes the numbered build scripts in order and skips optional inspection. Validation-only mode runs 05, 11 and 15. The schema report in 08 is informational.

Match results and bookmaker summaries use one fact per match. Team results expand each match into home and away rows. Attribute snapshots join staged history to player and team dimensions independently of matches. For same-day snapshots the greatest source ID wins. The latest rating may postdate a historical match.

A refresh is a full rebuild for a static dataset. Run it when readers can tolerate partially loaded tables. Row counts detect missing or extra rows but cannot prove all values are identical.
