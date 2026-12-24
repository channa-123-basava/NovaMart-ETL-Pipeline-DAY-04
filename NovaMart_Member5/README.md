# NovaMart Day 04 — Member 5: Reconciliation, SQL Analytics and Final Verification

## Scope
Work orders F (reconcile and monitor) and M (post-load verification), ten required SQL investigations, support for INC-07 (incorrect totals), final reporting and team documentation. Member 5 consumes Member 2's accepted/rejected outputs and Members 3–4's MySQL warehouse and run audit. No live database mutations are performed by the reporting script.

## Files
- `run_member5.py`: source-to-warehouse row/money reconciliation, scorecard, post-load checks, exports and QA summary.
- `sql/analytics_queries.sql`: all ten required MySQL reporting queries.
- `sql/post_load_checks.sql`: five warehouse integrity checks.
- `tests/test_member5.py`: nine executable tests and five synthetic fixture scenarios.
- `reports/test_evidence/`: real outputs from local SQLite-compatible tests (not team's actual MySQL output).
- `docs/`: daily report, contribution report, testing/errors, team architecture, demo and handover.

## Step 1 — Setup (Windows PowerShell)
From the team's repository root, place this directory as `NovaMart_Member5`. Run:

```powershell
python -m pip install -r NovaMart_Member5/requirements-member5.txt
python -m unittest discover -s NovaMart_Member5/tests -v
```

## Step 2 — Obtain real team handover
Ask Member 2 for original sales CSV, accepted **transformed** sales CSV for the specific batch, and rejected CSV containing `rejection_reason` (header-only if none).
Ask Member 3 for schema and local read access. Ask Member 4 for the completed run ID, exact batch paths and audit semantics. Do not use fixtures as real outputs.

Expected warehouse columns:
- customers: customer_id, customer_name
- products: product_id, product_name, category
- stores: store_id, store_name, city, region
- sales: order_id, order_date, customer_id, product_id, store_id, quantity, unit_price, discount, gross_amount, net_sales, run_id
- rejected_records: run_id, rejection_reason
- etl_run_log: run_id, status, source_row_count, valid_row_count, rejected_row_count, loaded_row_count, inserted_count, updated_count, skipped_duplicate_count

These exact fields were checked against Member 3's committed sql/create_tables.sql and loader on main (d8bb373). Check `DESCRIBE sales;` and `DESCRIBE etl_run_log;` first.

## Step 3 — Configure access
Create/use the team's local `.env` at the repository root (never commit it). For example:

```dotenv
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_DATABASE=NovaMart_ETL_DB
MYSQL_USER=root
MYSQL_PASSWORD=your_local_password
```

In MySQL Workbench, identify the correct run:
```sql
USE NovaMart_ETL_DB;
SELECT run_id, status FROM etl_run_log;
```

## Step 4 — Execute actual reporting
Replace the example paths and RUN_ID with the correct handover values:
```powershell
python NovaMart_Member5/run_member5.py --source data/raw/sales_orders.csv --accepted data/processed/valid_sales.csv --rejected data/processed/rejected_sales.csv --run-id RUN_ID --output NovaMart_Member5/reports/live_batch1
```
Use a new output folder for each run. Repeat using each run's exact source/accepted/rejected CSV for rerun and batch 2. By default, loaded_count means inserted + updated; if Member 4 defines it to include skipped records, add `--loaded-includes-skipped`. Accepted must equal inserted + updated + skipped. Use the reporting script immediately after the selected completed run; later modifications of historic orders can cause legitimate differences in the current warehouse.

The runner treats an invalid reconciliation as exit code 1. A normal completed run with rejected records may be `partial_success`; a clean run may be `success`. A failed run should contain audit error details; select a successful/partial run to verify its data, and use the audit SQL and Member 4's failure evidence separately.

## Step 5 — MySQL Workbench
Open `sql/analytics_queries.sql`, select the database and run:
```sql
USE NovaMart_ETL_DB;
SET @run_id = 'ACTUAL_RUN_ID';
```
Replace ACTUAL_RUN_ID. Execute the ten statements and capture query outputs. Execute `sql/post_load_checks.sql` (each issues value must be 0). Query 01 counts rows currently marked with that run_id; previously loaded skipped orders are accounted for by Q10 and the per-ID reconciliation, not counted as new inserts.

## Step 6 — Verify reports and capture screenshots
- `reconciliation_report.csv` — all PASS
- `row_discrepancies.csv` — empty except header
- `post_load_validation.csv` — zero issues
- `data_quality_scorecard.csv` — actual quality metrics
- `sql_results/Q01.csv` through Q10 — actual query outputs
- `final_reporting_dataset.csv` — current warehouse joined reporting data
- `member5_execution_summary.csv` — actual QA verdict

Capture genuine screenshots of successful execution, reconciliation, SQL Q01/Q07/Q10, incident detection and recovery. Coordinate with Member 4 for MySQL-down / recovery / schema-failure screenshots. Save actual captures in `screenshots/member5/`.

## Step 7 — GitHub
From the existing cloned team repository:
```powershell
git status
git branch
git switch day04/channabasava
git add NovaMart_Member5
git diff --cached --stat
git commit -m "Add Member 5 reconciliation, SQL analytics and QA verification"
git push -u origin day04/channabasava
```
Open a pull request into main. Ensure no credentials, real customer PII or unrelated changes are staged.

## Local test evidence only
Nine unit/integration-style checks passed using an in-memory SQLite fixture and an adapter for the selected run session variable. Baseline, repeat and incremental reconciliation passed; tampered totals failed as intended, and restoration passed. These are not MySQL server execution or actual team warehouse results. Live team MySQL execution remains required to finalize production evidence.


## Confirmed team integration (main d8bb373)
Member 2's committed accepted output is `data/processed/valid_sales.csv` (not transformed_sales.csv). Member 3 defines loaded_row_count as committed inserts + updates, and skips retain their original insertion run_id. All ten SQL queries and the post-load columns were checked against `sql/create_tables.sql`.

Run this reproducible data-based check from the repository root:
```powershell
python -m pip install -r requirements.txt
python NovaMart_Member5/verify_team_baseline.py --output NovaMart_Member5/reports/reference_new
```
The committed `reports/team_reference` evidence uses actual team input and accepted/rejected data, the team's Member 2 validation/transformation for Batch 2, and a temporary SQLite reference warehouse. It is NOT the real MySQL loader or live pipeline. Actual reference results:

| Run | Source | Valid | Rejected | Inserted | Skipped | Warehouse rows | Warehouse net sales |
|---|---:|---:|---:|---:|---:|---:|---:|
| Batch 1 | 50 | 38 | 12 | 38 | 0 | 38 | 161005.64 |
| Batch 1 repeat | 50 | 38 | 12 | 0 | 38 | 38 | 161005.64 |
| Batch 2 | 20 | 20 | 0 | 10 | 10 | 48 | 194820.89 |

INC-07 injected corruption in the reference copy was detected by three checks; restoration passed. This test intentionally uses SQLite without the MySQL CHECK constraint, allowing a bad stored value to be injected; real MySQL may reject the bad write earlier.
When Member 4's pipeline is available, use its actual run ID and output files in Step 4. Until then Member 3's standalone documented loader (`python src/load.py`) can be executed on an authorized local test database as a fallback, but must not be represented as the full pipeline.
