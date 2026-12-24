
import pandas as pd


def clean_text(series):
    """Remove leading/trailing spaces and standardise text casing."""
    return series.astype("string").str.strip()


def transform_data(valid_df, customers_df, products_df, stores_df):

    # 1. Work with copies of the original data
    sales = valid_df.copy()
    customers = customers_df.copy()
    products = products_df.copy()
    stores = stores_df.copy()

    # 2. Check required columns
    required_columns = {
        "sales": [
            "order_id", "order_date", "customer_id",
            "product_id", "quantity", "unit_price",
            "discount", "store_id"
        ],
        "customers": [
            "customer_id", "customer_name", "city"
        ],
        "products": [
            "product_id", "product_name",
            "category", "active_flag"
        ],
        "stores": [
            "store_id", "store_name", "city", "region"
        ]
    }

    datasets = {
        "sales": sales,
        "customers": customers,
        "products": products,
        "stores": stores
    }

    for name, columns in required_columns.items():
        missing = [
            col for col in columns
            if col not in datasets[name].columns
        ]

        if missing:
            raise ValueError(
                f"Missing columns in {name}: {missing}"
            )

    # 3. Standardise ID columns
    for df, columns in [
        (sales, ["order_id", "customer_id", "product_id", "store_id"]),
        (customers, ["customer_id"]),
        (products, ["product_id"]),
        (stores, ["store_id"])
    ]:
        for col in columns:
            df[col] = clean_text(df[col])

    # 4. Clean customer information
    customers["customer_name"] = clean_text(
        customers["customer_name"]
    )

    customers["city"] = clean_text(
        customers["city"]
    ).str.title()

    # 5. Clean product information
    products["product_name"] = clean_text(
        products["product_name"]
    )

    products["category"] = clean_text(
        products["category"]
    ).str.title()

    products["active_flag"] = clean_text(
        products["active_flag"]
    ).str.upper()

    # 6. Clean store information
    stores["store_name"] = clean_text(
        stores["store_name"]
    )

    stores["city"] = clean_text(
        stores["city"]
    ).str.title()

    stores["region"] = clean_text(
        stores["region"]
    ).str.title()

    # 7. Check master-data keys before joining
    master_keys = [
        (customers, "customer_id", "customers"),
        (products, "product_id", "products"),
        (stores, "store_id", "stores")
    ]

    for df, key, name in master_keys:
        if df[key].isna().any() or df[key].duplicated().any():
            raise ValueError(
                f"Missing or duplicate {key} in {name} master data"
            )

    # 8. Convert dates
    sales["order_date"] = pd.to_datetime(
        sales["order_date"],
        format="%Y-%m-%d",
        errors="raise"
    )

    # 9. Convert numeric columns
    sales["quantity"] = pd.to_numeric(
        sales["quantity"], errors="raise"
    ).astype("int64")

    for col in ["unit_price", "discount"]:
        sales[col] = pd.to_numeric(
            sales[col], errors="raise"
        ).round(2)

    # 10. Join customer master data
    sales = sales.merge(
        customers[
            ["customer_id", "customer_name"]
        ],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    # 11. Join product master data
    sales = sales.merge(
        products[
            ["product_id", "product_name", "category"]
        ],
        on="product_id",
        how="left",
        validate="many_to_one"
    )

    # 12. Join store master data
    sales = sales.merge(
        stores[
            ["store_id", "store_name", "city", "region"]
        ],
        on="store_id",
        how="left",
        validate="many_to_one"
    )

    # 13. Calculate gross amount
    sales["gross_amount"] = (
        sales["quantity"] * sales["unit_price"]
    ).round(2)

    # 14. Calculate net sales
    sales["net_sales"] = (
        sales["gross_amount"] - sales["discount"]
    ).round(2)

    # 15. Arrange final output columns
    output_columns = [
        "order_id",
        "order_date",
        "customer_id",
        "customer_name",
        "product_id",
        "product_name",
        "category",
        "quantity",
        "unit_price",
        "discount",
        "gross_amount",
        "net_sales",
        "store_id",
        "store_name",
        "city",
        "region"
    ]

    # Preserve audit fields if the pipeline supplies them
    for col in ["run_id", "source_file"]:
        if col in sales.columns:
            output_columns.append(col)

    transformed_df = sales[output_columns].copy()

    print("\n========== TRANSFORMATION RESULTS ==========")
    print("Transformed records:", len(transformed_df))
    print("Total gross amount :", transformed_df["gross_amount"].sum().round(2))
    print("Total net sales    :", transformed_df["net_sales"].sum().round(2))

    return transformed_df
