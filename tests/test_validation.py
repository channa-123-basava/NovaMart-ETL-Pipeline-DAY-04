
import pandas as pd
import pytest

from src.validate import validate_data


@pytest.fixture
def master_data():

    customers = pd.DataFrame({
        "customer_id": ["C001"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"]
    })

    return customers, products, stores


def create_sales():

    return pd.DataFrame({
        "order_id": ["O001", "O002"],
        "order_date": ["2026-12-20", "2026-12-21"],
        "customer_id": ["C001", "C001"],
        "product_id": ["P001", "P001"],
        "quantity": [2, 0],
        "unit_price": [100, 100],
        "discount": [10, 10],
        "store_id": ["S001", "S001"]
    })


# Test 1: Valid and invalid records
def test_valid_and_invalid_records(master_data):

    customers, products, stores = master_data

    valid, rejected = validate_data(
        create_sales(),
        customers,
        products,
        stores
    )

    assert len(valid) == 1
    assert len(rejected) == 1

    assert "Quantity must be positive" in rejected.iloc[0]["rejection_reason"]


# Test 2: Missing required column
def test_missing_required_column(master_data):

    customers, products, stores = master_data

    sales = create_sales().drop(columns=["discount"])

    with pytest.raises(ValueError, match="Missing required"):
        validate_data(
            sales,
            customers,
            products,
            stores
        )


# Test 3: Duplicate order ID
def test_duplicate_order_id(master_data):

    customers, products, stores = master_data

    sales = create_sales()
    sales.loc[1, "order_id"] = "O001"

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 2

    assert all(
        "Duplicate order_id" in reason
        for reason in rejected["rejection_reason"]
    )


# Test 4: Decimal quantity
def test_decimal_quantity_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales()

    # Convert quantity column to float before inserting 2.5
    sales["quantity"] = sales["quantity"].astype(float)
    sales.loc[0, "quantity"] = 2.5

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    # O001 is rejected because quantity is decimal.
    # O002 is rejected because quantity is zero.
    assert len(valid) == 0
    assert len(rejected) == 2

    assert "Quantity must be a whole number" in rejected.iloc[0]["rejection_reason"]



# Test 5: Negative discount
def test_negative_discount_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales()
    sales.loc[0, "discount"] = -10

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 1
    assert len(rejected) == 1

    assert "Discount cannot be negative" in rejected.iloc[0]["rejection_reason"]


# Test 5: Negative discount
def test_negative_discount_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales()
    sales.loc[0, "discount"] = -10

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 2

    assert "Discount cannot be negative" in rejected.iloc[0]["rejection_reason"]
    assert "Quantity must be positive" in rejected.iloc[1]["rejection_reason"]

    # Test 6: Discount exceeds gross amount
def test_discount_exceeds_gross_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales().iloc[[0]].copy()

    sales.loc[0, "discount"] = 250

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Discount exceeds gross amount" in rejected.iloc[0]["rejection_reason"]

    # Test 7: Invalid order date
def test_invalid_order_date_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales().iloc[[0]].copy()

    sales.loc[0, "order_date"] = "2026-02-30"

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Invalid order_date" in rejected.iloc[0]["rejection_reason"]

    # Test 8: Unknown customer ID
def test_unknown_customer_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales().iloc[[0]].copy()

    sales.loc[0, "customer_id"] = "C999"

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Unknown customer_id" in rejected.iloc[0]["rejection_reason"]

    # Test 9: Unknown product ID
def test_unknown_product_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales().iloc[[0]].copy()

    sales.loc[0, "product_id"] = "P999"

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Unknown product_id" in rejected.iloc[0]["rejection_reason"]


    # Test 10: Unknown store ID
def test_unknown_store_is_rejected(master_data):

    customers, products, stores = master_data

    sales = create_sales().iloc[[0]].copy()

    sales.loc[0, "store_id"] = "S999"

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Unknown store_id" in rejected.iloc[0]["rejection_reason"]

    # Test 11: Inactive product
def test_inactive_product_is_rejected(master_data):

    customers, products, stores = master_data

    products.loc[0, "active_flag"] = "N"

    sales = create_sales().iloc[[0]].copy()

    valid, rejected = validate_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(valid) == 0
    assert len(rejected) == 1

    assert "Inactive product" in rejected.iloc[0]["rejection_reason"]