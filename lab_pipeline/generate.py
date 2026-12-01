"""Synthetic data generator for lab records.

Generates realistic lab/clinic data with ~5% deliberately bad rows
for validation testing.
"""

import csv
import random
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

from faker import Faker

from lab_pipeline.config import settings


# Domain constants
TEST_TYPES = [
    ("CBC", "cells/µL", 3000, 20000),
    ("WBC", "cells/µL", 3000, 15000),
    ("RBC", "million/µL", 3.5, 6.5),
    ("HGB", "g/dL", 10.0, 18.0),
    ("HCT", "%", 30.0, 55.0),
    ("PLT", "cells/µL", 100000, 450000),
    ("GLU", "mg/dL", 50, 300),
    ("CREA", "mg/dL", 0.5, 2.0),
    ("BUN", "mg/dL", 5, 50),
    ("ALT", "U/L", 10, 80),
    ("AST", "U/L", 10, 60),
    ("ALP", "U/L", 30, 150),
    ("TBIL", "mg/dL", 0.1, 1.5),
    ("CHOL", "mg/dL", 100, 300),
    ("TRIG", "mg/dL", 30, 500),
    ("HDL", "mg/dL", 20, 100),
    ("LDL", "mg/dL", 30, 200),
    ("TSH", "mIU/L", 0.3, 5.0),
    ("FT4", "ng/dL", 0.7, 2.0),
    ("VITD", "ng/mL", 5, 80),
]

CLINICS = [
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
]

ANIMAL_TYPES = ["dog", "cat", "rabbit", "guinea_pig", "hamster", "ferret"]
ANIMAL_BREEDS = {
    "dog": ["Labrador", "German Shepherd", "Golden Retriever", "Bulldog", "Beagle", "Poodle", "Mixed"],
    "cat": ["Domestic Shorthair", "Siamese", "Persian", "Maine Coon", "Ragdoll", "Mixed"],
    "rabbit": ["Holland Lop", "Mini Rex", "Netherland Dwarf", "Mixed"],
    "guinea_pig": ["American", "Abyssinian", "Peruvian", "Mixed"],
    "hamster": ["Syrian", "Dwarf", "Roborovski", "Mixed"],
    "ferret": ["Standard", "Angora", "Mixed"],
}


def generate_animal_id(fake: Faker, idx: int) -> str:
    """Generate a realistic animal ID."""
    return f"ANM-{fake.random_int(10000, 99999)}-{idx:03d}"


def generate_sample_id(fake: Faker, idx: int) -> str:
    """Generate a unique sample ID."""
    return f"SMP-{fake.random_int(100000, 999999)}-{idx:04d}"


def generate_good_row(fake: Faker, idx: int) -> dict:
    """Generate a single valid lab record."""
    test_type, unit, min_val, max_val = random.choice(TEST_TYPES)
    animal_type = random.choice(ANIMAL_TYPES)
    breed = random.choice(ANIMAL_BREEDS[animal_type])

    # Generate a realistic result value within range
    if unit in ("%", "mIU/L", "ng/dL", "ng/mL"):
        result_value = round(random.uniform(min_val, max_val), 1)
    elif unit in ("cells/µL", "million/µL"):
        result_value = round(random.uniform(min_val, max_val), 2)
    else:
        result_value = round(random.uniform(min_val, max_val), 1)

    # Date within last 2 years
    days_ago = random.randint(0, 730)
    collected_date = date.today() - timedelta(days=days_ago)

    return {
        "sample_id": generate_sample_id(fake, idx),
        "animal_id": generate_animal_id(fake, idx),
        "animal_type": animal_type,
        "breed": breed,
        "test_type": test_type,
        "result_value": result_value,
        "unit": unit,
        "collected_date": collected_date.isoformat(),
        "clinic": random.choice(CLINICS),
    }


def generate_bad_row(fake: Faker, idx: int, bad_type: Literal[
    "missing_required",
    "duplicate_sample_id",
    "out_of_range",
    "invalid_date",
    "unknown_test_type",
    "invalid_unit",
    "negative_value",
]) -> dict:
    """Generate a deliberately bad row of a specific type."""
    base = generate_good_row(fake, idx)

    if bad_type == "missing_required":
        # Remove a required field
        field_to_remove = random.choice(["sample_id", "animal_id", "test_type", "result_value", "unit", "collected_date", "clinic"])
        base.pop(field_to_remove)

    elif bad_type == "duplicate_sample_id":
        # Use a sample_id that will collide with a good row
        base["sample_id"] = "SMP-DUPLICATE-0001"

    elif bad_type == "out_of_range":
        # Value far outside valid range
        test_type, unit, min_val, max_val = random.choice(TEST_TYPES)
        base["test_type"] = test_type
        base["unit"] = unit
        # Make it 10x the max or negative
        base["result_value"] = round(max_val * 10 + random.uniform(0, 100), 1)

    elif bad_type == "invalid_date":
        base["collected_date"] = "not-a-date"

    elif bad_type == "unknown_test_type":
        base["test_type"] = "UNKNOWN_TEST_XYZ"
        base["unit"] = "units"

    elif bad_type == "invalid_unit":
        base["unit"] = "invalid_unit_xyz"

    elif bad_type == "negative_value":
        base["result_value"] = -999.0

    return base


def generate_dataset(
    num_rows: int | None = None,
    bad_ratio: float | None = None,
    seed: int | None = None,
    output_path: Path | None = None,
) -> Path:
    """Generate synthetic lab data CSV with configurable bad rows.

    Args:
        num_rows: Total rows to generate (default from settings)
        bad_ratio: Fraction of bad rows (default from settings, ~5%)
        seed: Random seed for reproducibility
        output_path: Where to write CSV (default: data.csv in cwd)

    Returns:
        Path to generated CSV file
    """
    num_rows = num_rows or settings.num_rows
    bad_ratio = bad_ratio or settings.bad_row_ratio
    seed = seed or settings.seed
    output_path = output_path or Path("data.csv")

    random.seed(seed)
    fake = Faker()
    fake.seed_instance(seed)

    bad_types = [
        "missing_required",
        "duplicate_sample_id",
        "out_of_range",
        "invalid_date",
        "unknown_test_type",
        "invalid_unit",
        "negative_value",
    ]

    num_bad = int(num_rows * bad_ratio)
    num_good = num_rows - num_bad

    rows = []

    # Generate good rows first
    for i in range(num_good):
        rows.append(generate_good_row(fake, i))

    # Generate bad rows
    for i in range(num_bad):
        bad_type = random.choice(bad_types)
        rows.append(generate_bad_row(fake, num_good + i, bad_type))

    # Shuffle so bad rows aren't all at the end
    random.shuffle(rows)

    # Write CSV
    fieldnames = [
        "sample_id", "animal_id", "animal_type", "breed",
        "test_type", "result_value", "unit", "collected_date", "clinic"
    ]

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow(row)

    print(f"Generated {num_rows} rows ({num_good} good, {num_bad} bad) to {output_path}")
    return output_path


if __name__ == "__main__":
    generate_dataset()