# Lab Data Pipeline and Report Generator

> **Note: This project uses synthetic data only.** All data is generated programmatically for demonstration and testing purposes.

A command-line tool that processes lab/clinic CSV records, validates them, loads clean data into PostgreSQL, runs SQL analytical reports, and generates an HTML report with Matplotlib charts.

## Features

- **Data Validation**: Validates required fields, duplicates, out-of-range values, invalid dates, unknown test types
- **Validation Report**: Lists every bad row with specific failure reasons (bad rows never crash the pipeline)
- **PostgreSQL Loading**: Idempotent load with schema migrations (running twice creates no duplicates)
- **SQL Reports**: Joins, GROUP BY aggregations, window functions, data-quality summaries
- **Visual Reports**: Matplotlib charts embedded in a single HTML report
- **CLI**: Simple `pipeline run` command with clear options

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

# 4. Generate synthetic data
python -m lab_pipeline.generate

# 5. Run the pipeline
pipeline run --input data.csv --out reports/
```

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
| `pipeline run --input data.csv --out reports/` | Run full pipeline |
| `pipeline generate` | Generate synthetic CSV data |
| `pipeline validate --input data.csv` | Validate only |
| `pipeline load --input data.csv` | Load clean data to DB |
| `pipeline report` | Generate HTML report from DB |

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=lab_pipeline

# Run specific test file
pytest tests/test_validation.py -v
```

## CI/CD

GitHub Actions workflow runs pytest on every push to main.

## License

MIT