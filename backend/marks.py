try:
    from backend.database import get_connection, get_setting
except ImportError:
    from database import get_connection, get_setting


def add_or_update_marks(
    register_number,
    subject,
    internal_mark,
    max_marks=None,
    assessment_type="Internal",
    assignment_score=0.0,
    previous_exam_mark=0.0,
):
    """Add or update internal marks for a student and subject."""
    if max_marks is None:
        max_marks = float(get_setting("max_internal_marks", 100.0))

    try:
        mark_val = float(internal_mark)
        max_val = float(max_marks)
        assign_val = float(assignment_score or 0.0)
        prev_val = float(previous_exam_mark or 0.0)
    except (ValueError, TypeError):
        return {"success": False, "error": "Marks must be numeric values."}

    if mark_val < 0 or mark_val > max_val:
        return {"success": False, "error": f"Internal mark must be between 0 and {max_val}."}

    conn = get_connection()
    try:
        student = conn.execute(
            "SELECT 1 FROM students WHERE register_number = ?",
            (str(register_number).strip(),),
        ).fetchone()
        if not student:
            return {"success": False, "error": f"Student '{register_number}' does not exist."}

        existing = conn.execute(
            "SELECT id FROM marks WHERE register_number = ? AND subject = ? AND assessment_type = ?",
            (str(register_number).strip(), subject.strip(), assessment_type),
        ).fetchone()

        if existing:
            conn.execute(
                """
                UPDATE marks
                SET internal_mark = ?, max_marks = ?, assignment_score = ?, previous_exam_mark = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (mark_val, max_val, assign_val, prev_val, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO marks (register_number, subject, internal_mark, max_marks, assessment_type, assignment_score, previous_exam_mark)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (str(register_number).strip(), subject.strip(), mark_val, max_val, assessment_type, assign_val, prev_val),
            )
        conn.commit()
        return {"success": True, "message": "Internal marks saved successfully."}
    finally:
        conn.close()


def view_marks(register_number):
    """Return all marks records for a student."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM marks WHERE register_number = ? ORDER BY subject",
            (str(register_number).strip(),),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_marks_summary(register_number, pass_mark=None):
    """Compute average, highest, lowest marks, and subjects needing improvement."""
    if pass_mark is None:
        pass_mark = float(get_setting("pass_mark", 40.0))

    records = view_marks(register_number)
    if not records:
        return {
            "register_number": register_number,
            "pass_mark": pass_mark,
            "average": 0.0,
            "highest": None,
            "lowest": None,
            "subjects_needing_improvement": [],
            "records": [],
        }

    marks_list = [r["internal_mark"] for r in records]
    avg = round(sum(marks_list) / len(marks_list), 2)
    highest = max(records, key=lambda r: r["internal_mark"])
    lowest = min(records, key=lambda r: r["internal_mark"])
    weak = [
        r for r in records if r["internal_mark"] < max(pass_mark, 60.0)
    ]

    return {
        "register_number": register_number,
        "pass_mark": pass_mark,
        "average": avg,
        "highest": {"subject": highest["subject"], "mark": highest["internal_mark"]},
        "lowest": {"subject": lowest["subject"], "mark": lowest["internal_mark"]},
        "subjects_needing_improvement": [
            {
                "subject": w["subject"],
                "mark": w["internal_mark"],
                "status": "Below Pass" if w["internal_mark"] < pass_mark else "Needs Improvement",
            }
            for w in weak
        ],
        "records": records,
    }
