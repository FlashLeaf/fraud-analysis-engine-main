# 🔍 Fraud Analysis Engine
### AI-Assisted Financial Fraud Investigation Toolkit

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=flat-square&logo=python)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)
![Status](https://img.shields.io/badge/Status-Active-brightgreen?style=flat-square)
![Data](https://img.shields.io/badge/Real%20Data-Not%20Included-red?style=flat-square)

---

## 📌 What is this?

The **Fraud Analysis Engine** is a Python-based AI-assisted toolkit built to help **law enforcement agencies, cyber crime cells, and financial institutions** analyse large volumes of raw bank transaction data and convert it into actionable investigative intelligence — automatically.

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
- Handles inconsistent column naming across different bank statement formats
- Validates mandatory fields before any processing begins
- Hard-stops on data integrity failures — no silent errors, no wrong outputs

### 2. 🏷️ Transaction Classification Engine
- Automatically classifies every transaction:
  - ATM / POS Withdrawals
  - Low-value testing transactions (< ₹500)
  - Refunds & Reversals
  - Holds & Other Transfers
- Generates a **mandatory classification audit sample** for manual spot-checking

### 3. 🔁 Layer-Wise Fund Flow Analysis
- Groups transactions by laundering layer
- Calculates per-layer: total transactions, total amount, disputed (fraud) amount, low-value count
- Reveals **dispersion vs. concentration** behavior patterns used in layering schemes

### 4. 🧠 AI-Driven Investigative Lead Generation
- Automatically surfaces:
  - Peak laundering dates & time windows
  - Banks and IFSCs most heavily involved
  - Exit channels (ATM / POS cashouts)
  - Layer-wise activity clusters
- Each lead includes: **why it matters** + **recommended next action**

### 5. 🎯 Suspect & Beneficiary Account Identification
- Scores and ranks accounts by risk level based on:
  - Appearance frequency across layers
  - Withdrawal behavior
  - Low-value testing patterns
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
├── sample_data/
│   └── sample_bank_data.csv # Fictional demo data (safe to run)
│
├── outputs/                 # Generated reports (gitignored)
├── data/                    # Real case data folder (gitignored)
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🛠️ Setup & Installation

### Prerequisites
- Python 3.9 or higher

### Install dependencies

```bash
pip install pandas networkx pyvis python-docx openpyxl streamlit numpy scikit-learn python-dateutil
```

Or using requirements.txt:

```bash
pip install -r requirements.txt
```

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
| networkx + pyvis | Fund-flow graph generation |
| python-docx | Police-grade Word report export |
| openpyxl | Excel file support |
| scikit-learn | Data analysis support |

---

## ⚠️ Disclaimer

This tool is intended for **authorized investigative and educational use only**.  
The authors assume no liability for misuse or unauthorized analysis of financial data.  
Always ensure you have proper legal authorization before analysing any transaction data.

---

## 👤 Author

**Nayan Paleja**  
B.Tech – Electronics & Computer Science Engineering  
Shah and Anchor Kutchhi Engineering College, Mumbai  
[GitHub](https://github.com/FlashLeaf) · [LinkedIn](https://linkedin.com/in/nayan-paleja)
