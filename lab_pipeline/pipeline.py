"""Pipeline orchestration module."""

import logging
from pathlib import Path
from typing import Optional

from lab_pipeline.generate import generate_dataset
from lab_pipeline.load import load_data, run_migrations
from lab_pipeline.reports.queries import run_all_reports
from lab_pipeline.charts import generate_all_charts
from lab_pipeline.html_report import generate_html_report
from lab_pipeline.config import settings

logger = logging.getLogger(__name__)


def run_full_pipeline(
    num_rows: int = 1000,
    bad_ratio: float = 0.1,
    seed: Optional[int] = None,
    csv_path: Optional[Path] = None,
    output_path: Optional[Path] = None,
) -> dict:
    """
    Run the complete lab data pipeline.

    Steps:
    1. Generate synthetic data (or use provided CSV)
    2. Run database migrations
    3. Load data into PostgreSQL
    4. Run SQL reports
    5. Generate charts
    6. Generate HTML report

    Returns:
        Dict with pipeline results and paths
    """
    logger.info("Starting full pipeline run...")

    # Step 1: Generate or use CSV
    if csv_path is None:
        csv_path = settings.output_dir / "lab_data.csv"
        logger.info(f"Generating synthetic data: {num_rows} rows, bad_ratio={bad_ratio}")
        generate_dataset(
            num_rows=num_rows,
            bad_ratio=bad_ratio,
            seed=seed,
            output_path=csv_path,
        )
    else:
        logger.info(f"Using provided CSV: {csv_path}")

    # Step 2: Run migrations
    logger.info("Running database migrations...")
    run_migrations()

    # Step 3: Load data
    logger.info("Loading data into PostgreSQL...")
    load_result = load_data(csv_path)

    # Step 4: Run reports
    logger.info("Running SQL reports...")
    reports = run_all_reports()

    # Step 5: Generate charts
    logger.info("Generating charts...")
    charts = generate_all_charts()

    # Step 6: Generate HTML report
    logger.info("Generating HTML report...")
    report_path = generate_html_report(output_path)

    result = {
        "csv_path": str(csv_path),
        "report_path": str(report_path),
        "load_result": load_result,
        "reports": {k: len(v) for k, v in reports.items()},
        "charts": list(charts.keys()),
    }

    logger.info("Pipeline completed successfully!")
    logger.info(f"Report: {report_path}")

    return result


def run_generate_only(
    num_rows: int = 1000,
    bad_ratio: float = 0.1,
    seed: Optional[int] = None,
    output_path: Optional[Path] = None,
) -> Path:
    """Generate synthetic data only."""
    output_path = output_path or (settings.output_dir / "lab_data.csv")
    generate_dataset(
        num_rows=num_rows,
        bad_ratio=bad_ratio,
        seed=seed,
        output_path=output_path,
    )
    return output_path


def run_validate_only(csv_path: Path) -> dict:
    """Validate CSV data only."""
    from lab_pipeline.validate import validate_dataframe
    import pandas as pd

    df = pd.read_csv(csv_path)
    result = validate_dataframe(df)
    return result


def run_load_only(csv_path: Path) -> dict:
    """Load data into database only."""
    run_migrations()
    return load_data(csv_path)


def run_reports_only() -> dict:
    """Run SQL reports only."""
    reports = run_all_reports()
    return {k: len(v) for k, v in reports.items()}


def run_charts_only() -> list:
    """Generate charts only."""
    charts = generate_all_charts()
    return list(charts.keys())


def run_report_only(output_path: Optional[Path] = None) -> Path:
    """Generate HTML report only."""
    return generate_html_report(output_path)