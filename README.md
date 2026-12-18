# Superstore Sales ETL & Analytics Dashboard

An end-to-end ETL and analytics project using Python, Pandas, MySQL, SQLAlchemy, Streamlit and Plotly.

## Workflow

Excel (Orders, Returns, People) → extraction → cleaning, enrichment and validation → processed CSV → transactional MySQL load → SQL analysis and interactive Streamlit dashboard.

## Features
- Normalize column names, dates, postal codes and monetary values.
- Calculate shipping days and flag returned orders.
- Validate missing and duplicate records, financial fields and shipping intervals.
- Idempotent full refresh of the MySQL fact_sales table using transactions.
- SQL analytics: KPIs, products, customers, returns, discounts and shipping.
- Interactive four-tab Streamlit dashboard with Plotly charts, filters and CSV export.

## Tech stack
Python, Pandas, xlrd, MySQL 8, SQLAlchemy, PyMySQL, Streamlit, Plotly, python-dotenv.

## Setup
1. Create an environment and install dependencies: `pip install -r requirements.txt`.
2. Download the Superstore Excel dataset and save it as `data/raw/sample_-_superstore.xls`. The dataset is intentionally excluded from Git.
3. Copy `.env.example` to `.env` and provide your MySQL credentials. **Never commit .env**.
4. Create the database: `CREATE DATABASE sales_analytics;`.
5. Run `python run_pipeline.py` for full ETL, or `python run_pipeline.py --skip-load` to clean the data without MySQL.
6. Execute `sql/analytics.sql` in MySQL 8+ for analytics.
7. Run `streamlit run dashboard/app.py` from the project root.

## Structure
- `src/extract.py`: workbook ingestion.
- `src/transform.py`: cleaning, returned-order flag, shipping-days feature, validation.
- `src/load.py`: schema creation and transactional database load.
- `src/db.py`: MySQL engine and environment configuration.
- `sql/schema.sql`: MySQL fact table and views.
- `sql/analytics.sql`: business analytical queries.
- `dashboard/app.py`: interactive dashboard.
- `dashboard/style.py`: dashboard presentation.
- `run_pipeline.py`: pipeline entry point.

## Data quality
Preserves Canadian alphanumeric and leading-zero US ZIP codes, rounds money to four decimal places, and raises validation errors instead of silently discarding bad rows. Repeated loads replace data within a transaction, preventing duplicate rows.

## Dataset notes
The original workbook contains 10,194 Orders rows, 296 Returns rows and 4 People rows. The transform uses Orders and Returns; the People worksheet is extracted but not merged into the final table. The processed dataset has 23 columns, including two engineered fields. Dataset is not bundled in the repository; obtain a copy you are licensed to use.

## Future improvements
Incremental loads, automated tests, data quality monitoring, Airflow scheduling and dimensional modeling.
