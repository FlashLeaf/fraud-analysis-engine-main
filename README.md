# 🕵️‍♂️ Fraud Analysis Engine

[![CI](https://github.com/FlashLeaf/fraud-analysis-engine-main/actions/workflows/ci.yml/badge.svg)](https://github.com/FlashLeaf/fraud-analysis-engine-main/actions/workflows/ci.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**Automated Forensic Fund Flow Analysis for Financial Crime Investigations**

A Python-based engine that takes raw bank transaction data (CSV/Excel) and produces a complete forensic analysis pipeline — from data cleaning to layered fund-flow tracking, suspect scoring, interactive graph visualization, and police-grade investigation reports.

Instead of manually sifting through thousands of transactions, investigators get:
- A **visual fund-flow graph** showing how money moved between accounts
- **Auto-generated investigative leads** with recommended next actions
- **Risk-scored suspect accounts** ranked by withdrawal behavior and layer depth
- A **police-grade Word report** ready for senior officers, bank coordination, or court annexures

> ⚠️ **No real case data is included.** Investigators supply their own CSV/Excel files. All outputs are generated locally and never uploaded.

---

## 🎯 Problem It Solves

Financial fraud — UPI scams, digital arrest scams, mule account networks, layered money laundering — leaves a complex trail across dozens of bank accounts. Manual analysis is:

- **Slow** — investigators spend days tracing transactions
- **Error-prone** — patterns get missed under volume
- **Inconsistent** — different analysts reach different conclusions from the same data

This engine **automates the entire analytical pipeline**: from raw bank statement → normalized data → classified transactions → layered fund flow → risk-scored accounts → visual graph → final report.

---

## ✨ Core Features

### 1. 🧹 Input Normalization & Validation
- Dynamically scans, validates, and merges multiple sheets from a single Excel workbook
- Handles inconsistent column naming across different bank statement formats using a curated synonym map (e.g., `"beneficiary bank name"` → `bank_name`, `"narration"` → `remarks`). If a required column cannot be matched to any known synonym, the normalizer fills it with a safe default and the downstream validator raises a clear `ValueError` naming the missing column — the pipeline never silently proceeds with incomplete data.
- Validates mandatory fields (`txn_date`, `amount`, `disputed_amount`, `bank_name`, `ifsc`, `layer`, `dest_account`, `remarks`) before any processing begins
- Hard-stops on data integrity failures — no silent errors, no wrong outputs

> **Note on bank statement format coverage:** Indian banks produce wildly inconsistent statement exports. The normalizer covers common formats from major banks, but edge cases will arise. When they do, the validator will raise a specific error (e.g., `"Missing required columns: {'ifsc'}"`) rather than producing wrong outputs. If you encounter a format that isn't handled, open an issue with a redacted sample header row.

### 2. 🏷️ Transaction Classification Engine
- Automatically classifies every transaction using keyword matching against transaction remarks:
  - ATM / POS / AEPS Withdrawals
  - Cheque Withdrawals
  - Low-value testing transactions (< ₹500)
  - Refunds & Reversals
  - Holds & Other Transfers
- Generates a **classification audit sample** for manual spot-checking. Currently, the sample is drawn from the full classified dataset for the investigator to review. Future improvements could include stratified sampling (ensuring each classification category is represented) or edge-case-focused sampling (prioritizing transactions near classification boundaries).

### 3. 🔁 Layer-Wise Fund Flow Analysis
- Groups transactions by laundering layer
- Calculates per-layer: total transactions, total amount, disputed (fraud) amount, low-value count
- Reveals **dispersion vs. concentration** behavior patterns used in layering schemes

### 4. 🧠 Automated Investigative Lead Generation
- Uses deterministic, rule-based analytics (not ML) to automatically surface:
  - Peak laundering dates & time windows (ranked by total transaction volume)
  - Banks and IFSCs most heavily involved
  - Exit channels (ATM / POS cashouts)
  - Layer-wise activity clusters
- Each lead includes: **why it matters** + **recommended next action**

> **Transparency note:** This feature is rule-based analytics — it ranks dates by aggregate transaction volume and flags cash-out activity using keyword classification. No machine learning models are involved in lead generation. `scikit-learn` is listed as a dependency for potential future ML scoring but is not currently used in the core analytical pipeline.

### 5. 🎯 Suspect & Beneficiary Account Identification
- Scores and ranks accounts by risk level using an explicit, auditable formula:
  - `risk_score = (withdrawal_count × 2) + (low_value_txn_count × 3)`
  - Focuses on accounts in the deepest 3 layers (where cash-out typically occurs)
  - Factors: withdrawal frequency, low-value testing patterns (< ₹500), total withdrawal amount
- Outputs a prioritized list for **freezing orders and notices**

### 6. 💸 Cash-Out Account Detection
- Separately identifies accounts where fraud money was actually withdrawn
- Includes: withdrawal method, total disputed amount, first/last timestamps, risk priority
- Designed for **immediate action** by investigating officers

### 7. 📊 Interactive Transaction Flow Graph
- Visual HTML graph showing the full money movement network
- Nodes = accounts, Edges = fund flow (thickness ∝ fraud amount)
- Repeated mule accounts highlighted
- Output: `outputs/transaction_flow.html`

### 8. 📄 Police-Grade Word Report
- Tabular, rapid-scan Word document for senior officers
- Covers: case snapshot, layer-wise fraud flow, peak dates, cash-out accounts, mule accounts, immediate action checklist
- Output: `outputs/Fraud_Investigation_Report_POLICE.docx`

### 9. 🌐 Interactive Web Dashboard (Streamlit)
- Fully-featured UI with a dark/glassmorphism design
- Upload files directly via drag-and-drop
- Interactive tabs: Executive Summary, Forensic Leads, Actionable Targets, Flow Network, Classification Audit, and Export Reports

---

## 🧱 Project Structure

```
fraud-analysis-engine/
│
├── src/
│   ├── app.py               # Streamlit web dashboard & UI
│   ├── main.py              # Entry point & pipeline orchestration
│   ├── loader.py            # CSV / Excel file loading
│   ├── normalizer.py        # Column name normalization
│   ├── cleaner.py           # Data cleaning & date parsing
│   ├── validator.py         # Hard data validation checks
│   ├── classifier.py        # Transaction classification engine
│   ├── analyzer.py          # Layer-wise fund flow analysis
│   ├── reporter.py          # Investigative lead generation
│   ├── narrative.py         # Executive summary auto-generator
│   ├── suspects.py          # Suspect account risk scoring
│   ├── cashout.py           # Cash-out account detection
│   ├── graph_builder.py     # Interactive HTML flow graph
│   └── exporter_word.py     # Police-grade Word report export
│
├── src/backend/             # FastAPI secure backend (Phase 1–4)
│   ├── main.py              # FastAPI app entry point & startup
│   ├── config.py            # Settings (DB, JWT, S3, rate limits)
│   ├── models.py            # SQLAlchemy models (User, AuditLog, AnalysisJob)
│   ├── schemas.py           # Pydantic request/response schemas
│   ├── database.py          # Async SQLAlchemy engine & session
│   ├── middleware.py         # AuditLoggingMiddleware (structured JSON logs)
│   ├── logging_config.py    # Structured JSON logging configuration
│   ├── limiter.py           # Rate limiting configuration
│   ├── routers/
│   │   ├── auth_router.py       # JWT login, registration, RBAC
│   │   ├── analysis_router.py   # /api/analysis/process & /refresh-urls
│   │   ├── audit_router.py      # Admin-only audit log viewer
│   │   └── health_router.py     # /health & /ready endpoints
│   └── services/
│       ├── analysis.py          # Server-side fraud analysis orchestration
│       └── storage.py           # S3/MinIO artifact upload & pre-signed URLs
│
├── alembic/                 # Alembic migration scripts
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│
├── tests/
│   ├── test_analysis.py     # Artifact store & analysis endpoint tests
│   └── test_security.py     # Auth, RBAC, rate limiting, logging tests
│
├── docs/
│   ├── runbook.md           # Operational runbook (credential rotation, migrations)
│   └── monitoring_queries.md # jq/log queries for abuse detection
│
├── sample_data/
│   └── sample_bank_data.csv # Fictional demo data (safe to run)
│
├── outputs/                 # Generated reports (gitignored)
├── data/                    # Real case data folder (gitignored)
├── docker-compose.yml       # PostgreSQL + MinIO + Backend stack
├── backend.Dockerfile       # Backend container image
├── Makefile                 # make up/down/test/migrate shortcuts
├── alembic.ini              # Alembic configuration
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.9 or higher

### Install dependencies

The `requirements.txt` file contains **all** dependencies for both the core analysis engine and the secure backend (FastAPI, SQLAlchemy, Alembic, boto3, etc.). Just use:

```bash
pip install -r requirements.txt
```

> **Note:** If you only want to run the standalone analysis pipeline (`src/main.py`) without the backend, the core dependencies are: `pandas`, `networkx`, `python-docx`, `openpyxl`, `streamlit`, `numpy`, `python-dateutil`. The backend-specific packages (`fastapi`, `sqlalchemy`, `alembic`, `boto3`, `PyJWT`, `slowapi`, `uvicorn`, etc.) are only needed when running via Docker with the secure backend.

---

## ▶️ How to Run

### Web Dashboard (Recommended)

```bash
streamlit run src/app.py
```

### Demo mode (fictional sample data)

```bash
python src/main.py --data sample_data/sample_bank_data.csv
```

### With real case data

```bash
python src/main.py --data data/bank_statement.xlsx
```

> ⚠️ Never commit real case data. The `data/` folder and all `.csv`/`.xlsx` files are blocked by `.gitignore`.

> 🔴 **Security warning – Standalone mode:** The CLI (`src/main.py`) and standalone Streamlit (`src/app.py` without the backend) have **no authentication, no rate limiting, and no audit logging**. They are intended for single-user, local-only use (e.g., demos, development, or an investigator running analysis on their own machine). **Do not expose standalone mode on a shared network or multi-user environment.** For any networked or multi-user deployment, use the secure Docker-based backend (see [Running with Docker](#-running-with-docker-secure-backend) below).

---

## 📤 Outputs Generated

| Output File | Description |
|---|---|
| `outputs/transaction_flow.html` | Interactive fund-flow graph (open in any browser) |
| `outputs/Fraud_Investigation_Report_POLICE.docx` | Full police-grade investigation report |
| `Confirmed_CashOut_Accounts.csv` | Exported via Web Dashboard |
| `Identified_Suspect_Accounts.csv` | Exported via Web Dashboard |
| Console logs | Layer summaries, leads, and risk-scored accounts |

---

## 🔐 Data Privacy & Legal Compliance

- No victim, bank, or case data is shipped with this repository
- `.gitignore` blocks `data/`, `outputs/`, and all `.csv`/`.xlsx` files
- All processing happens **locally** — no data leaves the machine
- Designed for compliance with law enforcement data handling norms

---

## 🧠 Who Is This For?

| User | Use Case |
|---|---|
| Cyber Crime Police Units | Tracing UPI fraud, digital arrest scams, mule networks |
| Financial Intelligence Units (FIU) | AML transaction monitoring & reporting |
| Bank Fraud & Compliance Teams | Internal investigation support |
| DFIR / Cybersecurity Analysts | Financial forensics and evidence mapping |
| Academic / Training Environments | Demo mode with fictional data |

---

## 🏗️ Built With

| Technology | Purpose |
|---|---|
| Python 3.9+ | Core engine |
| Streamlit | Interactive Web Dashboard & UI |
| pandas / numpy | Data loading, normalization, analysis |
| networkx + vis-network | Fund-flow graph generation |
| python-docx | Police-grade Word report export |
| openpyxl | Excel file support |
| scikit-learn | Listed for future ML scoring (not currently used in core pipeline) |
| FastAPI | Secure backend API server |
| PostgreSQL | Persistent storage (users, audit logs, jobs) |
| SQLAlchemy + Alembic | Async ORM & schema migrations |
| MinIO / S3 | Private artifact storage with pre-signed URLs |
| boto3 | S3-compatible object store client |
| Docker + Docker Compose | Containerized deployment |

---

## 🔒 Secure Architecture – Phases 1–4

The project was evolved from a single-page Streamlit app into a production-ready, backend-driven platform with strong security and observability. Below is a summary of each phase.

### Phase 1 – Secure Backend Foundations

- Introduced a **FastAPI backend** with:
  - JWT-based authentication.
  - Role-based access control (`admin` vs `investigator`). Self-registration always creates an investigator; the only admin is the one created at startup from `ADMIN_USERNAME` and `ADMIN_PASSWORD`.
  - Rate limiting and maximum upload size enforcement.
- Added **PostgreSQL** for persistent storage:
  - `users` table with hashed passwords and roles.
  - `audit_logs` table for security events.
- Implemented initial **structured audit logging** for security-sensitive endpoints.

### Phase 2 – Move Logic to Backend

- Migrated all fraud analysis logic from Streamlit into the FastAPI backend:
  - All heavy analysis now runs server-side.
- Refactored **Streamlit into a thin client** that only handles:
  - Authentication UI.
  - File upload.
  - Display of results from backend responses.
- Added **Pydantic validation** for all incoming schemas.
- Responses initially returned Base64-encoded artifacts (HTML/DOCX) in JSON.

### Phase 3 – Hardening, Observability, and Ops

#### Health and Readiness
- `GET /health` – lightweight liveness check (process up).
- `GET /ready` – readiness check including `SELECT 1` on PostgreSQL; returns HTTP 503 if DB is unreachable.

#### Advanced Structured Observability
- Enhanced `AuditLoggingMiddleware` to log: `event_type`, `request_id`, `ip_address`, `user_id`, `process_time`, HTTP method, URL, and status code.
- Specific `event_type` values: `auth_failure` (401), `forbidden` (403), `rate_limit_exceeded` (429), `payload_too_large` (413), `success` (2xx).
- Strictly **no request bodies or sensitive query parameters** are logged.

#### Operational Tooling
- **Makefile**: `make up` / `make down` / `make test` / `make migrate`.
- **Runbook** (`docs/runbook.md`): credential rotation, rate limit tuning, migration workflows.
- **Monitoring Queries** (`docs/monitoring_queries.md`): `jq`/log queries for brute-force detection, rate-limit abuse, high-latency requests, and per-user activity.

#### Alembic Integration
- Schema changes applied via explicit migrations only (`alembic upgrade head`).
- Removed `Base.metadata.create_all` from application startup.

### Phase 4 – Artifact Store Migration (Base64 → S3/MinIO)

#### AnalysisJob Model
- New `analysis_jobs` table: `id` (UUID), `user_id`, `original_filename`, `status` (pending/completed/failed), `artifact_bucket`, `artifact_prefix`, `created_at`, `expires_at`.

#### Storage Service (`src/backend/services/storage.py`)
- `upload_artifact()` and `generate_presigned_url()` using `boto3`.
- Configurable via: `S3_ENDPOINT`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_BUCKET_NAME`, `S3_REGION`, `URL_EXPIRATION_SECONDS`.

#### API Changes
- **`POST /api/analysis/process`**: Runs analysis → uploads artifacts to MinIO → returns `job_id`, metrics, pre-signed URLs, and `expires_at`. **No Base64 in responses.**
- **`GET /api/analysis/{job_id}/refresh-urls`**: Ownership-enforced URL refresh (403 for other users, 404 for missing jobs).

#### Streamlit Updates
- Embeds HTML graph via `iframe` pointing to `flow_network_html_url`.
- Download links for DOCX/CSV via `<a>` tags with pre-signed URLs.
- Automatic URL refresh when `expires_at` is reached.

#### MinIO + Docker Compose
- `minio` service (ports 9000/9001, bound to localhost) with `minio-setup` helper for bucket creation; credentials come from `.env`.
- All buckets are **private**; pre-signed URLs are GET-only and short-lived (15 min default, configurable via `URL_EXPIRATION_SECONDS`).

> **URL expiry and the investigator workflow:** The default 15-minute expiry is a security trade-off. In practice, an officer may open the analysis, step away, and return an hour later. When this happens, Streamlit automatically detects the expired `expires_at` timestamp and transparently calls `GET /api/analysis/{job_id}/refresh-urls` to obtain fresh URLs — no re-analysis needed, no user action required. The officer simply sees the report load normally. If you need a longer window (e.g., for email-based report sharing), increase `URL_EXPIRATION_SECONDS` in your `.env` file.

#### Security & Audit Logs
- Artifact logs: `artifact_job_created`, `artifact_url_generated`, `object_store_unavailable`.
- Logs record `user_id`, `job_id`, `object_key` but **never** full pre-signed URLs or secrets.

---

## 🚀 Running with Docker (Secure Backend)

### Prerequisites
- Docker + Docker Compose
- Python 3.12+ (only needed for local development outside Docker)

### Quick Start

Copy `.env.example` to `.env` and replace every `change_me` value: `POSTGRES_PASSWORD`, `MINIO_ROOT_USER`/`MINIO_ROOT_PASSWORD` (and the matching `S3_ACCESS_KEY`/`S3_SECRET_KEY` and `DATABASE_URL`), `JWT_SECRET_KEY` (32+ characters) and `ADMIN_PASSWORD` (12+ characters). Docker Compose and the backend both refuse to start without them; there are no built-in defaults.

Published ports (backend 8000, MinIO 9000/9001) listen on `127.0.0.1` only, and PostgreSQL is reachable only inside the Compose network.

```bash
# Stop old containers
docker compose down

# Build the backend image
docker compose build backend

# Start the full stack (DB + MinIO + Backend)
docker compose up -d
```

### Database Migrations

```bash
# Generate a new migration (only when models change)
docker compose run --rm backend python -m alembic revision --autogenerate -m "Add AnalysisJob"

# Apply migrations
docker compose run --rm backend python -m alembic upgrade head
```

### Running Tests

```bash
docker compose run --rm -e PYTHONPATH=/app backend pytest
```

Or with `make` (if installed):

```bash
make test
make migrate
```

---

## ✅ Manual Testing Checklist

1. **Login** via Streamlit and verify JWT auth works.
2. **Upload** a sample statement and confirm:
   - Analysis completes.
   - Graph renders via MinIO URL.
   - DOCX/CSV download links work.
3. **Wait** for pre-signed URLs to expire and verify `/refresh-urls` is called automatically.
4. **Tail backend logs** and use `docs/monitoring_queries.md` to verify:
   - `auth_failure`, `rate_limit_exceeded`, `forbidden` events.
   - `artifact_job_created`, `artifact_url_generated` events.
   - No raw request bodies or pre-signed URLs in logs.

---

## 🗺️ Roadmap Ideas (Future Phases)

- **Explainability for risk scores** — Investigators will ask "why is this account flagged?" A per-account explanation (e.g., *"appeared in 3 layers, 4 low-value testing transactions, ₹2.3L ATM withdrawal"*) would make freezing orders much easier to justify in court.
- **Background job queue** — Heavy analysis currently blocks an HTTP request. For large statements (10K+ transactions), this should move to a background task queue (e.g., Celery + Redis) with status polling.
- **Case versioning** — If a new statement is uploaded for the same case, the system should diff results rather than overwrite, allowing investigators to see what changed.
- **Stratified audit sampling** — Improve the classification audit sample to use stratified or edge-case-focused sampling for stronger evidentiary credibility.
- More granular RBAC (e.g., per-organization, per-case).
- Additional fraud rules and machine learning scoring.
- Case management UI (tagging, comments, escalation).
- **Core module test coverage** — The current test suite covers the backend API layer (auth, RBAC, rate limiting, artifact store, health endpoints). Tests for the core analytical modules (`classifier.py`, `analyzer.py`, `suspects.py`, `cashout.py`) are not yet written. These are the most logic-heavy components and the most likely source of silent errors on edge cases — adding unit tests for them is a high priority.

---

## ⚠️ Disclaimer

This tool is intended for **authorized investigative and educational use only**.  
The authors assume no liability for misuse or unauthorized analysis of financial data.  
Always ensure you have proper legal authorization before analysing any transaction data.

---

## 🔁 Continuous Integration

Every push and pull request runs on GitHub Actions (`.github/workflows/ci.yml`):

- **Tests:** `pytest` on Python 3.12 and 3.13
- **Lint:** `ruff` (syntax errors and undefined names)
- **Static security analysis:** `bandit` on `src/`, failing on medium severity and up
- **Dependency vulnerabilities:** `pip-audit` against the installed requirements

Dependabot opens weekly update PRs for Python packages, GitHub Actions and Docker images.

---

## 📄 License

Released under the [MIT License](LICENSE).

---

## 👤 Author

**Nayan Paleja**  
B.Tech – Electronics & Computer Science Engineering  
Shah and Anchor Kutchhi Engineering College, Mumbai  
[GitHub](https://github.com/FlashLeaf) · [LinkedIn](https://linkedin.com/in/nayan-paleja)
