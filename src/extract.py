"""NovaMart Day 04 ETL Pipeline - Member 1: Source Data Extraction & Profiling.

Owns:
- Source CSV integrity verification (read-only access, SHA-256 checksums)
- Safe extraction using Python and Pandas with string preservation for raw values
- File-existence, path, empty-file, and required-schema checks
- Comprehensive source profiling across all four canonical input CSV files
- Generation of reports/source_profile.csv and reports/source_profile.txt

Integration contract (TEAM_HANDOFF_AND_BUILD_CONTRACT.md Section 7):
    extract_data(config) -> dict[str, pandas.DataFrame]
    profile_data(source_data) -> pandas.DataFrame
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

LOGGER = logging.getLogger("novamart.extract")

DEFAULT_CONFIG_CANDIDATES: tuple[str, ...] = (
    "config/config.json",
    "config/config.example.json",
)

CANONICAL_SCHEMAS: dict[str, list[str]] = {
    "sales_orders": [
        "order_id",
        "order_date",
        "customer_id",
        "product_id",
        "quantity",
        "unit_price",
        "discount",
        "store_id",
    ],
    "customers": [
        "customer_id",
        "customer_name",
        "email",
        "city",
        "registration_date",
    ],
    "products": [
        "product_id",
        "product_name",
        "category",
        "standard_price",
        "active_flag",
    ],
    "stores": [
        "store_id",
        "store_name",
        "city",
        "region",
    ],
}

PRIMARY_KEY_COLUMNS: dict[str, str] = {
    "sales_orders": "order_id",
    "customers": "customer_id",
    "products": "product_id",
    "stores": "store_id",
}

DATASET_CONFIG_KEYS: dict[str, str] = {
    "sales_orders": "sales_file",
    "customers": "customers_file",
    "products": "products_file",
    "stores": "stores_file",
}


class ExtractionError(Exception):
    """Base exception for source data extraction failures."""


class SourceFileNotFoundError(ExtractionError, FileNotFoundError):
    """Raised when a required source CSV file does not exist."""


class InvalidSourcePathError(ExtractionError, ValueError):
    """Raised when a configured source path is invalid (e.g., points to a directory)."""


class EmptySourceFileError(ExtractionError, ValueError):
    """Raised when a source CSV file is 0 bytes or header-only under fail policy."""


class SchemaValidationError(ExtractionError, ValueError):
    """Raised when a source CSV violates required schema expectations."""


def _project_root() -> Path:
    """Return the repository root directory relative to this module."""
    return Path(__file__).resolve().parent.parent


def load_config(config: Mapping[str, Any] | str | Path | None = None) -> dict[str, Any]:
    """Load pipeline configuration from a dictionary, JSON path, or repo default."""
    if config is None:
        root = _project_root()
        for rel in DEFAULT_CONFIG_CANDIDATES:
            candidate = root / rel
            if candidate.is_file():
                config = candidate
                break
        else:
            raise SourceFileNotFoundError(
                f"No configuration file found. Checked: {', '.join(DEFAULT_CONFIG_CANDIDATES)}"
            )

    if isinstance(config, Mapping):
        return json.loads(json.dumps(dict(config)))

    config_path = Path(config)
    if not config_path.exists():
        raise SourceFileNotFoundError(f"Configuration file not found: {config_path}")
    if not config_path.is_file():
        raise InvalidSourcePathError(f"Configuration path is not a file: {config_path}")

    with config_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict):
        raise ExtractionError(f"Configuration JSON must be an object: {config_path}")
    return data


def _compute_sha256(raw_bytes: bytes) -> str:
    """Compute lowercase hexadecimal SHA-256 checksum for raw file bytes."""
    return hashlib.sha256(raw_bytes).hexdigest()


def _resolve_source_path(
    base_dir: Path,
    raw_dir_value: str,
    file_value: str,
) -> Path:
    """Resolve a dataset path relative to raw_dir/base_dir without losing absolute paths."""
    candidate = Path(file_value)
    if candidate.is_absolute():
        return candidate

    raw_dir = Path(raw_dir_value)
    if not raw_dir.is_absolute():
        raw_dir = base_dir / raw_dir

    # If file_value already includes subdirectories (e.g. data/batch2/...), resolve from base_dir.
    if len(candidate.parts) > 1:
        from_base = base_dir / candidate
        if from_base.exists():
            return from_base
        return from_base
    return raw_dir / candidate


def _read_header_columns(raw_bytes: bytes, file_path: Path) -> list[str]:
    """Read raw CSV header tokens before Pandas deduplicates duplicate column names."""
    text = raw_bytes.decode("utf-8-sig")
    reader = csv.reader(io.StringIO(text))
    try:
        header = next(reader)
    except StopIteration as exc:
        raise EmptySourceFileError(
            f"Source file is completely empty (0 bytes / no header): {file_path}"
        ) from exc
    return header


def _normalize_empty_policy(policy: str | None) -> str:
    """Normalize configured empty-sales policy into 'fail' or 'warn'."""
    value = (policy or "fail_with_clear_error").strip().lower()
    if value in {"fail", "fail_with_clear_error", "error"}:
        return "fail"
    if value in {"warn", "warn_and_continue", "warning"}:
        return "warn"
    raise ExtractionError(
        f"Unsupported empty_sales_file_policy '{policy}'. "
        "Use 'fail_with_clear_error' or 'warn_and_continue'."
    )


def validate_file_path(file_path: Path, dataset_name: str) -> None:
    """Verify the source path exists and points to a readable regular file."""
    if not str(file_path).strip():
        raise InvalidSourcePathError(f"[{dataset_name}] Empty source file path configured.")
    if not file_path.exists():
        raise SourceFileNotFoundError(
            f"[{dataset_name}] Required source file not found: {file_path}"
        )
    if file_path.is_dir():
        raise InvalidSourcePathError(
            f"[{dataset_name}] Source path points to a directory, not a CSV file: {file_path}"
        )
    if not file_path.is_file():
        raise InvalidSourcePathError(
            f"[{dataset_name}] Source path is not a regular file: {file_path}"
        )


def read_and_validate_csv(
    dataset_name: str,
    file_path: str | Path,
    required_columns: list[str],
    *,
    empty_policy: str = "fail_with_clear_error",
    strict_unexpected_columns: bool = False,
) -> pd.DataFrame:
    """Read one CSV in read-only mode with raw string preservation and schema checks."""
    path = Path(file_path)
    validate_file_path(path, dataset_name)

    raw_bytes = path.read_bytes()
    file_size = len(raw_bytes)
    sha256 = _compute_sha256(raw_bytes)
    warnings: list[str] = []

    if file_size == 0 or not raw_bytes.decode("utf-8-sig").strip():
        raise EmptySourceFileError(
            f"[{dataset_name}] Source file is empty (0 bytes or whitespace only): {path}"
        )

    raw_header = _read_header_columns(raw_bytes, path)
    if not raw_header or all(col.strip() == "" for col in raw_header):
        raise EmptySourceFileError(
            f"[{dataset_name}] Source file has no valid header row: {path}"
        )

    # Check for duplicate column names before Pandas renames them silently.
    seen_cols: set[str] = set()
    duplicate_cols: list[str] = []
    for col in raw_header:
        if col in seen_cols and col not in duplicate_cols:
            duplicate_cols.append(col)
        seen_cols.add(col)
    if duplicate_cols:
        raise SchemaValidationError(
            f"[{dataset_name}] Duplicate header columns detected in {path}: {duplicate_cols}"
        )

    # Check for missing required columns and unexpected extra columns.
    missing_columns = [col for col in required_columns if col not in raw_header]
    unexpected_columns = [col for col in raw_header if col not in required_columns]

    if missing_columns:
        raise SchemaValidationError(
            f"[{dataset_name}] Missing required column(s) in {path.name}: {missing_columns}. "
            f"Found columns: {raw_header}. "
            "No default values were substituted (schema-level failure)."
        )

    if unexpected_columns:
        msg = (
            f"[{dataset_name}] Unexpected extra column(s) detected in {path.name}: "
            f"{unexpected_columns}. Expected canonical columns: {required_columns}."
        )
        if strict_unexpected_columns:
            raise SchemaValidationError(msg)
        LOGGER.warning(msg)
        warnings.append(msg)

    # Preserve canonical column ordering check as a non-fatal warning when columns match.
    present_canonical = [col for col in raw_header if col in required_columns]
    if present_canonical != required_columns:
        order_msg = (
            f"[{dataset_name}] Column order differs from canonical order in {path.name}. "
            f"Found: {present_canonical}; Expected: {required_columns}."
        )
        LOGGER.warning(order_msg)
        warnings.append(order_msg)

    # Read raw values as strings so IDs, leading zeros, invalid dates, and bad numbers survive intact.
    try:
        df = pd.read_csv(
            io.BytesIO(raw_bytes),
            dtype=str,
            keep_default_na=True,
            encoding="utf-8-sig",
        )
    except pd.errors.EmptyDataError as exc:
        raise EmptySourceFileError(
            f"[{dataset_name}] Source file could not be parsed because it is empty: {path}"
        ) from exc

    # Secondary read-only pass purely to record Pandas automatic type inference for profiling.
    try:
        inferred_df = pd.read_csv(
            io.BytesIO(raw_bytes),
            keep_default_na=True,
            encoding="utf-8-sig",
        )
        inferred_dtypes = {col: str(dtype) for col, dtype in inferred_df.dtypes.items()}
    except Exception:
        inferred_dtypes = {col: "unparsed" for col in df.columns}

    # Empty data (header-only CSV) handling.
    if len(df) == 0:
        normalized_policy = _normalize_empty_policy(empty_policy)
        if dataset_name == "sales_orders" and normalized_policy == "warn":
            empty_msg = (
                f"[{dataset_name}] Empty sales input file (header only, 0 data rows): {path}. "
                "Continuing because policy='warn_and_continue'."
            )
            LOGGER.warning(empty_msg)
            warnings.append(empty_msg)
        else:
            raise EmptySourceFileError(
                f"[{dataset_name}] Source file contains a header only and 0 data rows: {path}. "
                f"Policy='{empty_policy}'."
            )

    df.attrs.update(
        {
            "dataset_name": dataset_name,
            "source_file": path.name,
            "source_path": str(path.resolve()),
            "file_size_bytes": file_size,
            "sha256": sha256,
            "expected_columns": list(required_columns),
            "unexpected_columns": unexpected_columns,
            "inferred_dtypes": inferred_dtypes,
            "warnings": warnings,
            "extracted_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
    )

    LOGGER.info(
        "Extracted dataset=%s file=%s rows=%d cols=%d sha256=%s",
        dataset_name,
        path.name,
        len(df),
        len(df.columns),
        sha256[:12],
    )
    return df


def extract_data(
    config: Mapping[str, Any] | str | Path | None = None,
    *,
    sales_file_override: str | Path | None = None,
    raw_dir_override: str | Path | None = None,
    empty_sales_policy: str | None = None,
    strict_unexpected_columns: bool = False,
    base_dir: str | Path | None = None,
) -> dict[str, pd.DataFrame]:
    """Extract all four canonical NovaMart CSV files without altering source files.

    Matches the shared team contract:
        extract_data(config) -> dict[str, pandas.DataFrame]
    """
    cfg = load_config(config)
    root = Path(base_dir) if base_dir is not None else _project_root()

    source_cfg = cfg.get("source", {})
    validation_cfg = cfg.get("validation", {})

    raw_dir_value = str(raw_dir_override or source_cfg.get("raw_dir", "data/raw"))
    policy = empty_sales_policy or validation_cfg.get(
        "empty_sales_file_policy", "fail_with_clear_error"
    )

    required_sales_cols = list(
        validation_cfg.get("required_sales_columns", CANONICAL_SCHEMAS["sales_orders"])
    )

    extracted: dict[str, pd.DataFrame] = {}
    for dataset_name in ("sales_orders", "customers", "products", "stores"):
        cfg_key = DATASET_CONFIG_KEYS[dataset_name]
        default_filename = f"{dataset_name}.csv"
        if dataset_name == "sales_orders" and sales_file_override is not None:
            file_value = str(sales_file_override)
        else:
            file_value = str(source_cfg.get(cfg_key, default_filename))

        resolved_path = _resolve_source_path(root, raw_dir_value, file_value)
        required_cols = (
            required_sales_cols
            if dataset_name == "sales_orders"
            else list(CANONICAL_SCHEMAS[dataset_name])
        )
        extracted[dataset_name] = read_and_validate_csv(
            dataset_name=dataset_name,
            file_path=resolved_path,
            required_columns=required_cols,
            empty_policy=policy if dataset_name == "sales_orders" else "fail_with_clear_error",
            strict_unexpected_columns=strict_unexpected_columns,
        )

    return extracted


def _column_quality_notes(dataset_name: str, col: str, series: pd.Series) -> str:
    """Build factual, data-driven observations for a profiled column."""
    notes: list[str] = []
    non_null = series.dropna()
    null_count = int(series.isna().sum())
    if null_count > 0:
        label = "key value" if PRIMARY_KEY_COLUMNS.get(dataset_name) == col else "value"
        notes.append(f"{null_count} null {label}(s)")

    ws_only = int((non_null.str.strip() == "").sum())
    if ws_only > 0:
        notes.append(f"{ws_only} whitespace-only value(s)")

    lead_trail = int((non_null != non_null.str.strip()).sum())
    if lead_trail > 0:
        notes.append(f"{lead_trail} value(s) with leading/trailing spaces")

    if PRIMARY_KEY_COLUMNS.get(dataset_name) == col:
        dup_keys = int(non_null.duplicated(keep=False).sum())
        if dup_keys > 0:
            notes.append(f"{dup_keys} row(s) share duplicate {col}")

    if dataset_name == "sales_orders" and col == "quantity" and len(non_null) > 0:
        parsed = pd.to_numeric(non_null, errors="coerce")
        bad_text = non_null[parsed.isna()].tolist()
        if bad_text:
            notes.append(f"non-numeric value(s): {bad_text[:3]}")
        non_pos = int((parsed <= 0).sum())
        if non_pos > 0:
            notes.append(f"{non_pos} non-positive numeric value(s)")

    if dataset_name == "sales_orders" and col in {"unit_price", "discount"} and len(non_null) > 0:
        parsed = pd.to_numeric(non_null, errors="coerce")
        bad_text = int(parsed.isna().sum())
        if bad_text > 0:
            notes.append(f"{bad_text} non-numeric value(s)")
        neg = int((parsed < 0).sum())
        if neg > 0:
            notes.append(f"{neg} negative value(s)")
        if col == "unit_price":
            zeros = int((parsed == 0).sum())
            if zeros > 0:
                notes.append(f"{zeros} zero price value(s)")

    if col in {"order_date", "registration_date"} and len(non_null) > 0:
        parsed_dt = pd.to_datetime(non_null, format="%Y-%m-%d", errors="coerce")
        invalid_dates = non_null[parsed_dt.isna()].tolist()
        if invalid_dates:
            notes.append(f"invalid ISO date(s): {invalid_dates[:3]}")

    if dataset_name == "products" and col == "active_flag" and len(non_null) > 0:
        inactive = int((non_null.str.strip().str.upper() == "N").sum())
        if inactive > 0:
            notes.append(f"{inactive} inactive product(s) with active_flag='N'")

    if col in {"city", "category", "region"} and len(non_null) > 0:
        distinct_raw = non_null.nunique()
        distinct_norm = non_null.str.strip().str.title().nunique()
        if distinct_raw > distinct_norm:
            notes.append(
                f"inconsistent casing/spacing ({distinct_raw} raw variants -> {distinct_norm} normalized)"
            )

    return "; ".join(notes) if notes else "OK"


def profile_data(source_data: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Create a column-level profiling DataFrame for all extracted source datasets.

    Matches the shared team contract:
        profile_data(source_data) -> pandas.DataFrame
    """
    rows: list[dict[str, Any]] = []

    for dataset_name, df in source_data.items():
        attrs = df.attrs or {}
        source_file = attrs.get("source_file", f"{dataset_name}.csv")
        sha256 = attrs.get("sha256", "")
        inferred_map = attrs.get("inferred_dtypes", {})
        pk_col = PRIMARY_KEY_COLUMNS.get(dataset_name, "")
        row_count = int(len(df))
        col_count = int(len(df.columns))
        full_row_dups = int(df.duplicated().sum()) if row_count > 0 else 0

        if pk_col and pk_col in df.columns and row_count > 0:
            pk_non_null = df[pk_col].dropna().astype(str)
            # Count extra duplicate occurrences beyond first occurrence.
            pk_extra_dups = int(pk_non_null.duplicated(keep="first").sum())
        else:
            pk_extra_dups = 0

        for pos, col in enumerate(df.columns, start=1):
            raw_series = df[col]
            str_series = raw_series.where(raw_series.isna(), raw_series.astype(str))
            non_null = str_series.dropna()

            null_count = int(str_series.isna().sum())
            null_pct = round((null_count / row_count) * 100.0, 2) if row_count > 0 else 0.0
            ws_only_count = int((non_null.str.strip() == "").sum())
            lead_trail_count = int((non_null != non_null.str.strip()).sum())
            unique_non_null = int(non_null.nunique())
            dup_value_count = int(len(non_null) - unique_non_null)

            if len(non_null) > 0:
                lengths = non_null.str.len()
                min_len = int(lengths.min())
                max_len = int(lengths.max())
                sample_vals = ", ".join(repr(v) for v in non_null.drop_duplicates().head(3).tolist())
            else:
                min_len = 0
                max_len = 0
                sample_vals = ""

            rows.append(
                {
                    "dataset": dataset_name,
                    "source_file": source_file,
                    "row_count": row_count,
                    "column_count": col_count,
                    "column_name": col,
                    "column_position": pos,
                    "extracted_dtype": str(raw_series.dtype),
                    "inferred_dtype": inferred_map.get(col, str(raw_series.dtype)),
                    "non_null_count": int(len(non_null)),
                    "null_count": null_count,
                    "null_pct": null_pct,
                    "whitespace_only_count": ws_only_count,
                    "leading_trailing_space_count": lead_trail_count,
                    "unique_non_null_count": unique_non_null,
                    "duplicate_value_count": dup_value_count,
                    "is_key_column": "Y" if col == pk_col else "N",
                    "key_duplicate_count": pk_extra_dups if col == pk_col else 0,
                    "full_row_duplicate_count": full_row_dups,
                    "min_length": min_len,
                    "max_length": max_len,
                    "sample_values": sample_vals,
                    "file_sha256": sha256,
                    "notes": _column_quality_notes(dataset_name, col, str_series),
                }
            )

    return pd.DataFrame(rows)


def summarize_datasets(source_data: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Return one summary row per extracted dataset."""
    summary_rows: list[dict[str, Any]] = []
    for dataset_name, df in source_data.items():
        attrs = df.attrs or {}
        pk_col = PRIMARY_KEY_COLUMNS.get(dataset_name, "")
        total_nulls = int(df.isna().sum().sum())
        full_dups = int(df.duplicated().sum()) if len(df) > 0 else 0

        if pk_col and pk_col in df.columns:
            pk_series = df[pk_col]
            null_keys = int(pk_series.isna().sum())
            dup_keys = int(pk_series.dropna().duplicated(keep="first").sum())
        else:
            null_keys = 0
            dup_keys = 0

        ws_cells = 0
        for col in df.columns:
            non_null = df[col].dropna().astype(str)
            ws_cells += int((non_null != non_null.str.strip()).sum())

        expected_cols = attrs.get("expected_columns", list(df.columns))
        unexpected_cols = attrs.get("unexpected_columns", [])
        warnings = attrs.get("warnings", [])

        summary_rows.append(
            {
                "dataset": dataset_name,
                "source_file": attrs.get("source_file", f"{dataset_name}.csv"),
                "source_path": attrs.get("source_path", ""),
                "file_size_bytes": attrs.get("file_size_bytes", 0),
                "sha256": attrs.get("sha256", ""),
                "row_count": int(len(df)),
                "column_count": int(len(df.columns)),
                "columns": ", ".join(df.columns.tolist()),
                "total_null_cells": total_nulls,
                "whitespace_cells": ws_cells,
                "full_row_duplicates": full_dups,
                "key_column": pk_col,
                "null_key_count": null_keys,
                "duplicate_key_count": dup_keys,
                "expected_schema_matched": "Y" if set(expected_cols).issubset(df.columns) else "N",
                "unexpected_columns": ", ".join(unexpected_cols) if unexpected_cols else "None",
                "warnings": " | ".join(warnings) if warnings else "None",
            }
        )
    return pd.DataFrame(summary_rows)


def analyze_missing_values(source_data: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Return missing-value counts and percentages for every column across datasets."""
    profile_df = profile_data(source_data)
    cols = [
        "dataset",
        "source_file",
        "column_name",
        "row_count",
        "non_null_count",
        "null_count",
        "null_pct",
        "whitespace_only_count",
        "leading_trailing_space_count",
    ]
    return profile_df[cols].copy()


def analyze_duplicates(source_data: Mapping[str, pd.DataFrame]) -> pd.DataFrame:
    """Return full-row and business/primary-key duplicate analysis for each dataset."""
    rows: list[dict[str, Any]] = []
    for dataset_name, df in source_data.items():
        pk_col = PRIMARY_KEY_COLUMNS.get(dataset_name, "")
        row_count = int(len(df))
        full_dup_extra = int(df.duplicated(keep="first").sum()) if row_count > 0 else 0
        full_dup_total = int(df.duplicated(keep=False).sum()) if row_count > 0 else 0

        if pk_col and pk_col in df.columns and row_count > 0:
            pk_series = df[pk_col]
            null_keys = int(pk_series.isna().sum())
            non_null_pk = pk_series.dropna().astype(str)
            unique_keys = int(non_null_pk.nunique())
            dup_key_extra = int(non_null_pk.duplicated(keep="first").sum())
            dup_key_rows = int(non_null_pk.duplicated(keep=False).sum())
            dup_values = sorted(non_null_pk[non_null_pk.duplicated(keep=False)].unique().tolist())
        else:
            null_keys = 0
            unique_keys = 0
            dup_key_extra = 0
            dup_key_rows = 0
            dup_values = []

        rows.append(
            {
                "dataset": dataset_name,
                "source_file": df.attrs.get("source_file", f"{dataset_name}.csv"),
                "row_count": row_count,
                "key_column": pk_col,
                "non_null_key_count": row_count - null_keys,
                "unique_key_count": unique_keys,
                "null_key_count": null_keys,
                "full_row_duplicate_extra": full_dup_extra,
                "full_row_duplicate_total_rows": full_dup_total,
                "duplicate_key_extra": dup_key_extra,
                "duplicate_key_total_rows": dup_key_rows,
                "duplicate_key_values": ", ".join(dup_values) if dup_values else "None",
                "status": "OK" if (full_dup_extra == 0 and dup_key_extra == 0) else "DUPLICATES_FOUND",
            }
        )
    return pd.DataFrame(rows)


def get_sample_records(
    source_data: Mapping[str, pd.DataFrame],
    n: int = 5,
) -> dict[str, pd.DataFrame]:
    """Return the first n sample records for each extracted dataset."""
    return {name: df.head(n).copy() for name, df in source_data.items()}


def format_source_profile_text(
    source_data: Mapping[str, pd.DataFrame],
    profile_df: pd.DataFrame | None = None,
    *,
    sample_rows: int = 5,
) -> str:
    """Build a readable plain-text source profiling report for console and file output."""
    if profile_df is None:
        profile_df = profile_data(source_data)

    summary_df = summarize_datasets(source_data)
    missing_df = analyze_missing_values(source_data)
    dup_df = analyze_duplicates(source_data)
    samples = get_sample_records(source_data, n=sample_rows)

    lines: list[str] = []
    sep = "=" * 88
    sub = "-" * 88

    lines.append(sep)
    lines.append("NOVAMART DAY 04 ETL PIPELINE - SOURCE DATA EXTRACTION & PROFILING REPORT")
    lines.append("Owner: Member 1 - Source Data and Extraction")
    lines.append(f"Generated (UTC): {datetime.now(timezone.utc).isoformat(timespec='seconds')}")
    lines.append(sep)
    lines.append("")

    lines.append("1. DATASET OVERVIEW AND FILE INTEGRITY")
    lines.append(sub)
    overview_cols = [
        "dataset",
        "source_file",
        "row_count",
        "column_count",
        "file_size_bytes",
        "total_null_cells",
        "whitespace_cells",
        "full_row_duplicates",
        "duplicate_key_count",
    ]
    lines.append(summary_df[overview_cols].to_string(index=False))
    lines.append("")
    lines.append("SHA-256 Checksums (Read-Only Source Verification):")
    for _, row in summary_df.iterrows():
        lines.append(f"  {row['source_file']:<22} {row['sha256']}")
    lines.append("")

    lines.append("2. COLUMN NAMES, DATA TYPES AND QUALITY NOTES")
    lines.append(sub)
    col_view = [
        "dataset",
        "column_name",
        "extracted_dtype",
        "inferred_dtype",
        "non_null_count",
        "null_count",
        "unique_non_null_count",
        "notes",
    ]
    lines.append(profile_df[col_view].to_string(index=False))
    lines.append("")

    lines.append("3. MISSING VALUES AND WHITESPACE ANALYSIS")
    lines.append(sub)
    lines.append(missing_df.to_string(index=False))
    lines.append("")

    lines.append("4. DUPLICATE ANALYSIS (FULL-ROW AND KEY LEVEL)")
    lines.append(sub)
    dup_view = [
        "dataset",
        "row_count",
        "key_column",
        "unique_key_count",
        "null_key_count",
        "full_row_duplicate_extra",
        "duplicate_key_extra",
        "status",
    ]
    lines.append(dup_df[dup_view].to_string(index=False))
    lines.append("")

    lines.append("5. SCHEMA CHECKS AND WARNINGS")
    lines.append(sub)
    for _, row in summary_df.iterrows():
        lines.append(
            f"  [{row['dataset']}] expected_schema_matched={row['expected_schema_matched']} | "
            f"unexpected_columns={row['unexpected_columns']} | warnings={row['warnings']}"
        )
    lines.append("")

    lines.append(f"6. SAMPLE RECORDS (FIRST {sample_rows} ROWS PER DATASET)")
    lines.append(sub)
    for dataset_name, sample_df in samples.items():
        lines.append(f"\n--- {dataset_name} ({sample_df.shape[1]} columns, showing {len(sample_df)} rows) ---")
        lines.append(sample_df.to_string(index=False))
    lines.append("")
    lines.append(sep)
    lines.append("END OF SOURCE PROFILING REPORT (Raw source files were not modified.)")
    lines.append(sep)
    return "\n".join(lines) + "\n"


def save_source_profile_reports(
    source_data: Mapping[str, pd.DataFrame],
    reports_dir: str | Path = "reports",
    *,
    sample_rows: int = 5,
) -> tuple[Path, Path]:
    """Generate and write reports/source_profile.csv and reports/source_profile.txt."""
    out_dir = Path(reports_dir)
    if not out_dir.is_absolute():
        out_dir = _project_root() / out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    profile_df = profile_data(source_data)
    csv_path = out_dir / "source_profile.csv"
    txt_path = out_dir / "source_profile.txt"

    profile_df.to_csv(csv_path, index=False, encoding="utf-8")
    txt_content = format_source_profile_text(source_data, profile_df, sample_rows=sample_rows)
    txt_path.write_text(txt_content, encoding="utf-8")

    LOGGER.info("Saved source profiling CSV: %s", csv_path)
    LOGGER.info("Saved source profiling TXT: %s", txt_path)
    return csv_path, txt_path


def _configure_logging(verbose: bool = False) -> None:
    """Configure console logging for standalone execution."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entrypoint for Member 1 extraction and source profiling."""
    parser = argparse.ArgumentParser(
        description="NovaMart Day 04 - Member 1 Source Data Extraction and Profiling"
    )
    parser.add_argument(
        "--config",
        default=None,
        help="Path to JSON config file (defaults to config/config.json or config/config.example.json).",
    )
    parser.add_argument(
        "--sales-file",
        default=None,
        help="Optional override path/filename for sales_orders CSV (for testing fixtures or batch2).",
    )
    parser.add_argument(
        "--raw-dir",
        default=None,
        help="Optional override directory containing raw CSV files.",
    )
    parser.add_argument(
        "--empty-policy",
        default=None,
        help="Override empty sales file policy: fail_with_clear_error or warn_and_continue.",
    )
    parser.add_argument(
        "--strict-unexpected",
        action="store_true",
        help="Fail schema validation when unexpected extra columns appear.",
    )
    parser.add_argument(
        "--reports-dir",
        default="reports",
        help="Output directory for source_profile.csv and source_profile.txt.",
    )
    parser.add_argument(
        "--sample-rows",
        type=int,
        default=5,
        help="Number of sample rows to display per dataset.",
    )
    parser.add_argument(
        "--no-save",
        action="store_true",
        help="Run extraction and print profile to stdout without writing report files.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args(argv)
    _configure_logging(verbose=args.verbose)

    try:
        source_data = extract_data(
            config=args.config,
            sales_file_override=args.sales_file,
            raw_dir_override=args.raw_dir,
            empty_sales_policy=args.empty_policy,
            strict_unexpected_columns=args.strict_unexpected,
        )
        profile_df = profile_data(source_data)
        report_text = format_source_profile_text(
            source_data, profile_df, sample_rows=args.sample_rows
        )
        print(report_text, end="")

        if not args.no_save:
            csv_path, txt_path = save_source_profile_reports(
                source_data, reports_dir=args.reports_dir, sample_rows=args.sample_rows
            )
            print(f"Saved: {csv_path}")
            print(f"Saved: {txt_path}")
        return 0
    except ExtractionError as exc:
        LOGGER.error("Extraction failed: %s", exc)
        print(f"EXTRACTION FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        LOGGER.exception("Unexpected extraction error: %s", exc)
        print(f"UNEXPECTED ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
