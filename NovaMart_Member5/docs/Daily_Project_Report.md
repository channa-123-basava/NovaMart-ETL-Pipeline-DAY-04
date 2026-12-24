# Daily Project Report | NovaMart Day 04 — Member 5

## Problem
NovaMart receives sales events from multiple channels. A failed ETL run may leave incomplete or rejected data, duplicate orders or incorrect management totals. The reporting stage must establish whether the loaded warehouse matches the accepted data.

## Implementation
Compare source counts against accepted and rejected counts; compare accepted counts against inserted, updated and skipped counts. Read the audit row and rejected records for the selected run. Match each accepted order in the current warehouse, compare keys and order dates, recalculate gross = quantity × unit price and net = gross − discount, and compare per-order and aggregate totals. Execute integrity checks and the ten SQL investigations. Export reports to CSV without modifying the warehouse.

## Local verification performed
Nine automated tests passed in an isolated SQLite fixture. The expected-error incident produced three failed checks (per-row discrepancies, net sales mismatch and inconsistent warehouse arithmetic). Restoring the deliberately modified fixture value returned all checks to PASS. Demo data is synthetic; all actual MySQL reporting and team integration evidence must be generated after Members 2–4 deliver.

## Team integration
Member 1 extracts input; Member 2 validates/transforms; Member 3 loads MySQL; Member 4 orchestrates and logs. Member 5 reads their outputs and verifies the final data. Member 5 does not reload transactions or update production data.


## Reference evidence using the actual team datasets
Verified against main commit d8bb373 and Member 3's MySQL schema. Using the committed Batch 1 Member 2 CSV outputs and Member 2's Python validation/transformation for Batch 2 in an isolated SQLite reference warehouse, the reports verified 38 accepted / 12 rejected (76%), zero repeat inserts with 38 skips, then 10 new + 10 skipped with 48 final orders and net sales 194820.89 (Batch 1 net sales 161005.64). Incorrect total injection failed three QA checks; restoration passed. See `reports/team_reference/baseline_summary.csv` and execution log. This is actual dataset-based reference testing, not a live MySQL load or actual Member 4 pipeline run.
