import pandas as pd
import pytest

from src.transform import transform_data


def test_transform_data_calculates_amounts():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": ["Prem"],
        "city": ["Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    result = transform_data(
        sales,
        customers,
        products,
        stores
    )

    assert len(result) == 1
    assert result.iloc[0]["gross_amount"] == 200
    assert result.iloc[0]["net_sales"] == 190



# Test 2: Text standardisation
def test_transform_data_cleans_text():

    sales = pd.DataFrame({
        "order_id": [" O001 "],
        "order_date": ["2026-12-20"],
        "customer_id": [" C001 "],
        "product_id": [" P001 "],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": [" S001 "]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": [" Prem "],
        "city": ["bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": [" Laptop "],
        "category": ["electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": [" Main Store "],
        "city": ["bengaluru"],
        "region": ["south"]
    })

    result = transform_data(sales, customers, products, stores)

    assert result.iloc[0]["order_id"] == "O001"
    assert result.iloc[0]["customer_name"] == "Prem"
    assert result.iloc[0]["product_name"] == "Laptop"
    assert result.iloc[0]["category"] == "Electronics"
    assert result.iloc[0]["region"] == "South"


# Test 3: Correct output columns
def test_transform_data_output_columns():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": ["Prem"],
        "city": ["Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    result = transform_data(sales, customers, products, stores)

    expected_columns = [
        "order_id", "order_date", "customer_id", "customer_name",
        "product_id", "product_name", "category", "quantity",
        "unit_price", "discount", "gross_amount", "net_sales",
        "store_id", "store_name", "city", "region"
    ]

    assert list(result.columns) == expected_columns


# Test 4: Date conversion
def test_transform_data_converts_date():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": ["Prem"],
        "city": ["Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    result = transform_data(sales, customers, products, stores)

    assert pd.api.types.is_datetime64_any_dtype(result["order_date"])


# Test 5: Numeric data types
def test_transform_data_numeric_types():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": ["2"],
        "unit_price": ["100"],
        "discount": ["10"],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": ["Prem"],
        "city": ["Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    result = transform_data(sales, customers, products, stores)

    assert result.iloc[0]["quantity"] == 2
    assert result.iloc[0]["unit_price"] == 100.00
    assert result.iloc[0]["discount"] == 10.00


# Test 6: Missing required master-data column
def test_transform_data_missing_master_column():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    with pytest.raises(ValueError, match="Missing columns in customers"):
        transform_data(sales, customers, products, stores)


# Test 7: Duplicate customer master key
def test_transform_data_duplicate_customer_key():

    sales = pd.DataFrame({
        "order_id": ["O001"],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    customers = pd.DataFrame({
        "customer_id": ["C001", "C001"],
        "customer_name": ["Prem", "Prem Two"],
        "city": ["Bengaluru", "Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    with pytest.raises(ValueError, match="duplicate customer_id"):
        transform_data(sales, customers, products, stores)


# Test 8: Original input data remains unchanged
def test_transform_data_does_not_modify_input():

    sales = pd.DataFrame({
        "order_id": [" O001 "],
        "order_date": ["2026-12-20"],
        "customer_id": ["C001"],
        "product_id": ["P001"],
        "quantity": [2],
        "unit_price": [100],
        "discount": [10],
        "store_id": ["S001"]
    })

    original_sales = sales.copy(deep=True)

    customers = pd.DataFrame({
        "customer_id": ["C001"],
        "customer_name": ["Prem"],
        "city": ["Bengaluru"]
    })

    products = pd.DataFrame({
        "product_id": ["P001"],
        "product_name": ["Laptop"],
        "category": ["Electronics"],
        "active_flag": ["Y"]
    })

    stores = pd.DataFrame({
        "store_id": ["S001"],
        "store_name": ["Main Store"],
        "city": ["Bengaluru"],
        "region": ["South"]
    })

    transform_data(sales, customers, products, stores)

    pd.testing.assert_frame_equal(sales, original_sales)
