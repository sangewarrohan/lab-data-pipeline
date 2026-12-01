# Lab Data Pipeline - Interview Demo Walkthrough

> **Time target: 2 minutes** | **Audience: Technical interview** | **Repo: https://github.com/sangewarrohan/lab-data-pipeline**

---

## 1. The Problem (15 sec)

> "I built a pipeline that ingests messy veterinary lab CSV data, validates every row, loads clean data into PostgreSQL idempotently, runs analytical SQL with window functions, and produces a self-contained HTML report with embedded charts — all from a single CLI command."

**Key pain points solved:**
- Real-world CSVs have bad rows (missing fields, wrong units, out-of-range values, bad dates)
- Bad rows shouldn't crash the pipeline — they should be logged for review
- Re-running the pipeline must never create duplicates
- Analytical queries need to showcase SQL skills (GROUP BY, window functions, percentiles)

---

## 2. Architecture Overview (20 sec)

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│  Generate   │───▶│  Validate   │───▶│    Load     │───▶│   Reports   │
│  (Faker)    │    │ (pure fns)  │    │ (COPY +     │    │ (SQL +      │
│             │    │             │    │  ON CONFLICT)│   │  Window fns)│
└─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘
                                                                        │
                                                                        ▼
                                                               ┌─────────────┐
                                                               │  Charts +   │
                                                               │  HTML Report│
                                                               │ (Matplotlib)│
                                                               └─────────────┘
```

**Design decisions:**
- **Validation as pure functions** — each rule is a `(row) -> (bool, error_msg)` function, composable and unit-testable
- **psycopg 3 COPY** — 10x faster than INSERT, uses `cur.copy()` context manager (not deprecated `copy_expert`)
- **Idempotent loading** — COPY to temp table → `INSERT ... ON CONFLICT (sample_id) DO NOTHING`
- **SQL-first analytics** — business logic lives in `.sql` files, not Python loops

---

## 3. Live Demo (75 sec)

### Run the pipeline (reproducible seed)

```bash
# Clone & setup
git clone https://github.com/sangewarrohan/lab-data-pipeline
cd lab-data-pipeline
docker compose up -d
pip install -e .[dev]
cp .env.example .env

# One command does everything
lab-pipeline run --rows 1000 --bad-ratio 0.1 --seed 42
```

**Output:**
```
✓ Generated: output/lab_data.csv (1000 rows)
✓ Migrations applied
✓ Loaded 900 rows (skipped 0 duplicates)
✓ Logged 100 validation errors
✓ 4 SQL reports run
✓ 5 charts generated
✓ Report saved to: report.html
```

### Open the report

```bash
# On Windows: start report.html
# On Mac: open report.html
# On Linux: xdg-open report.html
```

**What the interviewer sees in the browser:**
- **Executive Summary** — 6 KPI cards (900 samples, 900 animals, 20 test types, 10 clinics, 100 errors, date range)
- **Test Type Analysis** — Horizontal bar charts + sortable table
- **Animal/Clinic Distribution** — Stacked bar chart by clinic
- **Temporal Trends** — Line chart using `ROW_NUMBER()` and `LAG()` window functions showing per-animal result progression
- **Data Quality** — IQR box-plot summary with `PERCENTILE_CONT` ordered-set aggregates
- **Validation Summary** — Error breakdown table (e.g., "Invalid sample_id format: 15", "Unknown test_type: 15", "Negative result_value: 13")

### Show the validation report

```bash
cat sample_output/validation_report.csv
```
Shows every bad row categorized by error type — proof that bad data is handled gracefully.

### Prove idempotency

```bash
lab-pipeline run --rows 1000 --bad-ratio 0.1 --seed 42
# Output: "Inserted 0 new rows (skipped 900 duplicates)"
```

---

## 4. Code Highlights (20 sec)

### Validation: Pure, composable rules

```python
# lab_pipeline/validate.py
def validate_result_value_range(row: dict) -> tuple[bool, str | None]:
    if result_value is None or (isinstance(result_value, float) and result_value != result_value):  # NaN check
        return False, "result_value is missing"
    # ... range checks per test_type
```

Each rule is independently testable. `validate_dataframe()` returns `(clean_df, bad_df)` — no exceptions for bad data.

### Loading: psycopg 3 COPY + ON CONFLICT

```python
# lab_pipeline/load.py
with cur.copy("COPY temp_lab_results FROM STDIN WITH (FORMAT CSV)") as copy:
    copy.write(buffer.read())

conn.execute(text("""
    INSERT INTO lab_results (...) SELECT ... FROM temp_lab_results
    ON CONFLICT (sample_id) DO NOTHING
"""))
```

- No `copy_expert` (deprecated in psycopg 3)
- Temp table `ON COMMIT DROP` — auto-cleanup
- Single transaction, ACID

### Reports: Window functions & percentiles

```sql
-- lab_pipeline/reports/sql/window_function_report.sql
ROW_NUMBER() OVER (PARTITION BY animal_id, test_type ORDER BY collected_date) as test_sequence,
LAG(result_value) OVER (PARTITION BY animal_id, test_type ORDER BY collected_date) as prev_result,
result_value - LAG(result_value) OVER (...) as change_from_prev
```

```sql
-- lab_pipeline/reports/sql/data_quality_report.sql
PERCENTILE_CONT(0.25) WITHIN GROUP (ORDER BY result_value) as p25,
PERCENTILE_CONT(0.50) WITHIN GROUP (ORDER BY result_value) as p50,
PERCENTILE_CONT(0.75) WITHIN GROUP (ORDER BY result_value) as p75
```

- `PERCENTILE_CONT` is an **ordered-set aggregate**, not a window function — no `OVER()` clause
- Window functions track per-animal trends over time

### Charts: Object-oriented Matplotlib

```python
# lab_pipeline/charts.py
def chart_test_type_counts(df: pd.DataFrame) -> str:
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.barh(df["test_type"], df["sample_count"], color=COLORS["primary"])
    # ... styling
    return fig_to_base64(fig)  # Returns base64 PNG for HTML embedding
```

- Colorblind-friendly palette
- Base64 embedding — single HTML file, no external assets
- `plt.rcParams` for consistent theming

---

## 5. Testing Strategy (10 sec)

```bash
pytest tests/ -v
# 50 tests pass:
#   test_validation.py  - 32 tests (pure functions, no DB)
#   test_load.py        - 8 tests  (integration with DB)
#   test_sql_reports.py - 9 tests  (SQL query results)
#   test_e2e.py         - 1 test   (full pipeline)
```

- **Validation tests**: Fast, no database, test each rule in isolation + edge cases (NaN, missing fields, boundary values)
- **Load tests**: Real PostgreSQL, test COPY, ON CONFLICT, idempotency
- **SQL report tests**: Verify query shapes and row counts
- **E2E test**: Full pipeline with `TRUNCATE ... CASCADE` fixture for isolation

---

## 6. What I'd Do Next (10 sec)

1. **Add data lineage** — track which CSV row produced each DB row
2. **Incremental loads** — process only new files via file hash tracking
3. **dbt integration** — move SQL models to dbt for transformation layer
4. **Alerting** — notify when validation error rate spikes
5. **API layer** — FastAPI to serve reports programmatically

---

## Quick Commands Reference

| Command | Purpose |
|---------|---------|
| `lab-pipeline run --seed 42` | Full pipeline (reproducible) |
| `lab-pipeline generate --rows 5000` | Just generate CSV |
| `lab-pipeline validate data.csv` | Show validation breakdown |
| `lab-pipeline load data.csv` | Load to DB only |
| `lab-pipeline report` | Generate HTML from existing DB |
| `lab-pipeline reports` | Run SQL reports, show row counts |
| `lab-pipeline charts` | Generate charts only |
| `lab-pipeline migrate` | Run migrations only |

---

*Generated with Lab Data Pipeline v0.1.0 — Synthetic data only*