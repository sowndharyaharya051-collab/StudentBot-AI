# StudentBot AI — Complete Project Report

## 1. Project Overview

### Project Title
**StudentBot AI: An Intelligent Academic Management, Analytics, and Hybrid RAG Chatbot Platform**

### Abstract
StudentBot AI is a full-stack web application built with Python, Flask, SQLite, Pandas, NumPy, ChromaDB, and the Google Gemini API (`google-genai`). It provides a ChatGPT-style conversational assistant and role-based dashboards for **Faculty** and **Students** to manage academic records (attendance and internal marks), analyze performance, generate demonstration ML predictions, and ask natural-language questions over both structured datasets (CSV/Excel) and unstructured academic documents (PDF/DOCX/TXT).

### Problem Statement
College students and faculty often rely on disconnected spreadsheets, PDFs, and manual portals to track attendance, internal marks, and syllabus/exam guidelines. Students lack a single personalized assistant that can answer questions about their own attendance, weak subjects, and uploaded study materials without exposing other students' private data.

### Proposed Solution
StudentBot AI unifies:
1. **Role-Based Web Portal**: Separate, secure workflows for Faculty and Students.
2. **Academic CRUD & Analytics**: SQLite storage with Pandas/NumPy analysis and Chart.js visualizations.
3. **Hybrid RAG + Structured Q&A**: ChromaDB vector search for PDF/DOCX/TXT documents and Pandas aggregation for CSV/XLSX datasets.
4. **Intelligent Query Routing**: Routes each question to SQLite, Pandas, ML prediction, RAG, or Gemini general academic knowledge.

### Objectives
- Provide secure, role-based authentication with faculty-approved student registration.
- Automate attendance percentage calculations, low-attendance alerts, and classes-needed-to-reach-75% math.
- Analyze internal marks and identify subjects needing improvement.
- Demonstrate regression-based future score estimation.
- Enable natural-language Q&A over uploaded syllabi, lecture notes, and spreadsheets with source citations.

### Real-World Applications
- College department academic portals
- Faculty early-warning systems for low attendance or low internal marks
- Student self-service study planners and syllabus Q&A assistants

---

## 2. Technologies Used

| Technology | What It Is | Why It Is Used | Where Implemented |
| :--- | :--- | :--- | :--- |
| **Python 3.12 & Flask** | Web microframework | Serves REST APIs, session auth, and static frontend | `backend/app.py` |
| **SQLite** | Embedded relational DB | Stores users, students, attendance, marks, chats, files | `backend/database.py` |
| **Pandas & NumPy** | Data analysis libraries | Class/student analytics, CSV/XLSX Q&A, OLS regression fallback | `backend/analysis.py`, `backend/structured_qa.py`, `backend/prediction.py` |
| **Scikit-learn / Joblib** | ML & serialization | Regression model comparison & persistence (with NumPy fallback) | `backend/prediction.py` |
| **Google Gemini (`google-genai`)** | Large Language Model SDK | Generates grounded & general academic responses (`gemini-3.5-flash-lite`) | `backend/chatbot.py` |
| **ChromaDB** | Vector database | Stores and queries document chunk embeddings | `backend/embeddings.py`, `backend/rag.py`, `backend/knowledge_base.py` |
| **PyPDF & python-docx & openpyxl** | Document parsers | Extracts text from PDF/DOCX and reads `.xlsx` spreadsheets | `backend/rag.py`, `backend/structured_qa.py` |
| **HTML5, CSS3, JS, Chart.js, Lucide, Marked** | Frontend stack | Responsive SaaS UI, Markdown rendering, interactive charts | `frontend/*.html`, `frontend/style.css`, `frontend/script.js` |

---

## 3. Complete Folder and File Structure

```text
studentbot/
├── backend/
│   ├── app.py              # Flask app, REST API routes, startup DB & KB sync
│   ├── database.py         # SQLite schema, migrations, seed_sample_data()
│   ├── auth.py             # Password hashing, login, registration approval, RBAC
│   ├── student.py          # Student CRUD operations
│   ├── attendance.py       # Attendance marking, % summary, classes-needed math
│   ├── marks.py            # Internal marks CRUD and summary
│   ├── analysis.py         # Pandas/NumPy student & class analytics
│   ├── prediction.py       # Regression model training/comparison & prediction
│   ├── embeddings.py       # ChromaDB PersistentClient & LocalHashEmbeddingFunction
│   ├── rag.py              # PDF/TXT/DOCX extraction, chunking, user-isolated retrieval
│   ├── structured_qa.py    # CSV/XLSX parsing, row matching, Chart.js generation
│   ├── knowledge_base.py   # Auto-sync for documents/knowledge_base/ with SHA-256
│   └── chatbot.py          # Intent classification, routing, Gemini API integration
├── frontend/
│   ├── login.html          # Split-screen login & student registration page
│   ├── index.html          # ChatGPT-style AI assistant interface
│   ├── dashboard.html      # Role-specific Faculty & Student dashboards
│   ├── style.css           # Light/Dark SaaS design system
│   └── script.js           # Frontend API integration, Chart.js, drag-and-drop
├── documents/
│   └── knowledge_base/     # Shared academic documents (auto-indexed on startup)
├── models/                 # Saved ML model (performance_model.pkl)
├── vector_store/           # Persistent ChromaDB storage
├── tests/
│   └── test_studentbot.py  # 12 automated unit & integration tests
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable template
└── README.md               # Setup and execution guide
```

---

## 4. Security & Data Privacy

- **Password Hashing**: `werkzeug.security.generate_password_hash` and `check_password_hash` in `backend/auth.py`.
- **Session-Based RBAC**: `@login_required`, `@role_required("faculty")`, and `can_access_student(register_number)` prevent students from accessing other students' records or faculty endpoints (`401`/`403`).
- **API Key Protection**: `GEMINI_API_KEY` and `FLASK_SECRET_KEY` are loaded from `.env` via `python-dotenv` and never exposed to the frontend.
- **Document Isolation**: Personal chat attachments are tagged with `user_id` in SQLite (`user_files`) and ChromaDB metadata; shared knowledge base files use `user_id: "global"`.
- **Prompt Injection Defense**: Retrieved document chunks are wrapped as untrusted reference data in `backend/chatbot.py`.

---

## 5. Future Enhancements

- Real historical semester datasets to replace synthetic ML training data.
- Sentence-transformer or Gemini embedding APIs for semantic search when offline constraints are lifted.
- Automated email/SMS alerts for low attendance.
- Exportable PDF report cards for students and faculty.
