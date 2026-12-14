# Feature Status Report

## 1. Implemented and Verified (Automated + Live Tests)
- **Authentication & RBAC** (`backend/auth.py`): Password hashing, session login/logout, `@role_required`, `can_access_student()`.
- **Student Registration & Faculty Approval** (`backend/auth.py`, `frontend/login.html`, `frontend/dashboard.html`): Register number verification, `pending` status, faculty approve/reject.
- **Student, Attendance & Marks CRUD** (`backend/student.py`, `backend/attendance.py`, `backend/marks.py`): Validation, duplicate prevention, subject-wise %, classes-needed math.
- **Pandas & NumPy Analytics** (`backend/analysis.py`): Student strengths/weaknesses and class-level support list.
- **Hybrid RAG & Structured Q&A** (`backend/rag.py`, `backend/structured_qa.py`, `backend/knowledge_base.py`): PDF/DOCX/TXT ChromaDB indexing, CSV/XLSX Pandas analysis, Kavin dataset row matching, follow-up context, and `documents/knowledge_base/` SHA-256 auto-sync.
- **Gemini AI Chatbot & Routing** (`backend/chatbot.py`): `gemini-3.5-flash-lite` integration, general academic fallback, strict document-only mode, and live citation verification with `CCS336-CSM_updated.pdf`.
- **Automated Test Suite** (`tests/test_studentbot.py`): 12/12 tests passing.

## 2. Prototype / Demonstration
- **ML Performance Prediction** (`backend/prediction.py`): Trained on 300 synthetic student records using `NumpyLinearRegressor` (because Windows Application Control blocks `sklearn` Cython `.pyd` DLLs on this host). Clearly labeled as a demonstration estimate.

## 3. Implemented but Not Visually Verified via Automated Browser
- **Frontend UI Redesign** (`frontend/*.html`, `frontend/style.css`, `frontend/script.js`): Implemented and served at `http://127.0.0.1:5000`, but automated Chrome DevTools screenshot verification could not connect because Chrome remote debugging was not enabled.
