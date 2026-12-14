import pandas as pd
import numpy as np

try:
    from backend.database import get_connection, get_setting
    from backend.attendance import get_attendance_summary
    from backend.marks import get_marks_summary
    from backend.student import get_student
except ImportError:
    from database import get_connection, get_setting
    from attendance import get_attendance_summary
    from marks import get_marks_summary
    from student import get_student


def get_student_analysis(register_number):
    """Analyze an individual student's attendance, marks, strengths, and areas for improvement."""
    student = get_student(register_number)
    if not student:
        return {"success": False, "error": f"Student '{register_number}' not found."}

    att_summary = get_attendance_summary(register_number)
    marks_summary = get_marks_summary(register_number)

    strengths = []
    improvements = []
    recommendations = []

    for m in marks_summary["records"]:
        if m["internal_mark"] >= 75:
            strengths.append(f"{m['subject']} ({m['internal_mark']}/{m['max_marks']})")
        elif m["internal_mark"] < 60:
            improvements.append(f"{m['subject']} ({m['internal_mark']}/{m['max_marks']})")
            recommendations.append(
                f"Focus on {m['subject']}: review core concepts, solve past internal questions, and schedule 30 mins daily practice."
            )

    for alert in att_summary["alerts"]:
        recommendations.append(f"Attendance Alert — {alert}")

    if not recommendations:
        recommendations.append("Great job! Maintain your current study schedule and attendance consistency.")

    return {
        "success": True,
        "student": student,
        "attendance": att_summary,
        "marks": marks_summary,
        "strengths": strengths,
        "areas_for_improvement": improvements,
        "recommendations": recommendations,
    }


def get_class_analytics(department=None):
    """Compute class-level and department-level analytics using Pandas and NumPy."""
    conn = get_connection()
    try:
        students_df = pd.read_sql_query("SELECT * FROM students", conn)
        att_df = pd.read_sql_query("SELECT * FROM attendance", conn)
        marks_df = pd.read_sql_query("SELECT * FROM marks", conn)
    finally:
        conn.close()

    if department and not students_df.empty:
        students_df = students_df[students_df["department"] == department]

    total_students = int(len(students_df))
    if total_students == 0:
        return {
            "total_students": 0,
            "average_attendance": 0.0,
            "average_internal_marks": 0.0,
            "subject_performance": [],
            "attendance_trends": [],
            "students_needing_support": [],
        }

    reg_set = set(students_df["register_number"].tolist())
    if not att_df.empty:
        att_df = att_df[att_df["register_number"].isin(reg_set)]
    if not marks_df.empty:
        marks_df = marks_df[marks_df["register_number"].isin(reg_set)]

    # Average attendance
    if not att_df.empty:
        att_df["is_present"] = (att_df["status"] == "Present").astype(int)
        avg_att = round(float(att_df["is_present"].mean() * 100.0), 2)
        trend_df = (
            att_df.groupby("date")["is_present"]
            .mean()
            .mul(100.0)
            .round(2)
            .reset_index()
            .sort_values("date")
        )
        attendance_trends = [
            {"date": row["date"], "percentage": float(row["is_present"])}
            for _, row in trend_df.iterrows()
        ]
    else:
        avg_att = 0.0
        attendance_trends = []

    # Average internal marks & subject-wise performance
    if not marks_df.empty:
        avg_marks = round(float(marks_df["internal_mark"].mean()), 2)
        subj_df = (
            marks_df.groupby("subject")["internal_mark"]
            .agg(["mean", "min", "max", "count"])
            .reset_index()
        )
        subject_performance = [
            {
                "subject": row["subject"],
                "average": round(float(row["mean"]), 2),
                "min": round(float(row["min"]), 2),
                "max": round(float(row["max"]), 2),
                "count": int(row["count"]),
            }
            for _, row in subj_df.iterrows()
        ]
    else:
        avg_marks = 0.0
        subject_performance = []

    # Identify students needing academic support
    threshold = float(get_setting("attendance_threshold", 75.0))
    pass_mark = float(get_setting("pass_mark", 40.0))
    support_list = []

    for _, st in students_df.iterrows():
        reg = st["register_number"]
        reasons = []

        if not att_df.empty:
            st_att = att_df[att_df["register_number"] == reg]
            if not st_att.empty:
                pct = float(st_att["is_present"].mean() * 100.0)
                if pct < threshold:
                    reasons.append(f"Low attendance ({pct:.1f}%)")

        if not marks_df.empty:
            st_marks = marks_df[marks_df["register_number"] == reg]
            if not st_marks.empty:
                low_subjs = st_marks[st_marks["internal_mark"] < max(pass_mark, 50.0)]
                if not low_subjs.empty:
                    subj_names = ", ".join(low_subjs["subject"].tolist())
                    reasons.append(f"Low marks in {subj_names}")

        if reasons:
            support_list.append({
                "register_number": reg,
                "name": st["name"],
                "department": st["department"],
                "reasons": reasons,
            })

    return {
        "total_students": total_students,
        "average_attendance": avg_att,
        "average_internal_marks": avg_marks,
        "subject_performance": subject_performance,
        "attendance_trends": attendance_trends,
        "students_needing_support": support_list,
    }
