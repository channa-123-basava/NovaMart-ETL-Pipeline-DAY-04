# NovaMart Day 04 – Team Handoff Pack

Start here: `docs/TEAM_HANDOFF_AND_BUILD_CONTRACT.md`. It defines the shared file schemas, validation rules, expected row counts, member responsibilities, interface contracts, testing plan, and setup.

## Contents
- `data/raw/`: four canonical CSV input files (50 rows each).
- `data/batch2/`: incremental-load test batch (20 rows: 10 existing + 10 new).
- `data/test_inputs/`: missing-column and empty-input incident fixtures.
- `docs/data_dictionary.csv`: field definitions and rules.
- `docs/TEAM_HANDOFF_AND_BUILD_CONTRACT.md`: full team agreement.
- `requirements.txt`: shared Python dependencies.
- `.env.example`: safe MySQL environment-variable template.
- `config/config.example.json`: sample runtime configuration.
- `reports/expected_baseline/batch1_expected_counts.csv`: acceptance baseline.

## Quick baseline
Batch 1 sales: 50 rows = 38 valid + 12 deliberate rejects.
Master data: 50 customers + 50 products + 50 stores.
Batch 2: 20 rows = 10 order IDs already present from batch 1 + 10 new IDs.

Do not repair or overwrite canonical raw inputs. All transformations should create outputs under `data/processed/`.
