
import re
import pandas as pd


EMAIL_PATTERN = r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"

PHONE_PATTERN = r"(?<!\w)(?:\+?\d{1,3}[-.\s]?)?(?:\d[-.\s]?){10}(?!\w)"


def mask_email(email: str) -> str:
    """Mask an email while preserving its domain."""
    if not isinstance(email, str) or "@" not in email:
        return email

    username, domain = email.split("@", 1)

    if not username:
        return email

    return username[0] + "***@" + domain


def mask_phone(phone: str) -> str:
    """Keep only the last four digits of a phone number."""
    if not isinstance(phone, str):
        return phone

    digits = re.sub(r"\D", "", phone)

    if len(digits) < 7:
        return phone

    return "***" + digits[-4:]


def analyze_privacy(df: pd.DataFrame) -> dict:
    """Detect and mask potential email and phone data."""

    masked_df = df.copy()

    email_columns = []
    phone_columns = []

    detected_emails = 0
    detected_phones = 0

    for column in masked_df.columns:
        column_name = str(column).lower()

        if "email" in column_name:
            email_columns.append(column)

            detected_emails += (
                masked_df[column]
                .astype(str)
                .str.contains(EMAIL_PATTERN, na=False)
                .sum()
            )

            masked_df[column] = masked_df[column].apply(
                lambda value: mask_email(value)
                if isinstance(value, str)
                and re.fullmatch(EMAIL_PATTERN, value.strip())
                else value
            )

        elif any(word in column_name for word in ["phone", "mobile", "contact_number"]):
            phone_columns.append(column)

            detected_phones += (
                masked_df[column]
                .astype(str)
                .str.contains(PHONE_PATTERN, na=False)
                .sum()
            )

            masked_df[column] = masked_df[column].apply(
                lambda value: mask_phone(value)
                if isinstance(value, str)
                and re.fullmatch(PHONE_PATTERN, value.strip())
                else value
            )

    return {
        "total_records": len(masked_df),
        "email_columns_detected": email_columns,
        "phone_columns_detected": phone_columns,
        "potential_emails_detected": int(detected_emails),
        "potential_phones_detected": int(detected_phones),
        "masked_data": masked_df.fillna("").to_dict(orient="records")
    }
