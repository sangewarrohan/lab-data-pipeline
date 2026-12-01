"""HTML report generation combining charts and summary tables."""

import logging
from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from lab_pipeline.charts import generate_all_charts
from lab_pipeline.reports.queries import run_all_reports
from lab_pipeline.config import settings

logger = logging.getLogger(__name__)


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Lab Data Pipeline Report</title>
    <style>
        * {{
            box-sizing: border-box;
            margin: 0;
            padding: 0;
        }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            color: #333;
            background: #fafafa;
            padding: 20px;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 8px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            overflow: hidden;
        }}
        header {{
            background: linear-gradient(135deg, #0173B2 0%, #029E73 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        header h1 {{
            font-size: 2.5rem;
            font-weight: 700;
            margin-bottom: 10px;
        }}
        header p {{
            font-size: 1.1rem;
            opacity: 0.9;
        }}
        .meta {{
            display: flex;
            justify-content: center;
            gap: 30px;
            margin-top: 20px;
            font-size: 0.9rem;
        }}
        .meta-item {{
            background: rgba(255,255,255,0.2);
            padding: 8px 16px;
            border-radius: 20px;
        }}
        main {{
            padding: 40px;
        }}
        .section {{
            margin-bottom: 50px;
        }}
        .section h2 {{
            font-size: 1.8rem;
            color: #0173B2;
            border-bottom: 3px solid #0173B2;
            padding-bottom: 10px;
            margin-bottom: 30px;
        }}
        .section h3 {{
            font-size: 1.3rem;
            color: #333;
            margin: 25px 0 15px;
        }}
        .chart-container {{
            text-align: center;
            margin: 30px 0;
            background: #fafafa;
            border-radius: 8px;
            padding: 20px;
        }}
        .chart-container img {{
            max-width: 100%;
            height: auto;
            border-radius: 4px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .chart-caption {{
            margin-top: 10px;
            font-style: italic;
            color: #666;
            font-size: 0.9rem;
        }}
        table {{
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            font-size: 0.9rem;
        }}
        th, td {{
            padding: 12px 15px;
            text-align: left;
            border-bottom: 1px solid #e0e0e0;
        }}
        th {{
            background: #f5f5f5;
            font-weight: 600;
            color: #333;
            position: sticky;
            top: 0;
        }}
        tr:hover {{
            background: #fafafa;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }}
        .summary-card {{
            background: linear-gradient(135deg, #f5f7fa 0%, #e4e8eb 100%);
            border-radius: 8px;
            padding: 25px;
            text-align: center;
            border: 1px solid #e0e0e0;
        }}
        .summary-card h3 {{
            font-size: 2.5rem;
            color: #0173B2;
            margin-bottom: 5px;
        }}
        .summary-card p {{
            color: #666;
            font-size: 0.9rem;
        }}
        .footer {{
            background: #f5f5f5;
            padding: 20px 40px;
            text-align: center;
            color: #666;
            font-size: 0.85rem;
            border-top: 1px solid #e0e0e0;
        }}
        .badge {{
            display: inline-block;
            background: #0173B2;
            color: white;
            padding: 4px 12px;
            border-radius: 20px;
            font-size: 0.75rem;
            font-weight: 600;
        }}
        .badge-warning {{
            background: #DE8F05;
        }}
        .badge-success {{
            background: #029E73;
        }}
        .badge-danger {{
            background: #D0021B;
        }}
        @media (max-width: 768px) {{
            main {{
                padding: 20px;
            }}
            header {{
                padding: 30px 20px;
            }}
            header h1 {{
                font-size: 2rem;
            }}
            .meta {{
                flex-direction: column;
                gap: 10px;
            }}
            table {{
                font-size: 0.8rem;
            }}
            th, td {{
                padding: 8px 10px;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>Lab Data Pipeline Report</h1>
            <p>Automated Analysis of Veterinary Lab Results</p>
            <div class="meta">
                <span class="meta-item">Generated: {generated_at}</span>
                <span class="meta-item">Data Source: {data_source}</span>
                <span class="meta-item">Pipeline Version: {version}</span>
            </div>
        </header>
        <main>
            <section class="section">
                <h2>Executive Summary</h2>
                <div class="summary-grid">
                    <div class="summary-card">
                        <h3>{total_samples}</h3>
                        <p>Total Samples Processed</p>
                    </div>
                    <div class="summary-card">
                        <h3>{unique_animals}</h3>
                        <p>Unique Animals</p>
                    </div>
                    <div class="summary-card">
                        <h3>{unique_test_types}</h3>
                        <p>Test Types</p>
                    </div>
                    <div class="summary-card">
                        <h3>{unique_clinics}</h3>
                        <p>Clinics</p>
                    </div>
                    <div class="summary-card">
                        <h3>{validation_errors}</h3>
                        <p>Validation Errors</p>
                    </div>
                    <div class="summary-card">
                        <h3>{date_range}</h3>
                        <p>Date Range</p>
                    </div>
                </div>
            </section>

            <section class="section">
                <h2>Test Type Analysis</h2>
                <h3>Sample Counts by Test Type</h3>
                <div class="chart-container">
                    <img src="data:image/png;base64,{chart_test_type_counts}" alt="Sample Count by Test Type">
                    <p class="chart-caption">Number of samples collected for each test type</p>
                </div>

                <h3>Average Result Values by Test Type</h3>
                <div class="chart-container">
                    <img src="data:image/png;base64,{chart_test_type_avg_results}" alt="Average Result Values">
                    <p class="chart-caption">Mean result values with standard deviation error bars</p>
                </div>

                <h3>Test Type Summary Table</h3>
                {table_test_type_summary}
            </section>

            <section class="section">
                <h2>Animal Type & Clinic Distribution</h2>
                <div class="chart-container">
                    <img src="data:image/png;base64,{chart_animal_type_distribution}" alt="Animal Type Distribution by Clinic">
                    <p class="chart-caption">Test volume distribution across animal types and clinics</p>
                </div>

                <h3>Animal Type by Clinic Summary</h3>
                {table_animal_type_summary}
            </section>

            <section class="section">
                <h2>Temporal Trends (Window Function Analysis)</h2>
                <div class="chart-container">
                    <img src="data:image/png;base64,{chart_window_function_trends}" alt="Result Trends Over Time">
                    <p class="chart-caption">Sequential test results per animal (first 5 tests per test type)</p>
                </div>

                <h3>Sequential Test Results</h3>
                <p>This analysis uses SQL window functions (ROW_NUMBER, LAG) to track result changes over time for each animal.</p>
                {table_window_function}
            </section>

            <section class="section">
                <h2>Data Quality Assessment</h2>
                <div class="chart-container">
                    <img src="data:image/png;base64,{chart_data_quality_iqr}" alt="IQR Ranges by Test Type">
                    <p class="chart-caption">Interquartile ranges showing data spread and potential outliers (box plot summary)</p>
                </div>

                <h3>Data Quality Metrics</h3>
                {table_data_quality}
            </section>

            <section class="section">
                <h2>Validation Summary</h2>
                <p>Rows that failed validation and were excluded from analysis:</p>
                {table_validation_summary}
            </section>
        </main>
        <footer class="footer">
            <p>Generated by Lab Data Pipeline v{version} | {generated_at}</p>
            <p><em>Note: This report uses synthetic data for demonstration purposes only.</em></p>
        </footer>
    </div>
</body>
</html>"""


def df_to_html_table(df: pd.DataFrame, max_rows: int = 50) -> str:
    """Convert DataFrame to HTML table with styling."""
    if df.empty:
        return "<p class='badge badge-warning'>No data available</p>"

    display_df = df.head(max_rows)

    # Format numeric columns
    for col in display_df.select_dtypes(include=['float64', 'float32']).columns:
        display_df[col] = display_df[col].apply(lambda x: f"{x:.2f}" if pd.notna(x) else "")

    html = display_df.to_html(index=False, classes="", border=0, escape=False)

    # Add row count note if truncated
    if len(df) > max_rows:
        html += f"<p class='badge badge-warning'>Showing {max_rows} of {len(df)} rows</p>"

    return html


def get_summary_stats() -> dict[str, Any]:
    """Get summary statistics for the report header."""
    # Run a quick query for summary stats
    from lab_pipeline.load import get_engine
    from sqlalchemy import text

    engine = get_engine()
    with engine.connect() as conn:
        # Total samples
        total = conn.execute(text("SELECT COUNT(*) FROM lab_results")).scalar()
        # Unique animals
        unique_animals = conn.execute(text("SELECT COUNT(DISTINCT animal_id) FROM lab_results")).scalar()
        # Unique test types
        unique_tests = conn.execute(text("SELECT COUNT(DISTINCT test_type) FROM lab_results")).scalar()
        # Unique clinics
        unique_clinics = conn.execute(text("SELECT COUNT(DISTINCT clinic) FROM lab_results")).scalar()
        # Date range
        date_range = conn.execute(text("SELECT MIN(collected_date), MAX(collected_date) FROM lab_results")).fetchone()
        # Validation errors
        val_errors = conn.execute(text("SELECT COUNT(*) FROM validation_reports")).scalar()

    if date_range and date_range[0] and date_range[1]:
        date_str = f"{date_range[0]} to {date_range[1]}"
    else:
        date_str = "N/A"

    return {
        "total_samples": total,
        "unique_animals": unique_animals,
        "unique_test_types": unique_tests,
        "unique_clinics": unique_clinics,
        "validation_errors": val_errors,
        "date_range": date_str,
    }


def generate_html_report(output_path: Path | None = None) -> Path:
    """Generate complete HTML report with charts and tables."""
    logger.info("Generating HTML report...")

    output_path = output_path or (settings.output_dir / "report.html")
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Get summary stats
    stats = get_summary_stats()

    # Generate charts
    charts = generate_all_charts()

    # Run reports for tables
    reports = run_all_reports()

    # Convert DataFrames to HTML tables
    tables = {
        "table_test_type_summary": df_to_html_table(reports.get("test_type_summary", pd.DataFrame())),
        "table_animal_type_summary": df_to_html_table(reports.get("animal_type_summary", pd.DataFrame())),
        "table_window_function": df_to_html_table(reports.get("window_function_report", pd.DataFrame())),
        "table_data_quality": df_to_html_table(reports.get("data_quality_report", pd.DataFrame())),
    }

    # Validation summary table
    from lab_pipeline.load import get_engine
    from sqlalchemy import text

    engine = get_engine()
    val_df = pd.read_sql(text("""
        SELECT errors, COUNT(*) as count
        FROM validation_reports
        GROUP BY errors
        ORDER BY count DESC
        LIMIT 20
    """), engine)
    tables["table_validation_summary"] = df_to_html_table(val_df)

    # Render template
    html = HTML_TEMPLATE.format(
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        data_source="Synthetic Data (lab_pipeline.generate)",
        version="0.1.0",
        total_samples=stats["total_samples"],
        unique_animals=stats["unique_animals"],
        unique_test_types=stats["unique_test_types"],
        unique_clinics=stats["unique_clinics"],
        validation_errors=stats["validation_errors"],
        date_range=stats["date_range"],
        chart_test_type_counts=charts.get("test_type_counts", ""),
        chart_test_type_avg_results=charts.get("test_type_avg_results", ""),
        chart_animal_type_distribution=charts.get("animal_type_distribution", ""),
        chart_window_function_trends=charts.get("window_function_trends", ""),
        chart_data_quality_iqr=charts.get("data_quality_iqr", ""),
        **tables,
    )

    output_path.write_text(html, encoding="utf-8")
    logger.info(f"Report written to {output_path}")

    return output_path


if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    output = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    generate_html_report(output)