
import pandas as pd
from pathlib import Path

from src.validate import validate_data
from src.transform import transform_data


# Project directory
BASE_DIR = Path(__file__).resolve().parent

# Input files
RAW_DIR = BASE_DIR / "data" / "raw"

# Output folders
PROCESSED_DIR = BASE_DIR / "data" / "processed"
REPORT_DIR = BASE_DIR / "reports"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def main():

    print("\n===================================")
    print("       NOVAMART MEMBER 2 ETL")
    print("===================================")

    # 1. Read all four source files
    print("\nSTEP 1: Reading source CSV files...")

    sales_df = pd.read_csv(
        RAW_DIR / "sales_orders.csv",
        encoding="utf-8-sig"
    )

    customers_df = pd.read_csv(
        RAW_DIR / "customers.csv",
        encoding="utf-8-sig"
    )

    products_df = pd.read_csv(
        RAW_DIR / "products.csv",
        encoding="utf-8-sig"
    )

    stores_df = pd.read_csv(
        RAW_DIR / "stores.csv",
        encoding="utf-8-sig"
    )

    print("Sales records   :", len(sales_df))
    print("Customers       :", len(customers_df))
    print("Products        :", len(products_df))
    print("Stores          :", len(stores_df))

    # 2. Validate sales records
    print("\nSTEP 2: Validating sales records...")

    valid_df, rejected_df = validate_data(
        sales_df,
        customers_df,
        products_df,
        stores_df
    )

    # 3. Save rejected records
    rejected_path = PROCESSED_DIR / "rejected_sales.csv"

    rejected_df.to_csv(
        rejected_path,
        index=False,
        encoding="utf-8-sig"
    )

    print("\nRejected records saved:", rejected_path)

    # 4. Transform valid records
    print("\nSTEP 3: Transforming valid records...")

    transformed_df = transform_data(
        valid_df,
        customers_df,
        products_df,
        stores_df
    )

    # Add audit information for future pipeline integration
    transformed_df["run_id"] = "MEMBER2-BATCH1"
    transformed_df["source_file"] = "sales_orders.csv"

    # 5. Save valid transformed records
    valid_path = PROCESSED_DIR / "valid_sales.csv"

    transformed_df.to_csv(
        valid_path,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d"
    )

    print("\nValid records saved:", valid_path)

    # 6. Generate rejection summary
    print("\nSTEP 4: Creating rejection summary...")

    if not rejected_df.empty:

        reasons = (
            rejected_df["rejection_reason"]
            .str.split("; ")
            .explode()
        )

        summary_df = (
            reasons.value_counts()
            .rename_axis("rejection_reason")
            .reset_index(name="rejected_count")
        )

    else:
        summary_df = pd.DataFrame(
            columns=["rejection_reason", "rejected_count"]
        )

    summary_path = REPORT_DIR / "rejection_summary.csv"

    summary_df.to_csv(
        summary_path,
        index=False,
        encoding="utf-8-sig"
    )

    # 7. Final summary
    print("\n===================================")
    print("          FINAL RESULTS")
    print("===================================")

    print("Source records   :", len(sales_df))
    print("Valid records    :", len(valid_df))
    print("Rejected records :", len(rejected_df))
    print("Transformed rows :", len(transformed_df))

    print("\nExpected validation:")
    print("Valid records    : 38")
    print("Rejected records : 12")

    print("\nGenerated files:")
    print("1.", valid_path)
    print("2.", rejected_path)
    print("3.", summary_path)

    if len(valid_df) == 38 and len(rejected_df) == 12:
        print("\nSUCCESS: Expected validation counts matched!")
    else:
        print("\nWARNING: Validation counts differ from expected baseline.")
        print("Check the validation reasons and source data.")

    print("\nMember 2 ETL execution completed.")


if __name__ == "__main__":
    main()
