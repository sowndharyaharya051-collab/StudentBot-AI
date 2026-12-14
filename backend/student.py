import sqlite3
try:
    from backend.database import get_connection
except ImportError:
    from database import get_connection


def _validate_student_fields(name, register_number, department, year, semester=1):
    if not name or not str(name).strip():
        return False, "Student name is required."
    if not register_number or not str(register_number).strip():
        return False, "Register number is required."
    if year is not None:
        try:
            y = int(year)
            if y < 1 or y > 6:
                return False, "Year must be between 1 and 6."
        except (ValueError, TypeError):
            return False, "Year must be a valid integer."
    if semester is not None:
        try:
            s = int(semester)
            if s < 1 or s > 12:
                return False, "Semester must be between 1 and 12."
        except (ValueError, TypeError):
            return False, "Semester must be a valid integer."
    return True, None


def add_student(name, register_number, department=None, year=1, semester=1, email=None):
    """Create a new student record with validation and duplicate prevention."""
    valid, err = _validate_student_fields(name, register_number, department, year, semester)
    if not valid:
        return {"success": False, "error": err}

    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO students (name, register_number, department, year, semester, email)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                name.strip(),
                str(register_number).strip(),
                department.strip() if department else None,
                int(year) if year is not None else 1,
                int(semester) if semester is not None else 1,
                email.strip() if email else None,
            ),
        )
        conn.commit()
        return {"success": True, "message": "Student added successfully.", "register_number": str(register_number).strip()}
    except sqlite3.IntegrityError:
        return {"success": False, "error": f"Student with register number '{register_number}' already exists."}
    finally:
        conn.close()


def view_students(department=None):
    """Return all students, optionally filtered by department."""
    conn = get_connection()
    try:
        if department:
            rows = conn.execute(
                "SELECT * FROM students WHERE department = ? ORDER BY register_number",
                (department,),
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM students ORDER BY register_number").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_student(register_number):
    """Return a single student by register number, or None."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM students WHERE register_number = ?",
            (str(register_number).strip(),),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def update_student(register_number, name=None, department=None, year=None, semester=None, email=None):
    """Update an existing student record."""
    existing = get_student(register_number)
    if not existing:
        return {"success": False, "error": f"Student '{register_number}' not found."}

    new_name = name.strip() if name is not None else existing["name"]
    new_dept = department.strip() if department is not None else existing["department"]
    new_year = year if year is not None else existing["year"]
    new_sem = semester if semester is not None else existing["semester"]
    new_email = email.strip() if email is not None else existing["email"]

    valid, err = _validate_student_fields(new_name, register_number, new_dept, new_year, new_sem)
    if not valid:
        return {"success": False, "error": err}

    conn = get_connection()
    try:
        conn.execute(
            """
            UPDATE students
            SET name = ?, department = ?, year = ?, semester = ?, email = ?
            WHERE register_number = ?
            """,
            (new_name, new_dept, int(new_year), int(new_sem), new_email, str(register_number).strip()),
        )
        conn.commit()
        return {"success": True, "message": "Student updated successfully."}
    finally:
        conn.close()


def delete_student(register_number):
    """Delete a student record by register number."""
    conn = get_connection()
    try:
        cur = conn.execute(
            "DELETE FROM students WHERE register_number = ?",
            (str(register_number).strip(),),
        )
        conn.commit()
        if cur.rowcount == 0:
            return {"success": False, "error": f"Student '{register_number}' not found."}
        return {"success": True, "message": "Student deleted successfully."}
    finally:
        conn.close()
