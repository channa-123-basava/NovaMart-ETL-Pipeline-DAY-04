# NovaMart Day 04 — Member 3: MySQL and loading

This package implements the shared handoff schema without modifying Member 1/2/4/5 files. MySQL 8.0.16+ is required for enforced CHECK constraints. Keep the team's `.env` private; use the supplied `.env.example` as the template.

## Windows execution from the repository root
```cmd
python -m pip install mysql-connector-python python-dotenv
python tests\test_member3.py
python src\load.py --schema-only
python src\load.py --masters-only
```
First command requires the local package installation (if not already installed).
Use `python src\load.py` once Member 2 supplies valid_sales.csv and rejected_sales.csv.
The loader requires transformed columns including gross_amount and net_sales; do not supply raw unvalidated orders instead. Master CSVs come from data/raw.
A separate batch can be passed using `--valid PATH --rejected PATH --batch-name NAME --source-file FILE`.
Do not overwrite canonical raw files. No deletion/truncation of target data.
Use a fresh local test database before running initial acceptance baselines if a previous test changed the target.

## Team integration
- `connect_database(env_config)`: use shared database_env variable-name map; opens a non-autocommit connection; `database=False` for first DDL.
- `create_tables(connection)`: executes database and table DDL; call before starting data transactions.
- `load_masters(connection, customers, products, stores)`: accepts DataFrames or record dictionaries; commits dimension upserts separately.
- `load_data(connection, transformed_df, run_id, *, source_file=..., rejected_df=None, fail_after=None)`: accepts DataFrame or record dictionaries. Pass rejected_df to persist rejected records. Use a fresh connection with no pending writes. Returns valid_row_count, inserted_count, updated_count, skipped_duplicate_count, loaded_row_count, rejected_row_count. Member 4 owns full pipeline audit start/end and failure logging; standalone CLI writes its own audit for test runs after successful connection. If DB is down the CLI reports failure to stderr; Member 4 must persist a local failure log.
- Sales stores dimension foreign keys and exact Decimal measures. Do not load denormalized dimension text into sales. SQL queries can join master tables. run_id is the first successful insert run; skipped records retain that run_id.
- Staging is scoped by run_id. No FK to etl_run_log so Member 4 can finalize audit independently. All staging/sales/rejection writes in load_data commit or roll back together. Concurrent same-ID conflicts can fail safely; retry after checking audit.
- Existing identical orders are skipped; changed payload for same ID fails/rolls back, not silently overwritten. Product active_flag is checked again. PK and FKs enforce uniqueness and referential integrity; report counts only committed inserts as loaded.
- Rejection JSON contains original fields supplied by validator; source row number from validator is preferred. If missing, use physical row number in rejected CSV and mark the basis explicitly in JSON. For exact original source row numbers Member 2 should export source_row_number.
- Row-level rejected records with committed valid records => partial_success for standalone CLI; confirm team agrees; Member 4 controls orchestration semantics.
- The standalone CSV report is written after successful database audit finalization; a failed DB connection cannot create a database audit row and must be captured via Member 4's local log.

## Expected baseline (not execution evidence)
Fresh warehouse: 50 customers, 50 products, 50 stores.
Batch 1: 50 source, 38 valid, 12 rejected, 38 inserted. Rerun: 0 inserted, 38 skipped, 38 total sales.
Batch 2 (validated/transformed by Member 2): 20 accepted, 10 inserted, 10 skipped, 48 total sales.
Failure injection: use a disposable test database/first-load test; --fail-after 5 raises before commit after five new inserts. Target count must stay unchanged, then rerun without flag. Existing IDs won't trigger fail-after because they do not insert.
Proof: SHOW TABLES; counts of each master; SELECT order_id,net_sales,run_id FROM sales LIMIT 10; report and audit counts; same-batch rerun, batch 2 and rollback evidence.
Offline tests use a simulated connection and do not verify actual SQL execution, FK behavior, or MySQL availability. Live tests and screenshot evidence are pending until execution on your machine. No generated database_load_report.csv is supplied before a real load.
