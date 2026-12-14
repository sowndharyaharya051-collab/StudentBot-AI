import os
import sqlite3
from werkzeug.security import generate_password_hash

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("STUDENTBOT_DB_PATH", os.path.join(BASE_DIR, "studentbot.db"))


def get_connection():
    """Return a SQLite connection with Row factory and foreign keys enabled."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _add_column_if_missing(cursor, table, column, definition):
    cursor.execute(f"PRAGMA table_info({table})")
    existing = {row[1] for row in cursor.fetchall()}
    if column not in existing:
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")


def create_table():
    """Create all application tables and migrate existing tables safely."""
    conn = get_connection()
    cursor = conn.cursor()

    # Users table for authentication & RBAC
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('faculty', 'student')),
            full_name TEXT NOT NULL,
            register_number TEXT UNIQUE,
            department TEXT,
            year INTEGER,
            semester INTEGER,
            status TEXT NOT NULL DEFAULT 'approved' CHECK(status IN ('pending', 'approved', 'rejected')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    _add_column_if_missing(cursor, "users", "year", "INTEGER")
    _add_column_if_missing(cursor, "users", "semester", "INTEGER")
    _add_column_if_missing(cursor, "users", "status", "TEXT NOT NULL DEFAULT 'approved'")

    # Students table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS students (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            register_number TEXT UNIQUE NOT NULL,
            department TEXT,
            year INTEGER,
            semester INTEGER DEFAULT 1,
            email TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    _add_column_if_missing(cursor, "students", "semester", "INTEGER DEFAULT 1")
    _add_column_if_missing(cursor, "students", "email", "TEXT")
    _add_column_if_missing(cursor, "students", "created_at", "TIMESTAMP")

    # Subjects table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            code TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            department TEXT,
            semester INTEGER DEFAULT 1,
            max_internal_marks REAL DEFAULT 100.0,
            pass_mark REAL DEFAULT 40.0
        )
    """)

    # Attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_number TEXT NOT NULL,
            subject TEXT NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
            recorded_by TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (register_number)
                REFERENCES students(register_number) ON DELETE CASCADE
        )
    """)
    _add_column_if_missing(cursor, "attendance", "recorded_by", "TEXT")
    _add_column_if_missing(cursor, "attendance", "created_at", "TIMESTAMP")

    # Internal Marks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS marks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            register_number TEXT NOT NULL,
            subject TEXT NOT NULL,
            internal_mark REAL NOT NULL,
            max_marks REAL DEFAULT 100.0,
            assessment_type TEXT DEFAULT 'Internal',
            assignment_score REAL DEFAULT 0.0,
            previous_exam_mark REAL DEFAULT 0.0,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (register_number)
                REFERENCES students(register_number) ON DELETE CASCADE
        )
    """)
    _add_column_if_missing(cursor, "marks", "max_marks", "REAL DEFAULT 100.0")
    _add_column_if_missing(cursor, "marks", "assessment_type", "TEXT DEFAULT 'Internal'")
    _add_column_if_missing(cursor, "marks", "assignment_score", "REAL DEFAULT 0.0")
    _add_column_if_missing(cursor, "marks", "previous_exam_mark", "REAL DEFAULT 0.0")
    _add_column_if_missing(cursor, "marks", "updated_at", "TIMESTAMP")

    # Chat sessions & messages
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT DEFAULT 'New Chat',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id INTEGER NOT NULL,
            sender TEXT NOT NULL CHECK(sender IN ('user', 'bot')),
            message TEXT NOT NULL,
            metadata_json TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
        )
    """)

    # Uploaded academic documents metadata
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            uploaded_by TEXT,
            chunk_count INTEGER DEFAULT 0,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Per-user chat file attachments (isolated by user_id and session_id)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            session_id INTEGER,
            filename TEXT NOT NULL,
            original_name TEXT NOT NULL,
            file_type TEXT NOT NULL CHECK(file_type IN ('structured', 'unstructured')),
            file_path TEXT NOT NULL,
            metadata_json TEXT,
            uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    """)

    # Automatic knowledge base folder index tracking
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS knowledge_base_files (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT UNIQUE NOT NULL,
            file_hash TEXT NOT NULL,
            file_type TEXT NOT NULL CHECK(file_type IN ('structured', 'unstructured')),
            status TEXT NOT NULL DEFAULT 'indexed',
            chunk_count INTEGER DEFAULT 0,
            error_message TEXT,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Configurable system settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS settings (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        )
    """)
    defaults = [
        ("attendance_threshold", "75.0"),
        ("max_internal_marks", "100.0"),
        ("pass_mark", "40.0"),
    ]
    cursor.executemany(
        "INSERT OR IGNORE INTO settings (key, value) VALUES (?, ?)", defaults
    )

    conn.commit()
    conn.close()


def get_setting(key, default=None):
    conn = get_connection()
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    conn.close()
    return row["value"] if row else default


def set_setting(key, value):
    conn = get_connection()
    conn.execute(
        "INSERT OR REPLACE INTO settings (key, value) VALUES (?, ?)",
        (key, str(value)),
    )
    conn.commit()
    conn.close()


def seed_sample_data():
    """Seed fictional students, subjects, attendance, marks, and demo users if empty."""
    create_table()
    conn = get_connection()
    cursor = conn.cursor()

    # Seed users if none exist
    user_count = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    if user_count == 0:
        demo_users = [
            (
                "faculty1",
                generate_password_hash("Faculty@123"),
                "faculty",
                "Dr. Priya Nair",
                None,
                "Artificial Intelligence",
            ),
            (
                "student101",
                generate_password_hash("Student@123"),
                "student",
                "Arun Kumar",
                "101",
                "Artificial Intelligence",
            ),
            (
                "student102",
                generate_password_hash("Student@123"),
                "student",
                "Divya Sharma",
                "102",
                "Artificial Intelligence",
            ),
            (
                "student103",
                generate_password_hash("Student@123"),
                "student",
                "Karthik Raja",
                "103",
                "Computer Science",
            ),
        ]
        cursor.executemany(
            """
            INSERT INTO users (username, password_hash, role, full_name, register_number, department)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            demo_users,
        )

    # Seed students (insert missing sample students without overwriting existing ones)
    fictional_students = [
        ("Arun Kumar", "101", "Artificial Intelligence", 3, 5, "arun.101@example.edu"),
        ("Divya Sharma", "102", "Artificial Intelligence", 3, 5, "divya.102@example.edu"),
        ("Karthik Raja", "103", "Computer Science", 2, 3, "karthik.103@example.edu"),
        ("Meena Devi", "104", "Artificial Intelligence", 3, 5, "meena.104@example.edu"),
        ("Vikram Singh", "105", "Data Science", 2, 4, "vikram.105@example.edu"),
    ]
    cursor.executemany(
        """
        INSERT OR IGNORE INTO students (name, register_number, department, year, semester, email)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        fictional_students,
    )

    # Seed subjects if none exist
    subj_count = cursor.execute("SELECT COUNT(*) FROM subjects").fetchone()[0]
    if subj_count == 0:
        subjects = [
            ("AI301", "Python", "Artificial Intelligence", 5, 100.0, 40.0),
            ("AI302", "Machine Learning", "Artificial Intelligence", 5, 100.0, 40.0),
            ("AI303", "Database Management Systems", "Artificial Intelligence", 5, 100.0, 40.0),
            ("AI304", "Data Structures", "Computer Science", 3, 100.0, 40.0),
            ("AI305", "Mathematics for AI", "Artificial Intelligence", 5, 100.0, 40.0),
        ]
        cursor.executemany(
            """
            INSERT INTO subjects (code, name, department, semester, max_internal_marks, pass_mark)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            subjects,
        )

    # Seed attendance if none exist
    att_count = cursor.execute("SELECT COUNT(*) FROM attendance").fetchone()[0]
    if att_count == 0:
        dates = [
            "2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04",
            "2026-12-05", "2026-12-08", "2026-12-09", "2026-12-10",
        ]
        att_rows = []
        patterns = {
            "101": {
                "Python": ["Present", "Present", "Present", "Present", "Present", "Present", "Absent", "Present"],
                "Machine Learning": ["Present", "Absent", "Present", "Absent", "Present", "Present", "Absent", "Present"],
                "Database Management Systems": ["Present", "Present", "Absent", "Present", "Present", "Present", "Present", "Present"],
            },
            "102": {
                "Python": ["Present", "Present", "Present", "Present", "Present", "Present", "Present", "Present"],
                "Machine Learning": ["Present", "Present", "Present", "Absent", "Present", "Present", "Present", "Present"],
                "Database Management Systems": ["Present", "Present", "Present", "Present", "Absent", "Present", "Present", "Present"],
            },
            "103": {
                "Data Structures": ["Absent", "Present", "Absent", "Absent", "Present", "Present", "Absent", "Present"],
                "Python": ["Present", "Absent", "Present", "Present", "Absent", "Present", "Present", "Absent"],
            },
            "104": {
                "Python": ["Present", "Present", "Present", "Present", "Present", "Absent", "Present", "Present"],
                "Mathematics for AI": ["Present", "Absent", "Absent", "Present", "Absent", "Present", "Present", "Absent"],
            },
            "105": {
                "Python": ["Present", "Present", "Absent", "Present", "Present", "Present", "Present", "Absent"],
                "Machine Learning": ["Present", "Present", "Present", "Present", "Absent", "Present", "Present", "Present"],
            },
        }
        for reg, subjs in patterns.items():
            for subj, statuses in subjs.items():
                for d, st in zip(dates, statuses):
                    att_rows.append((reg, subj, d, st, "faculty1"))
        cursor.executemany(
            """
            INSERT INTO attendance (register_number, subject, date, status, recorded_by)
            VALUES (?, ?, ?, ?, ?)
            """,
            att_rows,
        )

    # Seed marks if none exist
    marks_count = cursor.execute("SELECT COUNT(*) FROM marks").fetchone()[0]
    if marks_count == 0:
        sample_marks = [
            ("101", "Python", 82.0, 100.0, "Internal", 85.0, 78.0),
            ("101", "Machine Learning", 48.0, 100.0, "Internal", 55.0, 52.0),
            ("101", "Database Management Systems", 74.0, 100.0, "Internal", 76.0, 70.0),
            ("102", "Python", 91.0, 100.0, "Internal", 92.0, 88.0),
            ("102", "Machine Learning", 86.0, 100.0, "Internal", 84.0, 82.0),
            ("102", "Database Management Systems", 79.0, 100.0, "Internal", 80.0, 75.0),
            ("103", "Data Structures", 36.0, 100.0, "Internal", 40.0, 38.0),
            ("103", "Python", 58.0, 100.0, "Internal", 60.0, 55.0),
            ("104", "Python", 77.0, 100.0, "Internal", 78.0, 74.0),
            ("104", "Mathematics for AI", 39.0, 100.0, "Internal", 45.0, 42.0),
            ("105", "Python", 69.0, 100.0, "Internal", 72.0, 68.0),
            ("105", "Machine Learning", 75.0, 100.0, "Internal", 78.0, 73.0),
        ]
        cursor.executemany(
            """
            INSERT INTO marks (register_number, subject, internal_mark, max_marks, assessment_type, assignment_score, previous_exam_mark)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            sample_marks,
        )

    conn.commit()
    conn.close()


if __name__ == "__main__":
    seed_sample_data()
    print("Database initialized and sample data seeded successfully!")
