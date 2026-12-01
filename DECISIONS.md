# Design Decisions Log

This document records key architectural choices, alternatives considered, and rationale.

---

## 1. Project Structure: Package vs Scripts

**Decision**: Use a proper Python package (`lab_pipeline/`) with `pyproject.toml` rather than loose scripts.

**Alternatives**:
- Flat scripts in root directory
- Single `main.py` with everything

**Rationale**: Package structure enables proper imports, testing, CLI entry points via `[project.scripts]`, and pip-installable distribution. Follows Python packaging best practices.

---

## 2. Validation: Pure Functions vs Class-Based

**Decision**: Validation rules as small, pure, typed functions in `validate.py`.

**Alternatives**:
- Pydantic models with validators
- Great Expectations / Pandera
- Class-based validator with state

**Rationale**: 
- Pure functions are trivial to unit test (no mocking needed)
- Explicit, readable rules map 1:1 to requirements
- No external validation library dependency
- Easy to add/remove rules without framework friction
- Each rule returns `(bool, str)` — simple to compose

---

## 3. Database: SQLAlchemy Core vs ORM vs Raw psycopg

**Decision**: SQLAlchemy Core (not ORM) for schema and loading; raw SQL for reports.

**Alternatives**:
- Full SQLAlchemy ORM
- Raw psycopg everywhere
- Django ORM (overkill)

**Rationale**:
- Core gives type-safe schema definition without ORM overhead
- Report queries are complex analytical SQL — write them as `.sql` files, not Python strings
- Raw psycopg for bulk insert (`copy_expert`) is fastest for loading
- Migration file is plain SQL — version-controlled, reviewable

---

## 4. Idempotent Loading Strategy

**Decision**: `ON CONFLICT (sample_id) DO NOTHING` on `sample_id` primary key.

**Alternatives**:
- Delete + re-insert (slow, loses history)
- UPSERT with `ON CONFLICT DO UPDATE` (complex, not needed)
- Check existence in Python before insert (N+1 queries, slow)

**Rationale**: 
- `sample_id` is the natural primary key from source data
- Postgres `COPY` + `ON CONFLICT` is fastest bulk method
- Running pipeline twice = zero duplicates, zero errors
- Simpler than tracking loaded file hashes

---

## 5. SQL Reports as .sql Files

**Decision**: Store analytical queries in `migrations/` and `reports/sql/` as `.sql` files.

**Alternatives**:
- SQL strings in Python code
- SQLAlchemy query builder
- dbt (overkill for this scope)

**Rationale**:
- SQL is readable, reviewable, testable in any SQL client
- Separation of concerns: Python orchestrates, SQL computes
- Easy to hand to a DBA for optimization
- Integration tests execute files directly

---

## 6. Why SQL for Aggregations Instead of Pandas?

**Decision**: Use SQL (GROUP BY, window functions) for all analytical reports.

**Alternatives**:
- Load all data to pandas, aggregate in memory
- Hybrid: SQL for filtering, pandas for aggregation

**Rationale**:
- **Scale**: SQL handles millions of rows; pandas hits memory limits
- **Correctness**: Window functions (e.g., `ROW_NUMBER()` over partitions) are standard SQL; pandas equivalents are verbose and error-prone
- **Performance**: Database engine optimizes joins/aggregations; pandas does not
- **Skill demonstration**: Shows SQL proficiency for backend/data roles
- **Maintainability**: Analytical logic in SQL is declarative and stable

---

## 7. Charts: Matplotlib vs Plotly vs Seaborn

**Decision**: Matplotlib (with object-oriented API) for static charts embedded in HTML.

**Alternatives**:
- Plotly (interactive, but heavy JS in HTML)
- Seaborn (built on matplotlib, adds dependency)
- Altair/Vega (requires JS runtime)

**Rationale**:
- Matplotlib is stdlib-adjacent, zero JS dependencies
- Static PNGs embed cleanly in HTML via base64
- Full control over styling for consistent report look
- Lightweight: no extra runtime for viewers

---

## 8. HTML Report: Template String vs Jinja2

**Decision**: Python f-string template in `html_report.py` (no Jinja2 dependency).

**Alternatives**:
- Jinja2 templates
- Write HTML via `dominate` or similar
- Pandas `to_html()`

**Rationale**:
- Report structure is fixed and simple
- Avoids extra template engine dependency
- Easy to read and modify inline
- Base64-encoded images inline = single portable HTML file

---

## 9. CLI: Typer vs Argparse vs Click

**Decision**: Typer for CLI.

**Alternatives**:
- argparse (stdlib, verbose)
- Click (popular, but class-based)

**Rationale**:
- Typer uses type hints → auto-generates help, validation
- Modern, minimal boilerplate
- Built on Click, so robust
- Great for demonstrating modern Python CLI patterns

---

## 10. Testing: Pytest with Fixtures

**Decision**: Pytest with session-scoped DB fixture for integration tests.

**Alternatives**:
- unittest (stdlib, verbose)
- Hypothesis for property-based (nice to have, not required)

**Rationale**:
- Pytest fixtures = clean setup/teardown for DB
- Parametrized tests for validation rules
- Industry standard for Python
- Coverage reporting built-in

---

## 11. Synthetic Data: Faker vs Custom Generator

**Decision**: Custom generator using `random` + `faker` for names, but domain-specific logic in our code.

**Alternatives**:
- Pure Faker
- Pure custom (no Faker)
- CSV fixtures checked into repo

**Rationale**:
- Faker gives realistic names/clinics without writing name lists
- Domain logic (test types, units, ranges) must be custom anyway
- Generated data is reproducible with seed
- ~5% bad rows injected programmatically for validation testing

---

## 12. Logging: Stdlib logging vs structlog

**Decision**: Python stdlib `logging` with structured format.

**Alternatives**:
- structlog (great, but extra dep)
- print() statements (unprofessional)

**Rationale**:
- Stdlib is zero-dependency
- JSON-formatter can be added later if needed
- Sufficient for CLI tool observability

---

## 13. Configuration: Pydantic Settings vs python-dotenv

**Decision**: Pydantic Settings (v2) for type-safe config from env vars.

**Alternatives**:
- Raw `os.getenv()`
- python-dotenv + manual parsing
- Hydra/OmegaConf (overkill)

**Rationale**:
- Type validation on startup
- Clear `.env.example` documentation
- IDE autocomplete for config fields
- Modern Python standard