"""Integration tests for SQL reports (require running PostgreSQL with data)."""

import os
import pytest
import pandas as pd
from sqlalchemy import create_engine, text

from lab_pipeline.reports.queries import run_all_reports, run_single_report, get_engine
from lab_pipeline.generate import generate_dataset
from lab_pipeline.load import load_data


# Skip these tests if no database is available
@pytest.fixture(scope="session")
def db_engine():
    """Create database engine for testing."""
    database_url = os.environ.get("DATABASE_URL", "postgresql://lab_user:lab_pass@localhost:5432/lab_data")
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        yield engine
    except Exception as e:
        pytest.skip(f"Database not available: {e}")


@pytest.fixture(scope="function")
def populated_db(db_engine, tmp_path):
    """Load test data into database."""
    # Generate and load test data
    csv_path = tmp_path / "test_reports_data.csv"
    generate_dataset(num_rows=500, bad_ratio=0.05, seed=999, output_path=csv_path)
    load_data(csv_path)
    yield db_engine
    # Cleanup
    with db_engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE validation_reports, lab_results CASCADE"))


class TestRunAllReports:
    def test_all_reports_run_without_error(self, populated_db):
        reports = run_all_reports()
        assert len(reports) == 4
        expected_reports = {
            "test_type_summary",
            "animal_type_summary",
            "window_function_report",
            "data_quality_report",
        }
        assert set(reports.keys()) == expected_reports

        for name, df in reports.items():
            assert isinstance(df, pd.DataFrame)
            assert len(df) > 0

    def test_test_type_summary_structure(self, populated_db):
        df = run_single_report("test_type_summary")
        assert len(df) > 0
        expected_columns = {"test_type", "unit", "sample_count", "avg_result", "min_result", "max_result", "stddev_result"}
        assert set(df.columns) == expected_columns
        # Check all test types present
        assert df["test_type"].nunique() >= 10

    def test_animal_type_summary_structure(self, populated_db):
        df = run_single_report("animal_type_summary")
        assert len(df) > 0
        expected_columns = {"animal_type", "clinic", "unique_animals", "total_tests", "animal_type_test_count", "avg_result_value"}
        assert set(df.columns) == expected_columns

    def test_window_function_report_structure(self, populated_db):
        df = run_single_report("window_function_report")
        assert len(df) > 0
        expected_columns = {
            "animal_id", "animal_type", "test_type", "test_sequence",
            "collected_date", "result_value", "unit", "prev_result_value",
            "prev_collected_date", "change_from_previous", "clinic"
        }
        assert set(df.columns) == expected_columns
        # Check sequence numbers start at 1
        assert df["test_sequence"].min() == 1
        # Check sequence limited to 5
        assert df["test_sequence"].max() <= 5

    def test_data_quality_report_structure(self, populated_db):
        df = run_single_report("data_quality_report")
        assert len(df) > 0
        expected_columns = {
            "test_type", "total_samples", "non_null_results",
            "overall_min", "overall_max", "overall_avg", "overall_stddev",
            "p25", "p50", "p75", "iqr", "lower_fence", "upper_fence"
        }
        assert set(df.columns) == expected_columns
        # Check IQR = p75 - p25
        for _, row in df.iterrows():
            expected_iqr = round(row["p75"] - row["p25"], 2)
            assert abs(row["iqr"] - expected_iqr) < 0.01


class TestReportContent:
    def test_test_type_summary_aggregations_correct(self, populated_db):
        df = run_single_report("test_type_summary")
        # Total samples should match loaded data
        total_in_db = pd.read_sql("SELECT COUNT(*) FROM lab_results", populated_db).iloc[0, 0]
        total_in_report = df["sample_count"].sum()
        assert total_in_report == total_in_db

    def test_window_function_prev_values(self, populated_db):
        df = run_single_report("window_function_report")
        # For test_sequence > 1, prev_result_value should not be null
        seq_gt_1 = df[df["test_sequence"] > 1]
        if len(seq_gt_1) > 0:
            # At least some should have previous values
            assert seq_gt_1["prev_result_value"].notna().sum() > 0

    def test_data_quality_percentiles_ordered(self, populated_db):
        df = run_single_report("data_quality_report")
        for _, row in df.iterrows():
            assert row["p25"] <= row["p50"] <= row["p75"]
            assert row["lower_fence"] <= row["p25"]
            assert row["upper_fence"] >= row["p75"]


class TestReportErrorHandling:
    def test_invalid_report_name(self):
        with pytest.raises(ValueError, match="Report not found"):
            run_single_report("nonexistent_report")