"""End-to-end integration test (requires running PostgreSQL)."""

import os
import pytest
from pathlib import Path
from sqlalchemy import create_engine, text

from lab_pipeline.pipeline import run_full_pipeline
from lab_pipeline.load import get_engine


@pytest.fixture(scope="session")
def db_available():
    """Check if database is available."""
    database_url = os.environ.get("DATABASE_URL", "postgresql://lab_user:lab_pass@localhost:5432/lab_data")
    try:
        engine = create_engine(database_url, pool_pre_ping=True)
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@pytest.fixture
def clean_db():
    """Clean database tables before test."""
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE lab_results, validation_reports RESTART IDENTITY CASCADE"))
    yield
    # Cleanup after test
    with engine.begin() as conn:
        conn.execute(text("TRUNCATE TABLE lab_results, validation_reports RESTART IDENTITY CASCADE"))


def test_full_pipeline_run(tmp_path, db_available, clean_db):
    """Test full pipeline orchestration from generation to report."""
    if not db_available:
        pytest.skip("Database not available for E2E test")

    output_dir = tmp_path / "output"
    report_path = output_dir / "report.html"

    # Run pipeline
    result = run_full_pipeline(
        num_rows=100,
        bad_ratio=0.1,
        seed=42,
        output_path=report_path
    )

    # Verify results dict
    assert "csv_path" in result
    assert "report_path" in result
    assert "load_result" in result
    assert "reports" in result
    assert "charts" in result

    # Verify file creation
    assert Path(result["report_path"]).exists()
    assert Path(result["csv_path"]).exists()

    # Verify load counts
    load_res = result["load_result"]
    assert load_res["total"] == 100
    assert load_res["inserted"] > 0

    # Verify report components
    assert len(result["reports"]) == 4
    assert len(result["charts"]) == 5

    # Check HTML content
    html_content = Path(result["report_path"]).read_text(encoding="utf-8")
    assert "Lab Data Pipeline Report" in html_content
    assert "Executive Summary" in html_content
    assert "data:image/png;base64," in html_content  # Should have charts
    assert "table" in html_content  # Should have tables
