
import re
import pandas as pd


EMAIL_PATTERN = re.compile(
    r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
    r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)+$"
)


def analyze_data_quality(df: pd.DataFrame) -> dict:
    """
    Analyze a lead dataset for missing values,
    duplicate companies, invalid emails and completeness.
    """

    if df.empty:
        raise ValueError("Dataset contains no records.")

    # Work on a copy so the original DataFrame is unchanged.
    cleaned_df = df.copy()

    # Standardize column names.
    cleaned_df.columns = [
        str(column).strip().lower().replace(" ", "_")
        for column in cleaned_df.columns
    ]

    # Treat whitespace-only strings as missing values.
    for column in cleaned_df.select_dtypes(include=["object", "string"]).columns:
        cleaned_df[column] = cleaned_df[column].apply(
            lambda value: value.strip() if isinstance(value, str) else value
        )
        cleaned_df[column] = cleaned_df[column].replace("", pd.NA)

    total_records = len(cleaned_df)
    total_columns = len(cleaned_df.columns)
    total_cells = total_records * total_columns

    # 1. Missing values by column.
    missing_by_column = {}

    for column in cleaned_df.columns:
        missing_by_column[column] = int(
            cleaned_df[column].isna().sum()
        )

    total_missing = sum(missing_by_column.values())

    # 2. Duplicate company detection.
    company_column = next(
        (
            column
            for column in ["company", "company_name", "organization"]
            if column in cleaned_df.columns
        ),
        None
    )

    duplicate_records = 0

    if company_column:
        company_values = (
            cleaned_df[company_column]
            .astype("string")
            .str.strip()
            .str.casefold()
        )

        valid_companies = company_values.dropna()

        duplicate_records = int(
            valid_companies.duplicated(keep="first").sum()
        )

    # 3. Invalid email detection.
    email_column = next(
        (
            column
            for column in ["email", "email_address", "business_email"]
            if column in cleaned_df.columns
        ),
        None
    )

    invalid_emails = 0
    valid_email_records = 0

    if email_column:
        emails = cleaned_df[email_column].dropna().astype(str)

        valid_mask = emails.str.fullmatch(EMAIL_PATTERN)

        valid_email_records = int(valid_mask.sum())
        invalid_emails = int((~valid_mask).sum())

    # 4. Dataset completeness.
    completeness = (
        ((total_cells - total_missing) / total_cells) * 100
        if total_cells > 0
        else 0
    )

    # 5. Return structured analysis.
    return {
        "total_records": int(total_records),
        "total_columns": int(total_columns),
        "total_cells": int(total_cells),
        "missing_values": int(total_missing),
        "missing_by_column": missing_by_column,
        "duplicate_company_records": duplicate_records,
        "company_column_found": company_column is not None,
        "invalid_emails": invalid_emails,
        "valid_email_records": valid_email_records,
        "email_column_found": email_column is not None,
        "completeness_percentage": round(completeness, 2)
    }
