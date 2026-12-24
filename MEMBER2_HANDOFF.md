# Member 2 Handoff -- Data Validation and Transformation

## 1. Purpose

This document describes the completed Member 2 ETL component and the
files and interfaces available to the rest of the NovaMart team.

Member 2 is responsible for validating sales transactions, separating
valid and rejected records, transforming valid records, and producing a
rejection summary.

## 2. Implementation Files

  -----------------------------------------------------------------------
  File                                Responsibility
  ----------------------------------- -----------------------------------
  `src/validate.py`                   Implements `validate_data()` and
                                      sales-record validation

  `src/transform.py`                  Implements `transform_data()` and
                                      sales transformation

  `run_member2.py`                    Runs the Member 2 ETL workflow and
                                      writes output files

  `tests/test_validation.py`          Automated validation tests

  `tests/test_transformation.py`      Automated transformation tests
  -----------------------------------------------------------------------

## 3. Input Files

The pipeline reads the following files:

  -----------------------------------------------------------------------------
  Input                   Path                          Purpose
  ----------------------- ----------------------------- -----------------------
  Sales transactions      `data/raw/sales_orders.csv`   Transaction records to
                                                        validate

  Customers               `data/raw/customers.csv`      Customer reference data

  Products                `data/raw/products.csv`       Product reference data
                                                        and active status

  Stores                  `data/raw/stores.csv`         Store reference data
  -----------------------------------------------------------------------------

The sales input is expected to contain:

``` text
order_id
order_date
customer_id
product_id
quantity
unit_price
discount
store_id
```

The master files must contain the relevant ID/key columns and the
descriptive fields used by the transformation. The product master must
also provide the product active-status field used by validation.

## 4. Function Interfaces

### `validate_data()`

Location: `src/validate.py`

``` python
validate_data(sales_df, customers_df, products_df, stores_df)
```

Pass the sales DataFrame and the three master DataFrames. The function
returns two DataFrames:

1.  Valid sales records.
2.  Rejected sales records, including a `rejection_reason` column.

Example:

``` python
valid_df, rejected_df = validate_data(
    sales_df,
    customers_df,
    products_df,
    stores_df
)
```

### `transform_data()`

Location: `src/transform.py`

``` python
transform_data(valid_df, customers_df, products_df, stores_df)
```

Pass only validated sales records along with the master DataFrames. The
function returns cleaned and enriched sales records with calculated
amounts.

Example:

``` python
transformed_df = transform_data(
    valid_df,
    customers_df,
    products_df,
    stores_df
)
```

## 5. Validation Rules Implemented

The current validation implementation checks:

-   Required sales columns are available.
-   Mandatory transaction fields are not missing.
-   Duplicate order IDs are rejected.
-   Customer, product, and store references exist.
-   Inactive products are rejected.
-   Quantity is numeric, greater than zero, and a whole number.
-   Unit price is numeric and greater than zero.
-   Discount is numeric, non-negative, and no greater than gross amount.
-   Order date is valid in the expected `YYYY-MM-DD` format.

Rejected records contain a `rejection_reason` field explaining the
validation failure. A record may have multiple reasons.

## 6. Transformation Rules

The transformation process:

-   Trims and standardises key and text fields.
-   Converts date and numeric fields to the expected data types.
-   Enriches transactions with customer, product, and store master
    details.
-   Calculates gross and net sales.

``` text
gross_amount = quantity * unit_price
net_sales    = gross_amount - discount
```

The transformed output columns are:

``` text
order_id
order_date
customer_id
customer_name
product_id
product_name
category
quantity
unit_price
discount
gross_amount
net_sales
store_id
store_name
city
region
```

If present, `run_id` and `source_file` metadata columns are also
preserved by the runner.

## 7. Output Contract

After running `python run_member2.py`, the following files are
generated:

  -------------------------------------------------------------------------------------
  Output                  Path                                  Expected content
  ----------------------- ------------------------------------- -----------------------
  Valid sales             `data/processed/valid_sales.csv`      Transformed valid
                                                                transactions

  Rejected sales          `data/processed/rejected_sales.csv`   Rejected source
                                                                transactions and
                                                                rejection reasons

  Rejection summary       `reports/rejection_summary.csv`       Rejection counts
                                                                grouped by reason
  -------------------------------------------------------------------------------------

### Verified Batch 1 results

  Metric                      Result
  --------------------- ------------
  Source records                  50
  Valid records                   38
  Rejected records                12
  Transformed records             38
  Total gross amount      169,926.10
  Total net sales         161,005.64

The rejection summary has 11 rows representing distinct rejection
reasons. This is not the rejected-record count: one transaction may
contribute multiple reasons.

## 8. How to Run

Run these commands from the NovaMart project root in PowerShell.

Install required packages if needed:

``` powershell
python -m pip install pandas pytest
```

Execute the ETL pipeline:

``` powershell
python run_member2.py
```

Run all automated tests:

``` powershell
python -m pytest tests/ -v
```

## 9. Test Evidence

The current test suite completed successfully:

``` text
19 passed
```

This includes tests for validation rules, transformation calculations,
output columns, date and numeric types, missing master columns,
duplicate master keys, and preservation of input DataFrames.

## 10. Integration Notes for the Team

-   Downstream loading should consume `data/processed/valid_sales.csv`,
    not the raw sales file.
-   Rejected records should be retained for audit and troubleshooting;
    do not load them as valid sales.
-   `reports/rejection_summary.csv` can be used for data-quality
    reporting.
-   Preserve the transformed column names and data types when defining
    the downstream database table.
-   The ETL runner currently uses the Batch 1 raw sales file. Coordinate
    before changing the input path for another batch.
-   If the downstream process requires a stable primary key, use
    `order_id` after validation has confirmed uniqueness.
-   Re-run the test suite after changing validation or transformation
    logic.

## 11. Completion Status

-   [x] Validation function implemented
-   [x] Transformation function implemented
-   [x] Valid and rejected records generated
-   [x] Rejection summary generated
-   [x] Automated tests passed (19/19)
-   [x] Full ETL execution completed
-   [x] Output files verified

**Member 2 component is ready for downstream integration using the
output contract described above.**
