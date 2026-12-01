"""Database loading module with idempotent operations."""

import logging
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from lab_pipeline.config import settings
from lab_pipeline.validate import validate_dataframe

logger = logging.getLogger(__name__)


def get_engine() -> Engine:
    """Create SQLAlchemy engine from settings."""
    return create_engine(settings.database_url, pool_pre_ping=True)


def run_migration(engine: Engine, migration_path: Path) -> None:
    """Execute a SQL migration file."""
    sql = migration_path.read_text(encoding="utf-8")
    with engine.begin() as conn:
        # Split by semicolon and execute each statement
        statements = [s.strip() for s in sql.split(";") if s.strip()]
        for stmt in statements:
            conn.execute(text(stmt))
    logger.info(f"Applied migration: {migration_path.name}")


def ensure_schema(engine: Engine) -> None:
    """Ensure database schema exists by running migrations."""
    migration_dir = Path(__file__).parent.parent / "migrations"
    migration_files = sorted(migration_dir.glob("*.sql"))

    for migration_file in migration_files:
        run_migration(engine, migration_file)


def run_migrations(engine: Engine | None = None) -> None:
    """Convenience helper to run migrations."""
    if engine is None:
        engine = get_engine()
    ensure_schema(engine)


def load_clean_data(engine: Engine, clean_df: pd.DataFrame) -> int:
    """Load clean DataFrame into lab_results table idempotently.

    Uses ON CONFLICT (sample_id) DO NOTHING to avoid duplicates.

    Returns:
        Number of rows actually inserted
    """
    if clean_df.empty:
        logger.info("No clean rows to load")
        return 0

    # Prepare data for COPY
    # Convert to list of tuples for executemany
    columns = [
        "sample_id", "animal_id", "animal_type", "breed",
        "test_type", "result_value", "unit", "collected_date", "clinic"
    ]

    # Ensure we only have the columns we need
    df = clean_df[columns].copy()

    # Use COPY for bulk insert with conflict handling
    # We'll use a staging approach: COPY to temp table, then INSERT with ON CONFLICT
    with engine.begin() as conn:
        # Create temp table
        conn.execute(text("""
            CREATE TEMP TABLE temp_lab_results (
                sample_id VARCHAR(50) PRIMARY KEY,
                animal_id VARCHAR(50) NOT NULL,
                animal_type VARCHAR(30) NOT NULL,
                breed VARCHAR(100) NOT NULL,
                test_type VARCHAR(20) NOT NULL,
                result_value NUMERIC(12, 4) NOT NULL,
                unit VARCHAR(20) NOT NULL,
                collected_date DATE NOT NULL,
                clinic VARCHAR(100) NOT NULL
            ) ON COMMIT DROP
        """))

        # Use psycopg 3's copy for fast bulk insert
        raw_conn = conn.connection.driver_connection
        with raw_conn.cursor() as cur:
            # Write DataFrame to CSV in memory
            import io
            buffer = io.StringIO()
            # Replace NaNs with empty string or specific value handled by SQL
            df.to_csv(buffer, index=False, header=False, na_rep="")
            buffer.seek(0)

            # COPY into temp table
            with cur.copy("COPY temp_lab_results FROM STDIN WITH (FORMAT CSV)") as copy:
                copy.write(buffer.read())

        # Insert from temp to main table with ON CONFLICT DO NOTHING
        result = conn.execute(text("""
            INSERT INTO lab_results (sample_id, animal_id, animal_type, breed, test_type, result_value, unit, collected_date, clinic)
            SELECT sample_id, animal_id, animal_type, breed, test_type, result_value, unit, collected_date, clinic
            FROM temp_lab_results
            ON CONFLICT (sample_id) DO NOTHING
        """))

        inserted = result.rowcount
        logger.info(f"Inserted {inserted} new rows (skipped {len(df) - inserted} duplicates)")
        return inserted


def load_validation_report(engine: Engine, bad_df: pd.DataFrame) -> int:
    """Load validation errors into validation_reports table.

    Returns:
        Number of rows inserted
    """
    if bad_df.empty:
        logger.info("No bad rows to log")
        return 0

    columns = [
        "sample_id", "animal_id", "animal_type", "breed",
        "test_type", "result_value", "unit", "collected_date", "clinic",
        "errors", "row_index"
    ]

    # Ensure all columns exist
    for col in columns:
        if col not in bad_df.columns:
            bad_df[col] = None

    df = bad_df[columns].copy()

    with engine.begin() as conn:
        # Create temp table
        conn.execute(text("""
            CREATE TEMP TABLE temp_validation_reports (
                sample_id VARCHAR(50),
                animal_id VARCHAR(50),
                animal_type VARCHAR(30),
                breed VARCHAR(100),
                test_type VARCHAR(20),
                result_value NUMERIC(12, 4),
                unit VARCHAR(20),
                collected_date VARCHAR(50),
                clinic VARCHAR(100),
                errors TEXT NOT NULL,
                row_index INTEGER
            ) ON COMMIT DROP
        """))

        raw_conn = conn.connection.driver_connection
        with raw_conn.cursor() as cur:
            import io
            buffer = io.StringIO()
            df.to_csv(buffer, index=False, header=False, na_rep="")
            buffer.seek(0)

            with cur.copy("COPY temp_validation_reports FROM STDIN WITH (FORMAT CSV)") as copy:
                copy.write(buffer.read())

        result = conn.execute(text("""
            INSERT INTO validation_reports (sample_id, animal_id, animal_type, breed, test_type, result_value, unit, collected_date, clinic, errors, row_index)
            SELECT sample_id, animal_id, animal_type, breed, test_type, result_value, unit, collected_date, clinic, errors, row_index
            FROM temp_validation_reports
        """))

        inserted = result.rowcount
        logger.info(f"Logged {inserted} validation errors")
        return inserted


def load_data(csv_path: Path | str, validate: bool = True) -> dict[str, Any]:
    """Main load function: validate CSV, run migrations, load clean and bad data.

    Args:
        csv_path: Path to input CSV file

    Returns:
        Dict with counts: {'total': int, 'clean': int, 'bad': int, 'inserted': int}
    """
    csv_path = Path(csv_path)
    logger.info(f"Loading data from {csv_path}")

    # Read CSV
    df = pd.read_csv(csv_path)
    logger.info(f"Read {len(df)} total rows")

    # Validate
    clean_df, bad_df = validate_dataframe(df)
    logger.info(f"Validation: {len(clean_df)} clean, {len(bad_df)} bad")

    # Get engine and ensure schema
    engine = get_engine()
    ensure_schema(engine)

    # Load clean data (idempotent)
    inserted = load_clean_data(engine, clean_df)

    # Load validation report
    load_validation_report(engine, bad_df)

    return {
        "total": len(df),
        "clean": len(clean_df),
        "bad": len(bad_df),
        "inserted": inserted,
        "skipped": len(clean_df) - inserted,
        "validation_errors": len(bad_df),
    }


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    csv_path = sys.argv[1] if len(sys.argv) > 1 else "data.csv"
    result = load_data(csv_path)
    print(f"Load complete: {result}")