# API Documentation

All endpoints are implemented in `backend/app.py`. Protected endpoints use session cookies and return `401` if unauthenticated or `403` if unauthorized.

## 1. Authentication

| Method | Endpoint | Access | Purpose | Source Function |
| :--- | :--- | :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Public | Register student account (sets `status='pending'`) | `api_register()` |
| `POST` | `/api/auth/login` | Public | Authenticate user and start session | `api_login()` |
| `POST` | `/api/auth/logout` | Public | Clear session | `api_logout()` |
| `GET` | `/api/auth/me` | Logged-in | Get current user profile | `api_me()` |
| `GET` | `/api/auth/pending` | Faculty | List pending student registrations | `api_pending_registrations()` |
| `POST` | `/api/auth/approve/<user_id>` | Faculty | Approve or reject a pending student | `api_review_registration()` |

## 2. Student, Attendance & Marks Management

| Method | Endpoint | Access | Purpose | Source Function |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/students` | Faculty | List all students | `api_list_students()` |
| `POST` | `/api/students` | Faculty | Add a new student | `api_add_student()` |
| `GET` | `/api/students/<reg_no>` | Faculty or Own Student | Get student details | `api_get_student()` |
| `PUT` | `/api/students/<reg_no>` | Faculty | Update student details | `api_update_student()` |
| `DELETE` | `/api/students/<reg_no>` | Faculty | Delete student | `api_delete_student()` |
| `POST` | `/api/attendance` | Faculty | Mark/update attendance | `api_mark_attendance()` |
| `GET` | `/api/attendance/<reg_no>` | Faculty or Own Student | Get attendance summary & alerts | `api_get_attendance()` |
| `POST` | `/api/marks` | Faculty | Add/update internal marks | `api_add_marks()` |
| `GET` | `/api/marks/<reg_no>` | Faculty or Own Student | Get marks summary | `api_get_marks()` |

## 3. Analytics, ML Prediction, Documents & Chat

| Method | Endpoint | Access | Purpose | Source Function |
| :--- | :--- | :--- | :--- | :--- |
| `GET` | `/api/analysis/student/<reg_no>` | Faculty or Own Student | Student strengths, weaknesses, recommendations | `api_student_analysis()` |
| `GET` | `/api/analysis/class` | Faculty | Class/department analytics & support list | `api_class_analysis()` |
| `GET` | `/api/predict/<reg_no>` | Faculty or Own Student | Demonstration ML performance prediction | `api_predict()` |
| `GET` | `/api/documents` | Logged-in | List uploaded academic documents | `api_list_documents()` |
| `POST` | `/api/documents/upload` | Faculty | Upload PDF/TXT/DOCX to global RAG | `api_upload_document()` |
| `GET` | `/api/knowledge-base` | Faculty | List `documents/knowledge_base/` index status | `api_list_knowledge_base()` |
| `POST` | `/api/knowledge-base/sync` | Faculty | Trigger knowledge base sync | `api_sync_knowledge_base()` |
| `POST` | `/api/chat/upload` | Logged-in | Upload CSV/XLSX/PDF/TXT/DOCX to chat session | `api_chat_upload()` |
| `GET` | `/api/chat/sessions` | Logged-in | List user's chat sessions | `api_list_sessions()` |
| `POST` | `/api/chat/sessions` | Logged-in | Create new chat session | `api_create_session()` |
| `GET` | `/api/chat/sessions/<id>` | Own User | Get messages for a chat session | `api_get_session_messages()` |
| `POST` | `/api/chat` | Logged-in | Send message to StudentBot AI | `api_chat()` |
