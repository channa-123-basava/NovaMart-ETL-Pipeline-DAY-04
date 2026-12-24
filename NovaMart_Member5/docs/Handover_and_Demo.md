# Handover and Final Demo Plan

## Obtain from teammates
- Member 1: original CSVs and profiling report.
- Member 2: transformed accepted and rejected datasets for each batch.
- Member 3: schema, column names, SQL setup and read-only access.
- Member 4: completed run IDs, run logs, first/repeat/incremental execution, database-down recovery evidence and missing-column failure evidence.

## Team demo (8 minutes)
1. Member 1 — source problem and extraction (1 min).
2. Member 2 — validation/transformation and rejected rows (1.5 min).
3. Member 3 — MySQL schema and loading (1.5 min).
4. Member 4 — automation, incremental load, logging/recovery (2 min).
5. Member 5 — 2 minute script below.

## Member 5 speaking notes
“I worked on reconciliation, SQL analytics and final verification. I compare source, accepted, rejected and loaded records. Accepted records must equal inserted, updated and skipped records. I independently calculate gross amount and net sales and compare each order to the warehouse. I run SQL checks for duplicates, invalid quantities, orphan references and incorrect totals. For INC-07, the isolated test fixture demonstrates how incorrect totals are detected and how reconciliation passes after repair. These CSV reports and the final analytics dataset make the pipeline’s output verifiable.”

Show the actual run reports when available. Explain why skipped existing rows are not duplicate inserts. Show Q01, Q07, Q10, the post-load validation and incorrect-total detection.

## Team submission checklist
- [ ] Merge members' technical work and confirm actual integration.
- [ ] Add real execution screenshots and the final architecture.
- [ ] Add all members' daily and individual reports, tests/errors documentation.
- [ ] Record 5–10 minute demo video; link it in README.
- [ ] Verify repository access and submit link in shared Excel sheet.


## Reference evidence using the actual team datasets
Verified against main commit d8bb373 and Member 3's MySQL schema. Using the committed Batch 1 Member 2 CSV outputs and Member 2's Python validation/transformation for Batch 2 in an isolated SQLite reference warehouse, the reports verified 38 accepted / 12 rejected (76%), zero repeat inserts with 38 skips, then 10 new + 10 skipped with 48 final orders and net sales 194820.89 (Batch 1 net sales 161005.64). Incorrect total injection failed three QA checks; restoration passed. See `reports/team_reference/baseline_summary.csv` and execution log. This is actual dataset-based reference testing, not a live MySQL load or actual Member 4 pipeline run.
