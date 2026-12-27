"""
ScholarSaathi-AI
Scholarship Data Quality Validator

Checks scholarship JSON records for:
- Duplicate IDs
- Missing names
- Missing categories
- Invalid income and marks values
- Missing or invalid source information
- Unverified scholarship records

This script reports problems. It does not modify the data.
"""

import json
from pathlib import Path
from urllib.parse import urlparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = PROJECT_ROOT / "data" / "scholarships.json"


def get_value(record, possible_keys):
    """Return the first available non-empty field."""
    for key in possible_keys:
        value = record.get(key)

        if value is not None and value != "":
            return value

    return None


def is_valid_url(value):
    """Check whether a value looks like an HTTP or HTTPS URL."""
    if not isinstance(value, str):
        return False

    parsed = urlparse(value)

    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
    )


def validate_scholarships():
    print("\nSCHOLARSAATHI AI")
    print("SCHOLARSHIP DATA VALIDATION")
    print("=" * 45)

    if not DATA_FILE.exists():
        print("ERROR: Scholarship JSON file not found.")
        print(DATA_FILE)
        return

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

    except json.JSONDecodeError as error:
        print("ERROR: Invalid JSON format.")
        print(error)
        return

    except OSError as error:
        print("ERROR: Could not read the data file.")
        print(error)
        return

    # Support either a list or a dictionary containing a list.
    if isinstance(data, dict):
        records = data.get("scholarships", [])

    elif isinstance(data, list):
        records = data

    else:
        print("ERROR: Unexpected JSON structure.")
        return

    if not isinstance(records, list):
        print("ERROR: Scholarship records must be a list.")
        return

    errors = []
    warnings = []
    seen_ids = set()

    print(f"\nTotal records: {len(records)}")

    for index, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            errors.append(
                f"Record {index}: Record must be an object."
            )
            continue

        prefix = f"Record {index}"

        # Check ID
        scholarship_id = get_value(
            record, ["id", "scholarship_id"]
        )

        if scholarship_id is None:
            errors.append(f"{prefix}: Missing scholarship ID.")

        elif scholarship_id in seen_ids:
            errors.append(
                f"{prefix}: Duplicate ID '{scholarship_id}'."
            )

        else:
            seen_ids.add(scholarship_id)

        # Check scholarship name
        name = get_value(
            record,
            ["name", "title", "scholarship_name"]
        )

        if name is None:
            errors.append(f"{prefix}: Missing scholarship name.")

        # Check category
        category = get_value(
            record,
            ["category", "eligible_category"]
        )

        if category is None:
            warnings.append(
                f"{prefix}: Category information is missing."
            )

        # Check income limit
        income = get_value(
            record,
            ["max_income", "income_limit", "annual_income_limit"]
        )

        if income is not None:
            try:
                if float(income) < 0:
                    errors.append(
                        f"{prefix}: Income limit cannot be negative."
                    )
            except (ValueError, TypeError):
                errors.append(
                    f"{prefix}: Invalid income limit."
                )

        # Check marks criteria
        marks = get_value(
            record,
            ["min_marks", "marks_percentage", "minimum_marks"]
        )

        if marks is not None:
            try:
                marks_value = float(marks)

                if not 0 <= marks_value <= 100:
                    errors.append(
                        f"{prefix}: Marks must be between 0 and 100."
                    )

            except (ValueError, TypeError):
                errors.append(
                    f"{prefix}: Invalid marks criteria."
                )

        # Check official source
        source = get_value(
            record,
            ["official_source", "source_url", "website"]
        )

        if source is None:
            warnings.append(
                f"{prefix}: Official source is missing."
            )

        elif not is_valid_url(source):
            warnings.append(
                f"{prefix}: Source is not a valid HTTP/HTTPS URL."
            )

        # Check verification status
        status = get_value(
            record,
            ["source_status", "verification_status"]
        )

        if status is None:
            warnings.append(
                f"{prefix}: Source verification status is missing."
            )

        elif str(status).lower() not in (
            "verified",
            "official",
            "confirmed"
        ):
            warnings.append(
                f"{prefix}: Source needs manual confirmation."
            )

    print("\nVALIDATION RESULTS")
    print("-" * 45)

    print(f"Errors: {len(errors)}")
    print(f"Warnings: {len(warnings)}")

    if errors:
        print("\nERROR DETAILS:")

        for error in errors:
            print("[ERROR]", error)

    if warnings:
        print("\nWARNINGS:")

        for warning in warnings:
            print("[WARNING]", warning)

    print("\nFINAL RESULT")
    print("-" * 45)

    if errors:
        print("FAILED: Please review the errors.")

    elif warnings:
        print("PASSED WITH WARNINGS: Manual review required.")

    else:
        print("PASSED: No validation issues detected.")

    print("\nOriginal scholarship data was not modified.")


if __name__ == "__main__":
    validate_scholarships()