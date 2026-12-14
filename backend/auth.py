import sqlite3
from functools import wraps
from flask import session, jsonify
from werkzeug.security import generate_password_hash, check_password_hash

try:
    from backend.database import get_connection
except ImportError:
    from database import get_connection


def register_user(
    username,
    password,
    role,
    full_name,
    register_number=None,
    department=None,
    year=None,
    semester=None,
    confirm_password=None,
):
    """Register a new user. Student accounts require an existing student record and faculty approval."""
    if not username or not password or not full_name:
        return {"success": False, "error": "Username, password, and full name are required."}
    if role not in ("faculty", "student"):
        return {"success": False, "error": "Role must be 'faculty' or 'student'."}
    if len(password) < 6:
        return {"success": False, "error": "Password must be at least 6 characters long."}
    if confirm_password is not None and password != confirm_password:
        return {"success": False, "error": "Passwords do not match."}

    reg_clean = str(register_number).strip() if register_number else None
    if role == "student":
        if not reg_clean:
            return {"success": False, "error": "Register number is required for student accounts."}
        if not department or not str(department).strip():
            return {"success": False, "error": "Department is required."}

    conn = get_connection()
    try:
        if role == "student":
            student_row = conn.execute(
                "SELECT 1 FROM students WHERE register_number = ?",
                (reg_clean,),
            ).fetchone()
            if not student_row:
                return {
                    "success": False,
                    "error": f"Register number '{reg_clean}' not found in student records. Contact faculty.",
                }

        status = "pending" if role == "student" else "approved"
        conn.execute(
            """
            INSERT INTO users (username, password_hash, role, full_name, register_number, department, year, semester, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                username.strip(),
                generate_password_hash(password),
                role,
                full_name.strip(),
                reg_clean,
                department.strip() if department else None,
                int(year) if year else None,
                int(semester) if semester else None,
                status,
            ),
        )
        conn.commit()
        msg = (
            "Registration submitted! Awaiting faculty approval."
            if status == "pending"
            else "User registered successfully."
        )
        return {"success": True, "message": msg, "status": status}
    except sqlite3.IntegrityError:
        return {"success": False, "error": "Username or register number already exists."}
    finally:
        conn.close()


def authenticate_user(username, password):
    """Verify username, password, and approval status."""
    if not username or not password:
        return None
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ?",
            (username.strip(),),
        ).fetchone()
        if row and check_password_hash(row["password_hash"], password):
            status = row["status"] if "status" in row.keys() else "approved"
            if status == "pending":
                return {"error": "Account is pending faculty approval.", "status_code": 403}
            if status == "rejected":
                return {"error": "Account registration was rejected.", "status_code": 403}
            return {
                "id": row["id"],
                "username": row["username"],
                "role": row["role"],
                "full_name": row["full_name"],
                "register_number": row["register_number"],
                "department": row["department"],
                "year": row["year"] if "year" in row.keys() else None,
                "semester": row["semester"] if "semester" in row.keys() else None,
            }
        return None
    finally:
        conn.close()


def list_pending_registrations():
    """Return all student registrations awaiting faculty approval."""
    conn = get_connection()
    try:
        rows = conn.execute(
            """
            SELECT id, username, full_name, register_number, department, year, semester, created_at
            FROM users
            WHERE role = 'student' AND status = 'pending'
            ORDER BY created_at DESC
            """
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def review_registration(user_id, action):
    """Approve or reject a pending student registration."""
    if action not in ("approve", "reject"):
        return {"success": False, "error": "Action must be 'approve' or 'reject'."}
    new_status = "approved" if action == "approve" else "rejected"
    conn = get_connection()
    try:
        cur = conn.execute(
            "UPDATE users SET status = ? WHERE id = ? AND role = 'student'",
            (new_status, user_id),
        )
        conn.commit()
        if cur.rowcount == 0:
            return {"success": False, "error": "Pending student user not found."}
        return {"success": True, "message": f"Student registration {new_status}."}
    finally:
        conn.close()


def get_user_by_id(user_id):
    """Fetch user profile by ID."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, username, role, full_name, register_number, department, year, semester FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def login_required(f):
    """Decorator to require an authenticated session."""
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"success": False, "error": "Authentication required."}), 401
        return f(*args, **kwargs)
    return decorated


def role_required(*roles):
    """Decorator to enforce role-based access control."""
    def decorator(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if "user_id" not in session:
                return jsonify({"success": False, "error": "Authentication required."}), 401
            if session.get("role") not in roles:
                return jsonify({"success": False, "error": "Forbidden: insufficient permissions."}), 403
            return f(*args, **kwargs)
        return decorated
    return decorator


def can_access_student(register_number):
    """Return True if current session user is faculty or the matching student."""
    role = session.get("role")
    if role == "faculty":
        return True
    if role == "student":
        return str(session.get("register_number")) == str(register_number).strip()
    return False
