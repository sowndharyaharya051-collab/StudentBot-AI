# Database Documentation

- **Database Engine**: SQLite 3
- **File Location**: `studentbot.db` (configurable via `STUDENTBOT_DB_PATH`)
- **Schema & Migrations**: `backend/database.py` (`create_table()`, `seed_sample_data()`)

## Tables

1. **`users`**: `id` (PK), `username` (UNIQUE), `password_hash`, `role` (`'faculty'` | `'student'`), `full_name`, `register_number` (UNIQUE), `department`, `year`, `semester`, `status` (`'pending'` | `'approved'` | `'rejected'`), `created_at`.
2. **`students`**: `id` (PK), `name`, `register_number` (UNIQUE), `department`, `year`, `semester`, `email`, `created_at`.
3. **`subjects`**: `id` (PK), `code` (UNIQUE), `name`, `department`, `semester`, `max_internal_marks`, `pass_mark`.
4. **`attendance`**: `id` (PK), `register_number` (FK -> `students.register_number` ON DELETE CASCADE), `subject`, `date`, `status` (`'Present'` | `'Absent'`), `recorded_by`, `created_at`.
5. **`marks`**: `id` (PK), `register_number` (FK -> `students.register_number` ON DELETE CASCADE), `subject`, `internal_mark`, `max_marks`, `assessment_type`, `assignment_score`, `previous_exam_mark`, `updated_at`.
6. **`chat_sessions`**: `id` (PK), `user_id` (FK -> `users.id` ON DELETE CASCADE), `title`, `created_at`.
7. **`chat_messages`**: `id` (PK), `session_id` (FK -> `chat_sessions.id` ON DELETE CASCADE), `sender` (`'user'` | `'bot'`), `message`, `metadata_json`, `created_at`.
8. **`documents`**: `id` (PK), `filename`, `original_name`, `uploaded_by`, `chunk_count`, `uploaded_at`.
9. **`user_files`**: `id` (PK), `user_id` (FK -> `users.id` ON DELETE CASCADE), `session_id`, `filename`, `original_name`, `file_type` (`'structured'` | `'unstructured'`), `file_path`, `metadata_json`, `uploaded_at`.
10. **`knowledge_base_files`**: `id` (PK), `filename` (UNIQUE), `file_hash`, `file_type`, `status`, `chunk_count`, `error_message`, `updated_at`.
11. **`settings`**: `key` (PK), `value` (`attendance_threshold=75.0`, `max_internal_marks=100.0`, `pass_mark=40.0`).

## ER Diagram

```mermaid
erDiagram
    USERS ||--o{ CHAT_SESSIONS : has
    CHAT_SESSIONS ||--o{ CHAT_MESSAGES : contains
    USERS ||--o{ USER_FILES : uploads
    STUDENTS ||--o{ ATTENDANCE : records
    STUDENTS ||--o{ MARKS : scores
```
