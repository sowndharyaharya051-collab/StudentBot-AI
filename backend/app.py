import json
import os
import uuid
from flask import Flask, request, jsonify, session, send_from_directory
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

try:
    from backend.database import seed_sample_data, get_connection
    from backend.auth import (
        register_user,
        authenticate_user,
        get_user_by_id,
        list_pending_registrations,
        review_registration,
        login_required,
        role_required,
        can_access_student,
    )
    from backend.student import add_student, view_students, get_student, update_student, delete_student
    from backend.attendance import mark_attendance, get_attendance_summary
    from backend.marks import add_or_update_marks, get_marks_summary
    from backend.analysis import get_student_analysis, get_class_analytics
    from backend.prediction import predict_student_performance
    from backend.rag import ingest_document, list_documents, ALLOWED_EXTENSIONS
    from backend.structured_qa import inspect_structured_file, STRUCTURED_EXTENSIONS
    from backend.knowledge_base import sync_knowledge_base, list_knowledge_base_files
    from backend.chatbot import generate_chat_response
except ImportError:
    from database import seed_sample_data, get_connection
    from auth import (
        register_user,
        authenticate_user,
        get_user_by_id,
        list_pending_registrations,
        review_registration,
        login_required,
        role_required,
        can_access_student,
    )
    from student import add_student, view_students, get_student, update_student, delete_student
    from attendance import mark_attendance, get_attendance_summary
    from marks import add_or_update_marks, get_marks_summary
    from analysis import get_student_analysis, get_class_analytics
    from prediction import predict_student_performance
    from rag import ingest_document, list_documents, ALLOWED_EXTENSIONS
    from structured_qa import inspect_structured_file, STRUCTURED_EXTENSIONS
    from knowledge_base import sync_knowledge_base, list_knowledge_base_files
    from chatbot import generate_chat_response

load_dotenv()

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")
DOCUMENTS_DIR = os.path.join(BASE_DIR, "documents")
os.makedirs(DOCUMENTS_DIR, exist_ok=True)

app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16 MB upload limit

# Initialize DB, seed sample data, and sync knowledge base on startup
seed_sample_data()
sync_knowledge_base()


# --- Frontend Routes ---
@app.route("/")
def serve_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/<path:filename>")
def serve_static(filename):
    return send_from_directory(FRONTEND_DIR, filename)


# --- Auth Routes ---
@app.route("/api/auth/register", methods=["POST"])
def api_register():
    data = request.get_json(silent=True) or {}
    res = register_user(
        username=data.get("username"),
        password=data.get("password"),
        confirm_password=data.get("confirm_password"),
        role="student",
        full_name=data.get("full_name"),
        register_number=data.get("register_number"),
        department=data.get("department"),
        year=data.get("year"),
        semester=data.get("semester"),
    )
    return jsonify(res), (201 if res["success"] else 400)


@app.route("/api/auth/login", methods=["POST"])
def api_login():
    data = request.get_json(silent=True) or {}
    user = authenticate_user(data.get("username"), data.get("password"))
    if not user:
        return jsonify({"success": False, "error": "Invalid username or password."}), 401
    if "error" in user:
        return jsonify({"success": False, "error": user["error"]}), user.get("status_code", 403)
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = user["role"]
    session["register_number"] = user["register_number"]
    return jsonify({"success": True, "user": user})


@app.route("/api/auth/pending", methods=["GET"])
@role_required("faculty")
def api_pending_registrations():
    return jsonify({"success": True, "pending": list_pending_registrations()})


@app.route("/api/auth/approve/<int:user_id>", methods=["POST"])
@role_required("faculty")
def api_review_registration(user_id):
    data = request.get_json(silent=True) or {}
    action = data.get("action", "approve")
    res = review_registration(user_id, action)
    return jsonify(res), (200 if res["success"] else 400)


@app.route("/api/auth/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out."})


@app.route("/api/auth/me", methods=["GET"])
@login_required
def api_me():
    user = get_user_by_id(session["user_id"])
    return jsonify({"success": True, "user": user})


# --- Student CRUD Routes ---
@app.route("/api/students", methods=["GET"])
@role_required("faculty")
def api_list_students():
    dept = request.args.get("department")
    return jsonify({"success": True, "students": view_students(dept)})


@app.route("/api/students", methods=["POST"])
@role_required("faculty")
def api_add_student():
    data = request.get_json(silent=True) or {}
    res = add_student(
        name=data.get("name"),
        register_number=data.get("register_number"),
        department=data.get("department"),
        year=data.get("year", 1),
        semester=data.get("semester", 1),
        email=data.get("email"),
    )
    return jsonify(res), (201 if res["success"] else 400)


@app.route("/api/students/<reg_no>", methods=["GET"])
@login_required
def api_get_student(reg_no):
    if not can_access_student(reg_no):
        return jsonify({"success": False, "error": "Forbidden: cannot access another student's record."}), 403
    st = get_student(reg_no)
    if not st:
        return jsonify({"success": False, "error": "Student not found."}), 404
    return jsonify({"success": True, "student": st})


@app.route("/api/students/<reg_no>", methods=["PUT"])
@role_required("faculty")
def api_update_student(reg_no):
    data = request.get_json(silent=True) or {}
    res = update_student(
        reg_no,
        name=data.get("name"),
        department=data.get("department"),
        year=data.get("year"),
        semester=data.get("semester"),
        email=data.get("email"),
    )
    return jsonify(res), (200 if res["success"] else 400)


@app.route("/api/students/<reg_no>", methods=["DELETE"])
@role_required("faculty")
def api_delete_student(reg_no):
    res = delete_student(reg_no)
    return jsonify(res), (200 if res["success"] else 404)


# --- Attendance Routes ---
@app.route("/api/attendance", methods=["POST"])
@role_required("faculty")
def api_mark_attendance():
    data = request.get_json(silent=True) or {}
    res = mark_attendance(
        register_number=data.get("register_number"),
        subject=data.get("subject"),
        date=data.get("date"),
        status=data.get("status"),
        recorded_by=session.get("username"),
    )
    return jsonify(res), (201 if res["success"] else 400)


@app.route("/api/attendance/<reg_no>", methods=["GET"])
@login_required
def api_get_attendance(reg_no):
    if not can_access_student(reg_no):
        return jsonify({"success": False, "error": "Forbidden: cannot access another student's attendance."}), 403
    return jsonify({"success": True, "summary": get_attendance_summary(reg_no)})


# --- Marks Routes ---
@app.route("/api/marks", methods=["POST"])
@role_required("faculty")
def api_add_marks():
    data = request.get_json(silent=True) or {}
    res = add_or_update_marks(
        register_number=data.get("register_number"),
        subject=data.get("subject"),
        internal_mark=data.get("internal_mark"),
        max_marks=data.get("max_marks"),
        assessment_type=data.get("assessment_type", "Internal"),
        assignment_score=data.get("assignment_score", 0.0),
        previous_exam_mark=data.get("previous_exam_mark", 0.0),
    )
    return jsonify(res), (201 if res["success"] else 400)


@app.route("/api/marks/<reg_no>", methods=["GET"])
@login_required
def api_get_marks(reg_no):
    if not can_access_student(reg_no):
        return jsonify({"success": False, "error": "Forbidden: cannot access another student's marks."}), 403
    return jsonify({"success": True, "summary": get_marks_summary(reg_no)})


# --- Analysis & Prediction Routes ---
@app.route("/api/analysis/student/<reg_no>", methods=["GET"])
@login_required
def api_student_analysis(reg_no):
    if not can_access_student(reg_no):
        return jsonify({"success": False, "error": "Forbidden."}), 403
    res = get_student_analysis(reg_no)
    return jsonify(res), (200 if res["success"] else 404)


@app.route("/api/analysis/class", methods=["GET"])
@role_required("faculty")
def api_class_analysis():
    dept = request.args.get("department")
    return jsonify({"success": True, "analytics": get_class_analytics(dept)})


@app.route("/api/predict/<reg_no>", methods=["GET"])
@login_required
def api_predict(reg_no):
    if not can_access_student(reg_no):
        return jsonify({"success": False, "error": "Forbidden."}), 403
    res = predict_student_performance(reg_no)
    return jsonify(res), (200 if res["success"] else 400)


# --- RAG Document Routes ---
@app.route("/api/documents", methods=["GET"])
@login_required
def api_list_documents():
    return jsonify({"success": True, "documents": list_documents()})


@app.route("/api/knowledge-base", methods=["GET"])
@role_required("faculty")
def api_list_knowledge_base():
    return jsonify({"success": True, "files": list_knowledge_base_files()})


@app.route("/api/knowledge-base/sync", methods=["POST"])
@role_required("faculty")
def api_sync_knowledge_base():
    summary = sync_knowledge_base()
    return jsonify({"success": True, "summary": summary, "files": list_knowledge_base_files()})


@app.route("/api/documents/upload", methods=["POST"])
@role_required("faculty")
def api_upload_document():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file provided."}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "error": "Empty filename."}), 400

    orig_name = secure_filename(file.filename)
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        return jsonify({"success": False, "error": "Only .pdf and .txt files are allowed."}), 400

    unique_name = f"{uuid.uuid4().hex[:8]}_{orig_name}"
    save_path = os.path.join(DOCUMENTS_DIR, unique_name)
    file.save(save_path)

    res = ingest_document(save_path, orig_name, uploaded_by=session.get("username"))
    return jsonify(res), (201 if res["success"] else 400)


# --- Chatbot & History Routes ---
@app.route("/api/chat/sessions", methods=["GET"])
@login_required
def api_list_sessions():
    conn = get_connection()
    rows = conn.execute(
        "SELECT id, title, created_at FROM chat_sessions WHERE user_id = ? ORDER BY id DESC",
        (session["user_id"],),
    ).fetchall()
    conn.close()
    return jsonify({"success": True, "sessions": [dict(r) for r in rows]})


@app.route("/api/chat/sessions", methods=["POST"])
@login_required
def api_create_session():
    data = request.get_json(silent=True) or {}
    title = (data.get("title") or "New Chat")[:60]
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO chat_sessions (user_id, title) VALUES (?, ?)",
        (session["user_id"], title),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return jsonify({"success": True, "session_id": sid, "title": title}), 201


@app.route("/api/chat/sessions/<int:session_id>", methods=["GET"])
@login_required
def api_get_session_messages(session_id):
    conn = get_connection()
    owner = conn.execute(
        "SELECT user_id FROM chat_sessions WHERE id = ?", (session_id,)
    ).fetchone()
    if not owner or owner["user_id"] != session["user_id"]:
        conn.close()
        return jsonify({"success": False, "error": "Session not found."}), 404

    rows = conn.execute(
        "SELECT sender, message, metadata_json, created_at FROM chat_messages WHERE session_id = ? ORDER BY id ASC",
        (session_id,),
    ).fetchall()
    conn.close()
    messages = []
    for r in rows:
        m = dict(r)
        m["metadata"] = json.loads(m["metadata_json"]) if m["metadata_json"] else None
        messages.append(m)
    return jsonify({"success": True, "messages": messages})


@app.route("/api/chat/upload", methods=["POST"])
@login_required
def api_chat_upload():
    """Upload a CSV, XLSX, PDF, TXT, or DOCX file for the current user's chat session."""
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file provided."}), 400
    file = request.files["file"]
    if not file.filename:
        return jsonify({"success": False, "error": "Empty filename."}), 400

    orig_name = secure_filename(file.filename)
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS and ext not in STRUCTURED_EXTENSIONS:
        return jsonify({
            "success": False,
            "error": "Unsupported file type. Allowed: .csv, .xlsx, .pdf, .txt, .docx",
        }), 400

    user_id = session["user_id"]
    session_id = request.form.get("session_id", type=int)

    unique_name = f"u{user_id}_{uuid.uuid4().hex[:8]}_{orig_name}"
    save_path = os.path.join(DOCUMENTS_DIR, unique_name)
    file.save(save_path)

    conn = get_connection()
    if not session_id:
        cur = conn.execute(
            "INSERT INTO chat_sessions (user_id, title) VALUES (?, ?)",
            (user_id, f"File: {orig_name[:35]}"),
        )
        conn.commit()
        session_id = cur.lastrowid

    if ext in STRUCTURED_EXTENSIONS:
        try:
            preview = inspect_structured_file(save_path)
            file_type = "structured"
        except Exception as exc:
            conn.close()
            return jsonify({"success": False, "error": f"Failed to parse spreadsheet: {exc}"}), 400
    else:
        rag_res = ingest_document(save_path, orig_name, uploaded_by=session.get("username"), user_id=user_id)
        if not rag_res.get("success"):
            conn.close()
            return jsonify(rag_res), 400
        preview = {"chunk_count": rag_res["chunk_count"]}
        file_type = "unstructured"

    conn.execute(
        """
        INSERT INTO user_files (user_id, session_id, filename, original_name, file_type, file_path, metadata_json)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, session_id, unique_name, orig_name, file_type, save_path, json.dumps(preview)),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "session_id": session_id,
        "original_name": orig_name,
        "file_type": file_type,
        "preview": preview,
    }), 201


@app.route("/api/chat", methods=["POST"])
@login_required
def api_chat():
    data = request.get_json(silent=True) or {}
    message = (data.get("message") or "").strip()
    session_id = data.get("session_id")
    if not message:
        return jsonify({"success": False, "error": "Message cannot be empty."}), 400

    user = get_user_by_id(session["user_id"])
    conn = get_connection()
    if not session_id:
        cur = conn.execute(
            "INSERT INTO chat_sessions (user_id, title) VALUES (?, ?)",
            (user["id"], message[:45]),
        )
        conn.commit()
        session_id = cur.lastrowid

    conn.execute(
        "INSERT INTO chat_messages (session_id, sender, message) VALUES (?, 'user', ?)",
        (session_id, message),
    )
    conn.commit()

    bot_res = generate_chat_response(message, user, session_id=session_id)
    meta = json.dumps({
        "sources": bot_res.get("sources", []),
        "chart_data": bot_res.get("chart_data"),
        "intents": bot_res.get("intents", []),
    })
    conn.execute(
        "INSERT INTO chat_messages (session_id, sender, message, metadata_json) VALUES (?, 'bot', ?, ?)",
        (session_id, bot_res["reply"], meta),
    )
    conn.commit()
    conn.close()

    return jsonify({
        "success": True,
        "session_id": session_id,
        "reply": bot_res["reply"],
        "sources": bot_res.get("sources", []),
        "chart_data": bot_res.get("chart_data"),
    })


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(host="127.0.0.1", port=5000, debug=debug_mode)
