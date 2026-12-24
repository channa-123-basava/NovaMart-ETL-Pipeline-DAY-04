# Live MySQL QA evidence – Member 5
Date: 24 December 2026

The local Python unit tests passed 9/9 on the member's Windows machine, and the team CSV reference execution reported all three runs PASS, final 48 orders and net sales 194820.89. INC-07 was detected by three checks and restoration passed in the isolated reference copy.

MySQL Workbench was connected on port 3307. A local Python MySQL connection attempt failed with authentication error 1045. To avoid altering the team's warehouse, the independent SQL test created NovaMart_Member5_QA_20261224 and used the team's committed datasets. The two genuine user-supplied Workbench screenshots show:

- First QA batch: 50 source, 38 accepted, 12 rejected, 38 inserted, 0 skipped, 38 warehouse orders and net sales 161005.64.
- Three QA audit runs: first batch 38 inserted; rerun 0 inserted / 38 skipped; batch 2 20 accepted, 10 inserted and 10 skipped. Batch 1 and rerun are partial_success due to rejected rows; batch 2 is success.

The expected final total is 48 unique orders and 194820.89; the final total and duplicate-check result tabs were not captured in the two supplied screenshots. The full Member 4 Python-to-MySQL pipeline remains unverified due to local authentication. This is live SQL-only QA in a separate schema, not production pipeline execution. The included SQL script is reproducible and must be run only in a new QA schema, not over an existing database.
