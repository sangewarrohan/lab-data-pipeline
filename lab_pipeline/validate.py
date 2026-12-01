"""Validation rules for lab data records.

Each rule is a small, pure, typed function that returns (is_valid, error_message).
Rules can be composed to validate a full row.
"""

from datetime import date, datetime
from typing import Any


# Domain constants (mirroring generate.py)
VALID_TEST_TYPES = {
    "CBC": ("cells/µL", 3000, 20000),
    "WBC": ("cells/µL", 3000, 15000),
    "RBC": ("million/µL", 3.5, 6.5),
    "HGB": ("g/dL", 10.0, 18.0),
    "HCT": ("%", 30.0, 55.0),
    "PLT": ("cells/µL", 100000, 450000),
    "GLU": ("mg/dL", 50, 300),
    "CREA": ("mg/dL", 0.5, 2.0),
    "BUN": ("mg/dL", 5, 50),
    "ALT": ("U/L", 10, 80),
    "AST": ("U/L", 10, 60),
    "ALP": ("U/L", 30, 150),
    "TBIL": ("mg/dL", 0.1, 1.5),
    "CHOL": ("mg/dL", 100, 300),
    "TRIG": ("mg/dL", 30, 500),
    "HDL": ("mg/dL", 20, 100),
    "LDL": ("mg/dL", 30, 200),
    "TSH": ("mIU/L", 0.3, 5.0),
    "FT4": ("ng/dL", 0.7, 2.0),
    "VITD": ("ng/mL", 5, 80),
}

VALID_ANIMAL_TYPES = {"dog", "cat", "rabbit", "guinea_pig", "hamster", "ferret"}
VALID_CLINICS = {
    "Central Veterinary Clinic",
    "Northside Animal Hospital",
    "West Valley Pet Care",
    "Eastside Veterinary Group",
    "South County Animal Clinic",
    "Metro Pet Hospital",
    "Riverside Veterinary Center",
    "Hilltop Animal Clinic",
    "Lakeside Pet Hospital",
    "Downtown Vet Clinic",
}

REQUIRED_FIELDS = [
    "sample_id", "animal_id", "animal_type", "breed",
    "test_type", "result_value", "unit", "collected_date", "clinic"
]


def validate_required_fields(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check that all required fields are present and non-empty."""
    missing = [field for field in REQUIRED_FIELDS if field not in row or row[field] in (None, "")]
    if missing:
        return False, f"Missing required fields: {', '.join(missing)}"
    return True, None


def _get_str(row: dict[str, Any], key: str) -> str:
    """Safely get string value from row, handling NaN/None."""
    val = row.get(key)
    if val is None or (isinstance(val, float) and val != val):  # NaN check
        return ""
    return str(val)


def validate_sample_id_format(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check sample_id format: SMP-XXXXXX-XXXX"""
    sample_id = _get_str(row, "sample_id")
    if not sample_id.startswith("SMP-"):
        return False, f"Invalid sample_id format: {sample_id}"
    parts = sample_id.split("-")
    if len(parts) != 3:
        return False, f"Invalid sample_id format: {sample_id}"
    if not parts[1].isdigit() or not parts[2].isdigit():
        return False, f"Invalid sample_id format: {sample_id}"
    return True, None


def validate_animal_id_format(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check animal_id format: ANM-XXXXX-XXX"""
    animal_id = _get_str(row, "animal_id")
    if not animal_id.startswith("ANM-"):
        return False, f"Invalid animal_id format: {animal_id}"
    parts = animal_id.split("-")
    if len(parts) != 3:
        return False, f"Invalid animal_id format: {animal_id}"
    if not parts[1].isdigit() or not parts[2].isdigit():
        return False, f"Invalid animal_id format: {animal_id}"
    return True, None


def validate_animal_type(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check animal_type is in valid set."""
    animal_type = row.get("animal_type", "")
    if animal_type not in VALID_ANIMAL_TYPES:
        return False, f"Unknown animal_type: {animal_type}. Valid: {', '.join(sorted(VALID_ANIMAL_TYPES))}"
    return True, None


def validate_test_type(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check test_type is known."""
    test_type = row.get("test_type", "")
    if test_type not in VALID_TEST_TYPES:
        return False, f"Unknown test_type: {test_type}. Valid: {', '.join(sorted(VALID_TEST_TYPES.keys()))}"
    return True, None


def validate_unit_matches_test_type(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check unit matches the expected unit for the test_type."""
    test_type = row.get("test_type", "")
    unit = row.get("unit", "")

    if test_type not in VALID_TEST_TYPES:
        return True, None  # Let validate_test_type catch this

    expected_unit, _, _ = VALID_TEST_TYPES[test_type]
    if unit != expected_unit:
        return False, f"Unit mismatch for {test_type}: expected '{expected_unit}', got '{unit}'"
    return True, None


def validate_result_value_range(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check result_value is within valid range for the test_type."""
    test_type = row.get("test_type", "")
    result_value = row.get("result_value")

    if test_type not in VALID_TEST_TYPES:
        return True, None  # Let validate_test_type catch this

    if result_value is None or (isinstance(result_value, float) and result_value != result_value):  # NaN check
        return False, "result_value is missing"

    try:
        val = float(result_value)
    except (TypeError, ValueError):
        return False, f"result_value must be numeric, got: {result_value}"

    if val < 0:
        return False, f"result_value cannot be negative: {val}"

    _, min_val, max_val = VALID_TEST_TYPES[test_type]
    if val < min_val or val > max_val:
        return False, f"result_value {val} out of range for {test_type} [{min_val}, {max_val}]"

    return True, None


def validate_collected_date(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check collected_date is valid ISO format and not in future."""
    date_str = row.get("collected_date", "")
    try:
        parsed_date = datetime.fromisoformat(date_str).date()
    except (ValueError, TypeError):
        return False, f"Invalid date format (expected YYYY-MM-DD): {date_str}"

    if parsed_date > date.today():
        return False, f"collected_date is in the future: {parsed_date}"

    # Optional: reject dates too far in past (e.g., > 10 years)
    if parsed_date < date.today().replace(year=date.today().year - 10):
        return False, f"collected_date too far in past: {parsed_date}"

    return True, None


def validate_clinic(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check clinic is in known list."""
    clinic = row.get("clinic", "")
    if clinic not in VALID_CLINICS:
        return False, f"Unknown clinic: {clinic}"
    return True, None


def validate_breed(row: dict[str, Any]) -> tuple[bool, str | None]:
    """Check breed is non-empty string."""
    breed = row.get("breed", "")
    if not breed or not isinstance(breed, str) or not breed.strip():
        return False, "breed is required and must be non-empty"
    return True, None


# All validation rules in order
VALIDATION_RULES = [
    validate_required_fields,
    validate_sample_id_format,
    validate_animal_id_format,
    validate_animal_type,
    validate_test_type,
    validate_unit_matches_test_type,
    validate_result_value_range,
    validate_collected_date,
    validate_clinic,
    validate_breed,
]


def validate_row(row: dict[str, Any]) -> tuple[bool, list[str]]:
    """Run all validation rules on a single row.

    Returns:
        (is_valid, list_of_error_messages)
    """
    errors = []
    for rule in VALIDATION_RULES:
        is_valid, error = rule(row)
        if not is_valid:
            errors.append(error)
    return len(errors) == 0, errors


def validate_dataframe(df: "pandas.DataFrame") -> tuple["pandas.DataFrame", "pandas.DataFrame"]:
    """Validate all rows in a DataFrame.

    Returns:
        (clean_df, bad_df) where bad_df has an 'errors' column with list of error messages
    """
    import pandas as pd

    clean_rows = []
    bad_rows = []

    for idx, row in df.iterrows():
        row_dict = row.to_dict()
        is_valid, errors = validate_row(row_dict)

        if is_valid:
            clean_rows.append(row_dict)
        else:
            row_dict["errors"] = "; ".join(errors)
            row_dict["row_index"] = idx
            bad_rows.append(row_dict)

    clean_df = pd.DataFrame(clean_rows) if clean_rows else pd.DataFrame(columns=df.columns.tolist())
    bad_df = pd.DataFrame(bad_rows) if bad_rows else pd.DataFrame(columns=df.columns.tolist() + ["errors", "row_index"])

    return clean_df, bad_df