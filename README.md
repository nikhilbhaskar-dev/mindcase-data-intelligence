# MindCase — AI-Powered Web Data Intelligence Platform

Production-grade web data extraction, NLP sentiment classification, statistical/ML anomaly detection, and AI executive report synthesis platform built with **FastAPI**, **SQLAlchemy**, **PostgreSQL 16** (with seamless local SQLite fallback), **Scikit-Learn**, and **pure JavaScript React (Vite + Tailwind CSS + Recharts)**.

---

## Architecture Overview

```
┌───────────────────────────────────────────────────────────────────────────┐
│                    React Vite Frontend (Pure JS .jsx)                     │
│  Navbar │ KPI Cards │ Trend & Anomaly Chart │ Sentiment │ Record Explorer │
└─────────────────────────────────────┬─────────────────────────────────────┘
                                      │ Axios REST API (/api/*)
┌─────────────────────────────────────▼─────────────────────────────────────┐
│                         FastAPI Backend (Python)                          │
│                                                                           │
│  ┌──────────────────────┐  ┌──────────────────────┐  ┌─────────────────┐ │
│  │  Extraction Pipeline │  │   ML & Stats Engine  │  │  AI Report Gen  │ │
│  │  - Live RSS Fetcher  │  │  - TF-IDF + LogReg   │  │  - OpenAI /     │ │
│  │  - Offline Fallback  │  │    (~91.3% Macro F1) │  │    Gemini LLM   │ │
│  │  - SHA-256 Dedup     │  │  - Rolling Z-Score & │  │  - Analytical   │ │
│  │  - Pydantic v2       │  │    Isolation Forest  │  │    Fallback     │ │
│  │  - 100K+ Bulk Seeder │  │  - 7d Topic Velocity │  │  - .md Export   │ │
│  └──────────┬───────────┘  └──────────┬───────────┘  └────────┬────────┘ │
└─────────────┼─────────────────────────┼───────────────────────┼───────────┘
              │                         │                       │
┌─────────────▼─────────────────────────▼───────────────────────▼───────────┐
│        PostgreSQL 16 (via DATABASE_URL) / SQLite Local Fallback           │
│     Indexed Tables: web_records (100,450+) │ daily_metrics │ reports      │
└───────────────────────────────────────────────────────────────────────────┘
```

---

## Key Capabilities

- **Automated 100K+ Data Pipeline & Live RSS Ingestion:**
  - `extractor.py` & `validator.py`: Fetches live tech/market RSS feeds with strict timeouts and resilient offline fallback, normalizes text, deduplicates via deterministic SHA-256 hashes, and validates with Pydantic v2.
  - `seed_100k.py`: High-speed `bulk_insert_mappings` seeder populating **100,450+ records across 60 days** (`AI & Cloud`, `FinTech`, `Enterprise SaaS`, `Consumer Tech`) with realistic volume surges and sentiment drops. Automatically runs on startup when the database is empty.
- **ML Sentiment & Anomaly Detection (`backend/app/ml_engine/`):**
  - `sentiment.py`: TF-IDF (1–2 ngrams) + Logistic Regression classifier (`Positive`, `Neutral`, `Negative`).
  - `anomaly.py`: Rolling 7-day Z-score + `IsolationForest` detector flagging abnormal volume spikes and sentiment shocks.
  - `trends.py`: 7-day rolling topic velocity tracker comparing recent vs. prior 7-day keyword volume.
- **AI Executive Report Synthesizer (`report_synthesizer.py`):**
  - Converts aggregated trends, anomaly alerts, and sentiment distributions into structured Markdown briefings (`Executive Summary`, `Key Market Trends`, `Detected Anomalies & Risks`, `Recommended Actions`).
  - Supports `OPENAI_API_KEY` or `GEMINI_API_KEY`, falling back seamlessly to a data-driven analytical generator when no API key is configured.
- **Enterprise Dark UI (`frontend/` — Pure JS React):**
  - Deep slate (`#0B1120`) dashboard with live DB status pill, interactive Recharts dual-axis Trend & Anomaly graph, stacked Category Sentiment bar chart, 7-day Emerging Topic Velocity list, Live Anomaly Feed, searchable/paginated Record Explorer, and AI Report Modal with one-click Copy and `.md` download.

---

## Quick Start

### Option 1: Local Development (Out-of-the-Box with Automatic SQLite Fallback)

#### 1. Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Optional: run F1 evaluation benchmark
python app/ml_engine/evaluate_f1.py

# Start FastAPI server (auto-seeds 100,450+ records on first boot)
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

### Option 2: Docker Compose (PostgreSQL 16 + FastAPI + React)

```bash
docker compose up --build
```

- **PostgreSQL 16:** `localhost:5432`
- **FastAPI Backend:** `http://localhost:8000/docs`
- **React Frontend:** `http://localhost:5173`

---

## REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health and active DB backend status |
| `GET` | `/api/analytics/overview` | Platform KPIs (record count, model F1, active anomalies, time saved) |
| `GET` | `/api/analytics/trends` | 60-day daily volume, sentiment score, and anomaly spike flags |
| `GET` | `/api/analytics/sentiment` | Category sentiment distribution + 7-day emerging topic velocity |
| `GET` | `/api/analytics/anomalies` | Live anomaly alerts with severity badges and spike percentages |
| `GET` | `/api/records` | Paginated, searchable, category/sentiment-filterable record explorer |
| `POST` | `/api/pipeline/run` | Triggers live RSS/market extraction, validation & ML scoring |
| `POST` | `/api/reports/generate` | Generates and persists a structured AI executive briefing |
| `GET` | `/api/reports/history` | Retrieves previously generated executive reports |

---

## Sentiment Model Benchmark (`evaluate_f1.py`)

Evaluated on a 25% stratified held-out test split (270 test samples / 810 train samples):

```text
====================================================================
MindCase NLP Sentiment Classifier — Held-Out Evaluation Benchmark
====================================================================
Model Pipeline   : TF-IDF (1-2 ngrams) + Logistic Regression
Train Split Size : 810 samples
Test Split Size  : 270 samples (25% stratified hold-out)
--------------------------------------------------------------------
              precision    recall  f1-score   support

    Negative     0.9111    0.9535    0.9318        86
     Neutral     0.8958    0.8600    0.8776       100
    Positive     0.9286    0.9286    0.9286        84

    accuracy                         0.9111       270
   macro avg     0.9118    0.9140    0.9126       270
weighted avg     0.9109    0.9111    0.9107       270

--------------------------------------------------------------------
Macro F1-Score   : 0.9126 (91.3%)
Weighted F1      : 0.9107
Overall Accuracy : 0.9111
====================================================================
```
