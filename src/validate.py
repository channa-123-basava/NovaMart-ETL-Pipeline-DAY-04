
import pandas as pd


REQUIRED_COLUMNS = [
    "order_id",
    "order_date",
    "customer_id",
    "product_id",
    "quantity",
    "unit_price",
    "discount",
    "store_id"
]


def validate_data(sales_df, customers_df, products_df, stores_df):

    # 1. Check required columns
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in sales_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required sales columns: {missing_columns}"
        )

    # Work on a copy. Never modify original data.
    sales = sales_df.copy()

    # 2. Standardise ID fields
    id_columns = [
        "order_id", "customer_id",
        "product_id", "store_id"
    ]

    for col in id_columns:
        sales[col] = sales[col].astype("string").str.strip()

    # 3. Prepare master-data reference sets
    customer_ids = set(
        customers_df["customer_id"].astype("string").str.strip().dropna()
    )

    product_ids = set(
        products_df["product_id"].astype("string").str.strip().dropna()
    )

    store_ids = set(
        stores_df["store_id"].astype("string").str.strip().dropna()
    )

    product_status = products_df.copy()
    product_status["product_id"] = (
        product_status["product_id"].astype("string").str.strip()
    )

    active_products = set(
        product_status.loc[
            product_status["active_flag"].astype("string").str.strip().str.upper() == "Y",
            "product_id"
        ].dropna()
    )

    # 4. Convert values for validation
    quantity = pd.to_numeric(sales["quantity"], errors="coerce")
    unit_price = pd.to_numeric(sales["unit_price"], errors="coerce")
    discount = pd.to_numeric(sales["discount"], errors="coerce")

    order_dates = pd.to_datetime(
        sales["order_date"].astype("string").str.strip(),
        format="%Y-%m-%d",
        errors="coerce"
    )

    # 5. Calculate gross amount for validation
    gross_amount = quantity * unit_price

    # 6. Check each record
    reasons = []

    for i in range(len(sales)):

        row = sales.iloc[i]
        errors = []

        # Mandatory fields
        for col in REQUIRED_COLUMNS:
            if pd.isna(row[col]) or str(row[col]).strip() == "":
                errors.append(f"Missing {col}")

        # Duplicate order ID
        order_id = row["order_id"]

        if pd.notna(order_id) and order_id != "":
            if sales["order_id"].duplicated(keep=False).iloc[i]:
                errors.append("Duplicate order_id")

        # Customer reference
        if pd.notna(row["customer_id"]) and row["customer_id"] != "":
            if row["customer_id"] not in customer_ids:
                errors.append("Unknown customer_id")

        # Product reference and active status
        if pd.notna(row["product_id"]) and row["product_id"] != "":
            if row["product_id"] not in product_ids:
                errors.append("Unknown product_id")
            elif row["product_id"] not in active_products:
                errors.append("Inactive product")

        # Store reference
        if pd.notna(row["store_id"]) and row["store_id"] != "":
            if row["store_id"] not in store_ids:
                errors.append("Unknown store_id")

        # Quantity
        if pd.isna(quantity.iloc[i]):
            errors.append("Quantity must be numeric")
        elif quantity.iloc[i] <= 0:
            errors.append("Quantity must be positive")
        elif quantity.iloc[i] % 1 != 0:
            errors.append("Quantity must be a whole number")

        # Unit price
        if pd.isna(unit_price.iloc[i]):
            errors.append("Invalid unit_price")
        elif unit_price.iloc[i] <= 0:
            errors.append("Unit price must be greater than zero")

        # Discount
        if pd.isna(discount.iloc[i]):
            errors.append("Invalid discount")
        elif discount.iloc[i] < 0:
            errors.append("Discount cannot be negative")

        elif (
            pd.notna(gross_amount.iloc[i])
            and discount.iloc[i] > gross_amount.iloc[i]
        ):
            errors.append("Discount exceeds gross amount")

        # Order date
        if pd.isna(order_dates.iloc[i]):
            errors.append("Invalid order_date")

        reasons.append("; ".join(errors))

    # 7. Separate valid and rejected records
    sales["rejection_reason"] = reasons

    valid_df = sales[sales["rejection_reason"] == ""].copy()

    rejected_df = sales[sales["rejection_reason"] != ""].copy()

    rejected_df = rejected_df.reset_index(drop=True)

    # Remove internal validation column from valid records
    valid_df = valid_df.drop(columns=["rejection_reason"])
    valid_df = valid_df.reset_index(drop=True)

    print("\n========== VALIDATION RESULTS ==========")
    print("Total records   :", len(sales))
    print("Valid records   :", len(valid_df))
    print("Rejected records:", len(rejected_df))

    return valid_df, rejected_df
