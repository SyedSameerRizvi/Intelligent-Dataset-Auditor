<div align="center">
  <img src="assets/logo.png" width="200" alt="Intelligent Dataset Quality Auditor Logo">
  <h1>Intelligent Dataset Quality Auditor</h1>
  <p><strong>Ensuring Data Excellence through Deterministic Checks and AI-Grounded Insights</strong></p>

  <p>
    <img src="https://img.shields.io/badge/python-3.11+-blue.svg" alt="Python 3.11+">
    <img src="https://img.shields.io/badge/FastAPI-0.109+-009688.svg" alt="FastAPI">
    <img src="https://img.shields.io/badge/Streamlit-1.31+-FF4B4B.svg" alt="Streamlit">
    <img src="https://img.shields.io/badge/LLM-Groq-orange.svg" alt="Groq">
  </p>
</div>

---

## 🚀 Overview

The **Intelligent Dataset Quality Auditor** is a robust service designed to safeguard ML pipelines against data-driven failures. It combines deterministic statistical checks with LLM-powered narrative generation to provide a comprehensive, plain-language audit of your datasets.

### Why this exists?
Most ML failures stem from data quality issues: schema drift, missingness, duplicates, or distribution shifts. This tool acts as an automated "quality gate," ensuring data is valid, consistent, and ready for production before it ever hits a training loop.

---

## ✨ Key Features

- **🛡️ Deterministic Quality Gates**: Uses `pandas`, `numpy`, and `scipy` for rigorous, non-probabilistic data validation.
- **🤖 Grounded AI Reporting**: Leverages Groq LLMs (Llama 3) to translate complex statistical findings into actionable plain-language reports.
- **📉 Drift Detection**: Automatically detects schema and distribution drift between dataset versions.
- **⚖️ Risk Scoring**: Computes a 0–100 risk score based on a deterministic rubric.
- **🛡️ Hallucination Control**:
  - LLM receives only structured metrics and scores.
  - Output is constrained by strict JSON schema validation.
  - Automatic fallback to deterministic summaries if LLM validation fails.

---

## 🏗️ Architecture

```mermaid
graph TD
    A[Raw Data CSV/JSON] --> B[Ingestion Layer]
    B --> C[Deterministic Checks]
    C --> D[Risk Scoring]
    D --> E[LLM Narrative Engine]
    E --> F[Grounded Audit Report]
    C --> G[(SQLite DB)]
    D --> G
    F --> G
```

### Component Breakdown
- **`app/ingestion`**: Handles parsing of CSV, JSON, and JSONL formats.
- **`app/checks`**: The core suite of integrity, distribution, and drift checks.
- **`app/scoring`**: Logic for calculating the unified risk score.
- **`app/llm`**: Groq client and schema-validated narrative generation.
- **`app/api`**: FastAPI endpoints for orchestration and management.
- **`streamlit_frontend`**: A professional UI for interactive auditing and visualization.

---

## 🛠️ Getting Started

### Prerequisites
- Python 3.11+
- Groq API Key

### Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-repo/dataset-auditor.git
   cd dataset-auditor
   ```

2. **Set up environment**:
   Create a `.env` file in the root directory:
   ```env
   GROQ_API_KEY=your_actual_key_here
   DATABASE_URL=sqlite:///./dataset_auditor.db
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

### Running the Services

#### Backend (FastAPI)
```bash
uvicorn app.main:app --reload
```

#### Frontend (Streamlit)
```bash
cd streamlit_frontend
streamlit run streamlit_app.py
```

---

## 📂 Project Structure

- `app/`: Backend core logic and API.
- `streamlit_frontend/`: User interface components.
- `data/`: Local storage for raw dataset files.
- `reports/`: Generated audit artifacts.
- `tests/`: Automated test suite.

---

<div align="center">
  <sub>Built with ❤️ for Data Engineering Excellence</sub>
</div>
