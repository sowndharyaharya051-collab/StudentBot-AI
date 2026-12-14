# Viva Questions and Answers (30 Questions)

1. **What is StudentBot AI?**  
   An AI-powered academic management, analytics, and hybrid RAG chatbot built with Flask, SQLite, Pandas, ChromaDB, and Google Gemini.
2. **Which LLM model is used?**  
   `gemini-3.5-flash-lite` via the `google-genai` SDK, configurable through `GEMINI_MODEL` in `.env`.
3. **Why did you use `gemini-3.5-flash-lite` instead of `gemini-2.5-flash`?**  
   `gemini-2.5-flash` returned `404 NOT_FOUND` for new API accounts; `gemini-3.5-flash-lite` is available and supported.
4. **How are passwords stored?**  
   Hashed using `werkzeug.security.generate_password_hash` and verified with `check_password_hash`.
5. **How do you prevent students from viewing other students' data?**  
   Every protected endpoint checks `session["role"]` and `can_access_student(register_number)` in `backend/auth.py`.
6. **How does student registration approval work?**  
   New student accounts verify the `register_number` against `students`, start with `status='pending'`, and cannot log in (`403`) until faculty approves them.
7. **What is RAG?**  
   Retrieval-Augmented Generation: extracting text from documents, chunking it, storing embeddings in ChromaDB, and passing relevant chunks to Gemini.
8. **Which document formats are supported?**  
   Unstructured: `.pdf`, `.docx`, `.txt`. Structured: `.csv`, `.xlsx`.
9. **How are PDFs processed?**  
   Using `pypdf.PdfReader` page by page, preserving page numbers for citations.
10. **How are DOCX and Excel files processed?**  
    `.docx` via `python-docx`; `.csv` and `.xlsx` via `pandas` and `openpyxl`.
11. **What embedding function does ChromaDB use?**  
    `LocalHashEmbeddingFunction` (128-dim offline bag-of-words hash embedding) in `backend/embeddings.py` so it works offline without external model downloads.
12. **What is the chunk size and overlap?**  
    600 characters per chunk with 100 characters overlap (`backend/rag.py`).
13. **How do you prevent duplicate indexing in `documents/knowledge_base/`?**  
    By computing each file's SHA-256 hash and comparing it against `knowledge_base_files.file_hash` in SQLite.
14. **How does ChromaDB isolate private user uploads from shared documents?**  
    Personal uploads store `user_id` in metadata; shared knowledge base files store `user_id: "global"`. Queries filter with `{"user_id": {"$in": [str(user_id), "global"]}}`.
15. **What is Hybrid RAG in this project?**  
    Combining ChromaDB vector search for unstructured documents with Pandas DataFrame analysis for structured CSV/Excel datasets.
16. **How does the chatbot answer questions about a specific student in an uploaded CSV?**  
    `find_matching_rows()` in `backend/structured_qa.py` performs case-insensitive token matching across columns and extracts the exact row.
17. **How does the chatbot handle follow-up questions like "How can he improve?"**  
    `_get_previous_user_message(session_id)` in `backend/chatbot.py` passes the prior message as `fallback_query` to `build_structured_context_and_chart()`.
18. **How does intelligent query routing work?**  
    `classify_intents()` inspects keywords to route between `attendance`, `marks`, `analysis`, `prediction`, `class_analytics`, `rag`, `strict_doc_only`, and `general`.
19. **What happens when a user asks a general question like "What is Machine Learning?"**  
    It routes to `general`, skips RAG, and lets Gemini answer from general academic knowledge.
20. **What happens when a user asks "only from" a document?**  
    `strict_doc_only` mode instructs Gemini not to use external knowledge if no relevant chunks match.
21. **How is attendance percentage calculated?**  
    `(present / total_classes) * 100`, with `classes_needed_for_target()` computing `ceil((target * total - 100 * present) / (100 - target))`.
22. **How does the ML prediction module work?**  
    `backend/prediction.py` trains regression on 300 synthetic records (`attendance_pct`, `previous_exam_mark`, `internal_mark`, `assignment_score`) using `NumpyLinearRegressor` (OLS fallback when `sklearn` DLLs are blocked).
23. **Are ML predictions guaranteed?**  
    No; they are clearly labeled as demonstration estimates trained on synthetic data.
24. **How are charts generated?**  
    Backend returns `chart_data` (`labels`, `values`, `title`), and `frontend/script.js` renders them using `Chart.js`.
25. **How is SQL injection prevented?**  
    All SQLite queries use parameterized `?` placeholders; the LLM never generates raw SQL.
26. **How is prompt injection from uploaded documents mitigated?**  
    Retrieved chunks are delimited as untrusted reference data in the prompt.
27. **Where is chat history stored?**  
    In SQLite tables `chat_sessions` and `chat_messages`.
28. **How are API keys protected?**  
    Stored in `.env`, loaded via `python-dotenv`, and excluded via `.gitignore`.
29. **How many automated tests exist?**  
    12 tests in `tests/test_studentbot.py`, all passing.
30. **What is a key limitation of the current system?**  
    `LocalHashEmbeddingFunction` uses lexical hashing rather than semantic embeddings, and the ML model uses synthetic training data.
