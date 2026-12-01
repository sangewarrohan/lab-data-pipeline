"""Lab Data Pipeline - Synthetic data processing and reporting."""

__version__ = "0.1.0"

from lab_pipeline.config import settings
from lab_pipeline.generate import generate_dataset
from lab_pipeline.validate import validate_dataframe
from lab_pipeline.load import load_data, run_migrations
from lab_pipeline.reports.queries import run_all_reports, run_single_report
from lab_pipeline.charts import generate_all_charts
from lab_pipeline.html_report import generate_html_report
from lab_pipeline.pipeline import run_full_pipeline

__all__ = [
    "settings",
    "generate_dataset",
    "validate_dataframe",
    "load_data",
    "run_migrations",
    "run_all_reports",
    "run_single_report",
    "generate_all_charts",
    "generate_html_report",
    "run_full_pipeline",
]