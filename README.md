
# E-commerce Data Pipeline

An end-to-end ETL pipeline for processing e-commerce
order data using Python, Pandas, SQLite, Docker,
and GitHub Actions.

## Features

- CSV data extraction
- Data validation and error reporting
- Data cleaning and transformation
- SQLite database integration
- Idempotent data loading
- SQL-based sales reports
- Structured logging and error handling
- Automated unit and integration testing
- Docker containerization with a non-root user
- Continuous Integration with GitHub Actions

## Architecture

```mermaid
flowchart TD
    A[Raw CSV Data] --> B[Extract]
    B --> C[Data Validation]
    C -->|Invalid| D[Error Report]
    C -->|Valid| E[Transform]
    E --> F[SQLite Database]
    F --> G[SQL Sales Report]

    H[GitHub Actions] --> I[Automated Tests]
    I --> J[Docker Build]
    J --> K[Container Test]
```

## Tech Stack

- Python 3.14
- Pandas
- SQLite and SQL
- Pytest and pytest-cov
- Docker
- Git and GitHub
- GitHub Actions
- Linux / WSL 2

## Getting Started

### Local Execution

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python pipeline.py
```

### Docker Execution

```bash
docker build -t ecommerce-pipeline:2.0 .

mkdir -p output/docker

docker run --rm \
  --user "$(id -u):$(id -g)" \
  -v "$(pwd)/output/docker:/app/output" \
  ecommerce-pipeline:2.0
```

### Run Automated Tests

```bash
python -m pytest -v
```

### Code Coverage

```bash
python -m pytest --cov=pipeline --cov-report=term-missing -v
```

## Sample Results

| Metric | Result |
|---|---:|
| Input records | 8 |
| Valid records | 2 |
| Invalid records | 6 |
| Total quantity | 3 |
| Total revenue | 1,150 THB |

## Generated Outputs

- error_report.csv
- cleaned_orders.csv
- orders.db
- sales_report.csv

## Current Limitations

- Uses a small synthetic dataset.
- Processes batch CSV files rather than streaming data.
- Uses SQLite instead of a distributed data warehouse.
- Existing order IDs are skipped rather than updated.

## Future Improvements

- PostgreSQL integration
- Apache Airflow orchestration
- Cloud storage integration
- Infrastructure as Code with Terraform
