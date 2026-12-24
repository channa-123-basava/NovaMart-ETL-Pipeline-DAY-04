# NovaMart -- ETL Data Processing Pipeline

## Project Overview

NovaMart is a retail data-processing project that validates, cleans,
transforms, and prepares sales data for downstream analytics and
reporting.

The ETL workflow reads sales transactions and supporting customer,
product, and store master data. It separates valid and rejected
transactions, enriches valid sales with master-data details, calculates
sales amounts, and generates a rejection summary.

## Project Structure

``` text
NovaMart/
├── data/
│   ├── raw/
│   │   ├── sales_orders.csv
│   │   ├── customers.csv
│   │   ├── products.csv
│   │   └── stores.csv
│   ├── processed/
│   │   ├── valid_sales.csv
│   │   └── rejected_sales.csv
│   └── batch2/
│       └── sales_orders_batch2.csv
├── docs/
│   ├── data_dictionary.csv
│   └── TEAM_HANDOFF_AND_BUILD_CONTRACT.md
├── reports/
│   └── rejection_summary.csv
├── src/
│   ├── __init__.py
│   ├── validate.py
│   └── transform.py
├── tests/
│   ├── test_validation.py
│   └── test_transformation.py
├── run_member2.py
├── MEMBER2_HANDOFF.md
└── README.md
```

## ETL Workflow

1.  **Extract:** Read the sales, customer, product, and store CSV files.
2.  **Validate:** Check mandatory fields, duplicate order IDs, data
    types, dates, positive quantities and prices, discount limits,
    master-data references, and product activity.
3.  **Separate:** Write valid and rejected transactions to different CSV
    files. Rejected rows include a `rejection_reason`.
4.  **Transform:** Standardise values, convert data types, enrich sales
    with customer, product, and store details, and calculate sales
    amounts.
5.  **Report:** Generate a summary of rejection reasons.

## Validation Rules

The validation process checks:

-   Required sales columns are present.
-   Mandatory transaction fields are populated.
-   `order_id` values are unique.
-   Customer, product, and store IDs exist in their respective master
    files.
-   Products are active.
-   Quantity is numeric, positive, and a whole number.
-   Unit price is numeric and greater than zero.
-   Discount is numeric, non-negative, and does not exceed the gross
    amount.
-   Order date follows the expected `YYYY-MM-DD` format.

## Transformation Logic

For each valid transaction:

``` text
gross_amount = quantity * unit_price
net_sales    = gross_amount - discount
```

The transformed output includes transaction details and the related
customer, product, and store information.

## Output Files

  -------------------------------------------------------------------------
  File                                  Description
  ------------------------------------- -----------------------------------
  `data/processed/valid_sales.csv`      Validated, cleaned, and enriched
                                        sales records

  `data/processed/rejected_sales.csv`   Rejected records with rejection
                                        reasons

  `reports/rejection_summary.csv`       Counts grouped by rejection reason
  -------------------------------------------------------------------------

## Requirements

-   Python 3.10 or later
-   pandas
-   pytest (for running tests)

Install dependencies:

``` powershell
python -m pip install pandas pytest
```

## Run the ETL Pipeline

From the project root directory:

``` powershell
python run_member2.py
```

## Run Automated Tests

Run the complete test suite:

``` powershell
python -m pytest tests/ -v
```

## Verified Execution

The current verified Batch 1 execution produced:

  Metric                      Result
  --------------------- ------------
  Source records                  50
  Valid records                   38
  Rejected records                12
  Transformed records             38
  Total gross amount      169,926.10
  Total net sales         161,005.64
  Automated tests          19 passed

The rejection summary contains 11 distinct rejection-reason rows. A
single rejected transaction can have more than one rejection reason, so
the number of reason categories/occurrences does not necessarily equal
the number of rejected transactions.

## Notes

-   Run commands from the NovaMart project root.
-   The verified counts above refer to the current Batch 1 source data;
    different batches may produce different results.
-   Keep raw source files unchanged. Generated outputs are written under
    `data/processed/` and `reports/`.
-   Refer to `MEMBER2_HANDOFF.md` for the Member 2 interface, output
    contract, and integration notes.
