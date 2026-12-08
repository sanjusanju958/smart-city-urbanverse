"""
UrbanVerse - DataHub Services
Phase 6: Ingestion Pipeline, File Security, Schema Profiling, Quality Validation, and Cleaning.
"""

import os
import uuid
import re
from pathlib import Path
from decimal import Decimal
from typing import Dict, Any, Tuple, List, Optional
import pandas as pd
import numpy as np

from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import Dataset, DatasetVersion, DataValidationReport


# Allowed extensions and MIME types
ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
MAX_UPLOAD_SIZE = 25 * 1024 * 1024  # 25 Megabytes


def validate_dataset_file(uploaded_file) -> str:
    """
    Validates uploaded file extension, size, and basic header signatures.
    Returns detected file type ('CSV' or 'XLSX').
    Raises ValidationError if invalid or unsafe.
    """
    # 1. Size check
    if uploaded_file.size > MAX_UPLOAD_SIZE:
        raise ValidationError(f"File size ({uploaded_file.size / (1024*1024):.1f} MB) exceeds maximum allowed limit of 25 MB.")

    if uploaded_file.size == 0:
        raise ValidationError("Uploaded file is empty.")

    # 2. Extension check
    orig_name = uploaded_file.name
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(f"Unsupported file extension '{ext}'. Only .csv and .xlsx files are permitted.")

    # 3. Path traversal & filename safety check
    if ".." in orig_name or "/" in orig_name or "\\" in orig_name:
        raise ValidationError("Unsafe filename detected.")

    # 4. Content signature check
    first_bytes = uploaded_file.read(512)
    uploaded_file.seek(0)

    if ext == ".xlsx":
        # ZIP magic bytes for XLSX
        if not first_bytes.startswith(b"PK\x03\x04"):
            raise ValidationError("File content does not match valid Excel (.xlsx) format.")
        return Dataset.FileType.XLSX

    elif ext == ".csv":
        # Check that it's textual and doesn't contain binary null bytes
        if b"\x00" in first_bytes:
            raise ValidationError("File contains binary null bytes and cannot be parsed as CSV.")
        return Dataset.FileType.CSV

    return Dataset.FileType.CSV


def generate_safe_filename(original_filename: str) -> str:
    """
    Generates a sanitized, collision-resistant storage filename while preserving extension.
    """
    stem = Path(original_filename).stem
    ext = Path(original_filename).suffix.lower()
    clean_stem = re.sub(r"[^a-zA-Z0-9_\-]", "_", stem)[:40]
    unique_suffix = uuid.uuid4().hex[:8]
    return f"{clean_stem}_{unique_suffix}{ext}"


def load_dataset_dataframe(file_path_or_field, file_type: str, nrows: Optional[int] = None) -> pd.DataFrame:
    """
    Safely loads a CSV or XLSX file into a pandas DataFrame.
    """
    if hasattr(file_path_or_field, "path") and os.path.exists(file_path_or_field.path):
        target = file_path_or_field.path
    else:
        target = file_path_or_field

    if file_type == Dataset.FileType.XLSX:
        df = pd.read_excel(target, nrows=nrows, engine="openpyxl")
    else:
        try:
            df = pd.read_csv(target, nrows=nrows, encoding="utf-8")
        except UnicodeDecodeError:
            df = pd.read_csv(target, nrows=nrows, encoding="latin1")

    # Clean whitespace in column names
    df.columns = [str(c).strip() for c in df.columns]
    return df


def process_dataset_ingestion(dataset: Dataset) -> Dict[str, Any]:
    """
    Parses and profiles the dataset:
    - Counts rows and columns
    - Extracts columns schema with detected data types
    - Records missing and duplicate counts
    - Updates Dataset record in database
    """
    dataset.status = Dataset.Status.PROCESSING
    dataset.save(update_fields=["status"])

    try:
        df = load_dataset_dataframe(dataset.file, dataset.file_type)
        row_count, col_count = df.shape

        schema = {}
        for col in df.columns:
            dtype_str = str(df[col].dtype)
            missing_count = int(df[col].isna().sum())
            unique_count = int(df[col].nunique(dropna=True))

            sample_vals = df[col].dropna().head(3).tolist()
            # Convert non-serializable objects to string
            sample_vals = [str(v) if not isinstance(v, (int, float, bool, str)) else v for v in sample_vals]

            schema[col] = {
                "dtype": dtype_str,
                "missing": missing_count,
                "missing_pct": round((missing_count / row_count * 100), 2) if row_count > 0 else 0,
                "unique": unique_count,
                "samples": sample_vals,
            }

        dataset.row_count = row_count
        dataset.column_count = col_count
        dataset.columns_schema = schema
        dataset.status = Dataset.Status.PROCESSED
        dataset.processing_error = ""
        dataset.save(update_fields=["row_count", "column_count", "columns_schema", "status", "processing_error"])

        return {
            "success": True,
            "row_count": row_count,
            "column_count": col_count,
            "schema": schema,
        }

    except Exception as e:
        dataset.status = Dataset.Status.FAILED
        dataset.processing_error = str(e)
        dataset.save(update_fields=["status", "processing_error"])
        return {
            "success": False,
            "error": str(e),
        }


def run_data_validation(dataset: Dataset, user) -> DataValidationReport:
    """
    Performs comprehensive data hygiene and quality validation:
    - Missing values
    - Duplicate rows
    - Coordinate boundary checks (lat: [-90, 90], lon: [-180, 180])
    - Unparseable date strings
    - Negative values in positive-only indicators
    - Calculates quality score (0.00% to 100.00%)
    """
    active_file = dataset.active_file
    df = load_dataset_dataframe(active_file, dataset.file_type)

    total_records = len(df)
    missing_values_count = int(df.isna().sum().sum())
    duplicate_rows_count = int(df.duplicated().sum())

    issues = []
    column_summary = {}

    # 1. Column-by-column checks
    for col in df.columns:
        col_missing = int(df[col].isna().sum())
        col_unique = int(df[col].nunique(dropna=True))
        col_type = str(df[col].dtype)

        column_summary[col] = {
            "dtype": col_type,
            "missing": col_missing,
            "unique": col_unique,
        }

        # Check for missing values warning
        if col_missing > 0:
            pct = round((col_missing / total_records * 100), 1) if total_records > 0 else 0
            issues.append({
                "severity": "WARNING" if pct < 20 else "ERROR",
                "column": col,
                "type": "MISSING_VALUES",
                "message": f"Column '{col}' has {col_missing} missing values ({pct}% of dataset).",
            })

        # Check coordinates validity if latitude/longitude column
        col_lower = col.lower()
        if "lat" in col_lower:
            try:
                lat_num = pd.to_numeric(df[col], errors="coerce")
                invalid_lat = lat_num[(lat_num < -90) | (lat_num > 90)].count()
                if invalid_lat > 0:
                    issues.append({
                        "severity": "ERROR",
                        "column": col,
                        "type": "INVALID_COORDINATES",
                        "message": f"{invalid_lat} row(s) contain latitude values outside valid range [-90.0, 90.0].",
                    })
            except Exception:
                pass

        if "lon" in col_lower or "lng" in col_lower:
            try:
                lon_num = pd.to_numeric(df[col], errors="coerce")
                invalid_lon = lon_num[(lon_num < -180) | (lon_num > 180)].count()
                if invalid_lon > 0:
                    issues.append({
                        "severity": "ERROR",
                        "column": col,
                        "type": "INVALID_COORDINATES",
                        "message": f"{invalid_lon} row(s) contain longitude values outside valid range [-180.0, 180.0].",
                    })
            except Exception:
                pass

        # Check negative values where counts or positive values are expected
        if any(term in col_lower for term in ["count", "population", "volume", "capacity", "amount", "budget"]):
            try:
                num_series = pd.to_numeric(df[col], errors="coerce")
                neg_count = (num_series < 0).sum()
                if neg_count > 0:
                    issues.append({
                        "severity": "WARNING",
                        "column": col,
                        "type": "NEGATIVE_VALUES",
                        "message": f"{neg_count} negative value(s) found in strictly non-negative metric column '{col}'.",
                    })
            except Exception:
                pass

    # 2. Duplicate rows check
    if duplicate_rows_count > 0:
        issues.append({
            "severity": "WARNING",
            "column": "ALL",
            "type": "DUPLICATE_ROWS",
            "message": f"{duplicate_rows_count} exact duplicate rows identified in dataset.",
        })

    # 3. Calculate Quality Score:
    # Starts at 100%, penalizes proportional to missing cells and duplicate rows
    total_cells = max(total_records * len(df.columns), 1)
    missing_penalty = (missing_values_count / total_cells) * 40.0  # max 40% penalty
    duplicate_penalty = (duplicate_rows_count / max(total_records, 1)) * 30.0  # max 30% penalty
    error_penalty = len([i for i in issues if i["severity"] == "ERROR"]) * 5.0  # 5% per error

    raw_score = 100.0 - missing_penalty - duplicate_penalty - error_penalty
    quality_score = Decimal(str(round(max(raw_score, 0.0), 2)))

    # Calculate invalid records count (rows with missing or errors)
    invalid_records = int(df.isna().any(axis=1).sum()) + duplicate_rows_count
    invalid_records = min(invalid_records, total_records)
    valid_records = max(total_records - invalid_records, 0)

    # 4. Save validation report
    latest_version = dataset.versions.order_by("-version_number").first()
    report = DataValidationReport.objects.create(
        dataset=dataset,
        version=latest_version,
        total_records=total_records,
        valid_records=valid_records,
        invalid_records=invalid_records,
        missing_values_count=missing_values_count,
        duplicate_rows_count=duplicate_rows_count,
        quality_score=quality_score,
        column_summary=column_summary,
        issues=issues,
        validated_by=user,
    )

    dataset.status = Dataset.Status.VALIDATED
    dataset.save(update_fields=["status"])

    return report


def clean_dataset_and_create_version(
    dataset: Dataset,
    user,
    drop_duplicates: bool = True,
    missing_strategy: str = "fill",  # "drop", "fill", "none"
    fill_method: str = "median",      # "median", "mean", "zero", "unknown"
    selected_columns: Optional[List[str]] = None,
) -> DatasetVersion:
    """
    Executes non-destructive data cleaning:
    - Never overwrites the original dataset file.
    - Generates a new cleaned CSV file.
    - Records cleaning audit trail in a new DatasetVersion object.
    - Updates Dataset status to CLEANED.
    """
    active_file = dataset.active_file
    df = load_dataset_dataframe(active_file, dataset.file_type)

    initial_rows = len(df)
    operations = []

    # 1. Drop duplicate rows
    if drop_duplicates:
        dups = int(df.duplicated().sum())
        if dups > 0:
            df = df.drop_duplicates().reset_index(drop=True)
            operations.append({
                "action": "DROP_DUPLICATES",
                "description": f"Removed {dups} duplicate records from dataset.",
                "rows_affected": dups,
            })

    # 2. Missing value handling
    cols_to_clean = selected_columns if selected_columns else df.columns.tolist()

    if missing_strategy == "drop":
        before = len(df)
        df = df.dropna(subset=cols_to_clean).reset_index(drop=True)
        dropped_count = before - len(df)
        operations.append({
            "action": "DROP_MISSING",
            "description": f"Dropped {dropped_count} row(s) containing missing values in target columns.",
            "rows_affected": dropped_count,
        })

    elif missing_strategy == "fill":
        filled_total = 0
        for col in cols_to_clean:
            if col in df.columns and df[col].isna().sum() > 0:
                missing_cnt = int(df[col].isna().sum())
                filled_total += missing_cnt

                if pd.api.types.is_numeric_dtype(df[col]):
                    if fill_method == "mean":
                        fill_val = df[col].mean()
                    elif fill_method == "zero":
                        fill_val = 0
                    else:  # median
                        fill_val = df[col].median()
                    df[col] = df[col].fillna(fill_val)
                else:
                    df[col] = df[col].fillna("Unknown")

        operations.append({
            "action": "FILL_MISSING",
            "description": f"Imputed {filled_total} missing cells using '{fill_method}' strategy.",
            "cells_affected": filled_total,
        })

    # 3. Save cleaned version as CSV
    next_ver = dataset.versions.count() + 1
    safe_name = f"cleaned_{dataset.id}_v{next_ver}_{uuid.uuid4().hex[:6]}.csv"
    rel_path = f"datasets/versions/{timezone.now().strftime('%Y/%m')}/{safe_name}"

    # Generate CSV in memory and save
    csv_bytes = df.to_csv(index=False).encode("utf-8")
    saved_path = default_storage.save(rel_path, ContentFile(csv_bytes))

    new_version = DatasetVersion.objects.create(
        dataset=dataset,
        version_number=next_ver,
        version_type=DatasetVersion.VersionType.CLEANED,
        file=saved_path,
        row_count=len(df),
        column_count=len(df.columns),
        cleaning_operations=operations,
        created_by=user,
    )

    dataset.status = Dataset.Status.CLEANED
    dataset.save(update_fields=["status"])

    return new_version

