"""SQL Report execution module."""

import logging
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text

from lab_pipeline.config import settings

logger = logging.getLogger(__name__)


def get_engine():
    """Create SQLAlchemy engine."""
    return create_engine(settings.database_url, pool_pre_ping=True)


def load_sql_file(sql_path: Path) -> str:
    """Load SQL from file."""
    return sql_path.read_text(encoding="utf-8")


def run_query(engine, sql: str) -> pd.DataFrame:
    """Execute SQL query and return DataFrame."""
    with engine.connect() as conn:
        df = pd.read_sql(text(sql), conn)
    return df


def run_all_reports() -> dict[str, pd.DataFrame]:
    """Run all SQL reports and return as dict of DataFrames."""
    engine = get_engine()
    sql_dir = Path(__file__).parent / "sql"

    reports = {}

    for sql_file in sorted(sql_dir.glob("*.sql")):
        report_name = sql_file.stem
        logger.info(f"Running report: {report_name}")
        sql = load_sql_file(sql_file)
        df = run_query(engine, sql)
        reports[report_name] = df
        logger.info(f"  {report_name}: {len(df)} rows")

    return reports


def run_single_report(report_name: str) -> pd.DataFrame:
    """Run a single named report."""
    engine = get_engine()
    sql_dir = Path(__file__).parent / "sql"
    sql_file = sql_dir / f"{report_name}.sql"

    if not sql_file.exists():
        raise ValueError(f"Report not found: {report_name}")

    sql = load_sql_file(sql_file)
    return run_query(engine, sql)


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    if len(sys.argv) > 1:
        report_name = sys.argv[1]
        df = run_single_report(report_name)
        print(df.to_string(index=False))
    else:
        reports = run_all_reports()
        for name, df in reports.items():
            print(f"\n=== {name} ===")
            print(df.to_string(index=False))