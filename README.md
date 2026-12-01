# Lab Data Pipeline and Report Generator

> **Note: This project uses synthetic data only.** All data is generated programmatically for demonstration and testing purposes.

A command-line tool that processes lab/clinic CSV records, validates them, loads clean data into PostgreSQL, runs SQL analytical reports, and generates an HTML report with Matplotlib charts.

## Features

- **Data Validation**: Validates required fields, duplicates, out-of-range values, invalid dates, unknown test types
- **Validation Report**: Lists every bad row with specific failure reasons (bad rows never crash the pipeline)
- **PostgreSQL Loading**: Idempotent load with schema migrations (running twice creates no duplicates)
- **SQL Reports**: Joins, GROUP BY aggregations, window functions, data-quality summaries
- **Visual Reports**: Matplotlib charts embedded in a single HTML report
- **CLI**: Simple `lab-pipeline` command with clear options

## Stack

- Python 3.11+
- pandas, SQLAlchemy, psycopg
- PostgreSQL 16 (via Docker)
- Matplotlib, Typer
- pytest for testing

## Quick Start

```bash
# 1. Start PostgreSQL
docker compose up -d

# 2. Install dependencies
pip install -e .[dev]

# 3. Copy environment file
cp .env.example .env

# 4. Run the full pipeline (generates data, loads, creates report)
lab-pipeline run

# Or run individual steps
lab-pipeline generate --rows 1000
lab-pipeline load lab_data.csv
lab-pipeline report
```

## Results

### Sample Output

Run the pipeline with the fixed seed for reproducible results:

```bash
lab-pipeline run --rows 1000 --bad-ratio 0.1 --seed 42
```

This generates the following outputs in `sample_output/`:

| File | Description |
|------|-------------|
| `report.html` | Complete HTML report with charts and tables |
| `lab_data.csv` | Synthetic input data (1000 rows, 900 clean, 100 bad) |
| `summary.json` | Pipeline run summary statistics |
| `validation_report.csv` | Validation error breakdown |
| `test_type_counts.png` | Bar chart: sample count per test type |
| `test_type_avg_results.png` | Bar chart: average result value ± stddev |
| `animal_type_distribution.png` | Stacked bar: test distribution by animal type & clinic |
| `window_function_trends.png` | Line chart: result trends over time per animal |
| `data_quality_iqr.png` | Box-plot summary: IQR ranges per test type |

### Summary Statistics (seed=42)

| Metric | Value |
|--------|-------|
| Total Samples Processed | 900 |
| Unique Animals | 900 |
| Test Types | 20 |
| Clinics | 10 |
| Validation Errors Logged | 100 |
| Date Range | 2024-12-01 to 2026-12-01 |

### Report Sections

The HTML report contains:

1. **Executive Summary** - Key metrics at a glance
2. **Test Type Analysis** - Sample counts, average results, summary table
3. **Animal Type & Clinic Distribution** - Stacked bar chart + summary table
4. **Temporal Trends** - Window function analysis (ROW_NUMBER, LAG) tracking result changes over time
5. **Data Quality Assessment** - IQR ranges, percentiles, outlier fences
6. **Validation Summary** - Breakdown of validation errors by type

### Sample Charts

| Chart | Preview |
|-------|---------|
| Test Type Counts | ![Test Type Counts](sample_output/test_type_counts.png) |
| Average Results | ![Average Results](sample_output/test_type_avg_results.png) |
| Animal Distribution | ![Animal Distribution](sample_output/animal_type_distribution.png) |
| Window Function Trends | ![Window Function Trends](sample_output/window_function_trends.png) |
| Data Quality IQR | ![Data Quality IQR](sample_output/data_quality_iqr.png) |

### CI Status

![CI](https://github.com/sangewarrohan/lab-data-pipeline/workflows/CI/badge.svg)

## Project Structure

```
lab-data-pipeline/
├── docker-compose.yml
├── pyproject.toml
├── .env.example
├── README.md
├── DECISIONS.md
├── lab_pipeline/
│   ├── __init__.py
│   ├── cli.py              # Typer CLI entry point
│   ├── config.py           # Settings from env vars
│   ├── generate.py         # Synthetic data generator
│   ├── validate.py         # Validation rules (pure functions)
│   ├── load.py             # Database loading
│   ├── reports/
│   │   ├── __init__.py
│   │   ├── queries.py      # SQL report queries
│   │   └── sql/            # .sql files
│   ├── charts.py           # Matplotlib chart generation
│   ├── html_report.py      # HTML report assembly
│   └── pipeline.py         # Orchestration
├── tests/
│   ├── test_validation.py
│   ├── test_load.py
│   ├── test_sql_reports.py
│   └── test_e2e.py
└── migrations/
    └── 001_initial_schema.sql
```

## Commands

| Command | Description |
|---------|-------------|
| `lab-pipeline run` | Run full pipeline (generate → migrate → load → report → charts → HTML) |
| `lab-pipeline generate` | Generate synthetic CSV data |
| `lab-pipeline validate <csv>` | Validate CSV data |
| `lab-pipeline load <csv>` | Load clean data to DB |
| `lab-pipeline report` | Generate HTML report from DB |
| `lab-pipeline reports` | Run SQL reports and show summary |
| `lab-pipeline charts` | Generate charts and show summary |
| `lab-pipeline migrate` | Run database migrations |

## Options

### `lab-pipeline run`
| Option | Description | Default |
|--------|-------------|---------|
| `--rows`, `-n` | Number of synthetic rows to generate | 1000 |
| `--bad-ratio`, `-b` | Ratio of invalid rows (0.0-1.0) | 0.1 |
| `--seed`, `-s` | Random seed for reproducibility | None |
| `--csv`, `-c` | Path to existing CSV (skip generation) | None |
| `--output`, `-o` | Output HTML report path | output/report.html |

### `lab-pipeline generate`
| Option | Description | Default |
|--------|-------------|---------|
| `--rows`, `-n` | Number of rows to generate | 1000 |
| `--bad-ratio`, `-b` | Ratio of invalid rows | 0.1 |
| `--seed`, `-s` | Random seed | None |
| `--output`, `-o` | Output CSV path | output/lab_data.csv |

## Testing

```bash
# Run all tests (requires PostgreSQL)
pytest

# Run only validation tests (no DB required)
pytest tests/test_validation.py -v

# Run with coverage
pytest --cov=lab_pipeline

# Run specific test file
pytest tests/test_validation.py -v
```

## CI/CD

GitHub Actions workflow runs pytest on every push to main.

## License

MIT