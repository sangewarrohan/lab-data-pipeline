"""Unit tests for validation rules."""

import pytest
from lab_pipeline.validate import (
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
    validate_row,
    VALIDATION_RULES,
)


class TestValidateRequiredFields:
    def test_all_fields_present(self):
        row = {
            "sample_id": "SMP-123456-0001",
            "animal_id": "ANM-12345-001",
            "animal_type": "dog",
            "breed": "Labrador",
            "test_type": "CBC",
            "result_value": 10000,
            "unit": "cells/µL",
            "collected_date": "2024-01-15",
            "clinic": "Central Veterinary Clinic",
        }
        is_valid, error = validate_required_fields(row)
        assert is_valid is True
        assert error is None

    def test_missing_sample_id(self):
        row = {"animal_id": "ANM-12345-001", "test_type": "CBC"}
        is_valid, error = validate_required_fields(row)
        assert is_valid is False
        assert "sample_id" in error

    def test_missing_multiple_fields(self):
        row = {"test_type": "CBC"}
        is_valid, error = validate_required_fields(row)
        assert is_valid is False
        assert "sample_id" in error
        assert "animal_id" in error


class TestValidateSampleIdFormat:
    def test_valid_format(self):
        row = {"sample_id": "SMP-123456-0001"}
        is_valid, error = validate_sample_id_format(row)
        assert is_valid is True

    def test_invalid_prefix(self):
        row = {"sample_id": "SAMPLE-123456-0001"}
        is_valid, error = validate_sample_id_format(row)
        assert is_valid is False

    def test_invalid_parts(self):
        row = {"sample_id": "SMP-abc-xyz"}
        is_valid, error = validate_sample_id_format(row)
        assert is_valid is False


class TestValidateAnimalIdFormat:
    def test_valid_format(self):
        row = {"animal_id": "ANM-12345-001"}
        is_valid, error = validate_animal_id_format(row)
        assert is_valid is True

    def test_invalid_prefix(self):
        row = {"animal_id": "ANIMAL-12345-001"}
        is_valid, error = validate_animal_id_format(row)
        assert is_valid is False


class TestValidateAnimalType:
    def test_valid_dog(self):
        row = {"animal_type": "dog"}
        is_valid, error = validate_animal_type(row)
        assert is_valid is True

    def test_valid_cat(self):
        row = {"animal_type": "cat"}
        is_valid, error = validate_animal_type(row)
        assert is_valid is True

    def test_invalid_type(self):
        row = {"animal_type": "dragon"}
        is_valid, error = validate_animal_type(row)
        assert is_valid is False
        assert "dragon" in error


class TestValidateTestType:
    def test_valid_cbc(self):
        row = {"test_type": "CBC"}
        is_valid, error = validate_test_type(row)
        assert is_valid is True

    def test_valid_glu(self):
        row = {"test_type": "GLU"}
        is_valid, error = validate_test_type(row)
        assert is_valid is True

    def test_invalid_type(self):
        row = {"test_type": "UNKNOWN_XYZ"}
        is_valid, error = validate_test_type(row)
        assert is_valid is False
        assert "UNKNOWN_XYZ" in error


class TestValidateUnitMatchesTestType:
    def test_cbc_correct_unit(self):
        row = {"test_type": "CBC", "unit": "cells/µL"}
        is_valid, error = validate_unit_matches_test_type(row)
        assert is_valid is True

    def test_cbc_wrong_unit(self):
        row = {"test_type": "CBC", "unit": "mg/dL"}
        is_valid, error = validate_unit_matches_test_type(row)
        assert is_valid is False
        assert "cells/µL" in error
        assert "mg/dL" in error


class TestValidateResultValueRange:
    def test_cbc_in_range(self):
        row = {"test_type": "CBC", "result_value": 10000}
        is_valid, error = validate_result_value_range(row)
        assert is_valid is True

    def test_cbc_below_range(self):
        row = {"test_type": "CBC", "result_value": 1000}
        is_valid, error = validate_result_value_range(row)
        assert is_valid is False
        assert "out of range" in error

    def test_cbc_above_range(self):
        row = {"test_type": "CBC", "result_value": 50000}
        is_valid, error = validate_result_value_range(row)
        assert is_valid is False
        assert "out of range" in error

    def test_negative_value(self):
        row = {"test_type": "CBC", "result_value": -100}
        is_valid, error = validate_result_value_range(row)
        assert is_valid is False
        assert "negative" in error

    def test_non_numeric(self):
        row = {"test_type": "CBC", "result_value": "not-a-number"}
        is_valid, error = validate_result_value_range(row)
        assert is_valid is False
        assert "numeric" in error


class TestValidateCollectedDate:
    def test_valid_date(self):
        row = {"collected_date": "2024-01-15"}
        is_valid, error = validate_collected_date(row)
        assert is_valid is True

    def test_invalid_format(self):
        row = {"collected_date": "not-a-date"}
        is_valid, error = validate_collected_date(row)
        assert is_valid is False

    def test_future_date(self):
        from datetime import date, timedelta
        future = (date.today() + timedelta(days=1)).isoformat()
        row = {"collected_date": future}
        is_valid, error = validate_collected_date(row)
        assert is_valid is False
        assert "future" in error


class TestValidateClinic:
    def test_valid_clinic(self):
        row = {"clinic": "Central Veterinary Clinic"}
        is_valid, error = validate_clinic(row)
        assert is_valid is True

    def test_invalid_clinic(self):
        row = {"clinic": "Unknown Clinic XYZ"}
        is_valid, error = validate_clinic(row)
        assert is_valid is False


class TestValidateBreed:
    def test_valid_breed(self):
        row = {"breed": "Labrador"}
        is_valid, error = validate_breed(row)
        assert is_valid is True

    def test_empty_breed(self):
        row = {"breed": ""}
        is_valid, error = validate_breed(row)
        assert is_valid is False


class TestValidateRow:
    def test_fully_valid_row(self):
        row = {
            "sample_id": "SMP-123456-0001",
            "animal_id": "ANM-12345-001",
            "animal_type": "dog",
            "breed": "Labrador",
            "test_type": "CBC",
            "result_value": 10000,
            "unit": "cells/µL",
            "collected_date": "2024-01-15",
            "clinic": "Central Veterinary Clinic",
        }
        is_valid, errors = validate_row(row)
        assert is_valid is True
        assert errors == []

    def test_multiple_errors(self):
        row = {
            "sample_id": "BAD-ID",
            "animal_type": "dragon",
            "test_type": "UNKNOWN",
            "result_value": -5,
        }
        is_valid, errors = validate_row(row)
        assert is_valid is False
        assert len(errors) >= 3


class TestValidationRulesList:
    def test_all_rules_are_callable(self):
        for rule in VALIDATION_RULES:
            assert callable(rule)

    def test_rule_count(self):
        # We expect at least 10 rules
        assert len(VALIDATION_RULES) >= 10