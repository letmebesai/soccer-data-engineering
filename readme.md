# ⚽ European Soccer Data Engineering Platform 📊

[![Database](https://img.shields.io/badge/Database-MySQL%208.0.46-blue?logo=mysql&logoColor=white)](https://www.mysql.com/)
[![Python](https://img.shields.io/badge/Python-3.10-yellow?logo=python&logoColor=white)](https://www.python.org/)
[![Data Source](https://img.shields.io/badge/Dataset-Kaggle%20Soccer-orange?logo=kaggle&logoColor=white)](https://www.kaggle.com/datasets/hugomathien/soccer)
[![Architecture](https://img.shields.io/badge/Architecture-Star%20Schema%20Warehouse-brightgreen)](docs/data_dictionary.md)
[![Validation](https://img.shields.io/badge/Validation-7%2F7%20Reconciled%20(PASS)-success)](sql/05_staging_validation.sql)

An end-to-end **Data Engineering and Analytics Platform** that extracts multi-season European football data from a raw SQLite relational database, automates batch ETL loads into **MySQL 8.0**, enforces an idempotent staging pipeline with strict reconciliation, models a **Star-Schema Data Warehouse**, and exposes downstream analytics views and betting-market marts.

---

## 📌 Architecture Overview

```mermaid
flowchart TD
    A[("📂 SQLite Source<br/>(European Soccer DB)")] -->|Python 3.10 ETL<br/>MySQL Connector/Python| B[("🗄️ MySQL Raw Layer<br/>(soccer_dw)")]
    B -->|TRUNCATE + Full-Refresh Load| C[("⚙️ Staging Layer<br/>(stg_tables)")]
    C -->|Reconciliation Checks<br/>PASS/FAIL Validation| D{"🧪 Data Quality Gate"}
    D -->|Passed| E[("⭐ Dimensional Warehouse<br/>(Star Schema)")]
    E --> F["📅 dim_date"]
    E --> G["🌍 dim_country & dim_league"]
    E --> H["👥 dim_team & dim_player"]
    E --> I["🎯 fact_match (Surrogate Keys & Derived Measures)"]
    I --> J["📈 Analytics Views (Match-level)"]
    C --> K["🏷️ Attribute Marts (Team / Player FIFA Ratings)"]
    I --> L["🎲 Betting-Market Views (Bookmaker Odds)"]
```

## Run locally

Use Python 3.10 and MySQL 8.0. Download and extract the [European Soccer Database](https://www.kaggle.com/datasets/hugomathien/soccer). Keep the SQLite file outside Git. Use a dedicated MySQL instance or an empty project schema. The SQL targets **soccer_dw**.

Run once in MySQL with a database administrator account.

```sql
CREATE DATABASE soccer_dw CHARACTER SET utf8mb4;
```

Use an account with read, write, table, index, references and view privileges on this schema. From the repository root in PowerShell, update the source path and account as needed.

```powershell
python -m venv .venv
$py = ".\.venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
$env:MYSQL_HOST = "localhost"
$env:MYSQL_PORT = "3306"
$env:MYSQL_USER = Read-Host "MySQL user"
$env:MYSQL_PASSWORD = (Get-Credential -UserName $env:MYSQL_USER -Message "MySQL password").GetNetworkCredential().Password
& $py python/load_raw.py "..\European_Soccer_Data\database.sqlite"
if ($LASTEXITCODE -ne 0) { throw "Raw load failed" }
& $py python/run_pipeline.py --rebuild
if ($LASTEXITCODE -ne 0) { throw "Warehouse build failed" }
```

**Refresh warning** — The loader refuses to overwrite existing raw tables by default. Adding `--replace-raw` drops and reloads all seven. The runner's `--rebuild` replaces staging and warehouse tables and recreates views. These operations commit in stages. Back up any existing data first. After a partial failure, correct the error and repeat the affected load.

To validate an existing warehouse without changing data, run `& $py python/run_pipeline.py` with the same connection settings. Remove the password from the session with `Remove-Item Env:MYSQL_PASSWORD` when finished.

## Verify the result

For the original dataset, expect 25,979 matches, 51,958 team results, 1,481 team-season rows, 183,978 player snapshots and 1,458 team snapshots. The runner stops on SQL errors, failed reconciliation, missing views or nonzero issue counts.

```sql
SELECT league_name, season, matches_played, avg_goals_per_match
FROM soccer_dw.vw_league_season_summary
WHERE matches_played >= 100
ORDER BY avg_goals_per_match DESC, league_name, season
LIMIT 10;
```

See the [execution order](docs/architecture.md) and [warehouse dictionary](docs/data_dictionary.md).
