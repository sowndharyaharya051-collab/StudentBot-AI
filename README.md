# StudentBot AI

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-000000?logo=flask&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-3.1-150458?logo=pandas&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-1.5-FF6F00)
![Gemini](https://img.shields.io/badge/Google%20Gemini-3.5--flash--lite-4285F4?logo=google&logoColor=white)

An intelligent academic management, analytics, and hybrid RAG chatbot platform for **Faculty** and **Students**.

---

## Project Overview

### Problem Statement
College students and faculty often rely on disconnected spreadsheets, PDFs, and manual portals to track attendance, internal marks, and syllabus/exam guidelines. Students lack a single personalized assistant that can answer questions about their own attendance, weak subjects, and uploaded study materials without exposing other students' private data.

### Objectives
- Provide secure, role-based authentication (`faculty` and `student`) with faculty-approved student registration.
- Automate attendance percentage calculations, low-attendance alerts, and classes-needed-to-reach-75% math.
- Analyze internal marks and identify subjects needing improvement.
- Demonstrate regression-based future score estimation (`NumpyLinearRegressor` / Scikit-learn).
- Enable natural-language Q&A over uploaded PDF/DOCX/TXT documents (ChromaDB RAG) and CSV/Excel datasets (Pandas + `openpyxl`) with source citations.

---

## System Architecture

```mermaid
flowchart TD
    UI[Frontend: HTML / CSS / JS / Chart.js] -->|HTTP + Session Cookie| API[Flask Backend: app.py]
    API --> AUTH[auth.py: RBAC & Registration]
    API --> CRUD[student.py / attendance.py / marks.py]
    API --> AN[analysis.py: Pandas & NumPy]
    API --> ML[prediction.py: Regression]
    API --> BOT[chatbot.py: Intelligent Query Router]
    BOT --> RAG[rag.py + knowledge_base.py + ChromaDB]
    BOT --> STRUCT[structured_qa.py: Pandas + openpyxl]
    BOT --> GEMINI[Google Gemini API: gemini-3.5-flash-lite]
    CRUD --> DB[(SQLite: studentbot.db)]
```

---

## Intelligent Query Routing & RAG Pipeline

```mermaid
flowchart LR
    Q[User Question] --> R[classify_intents]
    R -->|attendance / marks / analysis| SQL[Parameterized SQLite]
    R -->|prediction| ML[ML Forecast]
    R -->|Active CSV/XLSX| PD[Pandas Row Matching & Stats]
    R -->|rag / strict_doc_only| CHROMA[ChromaDB Cosine Search]
    R -->|general| GEN[Gemini General Knowledge]
    SQL --> G[Gemini API]
    ML --> G
    PD --> G
    CHROMA --> G
    GEN --> G
```

---

## Database ER Diagram

```mermaid
erDiagram
    USERS ||--o{ CHAT_SESSIONS : has
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains
    USERS ||--o{ USER_FILES : uploads
    STUDENTS ||--o{ ATTENDANCE : records
    STUDENTS ||--o{ MARKS : scores
```

---

## Folder Structure

```text
StudentBot-AI/
├── backend/
│   ├── app.py              # Flask server, REST APIs, startup DB & KB sync
│   ├── database.py         # SQLite schema & sample data seeding
│   ├── auth.py             # Password hashing, RBAC, registration approval
│   ├── student.py          # Student CRUD
│   ├── attendance.py       # Attendance tracking & classes-needed math
│   ├── marks.py            # Internal marks CRUD & summary
│   ├── analysis.py         # Pandas/NumPy analytics
│   ├── prediction.py       # Regression performance prediction
│   ├── embeddings.py       # ChromaDB & LocalHashEmbeddingFunction
│   ├── rag.py              # PDF/DOCX/TXT extraction & user-isolated retrieval
│   ├── structured_qa.py    # CSV/XLSX analysis & Chart.js data
│   ├── knowledge_base.py   # Auto-sync for documents/knowledge_base/
│   └── chatbot.py          # Query routing & Gemini integration
├── frontend/
│   ├── login.html          # Split-screen login & student registration
│   ├── index.html          # ChatGPT-style AI assistant
│   ├── dashboard.html      # Faculty & Student dashboards
│   ├── style.css           # Light/Dark SaaS design system
│   └── script.js           # API integration, Chart.js, drag-and-drop
├── documents/knowledge_base/
├── project_documentation/  # Full technical reports, API & DB docs, viva Q&A
├── tests/test_studentbot.py
├── requirements.txt
├── .env.example
├── .gitignore
└── CONTRIBUTING.md
```

---

## Installation & Execution

1. **Clone the repository**:
   ```bash
   git clone https://github.com/sowndharyaharya051-collab/StudentBot-AI.git
   cd StudentBot-AI
   ```
2. **Create and activate a virtual environment**:
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   ```
3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Configure environment variables**:
   ```powershell
   Copy-Item .env.example .env
   ```
   Edit `.env` and add your `GEMINI_API_KEY` and `FLASK_SECRET_KEY`.
5. **Run the application**:
   ```bash
   python backend/app.py
   ```
   Open `http://127.0.0.1:5000` in your browser.
   - **Faculty Demo**: `faculty1` / `Faculty@123`
   - **Student Demo**: `student101` / `Student@123`

---

## Verified Testing Results

- **Automated Test Suite** (`python -m unittest tests/test_studentbot.py -v`): **12/12 tests passed** (`OK`), covering student CRUD, attendance math, marks summary, ML prediction, RBAC enforcement, student registration & faculty approval, hybrid CSV/DOCX Q&A, Kavin dataset row matching, knowledge base auto-sync, and intelligent query routing.
- **Live HTTP API Verification**: Verified `200 OK` responses on `/login.html`, `/api/auth/login`, and `/api/chat` for general academic questions, document-grounded RAG (`CCS336-CSM_updated.pdf`), and strict document-only mode.

---

## Limitations & Future Enhancements

- **Limitations**: `LocalHashEmbeddingFunction` uses lexical hashing rather than semantic embeddings; the ML model trains on synthetic data for demonstration; automated browser screenshot verification was not run due to Chrome remote debugging being disabled.
- **Future Enhancements**: Real historical semester datasets, semantic embedding models, automated low-attendance email alerts, and PDF report exports.

---

## Contributors

- **Owner:** [@sowndharyaharya051-collab](https://github.com/sowndharyaharya051-collab)
- **Collaborator:** [@shanmugaharini2030-web](https://github.com/shanmugaharini2030-web)
