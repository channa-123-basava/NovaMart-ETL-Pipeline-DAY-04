# NovaMart Day 04 – Shared Team Handoff and Build Contract

## 1. Purpose
This pack is the single shared input contract for all five team members. Use these exact filenames, column names, IDs, and rules. Do not independently rename columns or create different sample data.

## 2. Supplied datasets

| File | Rows (excluding header) | Purpose |
|---|---:|---|
| `data/raw/sales_orders.csv` | 50 | Main sales batch; 38 deliberately valid rows and 12 deliberately invalid rows. |
| `data/raw/customers.csv` | 50 | Customer master data. |
| `data/raw/products.csv` | 50 | Product master data; `PRD-050` is inactive. |
| `data/raw/stores.csv` | 50 | Store master data. |
| `data/batch2/sales_orders_batch2.csv` | 20 | Incremental-load test: 10 existing IDs and 10 new IDs. |
| `data/test_inputs/missing_field/sales_orders_missing_discount.csv` | 2 | Incident fixture; required `discount` column is deliberately absent. |
| `data/test_inputs/empty_input/sales_orders_empty.csv` | 0 | Header-only empty-input fixture. |

The first 38 rows of `sales_orders.csv` are designed to pass row-level validation. Rows 39–50 are deliberate rejects in this order: missing order_id, text quantity (`three`), zero quantity, negative quantity, zero unit_price, negative discount, discount greater than gross amount, invalid date, unknown customer, unknown product, unknown store, and inactive product.

Do not remove or repair those deliberate errors in `data/raw/sales_orders.csv`. Preserve the originals and write outputs under `data/processed/`.

## 3. Canonical source schemas

### sales_orders.csv (column order is fixed)
`order_id, order_date, customer_id, product_id, quantity, unit_price, discount, store_id`

### customers.csv
`customer_id, customer_name, email, city, registration_date`

### products.csv
`product_id, product_name, category, standard_price, active_flag`

### stores.csv
`store_id, store_name, city, region`

IDs are strings, not integers. Preserve leading zeros and prefixes. Source dates use `YYYY-MM-DD` except the deliberate invalid-date test row.

## 4. Business and quality rules

1. `order_id` must be present and unique in accepted sales.
2. `customer_id`, `product_id`, and `store_id` must exist in their respective master files.
3. `quantity` must parse as a positive whole number.
4. `unit_price` must parse as a number greater than zero.
5. `discount` must parse as a non-negative number and must not exceed gross amount.
6. `order_date` must be a valid date. Invalid dates are rejected and logged.
7. `gross_amount = quantity * unit_price`.
8. `net_sales = gross_amount - discount`.
9. Unknown and inactive products must be explicitly flagged for review; this sample contract treats them as rejected from accepted sales.
10. Standardise names/categories/cities by trimming whitespace and applying a consistent canonical case. Do not change source files in place.
11. Missing required source columns (for example, `discount`) are a schema-level failure. Do not silently substitute zero.
12. All money values should be stored/compared to 2 decimal places. Use decimal-safe handling where possible.

## 5. Expected validation baseline

For `data/raw/sales_orders.csv`:
- Source rows: 50
- Row-level valid: 38
- Row-level rejected: 12
- Expected valid percentage: 76%

These counts are before database-level duplicate handling. Rejection reasons may contain more than one reason for a row if a member's validator checks all rules, but each of the 12 intentional test rows must be rejected for at least the reason described above.

For `data/batch2/sales_orders_batch2.csv`:
- Source rows: 20
- Existing IDs: `ORD-0001` through `ORD-0010` (10 rows already loaded from batch 1)
- New IDs: `ORD-0051` through `ORD-0060` (10 rows)
- Expected idempotent load behavior: insert 10 new rows, skip 10 identical existing rows, create no duplicates. If the team chooses an update/upsert policy, it must log the 10 updates explicitly and still leave only one target row per order_id.

Re-running batch 1 after the first successful load must insert 0 additional rows and create no duplicates. It may report 38 already-existing rows skipped, while the 12 bad rows remain rejected.

## 6. Team ownership

### Member 1 – Source data and extraction
- Owns source CSV integrity and `src/extract.py`.
- Implement `extract_data()` and `profile_data()`.
- Produce source profile: row counts, columns, types, nulls, duplicates, sample rows.
- Test missing file, empty file, and missing-column detection.
- Deliver: source profiling report and extraction tests.

### Member 2 – Validation and transformation
- Owns `src/validate.py` and `src/transform.py`.
- Implement `validate_data()` and `transform_data()`.
- Separate valid/rejected rows and attach `rejection_reason`.
- Standardise values, join masters, compute gross_amount and net_sales.
- Deliver: valid_sales.csv, rejected_sales.csv, rejection summary, unit tests.

### Member 3 – MySQL schema and loading
- Owns `sql/` schema files, `src/db_connection.py`, and `src/load.py`.
- Create database `NovaMart_ETL_DB` and tables: customers, products, stores, sales, etl_run_log, rejected_records. Add staging support if used.
- Use primary/foreign keys and a UNIQUE constraint on `sales.order_id`.
- Implement transactional or controlled staging/upsert loading.
- Deliver: SQL scripts, loader, load report and database evidence.

### Member 4 – Orchestration, configuration, audit and recovery
- Owns `src/pipeline.py`, `src/run_logger.py`, config, and top-level `main.py`.
- Orchestrate stages in order and handle exceptions.
- Generate a unique run_id and log start/end/duration/status/counts/error details.
- Support `success`, `partial_success`, and `failed` statuses.
- Implement rerun safety, second-batch processing and controlled partial-load recovery.
- Deliver: configurable pipeline, run summary, logs and recovery evidence.

### Member 5 – Reconciliation, SQL reporting, QA and final demo
- Owns reconciliation/scorecard/post-load reports, SQL reporting checks and shared demo/documentation coordination.
- Reconcile source = valid + rejected at row-validation level.
- Reconcile valid = inserted + updated + skipped-existing at load level.
- Verify no duplicate order IDs, missing foreign keys, non-positive quantities or negative totals.
- Deliver: reconciliation report, data quality scorecard, SQL outputs, test evidence, architecture diagram and demo plan.

## 7. Integration interfaces (agree on these before coding)

Use these suggested function contracts. Keep function names and input/output meaning stable across branches.

```python
# Member 1
extract_data(config) -> dict[str, pandas.DataFrame]
profile_data(source_data) -> pandas.DataFrame

# Member 2
validate_data(sales_df, customers_df, products_df, stores_df):
    -> (valid_df, rejected_df)
transform_data(valid_df, customers_df, products_df, stores_df) -> transformed_df

# Member 3
connect_database(env_config)
create_tables(connection)
load_data(connection, transformed_df, run_id) -> load_counts

# Member 4
log_run(connection, run_summary)
run_pipeline(config_path, batch_name) -> run_summary
recover_failed_run(run_id)

# Member 5
reconcile_data(source_count, valid_count, rejected_count, load_counts) -> reconciliation_df
generate_quality_scorecard(source_data, valid_df, rejected_df) -> scorecard_df
run_post_load_checks(connection, run_id) -> validation_df
```

All team members should agree the exact output columns for `valid_df`, `rejected_df`, and `transformed_df` before implementation. Suggested transformed sales fields:
`order_id, order_date, customer_id, customer_name, product_id, product_name, category, quantity, unit_price, discount, gross_amount, net_sales, store_id, store_name, city, region, run_id, source_file`.

The MySQL `sales` fact table may store only dimension foreign keys plus measures; the CSV reporting output can be denormalised. Document whichever design is chosen and use it consistently.

## 8. Required audit fields

Every pipeline attempt must record at least:
`run_id, batch_name, start_time, end_time, duration_seconds, status, source_row_count, valid_row_count, rejected_row_count, loaded_row_count, inserted_count, updated_count, skipped_duplicate_count, error_details`.

For an execution that fails before row validation, record the run as `failed` and capture the schema/connection exception. Do not leave an unlogged failure.

## 9. Required database entities

- `customers`: primary key `customer_id`.
- `products`: primary key `product_id`, plus active flag.
- `stores`: primary key `store_id`.
- `sales`: primary key or surrogate key and UNIQUE `order_id`; foreign keys to customer/product/store; numeric measures; run_id.
- `etl_run_log`: one record per attempt/run_id.
- `rejected_records`: raw record or JSON, source file, source row number, run_id, rejection_reason.
- Optional `sales_staging`: supports controlled validation/merge and partial-load recovery.

## 10. Required SQL/report checks

1. Total orders and net sales for a selected run_id.
2. Daily net sales grouped by order_date.
3. Sales by store and region.
4. Sales by product category.
5. Top five products by net sales.
6. Orders with missing customer/product/store references.
7. Duplicate order_id values in staging/target.
8. Rejected-record count grouped by rejection_reason.
9. Pipeline runs grouped by status.
10. Compare source, valid, rejected and loaded/inserted/updated/skipped counts by run_id.

Post-load checks: valid foreign keys, positive quantities, non-negative totals, no duplicate order IDs, and source/warehouse net_sales reconciliation.

## 11. Incident test plan

| Incident | How to reproduce / expected result |
|---|---|
| Missing field | Run the `missing_discount` fixture; schema validation fails clearly before loading. |
| Wrong data type | Use the `three` quantity row in batch 1; reject with a numeric/integer reason. |
| Duplicate delivery | Run batch 1 twice; second run creates no duplicate target rows. |
| Broken reference | Batch 1 contains unknown customer/product/store IDs; reject and log them. |
| Database unavailable | Stop MySQL or use invalid local credentials; run is failed and error is logged. Restart DB and rerun safely. |
| Partial load | Enable a test-only fail-after-N-rows switch; simulate failure, then recover through transaction rollback or staging/unique-key merge. Never leave an untracked partial batch. |
| Incorrect totals | In a disposable test copy, alter a target net_sales value; post-load reconciliation must detect the mismatch. Do not edit the canonical raw input. |
| Invalid date | Batch 1 contains `2026-02-30`; reject and log it. |
| Empty input | Run the header-only fixture; apply the configured empty-sales policy and document it. |
| Logging gap | Force a controlled exception; verify the run log still contains run_id, failed status and error details. |

## 12. Environment setup

Recommended: Python 3.10 or newer and MySQL 8.0 or compatible. Use a virtual environment.

```bash
python -m venv .venv
# Windows PowerShell
.venv\\Scripts\\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
```

Copy `.env.example` to `.env`, fill in local MySQL credentials, and keep `.env` out of Git. Create the database using the team's SQL script. Do not put passwords in JSON, Python files, screenshots, or Git commits.

## 13. Git and file ownership rules

- Use one shared repository and agreed branch/PR workflow.
- Commit only files owned by the member or coordinate changes to shared files.
- Do not edit the canonical files in `data/raw/` or `data/batch2/`.
- Write derived data to `data/processed/`; logs to `logs/`; generated reports to `reports/`.
- Add `.env` and local virtual environments to `.gitignore`.
- Do not rename canonical columns. Changes to shared interfaces require team agreement and a README update.

## 14. Final proof expected

Capture evidence of: source profile; valid/rejected split; MySQL tables and loaded rows; one successful run; same-batch rerun with no duplicates; second batch with 10 new and 10 existing IDs; MySQL-down failure and successful recovery; missing-discount schema failure; reconciliation/scorecard; all SQL checks; final architecture and 5–10 minute demo.
