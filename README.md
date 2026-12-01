# Financial Data Engineering & Analytics Pipeline

A Python ETL pipeline that ingests daily BTCUSDT market data from the Binance REST API, validates and stores OHLCV records in PostgreSQL, and calculates daily returns using SQL.

This portfolio project demonstrates incremental ingestion, data quality checks, idempotent database writes, automated testing, containerization and CI/CD.

## Architecture

``` mermaid
flowchart TD
    DB[(PostgreSQL 17)] -->|MAX open_time| S[Determine start date]
    S -->|New dates available| E[Extract: Binance API]
    S -->|No new dates| N[Stop]
    E --> T[Transform: Pandas]
    T --> V{Validate}
    V -->|Invalid| F[Stop with error]
    V -->|Valid| L[Load: UPSERT]
    L --> DB
    L --> A[SQL: daily returns]
```

## Key features

- **Extract:** daily BTCUSDT OHLCV candles from `/api/v3/klines`, retrieved in configurable batches using Requests, with request timeouts and HTTP error handling.
- **Transform:** Pandas DataFrame construction, numeric OHLCV conversion and UTC-aware timestamps using `pd.to_datetime(..., unit="ms", utc=True)`.
- **Validate:** reject empty datasets, missing values, duplicates, unsorted timestamps and invalid OHLC price relationships.
- **Load:** PostgreSQL UPSERT keyed by `open_time`, preventing duplicate keys when records are written again.
- **Incremental ingestion:** query the latest stored timestamp and fetch only subsequent daily candles within the configured date range.
- **Analytics:** calculate daily returns in PostgreSQL using the `LAG()` window function.
- **Observability:** Python logging for pipeline execution, API responses, record counts and validation.

## Incremental loading

The pipeline creates the target table if necessary and queries:

``` sql
SELECT MAX(open_time) FROM btc_ohlcv;
```

If the table is empty, ingestion starts at `START_DATE`. Otherwise, the next start date is the latest stored timestamp plus one day. If that date exceeds `END_DATE`, the pipeline exits without fetching data.

| Latest stored date (UTC) | Configured end date | Result                                               |
|--------------------------|---------------------|------------------------------------------------------|
| None                     | 2026-01-15          | Fetch January 1–15, assuming START_DATE is January 1 |
| 2026-01-10               | 2026-01-15          | Fetch January 11–15                                  |
| 2026-01-15               | 2026-01-15          | No new data to fetch                                 |

Incremental loading reduces redundant API requests; UPSERT protects against duplicate keys and supports updates when a record is explicitly reloaded. The current watermark strategy does not automatically repair historical gaps or refresh previously stored candles.

## Database and analytics

Table: `btc_ohlcv`.

| Column    | PostgreSQL type | Constraint  |
|-----------|-----------------|-------------|
| open_time | TIMESTAMPTZ     | PRIMARY KEY |
| open      | NUMERIC         | NOT NULL    |
| high      | NUMERIC         | NOT NULL    |
| low       | NUMERIC         | NOT NULL    |
| close     | NUMERIC         | NOT NULL    |
| volume    | NUMERIC         | NOT NULL    |

Timestamps are handled in UTC throughout ingestion. PostgreSQL stores the instant represented by `TIMESTAMPTZ`; its displayed time zone depends on the database session.

The SQL analysis in `sql/daily_returns.sql` uses:

``` sql
LAG(close) OVER (ORDER BY open_time)
```

Daily return is `(close - previous_close) / previous_close`. The first row has no previous closing price, so its return is NULL. This compares consecutive stored records; missing calendar days are not automatically filled.

## Technology stack

| Area                         | Technologies                    |
|------------------------------|---------------------------------|
| Ingestion and transformation | Python 3.13, Requests, Pandas   |
| Storage and analytics        | PostgreSQL 17, SQL, psycopg     |
| Configuration and logging    | python-dotenv, Python logging   |
| Testing and quality          | pytest, pytest-cov, Ruff        |
| Infrastructure               | Docker, Docker Compose          |
| Version control and CI/CD    | Git, GitHub Actions, Docker Hub |

## Repository structure

``` text
financial-data-pipeline/
├── .github/workflows/ci.yml
├── sql/
│   ├── create_btc_ohlcv.sql
│   └── daily_returns.sql
├── src/
│   ├── config.py
│   ├── db.py
│   ├── extract.py
│   ├── logger_config.py
│   ├── main.py
│   ├── sql_runner.py
│   ├── transform.py
│   └── validate.py
├── tests/
│   ├── conftest.py
│   ├── test_db.py
│   ├── test_extract.py
│   ├── test_integration_postgres.py
│   ├── test_main.py
│   ├── test_sql_runner.py
│   ├── test_transform.py
│   └── test_validate.py
├── compose.yaml
├── Dockerfile
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Getting started

Prerequisites: Python 3.13 for local execution, Docker with Compose, and access to the Binance API.

Clone the repository:

``` bash
git clone https://github.com/KrzysiekGdansk1985/financial-data-pipeline.git
cd financial-data-pipeline
```

Create a local `.env` file (never commit credentials):

``` dotenv
POSTGRES_HOST=localhost
POSTGRES_PORT=5433
POSTGRES_DB=financial_data
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your_local_password
```

Set the desired ingestion range and batch size in `src/config.py`. Use completed daily candles when building historical datasets.

### Run with Docker Compose

``` bash
docker compose up --build
```

Compose runs PostgreSQL 17 and the Python application. A `pg_isready` healthcheck gates application startup. The application connects to `db:5432` inside the Compose network; local clients connect to `localhost:5433`.

The pipeline is a one-shot process, not a scheduled service. PostgreSQL data persists in the named volume `postgres_data`.

``` bash
docker compose down
```

This stops the environment while retaining the volume. **Warning:** `docker compose down -v` deletes the database volume and its data.

### Run Python locally (Windows PowerShell)

``` powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
docker compose up -d db
python -m src.main
```

For an existing database created with the earlier `TIMESTAMP` schema, `CREATE TABLE IF NOT EXISTS` does not migrate the column. Review and migrate existing data separately; only interpret old timestamps as UTC if that assumption is correct.

## Testing and code quality

Install development dependencies:

``` bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt
```

The suite contains **15 unit test cases and 1 PostgreSQL integration test**.

| Unit test area                    | Cases |
|-----------------------------------|------:|
| Database watermark                |     2 |
| API extraction and error handling |     2 |
| Pipeline orchestration            |     3 |
| SQL runner                        |     1 |
| Transformation and UTC            |     1 |
| Data validation                   |     6 |

Unit tests use `MagicMock`, `monkeypatch`, fixtures and parametrization to isolate external dependencies and control configuration.

``` bash
python -m pytest -m "not integration" -v
python -m ruff check .
```

### Integration test

Start PostgreSQL and create the dedicated test database if it does not already exist:

``` bash
docker compose up -d db
docker compose exec db psql -U postgres -d postgres -c "CREATE DATABASE financial_data_test;"
```

Run the CREATE DATABASE command only once. The test fixture selects `financial_data_test`, checks the exact database name before setup, creates the table if needed, and truncates it before and after the test using `yield` and `try/finally`.

**Use a disposable test database only:** the fixture deletes all rows from its `btc_ohlcv` table.

The integration test writes three known records, executes the real SQL query, and verifies record count, UTC timestamps and expected daily returns (NULL, +10%, -10%).

``` bash
python -m pytest -m integration -v
python -m pytest -v
```

## CI/CD

The workflow in `.github/workflows/ci.yml` defines the following stages:

``` mermaid
flowchart LR
    T[Ruff and unit tests] --> I[PostgreSQL integration test]
    I --> D[Docker build and push]
    D --> H[Docker Hub]
```

The integration job uses a PostgreSQL 17 service container. The Docker publishing job depends on successful tests and runs on pushes to `master`; pull requests run quality checks and tests without publishing. Images are tagged with `latest` and the Git commit SHA.

Docker Hub image:

``` bash
docker pull krzysiekgdansk1985/financial-data-pipeline:latest
```

Running the image separately requires a reachable PostgreSQL instance and appropriate environment variables.

## Limitations and future improvements

- Add historical gap detection and a configurable lookback for late or corrected records.
- Automatically determine the latest completed daily candle.
- Add versioned schema migrations and more integration coverage, including UPSERT and incremental ingestion against a real database.
- Introduce scheduled execution, orchestration (e.g. Airflow), monitoring and cloud deployment.

This is an educational portfolio project, not a production trading system or investment recommendation.
