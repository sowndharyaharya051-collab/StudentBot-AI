import math
try:
    from backend.database import get_connection, get_setting
except ImportError:
    from database import get_connection, get_setting


def mark_attendance(register_number, subject, date, status, recorded_by=None):
    """Record attendance for a student in a subject on a given date."""
    if status not in ("Present", "Absent"):
        return {"success": False, "error": "Status must be 'Present' or 'Absent'."}
    if not register_number or not subject or not date:
        return {"success": False, "error": "register_number, subject, and date are required."}

    conn = get_connection()
    try:
        student = conn.execute(
            "SELECT 1 FROM students WHERE register_number = ?",
            (str(register_number).strip(),),
        ).fetchone()
        if not student:
            return {"success": False, "error": f"Student '{register_number}' does not exist."}

        # Prevent duplicate entry for same student, subject, date — update instead
        existing = conn.execute(
            "SELECT id FROM attendance WHERE register_number = ? AND subject = ? AND date = ?",
            (str(register_number).strip(), subject.strip(), date.strip()),
        ).fetchone()

        if existing:
            conn.execute(
                "UPDATE attendance SET status = ?, recorded_by = ? WHERE id = ?",
                (status, recorded_by, existing["id"]),
            )
        else:
            conn.execute(
                """
                INSERT INTO attendance (register_number, subject, date, status, recorded_by)
                VALUES (?, ?, ?, ?, ?)
                """,
                (str(register_number).strip(), subject.strip(), date.strip(), status, recorded_by),
            )
        conn.commit()
        return {"success": True, "message": "Attendance recorded successfully."}
    finally:
        conn.close()


def view_attendance(register_number, subject=None):
    """Return attendance records for a student, optionally filtered by subject."""
    conn = get_connection()
    try:
        if subject:
            rows = conn.execute(
                "SELECT * FROM attendance WHERE register_number = ? AND subject = ? ORDER BY date DESC",
                (str(register_number).strip(), subject.strip()),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM attendance WHERE register_number = ? ORDER BY date DESC",
                (str(register_number).strip(),),
            ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def classes_needed_for_target(present, total, target_pct=75.0):
    """Calculate additional consecutive classes needed to reach target_pct."""
    if total == 0:
        return 0
    current_pct = (present / total) * 100.0
    if current_pct >= target_pct:
        return 0
    if target_pct >= 100.0:
        return None
    # (present + x) / (total + x) >= target_pct / 100
    # 100*present + 100*x >= target*total + target*x
    # x * (100 - target) >= target*total - 100*present
    numerator = target_pct * total - 100.0 * present
    denominator = 100.0 - target_pct
    return max(0, math.ceil(numerator / denominator))


def get_attendance_summary(register_number, threshold=None):
    """Compute overall and subject-wise attendance percentages, alerts, and classes needed."""
    if threshold is None:
        threshold = float(get_setting("attendance_threshold", 75.0))

    records = view_attendance(register_number)
    if not records:
        return {
            "register_number": register_number,
            "threshold": threshold,
            "overall": {
                "total_classes": 0,
                "present": 0,
                "absent": 0,
                "percentage": 0.0,
                "low_attendance": False,
                "classes_needed": 0,
            },
            "subjects": [],
            "alerts": [],
        }

    subj_map = {}
    for r in records:
        s = r["subject"]
        if s not in subj_map:
            subj_map[s] = {"present": 0, "absent": 0, "total": 0}
        subj_map[s]["total"] += 1
        if r["status"] == "Present":
            subj_map[s]["present"] += 1
        else:
            subj_map[s]["absent"] += 1

    subjects = []
    alerts = []
    total_present = 0
    total_classes = 0

    for subj, counts in sorted(subj_map.items()):
        p = counts["present"]
        t = counts["total"]
        pct = round((p / t) * 100.0, 2) if t > 0 else 0.0
        needed = classes_needed_for_target(p, t, threshold)
        is_low = pct < threshold
        subjects.append({
            "subject": subj,
            "present": p,
            "absent": counts["absent"],
            "total_classes": t,
            "percentage": pct,
            "low_attendance": is_low,
            "classes_needed": needed,
        })
        if is_low:
            alerts.append(
                f"{subj}: {pct}% (below {threshold}%). Attend {needed} more consecutive class(es) to reach {threshold}%."
            )
        total_present += p
        total_classes += t

    overall_pct = round((total_present / total_classes) * 100.0, 2) if total_classes > 0 else 0.0
    overall_needed = classes_needed_for_target(total_present, total_classes, threshold)

    return {
        "register_number": register_number,
        "threshold": threshold,
        "overall": {
            "total_classes": total_classes,
            "present": total_present,
            "absent": total_classes - total_present,
            "percentage": overall_pct,
            "low_attendance": overall_pct < threshold,
            "classes_needed": overall_needed,
        },
        "subjects": subjects,
        "alerts": alerts,
    }
