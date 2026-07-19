# 🏠 Airbnb End-to-End Data Engineering Pipeline

A production-grade, metadata-driven data engineering pipeline built using industry-standard tools — AWS S3, Snowflake, DBT Core, Apache Airflow, and Streamlit.

![Pipeline Architecture](airbnb_dbt_flow_diagram.jpg)

![Airflow DAG](Airbnb_Complete_Airflow_Flow.jpg)

![Dashboard Overview](Airbnb_dashboard_1.jpg)

![Dashboard Charts](Airbnb_dashboard_2.jpg)

---

## 📌 Project Overview

This project implements a complete data engineering pipeline that ingests raw Airbnb CSV data from AWS S3, transforms it through a Medallion Architecture (Bronze → Silver → Gold) using DBT, orchestrates the entire workflow using Apache Airflow, and presents insights through a live Streamlit analytics dashboard.

---

## 🏗️ Architecture

```
AWS S3 (Source)
    ↓  COPY INTO via Snowflake External Stage
Snowflake Staging Layer
    ↓  DBT Incremental Models
Bronze Layer  (raw + incremental load)
    ↓  DBT Transforms + Jinja Macros
Silver Layer  (cleaned + upserted)
    ↓  DBT OBT Join
Gold Layer    (One Big Table)
    ↓  DBT Snapshots
SCD Type 2 Dimension Tables
    ↓  DBT Tests
Data Quality Checks
    ↓
Streamlit Dashboard (Live Analytics)

All orchestrated by Apache Airflow (11-task DAG)
```

---

## 🛠️ Tech Stack

| Tool | Purpose |
|------|---------|
| **AWS S3** | Data lake — stores raw CSV source files |
| **AWS IAM** | Secure role-based access from Snowflake to S3 |
| **Snowflake** | Cloud data warehouse — staging, bronze, silver, gold layers |
| **Snowflake External Stages** | Connects S3 bucket to Snowflake |
| **Snowflake External File Formats** | CSV parsing configuration |
| **DBT Core** | Data transformation framework |
| **DBT Models** | SQL models for each layer |
| **DBT Jinja Templates** | Metadata-driven SQL generation |
| **DBT Macros** | Reusable SQL logic (tag, trimmer, multiply) |
| **DBT Data Tests** | Data quality validation |
| **DBT Snapshots** | SCD Type 2 historical tracking |
| **Apache Airflow** | Pipeline orchestration — 11-task DAG |
| **Astro CLI** | Airflow local development environment |
| **Streamlit** | Live analytics dashboard |
| **Python** | Scripting and dashboard development |
| **Git & GitHub** | Version control |

---

## 📁 Project Structure

```
aws_dbt_snowflake_project/
├── models/
│   ├── bronze/
│   │   ├── bronze_bookings.sql     # Incremental load from staging
│   │   ├── bronze_hosts.sql        # Incremental load from staging
│   │   └── bronze_listings.sql     # Incremental load from staging
│   ├── silver/
│   │   ├── silver_bookings.sql     # Transforms + upsert logic
│   │   ├── silver_hosts.sql        # Response rate quality categorization
│   │   └── silver_listings.sql     # Price tag category + cleaning
│   └── gold/
│       ├── obt.sql                 # One Big Table — joins all silver
│       ├── fact.sql                # Fact table
│       └── ephemeral/
│           ├── bookings.sql
│           ├── hosts.sql
│           └── listings.sql
├── macros/
│   ├── generate_schema_name.sql    # Custom schema naming
│   ├── tag.sql                     # Tag macro
│   ├── trimmer.sql                 # String trimmer
│   └── multiply.sql                # Multiply macro
├── snapshots/
│   ├── dim_bookings.yml            # SCD Type 2 bookings dim
│   ├── dim_hosts.yml               # SCD Type 2 hosts dim
│   └── dim_listings.yml            # SCD Type 2 listings dim
├── models/sources/
│   └── sources.yml                 # Source definitions
├── analyses/
│   ├── explore.sql
│   ├── if_else.sql
│   └── loop.sql
├── tests/
│   └── source_tests.sql
├── dbt_project.yml
└── profiles.yml                    # (gitignored — contains credentials)
```

```
DDL/
├── ddl.sql                         # Snowflake table definitions
└── resources.sql                   # Stage + file format + COPY INTO

SourceData/
├── bookings.csv
├── hosts.csv
└── listings.csv

streamlit_app.py                    # Analytics dashboard
dags/
└── airbnb_pipeline.py              # Airflow DAG
```

---

## 🗄️ Data Model

### Staging Layer
| Table | Description |
|-------|-------------|
| `BOOKINGS` | Raw booking records — booking_id, listing_id, dates, amounts, status |
| `HOSTS` | Raw host records — host_id, name, superhost flag, response rate |
| `LISTINGS` | Raw listing records — listing_id, property type, room type, city, price |

### Bronze Layer
Incremental loads from staging — raw data preserved with minimal transformation.

### Silver Layer
| Table | Key Transformations |
|-------|---------------------|
| `SILVER_BOOKINGS` | Calculates `TOTAL_AMOUNT` = booking_amount + cleaning_fee + service_fee |
| `SILVER_HOSTS` | Categorizes `RESPONSE_RATE_QUALITY` as FAIR / GOOD / VERY GOOD |
| `SILVER_LISTINGS` | Applies `PRICE_PER_NIGHT_TAG` using custom DBT macro |

### Gold Layer
| Table | Description |
|-------|-------------|
| `OBT` | One Big Table — joins silver_bookings + silver_hosts + silver_listings |
| `FACT` | Fact table for analytics |

### Snapshot Layer (SCD Type 2)
| Table | Tracks |
|-------|--------|
| `DIM_BOOKINGS` | Historical changes to booking records |
| `DIM_HOSTS` | Historical changes to host attributes |
| `DIM_LISTINGS` | Historical changes to listing details |

---

## ⚙️ Airflow DAG — `airbnb_pipeline`

**Schedule:** Daily at 6am (`0 6 * * *`)

**11-task pipeline:**

```
start_pipeline
    ↓
validate_source_data_s3
    ↓
load_bookings_staging ─┐
load_hosts_staging     ├─ (parallel)
load_listings_staging ─┘
    ↓
staging_quality_check
    ↓
dbt_bronze_bookings ─┐
dbt_bronze_hosts     ├─ (parallel)
dbt_bronze_listings ─┘
    ↓
bronze_quality_check
    ↓
dbt_silver_bookings ─┐
dbt_silver_hosts     ├─ (parallel)
dbt_silver_listings ─┘
    ↓
silver_quality_check
    ↓
dbt_gold_obt
    ↓
dbt_snapshot_dim_bookings ─┐
dbt_snapshot_dim_hosts     ├─ (parallel)
dbt_snapshot_dim_listings ─┘
    ↓
dbt_data_quality_tests
    ↓
pipeline_success_notification
    ↓
end_pipeline
```

![Airflow DAG](Airbnb_Complete_Airflow_Flow.jpg)

---

## 📊 Streamlit Dashboard

Live analytics dashboard built with Streamlit and Plotly.

**Features:**
- 5 KPI metric cards (Total Bookings, Total Revenue, Avg Booking Value, Avg Price/Day, Superhost Rate)
- 4 interactive filters (City, Property Type, Booking Status, Room Type)
- Geographic distribution map (bubble map by country)
- Property Type × Capacity Tier stacked bar chart
- Bookings by Property Type donut chart
- Booking Flow Sankey diagram (Property → Room Type → Status)
- Listings vs Avg Price/Day combo chart (bars + line)
- Host Population Pyramid (Superhost vs Non-Superhost)
- Raw Data Explorer (Bookings, Listings, Hosts tabs)

![Dashboard](Airbnb_dashboard_1.jpg)

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.12+
- AWS account with S3 bucket
- Snowflake account
- Docker Desktop
- Astro CLI
- Git

### 1. Clone the repository
```bash
git clone https://github.com/anupbpote02/airbnb-dbt-snowflake-aws.git
cd airbnb-dbt-snowflake-aws
```

### 2. Install dependencies
```bash
pip install uv
uv add dbt-core dbt-snowflake streamlit snowflake-connector-python pandas plotly
```

### 3. Set up Snowflake
Run the DDL scripts in your Snowflake worksheet:
```sql
-- Run DDL/ddl.sql to create staging tables
-- Run DDL/resources.sql to create file format, stage and load data
```

### 4. Configure DBT
Create `~/.dbt/profiles.yml`:
```yaml
aws_dbt_snowflake_project:
  outputs:
    dev:
      account: <your_snowflake_account>
      database: AIRBNB
      password: <your_password>
      role: ACCOUNTADMIN
      schema: dbt_schema
      threads: 1
      type: snowflake
      user: <your_username>
      warehouse: COMPUTE_WH
  target: dev
```

### 5. Run DBT
```bash
cd aws_dbt_snowflake_project
source .venv/Scripts/activate
dbt debug          # Test connection
dbt run            # Build all models
dbt snapshot       # Build SCD Type 2 dims
dbt test           # Run data quality tests
dbt docs generate  # Generate documentation
dbt docs serve     # View lineage graph
```

### 6. Configure Streamlit
Create `.streamlit/secrets.toml`:
```toml
[snowflake]
account = "your_account"
user = "your_username"
password = "your_password"
role = "ACCOUNTADMIN"
warehouse = "COMPUTE_WH"
database = "AIRBNB"
schema = "GOLD"
```

Run the dashboard:
```bash
streamlit run streamlit_app.py
```

### 7. Start Airflow
```bash
cd dbt_airflow/dbt-dag
astro dev start
```
Open `http://localhost:8080` → Trigger `airbnb_pipeline` DAG.

---

## 🔒 Security Notes
- `profiles.yml` is gitignored — never commit Snowflake credentials
- `.streamlit/secrets.toml` is gitignored — never commit API keys
- AWS access via IAM role — never hardcode AWS keys in code

---

## 📬 Contact

- LinkedIn: [linkedin.com/in/anupbpote](https://www.linkedin.com/in/anup-b-pote/)

