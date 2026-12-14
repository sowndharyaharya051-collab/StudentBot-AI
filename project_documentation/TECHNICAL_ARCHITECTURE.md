# Technical Architecture

## 1. Frontend Architecture
- **Pages**:
  - `frontend/login.html`: Split-screen authentication with Login and Create Account forms, password visibility toggle, and demo account quick-fill.
  - `frontend/index.html`: Three-section ChatGPT-style layout (collapsible sidebar with searchable history, main chat area with Markdown/Highlight.js/Chart.js rendering, floating auto-expanding composer with `📎` attachment and drag-and-drop).
  - `frontend/dashboard.html`: Role-aware dashboard rendering Faculty analytics/CRUD/approvals or Student personal stats/ML predictions.
- **Styling & Scripts**: `frontend/style.css` (CSS variables for Light/Dark themes) and `frontend/script.js` (Fetch API calls, Lucide icons, Chart.js, toast notifications).

## 2. Backend Architecture
- **Entry Point**: `backend/app.py` initializes SQLite (`seed_sample_data()`), syncs `documents/knowledge_base/` (`sync_knowledge_base()`), and serves both static frontend files and `/api/*` JSON endpoints.
- **Modular Layers**:
  - **Auth & RBAC**: `backend/auth.py`
  - **Academic CRUD**: `backend/student.py`, `backend/attendance.py`, `backend/marks.py`
  - **Analytics & ML**: `backend/analysis.py`, `backend/prediction.py`
  - **RAG & Structured Q&A**: `backend/embeddings.py`, `backend/rag.py`, `backend/structured_qa.py`, `backend/knowledge_base.py`
  - **AI Orchestration**: `backend/chatbot.py`

## 3. Database & Vector Store Architecture
- **Relational (SQLite)**: `studentbot.db` managed by `backend/database.py` with `PRAGMA foreign_keys = ON` and `sqlite3.Row` factory.
- **Vector Store (ChromaDB)**: `vector_store/` managed by `backend/embeddings.py` using `chromadb.PersistentClient` and `LocalHashEmbeddingFunction` (128-dim offline bag-of-words hash embedding, cosine space).

## 4. AI & ML Architecture
- **LLM**: Google Gemini (`gemini-3.5-flash-lite` configurable via `GEMINI_MODEL` in `.env`) called via `google-genai` `client.models.generate_content()`.
- **Query Router**: `classify_intents()` in `backend/chatbot.py` routes queries to `attendance`, `marks`, `analysis`, `prediction`, `class_analytics`, `rag`, `strict_doc_only`, or `general`.
- **ML Prediction**: `backend/prediction.py` trains regression models on 300 synthetic student records (`attendance_pct`, `previous_exam_mark`, `internal_mark`, `assignment_score` -> `future_score`). Because Windows Application Control blocks `sklearn` Cython `.pyd` DLLs on this host, `prediction.py` automatically falls back to `NumpyLinearRegressor` (pure-NumPy OLS).
