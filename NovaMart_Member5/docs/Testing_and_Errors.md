# Testing, Validation and Error Handling

| Test | Local result | Evidence |
|---|---|---|
| Baseline reconciliation and all ten SQL queries | PASS | reports/team_reference/REFERENCE-B1/ |
| Repeat delivery with skipped IDs | PASS | reports/team_reference/REFERENCE-RERUN/ |
| New and existing IDs in batch 2 | PASS | reports/team_reference/REFERENCE-B2/ |
| INC-07: tampered total | Detected (expected QA FAIL) | reports/team_reference/INC07_tampered/ |
| INC-07: restored original fixture amount | PASS | reports/team_reference/INC07_restored/ |
| Audit source count mismatch | Detected | unit_test_execution.txt |
| Missing warehouse order | Detected | unit_test_execution.txt |
| Equal aggregate, wrong per-order totals | Detected | unit_test_execution.txt |
| Blank rejection reason | Detected | unit_test_execution.txt |
| Unknown run ID | Controlled error | unit_test_execution.txt |

All evidence above is generated from the included synthetic fixture, not live MySQL. For actual integration, run on real team files and compare the real warehouse.

## INC-07 handling
Symptoms: source/accepted net sales and warehouse net sales do not match.
Diagnosis: trace discrepancies by order_id, compare quantity, price, discount, gross and net, and inspect audit/load logs. Do not change raw source or blindly edit production totals. Coordinate with Member 3 and 4 to correct the faulty calculation or load and recover safely. Re-run reconciliation after repair. The in-memory test deliberately modifies an isolated test value, flags failures, restores it, and verifies checks pass.

## Other team incidents
Member 5 must verify evidence supplied by the responsible members: missing field, wrong type, duplicate delivery, broken reference, database unavailable, partial load, invalid date, empty input and missing logging. Actual failure and recovery of MySQL are not tested by this fixture.


## Reference evidence using the actual team datasets
Verified against main commit d8bb373 and Member 3's MySQL schema. Using the committed Batch 1 Member 2 CSV outputs and Member 2's Python validation/transformation for Batch 2 in an isolated SQLite reference warehouse, the reports verified 38 accepted / 12 rejected (76%), zero repeat inserts with 38 skips, then 10 new + 10 skipped with 48 final orders and net sales 194820.89 (Batch 1 net sales 161005.64). Incorrect total injection failed three QA checks; restoration passed. See `reports/team_reference/baseline_summary.csv` and execution log. This is actual dataset-based reference testing, not a live MySQL load or actual Member 4 pipeline run.
