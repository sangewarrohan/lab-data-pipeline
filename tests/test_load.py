"""Integration tests for database loading (require running PostgreSQL)."""

import os
import pytest
import pandas as pd
from sqlalchemy import create_engine, text

from lab_pipeline.load import get_engine, ensure_schema, load_clean_data, load_validation_report, load_data
from lab_pipeline.validate import validate_dataframe
from lab_pipeline.generate import generate_dataset


# Skip these tests if no database is available
@pytest.fixture(scope="session")
def db_engine():
    """Create database engine for testing."""
    database_url = os.environ.get("DATABASE_URL", "postgresql://lab_user:lab_pass@localhost:5432/lab_data")
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        # Test connection
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        yield engine
    except Exception as e:
        pytest.skip(f"Database not available: {e}")


@pytest.fixture(scope="function")
def clean_db(db_engine):
    """Ensure clean database state for each test."""
    with db_engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE validation_reports, lab_results CASCADE"))
    yield db_engine
    with db_engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE validation_reports, lab_results CASCADE"))


@pytest.fixture
def sample_clean_df():
    """Create a sample clean DataFrame."""
    return pd.DataFrame([
        {
            "sample_id": "SMP-TEST-0001",
            "animal_id": "ANM-TEST-001",
            "animal_type": "dog",
            "breed": "Labrador",
            "test_type": "CBC",
            "result_value": 10000.0,
            "unit": "cells/µL",
            "collected_date": "2024-01-15",
            "clinic": "Central Veterinary Clinic",
        },
        {
            "sample_id": "SMP-TEST-0002",
            "animal_id": "ANM-TEST-002",
            "animal_type": "cat",
            "breed": "Siamese",
            "test_type": "GLU",
            "result_value": 120.0,
            "unit": "mg/dL",
            "collected_date": "2024-01-16",
            "clinic": "Northside Animal Hospital",
        },
    ])


@pytest.fixture
def sample_bad_df():
    """Create a sample bad DataFrame."""
    return pd.DataFrame([
        {
            "sample_id": "SMP-BAD-0001",
            "animal_id": "ANM-BAD-001",
            "animal_type": "dragon",
            "breed": "Unknown",
            "test_type": "INVALID",
            "result_value": -100.0,
            "unit": "bad",
            "collected_date": "not-a-date",
            "clinic": "Unknown Clinic",
            "errors": "Multiple validation errors",
            "row_index": 0,
        }
    ])


class TestSchema:
    def test_ensure_schema_creates_tables(self, db_engine):
        ensure_schema(db_engine)
        with db_engine.connect() as conn:
            # Check tables exist
            result = conn.execute(text("""
                SELECT table_name FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name IN ('lab_results', 'validation_reports')
            """))
            tables = [row[0] for row in result]
            assert "lab_results" in tables
            assert "validation_reports" in tables

            # Check view exists
            result = conn.execute(text("""
                SELECT table_name FROM information_schema.views
                WHERE table_schema = 'public' AND table_name = 'data_quality_summary'
            """))
            views = [row[0] for row in result]
            assert "data_quality_summary" in views


class TestLoadCleanData:
    def test_load_clean_data_inserts_rows(self, db_engine, clean_db, sample_clean_df):
        inserted = load_clean_data(db_engine, sample_clean_df)
        assert inserted == 2

        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM lab_results"))
            count = result.scalar()
            assert count == 2

    def test_load_clean_data_idempotent(self, db_engine, clean_db, sample_clean_df):
        # Load once
        load_clean_data(db_engine, sample_clean_df)
        # Load again
        inserted = load_clean_data(db_engine, sample_clean_df)
        # Should insert 0 new rows
        assert inserted == 0

        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM lab_results"))
            count = result.scalar()
            assert count == 2

    def test_load_empty_dataframe(self, db_engine, clean_db):
        empty_df = pd.DataFrame(columns=[
            "sample_id", "animal_id", "animal_type", "breed",
            "test_type", "result_value", "unit", "collected_date", "clinic"
        ])
        inserted = load_clean_data(db_engine, empty_df)
        assert inserted == 0


class TestLoadValidationReport:
    def test_load_validation_report(self, db_engine, clean_db, sample_bad_df):
        inserted = load_validation_report(db_engine, sample_bad_df)
        assert inserted == 1

        with db_engine.connect() as conn:
            result = conn.execute(text("SELECT COUNT(*) FROM validation_reports"))
            count = result.scalar()
            assert count == 1

            # Check error message was stored
            result = conn.execute(text("SELECT errors FROM validation_reports"))
            errors = result.scalar()
            assert "Multiple validation errors" in errors


class TestLoadDataIntegration:
    def test_load_data_from_csv(self, db_engine, clean_db, tmp_path):
        # Generate test CSV
        csv_path = tmp_path / "test_data.csv"
        generate_dataset(num_rows=100, bad_ratio=0.1, seed=123, output_path=csv_path)

        # Load
        result = load_data(csv_path)

        assert result["total"] == 100
        assert result["clean"] + result["bad"] == 100
        assert result["inserted"] == result["clean"]  # All clean rows inserted

        # Verify in database
        with db_engine.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM lab_results")).scalar()
            assert count == result["clean"]

            bad_count = conn.execute(text("SELECT COUNT(*) FROM validation_reports")).scalar()
            assert bad_count == result["bad"]

    def test_load_data_twice_is_idempotent(self, db_engine, clean_db, tmp_path):
        csv_path = tmp_path / "test_data.csv"
        generate_dataset(num_rows=50, bad_ratio=0.1, seed=456, output_path=csv_path)

        # First load
        result1 = load_data(csv_path)
        # Second load
        result2 = load_data(csv_path)

        assert result1["inserted"] == result1["clean"]
        assert result2["inserted"] == 0  # No new inserts

        with db_engine.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM lab_results")).scalar()
            assert count == result1["clean"]


class TestValidateDataFrameIntegration:
    def test_validate_then_load(self, db_engine, clean_db, tmp_path):
        csv_path = tmp_path / "test_data.csv"
        generate_dataset(num_rows=200, bad_ratio=0.05, seed=789, output_path=csv_path)

        df = pd.read_csv(csv_path)
        clean_df, bad_df = validate_dataframe(df)

        inserted_clean = load_clean_data(db_engine, clean_df)
        inserted_bad = load_validation_report(db_engine, bad_df)

        assert inserted_clean == len(clean_df)
        assert inserted_bad == len(bad_df)

        with db_engine.connect() as conn:
            clean_count = conn.execute(text("SELECT COUNT(*) FROM lab_results")).scalar()
            bad_count = conn.execute(text("SELECT COUNT(*) FROM validation_reports")).scalar()
            assert clean_count == len(clean_df)
            assert bad_count == len(bad_df)