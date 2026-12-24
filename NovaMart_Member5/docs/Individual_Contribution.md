# Individual Contribution Report — Member 5
**Name:** [Enter your name]  
**Project:** NovaMart Automated ETL Pipeline Development and Troubleshooting  
**Role:** Reconciliation, SQL Analytics and Final Verification Engineer

## Assigned responsibility
Work orders F and M: reconcile the incoming source, accepted, rejected and loaded counts; verify data integrity after load; generate SQL business analytics and final reporting data; investigate incorrect totals (INC-07).

## Implementation prepared
- A read-only Python reporting module that uses an actual completed run ID.
- Count reconciliation and order-ID-level comparisons, including gross and net sales recalculation using Decimal.
- Ten MySQL reporting queries and five integrity checks.
- A joined final reporting output containing product, customer, store and sales information.
- A batch quality scorecard and QA execution summary.
- Automated tests using an isolated SQLite sample database with baseline, rerun, incremental and deliberate total-corruption scenarios.
- Architecture documentation, team demo plan and handover instructions.

## Challenges and solutions
- A repeat load may insert no records even if all valid orders already exist: reconcile accepted rows against inserted, updated and skipped counts rather than inserts alone.
- Equal aggregate net sales can hide offsetting incorrect orders: compare measures per order ID and then totals.
- Database-specific testing environment: used a clearly labeled SQLite fixture for portable checks; live MySQL verification must be completed with the team warehouse.
- Run-specific SQL totals and current warehouse totals differ when existing orders are skipped: label these distinct metrics.

## Evidence to complete before submission
Attach actual run ID, team CSV paths, MySQL reports, screenshots and verified GitHub commit. Local fixture evidence demonstrates the prepared implementation; do not present it as live team data. Review and personalize this report so that it truthfully describes your own work and what you can demonstrate.


## Reference evidence using the actual team datasets
Verified against main commit d8bb373 and Member 3's MySQL schema. Using the committed Batch 1 Member 2 CSV outputs and Member 2's Python validation/transformation for Batch 2 in an isolated SQLite reference warehouse, the reports verified 38 accepted / 12 rejected (76%), zero repeat inserts with 38 skips, then 10 new + 10 skipped with 48 final orders and net sales 194820.89 (Batch 1 net sales 161005.64). Incorrect total injection failed three QA checks; restoration passed. See `reports/team_reference/baseline_summary.csv` and execution log. This is actual dataset-based reference testing, not a live MySQL load or actual Member 4 pipeline run.
