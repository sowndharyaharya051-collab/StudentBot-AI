# Presentation Script & Live Demo Guide

## 1. Two-Minute Presentation Speech
"Good morning, everyone. Today I am presenting **StudentBot AI**, an intelligent academic management and hybrid RAG chatbot platform built using Python, Flask, SQLite, Pandas, ChromaDB, and Google Gemini.

In colleges, student attendance, internal marks, and syllabus documents are scattered across different files. StudentBot AI brings them into one secure, role-based platform for **Faculty** and **Students**.

Students can log in—after faculty approval—to check their attendance percentage, internal marks, personalized study plans, and demonstration ML performance predictions. They can also ask natural-language questions about uploaded PDFs, DOCX notes, or CSV/Excel sheets.

Under the hood, our **intelligent query router** classifies each question: student record queries use parameterized SQLite queries, spreadsheets use Pandas, academic documents use ChromaDB RAG with page citations, and general questions use Gemini's general knowledge. All 12 automated tests and live API checks are passing. Thank you!"

## 2. Step-by-Step Live Demonstration Procedure
1. **Start Server**: Run `.\venv\Scripts\python.exe backend/app.py` and open `http://127.0.0.1:5000/login.html`.
2. **Student Registration & Approval**:
   - Click **Create Account**, register a student (e.g., Reg No `104`), and show that login is blocked (`pending`).
   - Click **Faculty Demo** (`faculty1`), log in, go to **Dashboard**, and click **Approve**.
3. **Faculty Dashboard**:
   - Show Total Students, Average Attendance, Chart.js graphs, and **Knowledge Base Management** (`CCS336-CSM_updated.pdf` indexed).
4. **Chatbot & Hybrid RAG**:
   - Ask `"What is Machine Learning?"` (general knowledge).
   - Ask `"Explain cloud security from CCS336-CSM_updated.pdf"` (RAG with page citations).
   - Attach a CSV file using `📎` and ask `"Suggest a study plan for Kavin"` (Pandas row matching + Chart.js).
5. **Student RBAC**:
   - Log in as `student101` and show that personal data is visible while other students' records are protected.
