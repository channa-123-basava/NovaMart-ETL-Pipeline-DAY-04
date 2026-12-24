"""Automated unit and fixture tests for Member 1: src/extract.py."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd
import pytest

from src.extract import (
    CANONICAL_SCHEMAS,
    EmptySourceFileError,
    InvalidSourcePathError,
    SchemaValidationError,
    SourceFileNotFoundError,
    analyze_duplicates,
    analyze_missing_values,
    extract_data,
    main as extract_main,
    profile_data,
    save_source_profile_reports,
    summarize_datasets,
)

REPO_ROOT = Path(__file__).resolve().parent.parent


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _copy_canonical_raw_to(target_dir: Path) -> None:
    target_dir.mkdir(parents=True, exist_ok=True)
    for name in ("sales_orders.csv", "customers.csv", "products.csv", "stores.csv"):
        (target_dir / name).write_bytes((REPO_ROOT / "data" / "raw" / name).read_bytes())


def _base_config(raw_dir: Path) -> dict:
    return {
        "batch_name": "test_batch",
        "source": {
            "raw_dir": str(raw_dir),
            "sales_file": "sales_orders.csv",
            "customers_file": "customers.csv",
            "products_file": "products.csv",
            "stores_file": "stores.csv",
        },
        "validation": {
            "required_sales_columns": CANONICAL_SCHEMAS["sales_orders"],
            "empty_sales_file_policy": "fail_with_clear_error",
        },
    }


def test_successful_extraction_canonical_datasets():
    """TC-M1-01: Extract all four canonical CSVs cleanly."""
    data = extract_data(REPO_ROOT / "config" / "config.example.json")
    assert list(data.keys()) == ["sales_orders", "customers", "products", "stores"]

    for name, expected_cols in CANONICAL_SCHEMAS.items():
        df = data[name]
        assert list(df.columns) == expected_cols
        assert len(df) == 50
        # All extracted columns preserve raw strings (object/string dtype) before Member 2 coercion.
        assert all(str(dt) in {"object", "string", "str"} for dt in df.dtypes)


def test_row_counts_match_expected_baseline():
    """TC-M1-02: Verify extracted counts match reports/expected_baseline/batch1_expected_counts.csv."""
    baseline = pd.read_csv(REPO_ROOT / "reports" / "expected_baseline" / "batch1_expected_counts.csv")
    expected_map = dict(zip(baseline["metric"], baseline["expected_value"]))

    data = extract_data(REPO_ROOT / "config" / "config.example.json")
    assert len(data["sales_orders"]) == int(expected_map["sales_orders_source_rows"])
    assert len(data["customers"]) == int(expected_map["customers_source_rows"])
    assert len(data["products"]) == int(expected_map["products_source_rows"])
    assert len(data["stores"]) == int(expected_map["stores_source_rows"])


def test_raw_files_unchanged_and_deliberate_values_preserved():
    """TC-M1-03: Confirm extraction is read-only and preserves deliberate raw anomalies."""
    raw_dir = REPO_ROOT / "data" / "raw"
    files = ["sales_orders.csv", "customers.csv", "products.csv", "stores.csv"]
    hashes_before = {name: _sha256(raw_dir / name) for name in files}

    data = extract_data(REPO_ROOT / "config" / "config.example.json")
    hashes_after = {name: _sha256(raw_dir / name) for name in files}
    assert hashes_before == hashes_after

    sales = data["sales_orders"]
    assert sales["order_id"].isna().sum() == 1
    assert "three" in sales["quantity"].dropna().tolist()
    assert "2026-02-30" in sales["order_date"].dropna().tolist()
    assert "PRD-050" in data["products"]["product_id"].tolist()
    prd_050_flag = data["products"].loc[data["products"]["product_id"] == "PRD-050", "active_flag"].iloc[0]
    assert prd_050_flag == "N"


def test_missing_source_file_raises_clear_error(tmp_path: Path):
    """TC-M1-04: Missing required source CSV fails with SourceFileNotFoundError."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    (raw_dir / "customers.csv").unlink()

    with pytest.raises(SourceFileNotFoundError, match="customers.csv"):
        extract_data(_base_config(raw_dir))


def test_incorrect_file_path_directory_raises_error(tmp_path: Path):
    """TC-M1-05: Configured path pointing to a directory raises InvalidSourcePathError."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    cfg = _base_config(raw_dir)
    cfg["source"]["sales_file"] = str(raw_dir)

    with pytest.raises(InvalidSourcePathError, match="directory"):
        extract_data(cfg)


def test_nonexistent_sales_path_raises_error(tmp_path: Path):
    """TC-M1-06: Non-existent incorrect file path raises SourceFileNotFoundError."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    cfg = _base_config(raw_dir)
    cfg["source"]["sales_file"] = "does_not_exist_sales.csv"

    with pytest.raises(SourceFileNotFoundError, match="does_not_exist_sales.csv"):
        extract_data(cfg)


def test_empty_header_only_sales_file_fails_under_default_policy():
    """TC-M1-07 (INC-09): Header-only sales fixture fails cleanly under default policy."""
    empty_fixture = REPO_ROOT / "data" / "test_inputs" / "empty_input" / "sales_orders_empty.csv"
    with pytest.raises(EmptySourceFileError, match="0 data rows"):
        extract_data(
            REPO_ROOT / "config" / "config.example.json",
            sales_file_override=empty_fixture,
        )


def test_empty_header_only_sales_file_warns_under_warn_policy():
    """TC-M1-08 (INC-09): Header-only sales fixture warns and returns 0 rows under warn policy."""
    empty_fixture = REPO_ROOT / "data" / "test_inputs" / "empty_input" / "sales_orders_empty.csv"
    data = extract_data(
        REPO_ROOT / "config" / "config.example.json",
        sales_file_override=empty_fixture,
        empty_sales_policy="warn_and_continue",
    )
    assert len(data["sales_orders"]) == 0
    assert list(data["sales_orders"].columns) == CANONICAL_SCHEMAS["sales_orders"]
    assert any("0 data rows" in w for w in data["sales_orders"].attrs["warnings"])


def test_zero_byte_sales_file_raises_empty_error(tmp_path: Path):
    """TC-M1-09 (INC-09): Truly 0-byte sales CSV raises EmptySourceFileError."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    (raw_dir / "sales_orders.csv").write_text("", encoding="utf-8")

    with pytest.raises(EmptySourceFileError, match="empty"):
        extract_data(_base_config(raw_dir))


def test_missing_discount_column_fails_schema_validation():
    """TC-M1-10 (INC-01): Missing required 'discount' column fails without default substitution."""
    missing_fixture = (
        REPO_ROOT / "data" / "test_inputs" / "missing_field" / "sales_orders_missing_discount.csv"
    )
    with pytest.raises(SchemaValidationError, match="discount"):
        extract_data(
            REPO_ROOT / "config" / "config.example.json",
            sales_file_override=missing_fixture,
        )


def test_unexpected_extra_column_warns_and_records_metadata(tmp_path: Path):
    """TC-M1-11: Extra unexpected column is flagged in warnings and metadata."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    extra_csv = raw_dir / "sales_orders.csv"
    df = pd.read_csv(extra_csv, dtype=str)
    df["extra_channel_note"] = "web"
    df.to_csv(extra_csv, index=False)

    data = extract_data(_base_config(raw_dir))
    assert "extra_channel_note" in data["sales_orders"].attrs["unexpected_columns"]
    assert any("extra_channel_note" in w for w in data["sales_orders"].attrs["warnings"])

    with pytest.raises(SchemaValidationError, match="extra_channel_note"):
        extract_data(_base_config(raw_dir), strict_unexpected_columns=True)


def test_batch2_extraction_and_id_overlap():
    """TC-M1-12: Extract batch2 CSV (20 rows: 10 overlapping IDs + 10 new IDs)."""
    batch1 = extract_data(REPO_ROOT / "config" / "config.example.json")
    batch2 = extract_data(
        REPO_ROOT / "config" / "config.example.json",
        sales_file_override=REPO_ROOT / "data" / "batch2" / "sales_orders_batch2.csv",
    )
    s1_ids = set(batch1["sales_orders"]["order_id"].dropna())
    s2_ids = set(batch2["sales_orders"]["order_id"].dropna())

    assert len(batch2["sales_orders"]) == 20
    assert list(batch2["sales_orders"].columns) == CANONICAL_SCHEMAS["sales_orders"]
    assert len(s1_ids & s2_ids) == 10
    assert len(s2_ids - s1_ids) == 10


def test_profiling_reports_and_counts(tmp_path: Path):
    """TC-M1-13: Verify profiling dataframe, missing values, duplicates, and report generation."""
    data = extract_data(REPO_ROOT / "config" / "config.example.json")
    prof = profile_data(data)
    assert len(prof) == 8 + 5 + 5 + 4  # 22 total columns across 4 CSVs

    sales_order_id_row = prof[(prof["dataset"] == "sales_orders") & (prof["column_name"] == "order_id")].iloc[0]
    assert int(sales_order_id_row["null_count"]) == 1
    assert float(sales_order_id_row["null_pct"]) == 2.0
    assert int(sales_order_id_row["key_duplicate_count"]) == 0

    qty_row = prof[(prof["dataset"] == "sales_orders") & (prof["column_name"] == "quantity")].iloc[0]
    assert "three" in str(qty_row["notes"])
    assert str(qty_row["inferred_dtype"]) in {"object", "str"}

    date_row = prof[(prof["dataset"] == "sales_orders") & (prof["column_name"] == "order_date")].iloc[0]
    assert "2026-02-30" in str(date_row["notes"])

    missing_df = analyze_missing_values(data)
    assert int(missing_df["null_count"].sum()) == 1

    dup_df = analyze_duplicates(data)
    assert (dup_df["full_row_duplicate_extra"] == 0).all()
    assert (dup_df["duplicate_key_extra"] == 0).all()
    assert int(dup_df.loc[dup_df["dataset"] == "sales_orders", "null_key_count"].iloc[0]) == 1

    summary_df = summarize_datasets(data)
    assert len(summary_df) == 4
    assert int(summary_df["row_count"].sum()) == 200

    csv_path, txt_path = save_source_profile_reports(data, reports_dir=tmp_path)
    assert csv_path.is_file() and txt_path.is_file()
    assert len(pd.read_csv(csv_path)) == 22
    txt = txt_path.read_text(encoding="utf-8")
    assert "SHA-256" in txt
    assert "SAMPLE RECORDS" in txt


def test_duplicate_header_column_rejected(tmp_path: Path):
    """TC-M1-14: Duplicate header column names fail clearly before Pandas renames them."""
    raw_dir = tmp_path / "raw"
    _copy_canonical_raw_to(raw_dir)
    (raw_dir / "sales_orders.csv").write_text(
        "order_id,order_date,customer_id,product_id,quantity,unit_price,discount,store_id,discount\n"
        "ORD-1,2026-12-01,CUS-001,PRD-001,1,100.00,0.00,STR-001,0.00\n",
        encoding="utf-8",
    )
    with pytest.raises(SchemaValidationError, match="Duplicate header"):
        extract_data(_base_config(raw_dir))


def test_cli_returns_nonzero_on_failure_and_zero_on_success(tmp_path: Path):
    """TC-M1-15: CLI exit codes match execution outcome."""
    ok_code = extract_main(["--reports-dir", str(tmp_path), "--sample-rows", "3"])
    assert ok_code == 0
    assert (tmp_path / "source_profile.csv").is_file()
    assert (tmp_path / "source_profile.txt").is_file()

    missing_fixture = (
        REPO_ROOT / "data" / "test_inputs" / "missing_field" / "sales_orders_missing_discount.csv"
    )
    fail_code = extract_main(["--sales-file", str(missing_fixture), "--no-save"])
    assert fail_code == 1
