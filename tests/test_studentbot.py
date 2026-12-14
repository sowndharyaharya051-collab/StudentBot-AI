import os
import tempfile
import unittest

# Use an isolated temporary database for tests
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["STUDENTBOT_DB_PATH"] = _tmp_db.name

from backend.app import app
from backend.database import seed_sample_data
from backend.student import add_student, get_student, update_student, delete_student
from backend.attendance import mark_attendance, get_attendance_summary, classes_needed_for_target
from backend.marks import add_or_update_marks, get_marks_summary
from backend.prediction import predict_student_performance
from backend.rag import ingest_document, retrieve_relevant_chunks


class StudentBotTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        seed_sample_data()
        app.config["TESTING"] = True

    def setUp(self):
        self.client = app.test_client()

    def _login(self, username, password):
        return self.client.post(
            "/api/auth/login",
            json={"username": username, "password": password},
        )

    def test_01_student_crud_and_duplicate(self):
        res = add_student("Test User", "999", "AI", 2, 3, "test@example.edu")
        self.assertTrue(res["success"])
        dup = add_student("Test User 2", "999", "AI", 2, 3)
        self.assertFalse(dup["success"])
        st = get_student("999")
        self.assertEqual(st["name"], "Test User")
        upd = update_student("999", name="Updated User")
        self.assertTrue(upd["success"])
        self.assertEqual(get_student("999")["name"], "Updated User")
        dlt = delete_student("999")
        self.assertTrue(dlt["success"])

    def test_02_attendance_calculations(self):
        self.assertEqual(classes_needed_for_target(6, 10, 75.0), 6)
        self.assertEqual(classes_needed_for_target(8, 10, 75.0), 0)
        summary = get_attendance_summary("101")
        self.assertIn("overall", summary)
        self.assertIn("subjects", summary)

    def test_03_marks_summary(self):
        summary = get_marks_summary("101")
        self.assertGreater(summary["average"], 0)
        self.assertIsNotNone(summary["highest"])
        self.assertIsNotNone(summary["lowest"])

    def test_04_ml_prediction(self):
        pred = predict_student_performance("101")
        self.assertTrue(pred["success"])
        self.assertIn("estimated_overall_score", pred)
        self.assertIn("disclaimer", pred["model_info"])

    def test_05_rbac_student_cannot_access_other_student(self):
        # Unauthenticated should be 401
        r0 = self.client.get("/api/students/101")
        self.assertEqual(r0.status_code, 401)

        # Login as student101
        login_res = self._login("student101", "Student@123")
        self.assertEqual(login_res.status_code, 200)

        # Can access own record
        r_own = self.client.get("/api/students/101")
        self.assertEqual(r_own.status_code, 200)

        # Cannot access student 102
        r_other = self.client.get("/api/students/102")
        self.assertEqual(r_other.status_code, 403)

        # Cannot access faculty class analytics
        r_class = self.client.get("/api/analysis/class")
        self.assertEqual(r_class.status_code, 403)

    def test_06_faculty_access_and_chat(self):
        login_res = self._login("faculty1", "Faculty@123")
        self.assertEqual(login_res.status_code, 200)

        r_class = self.client.get("/api/analysis/class")
        self.assertEqual(r_class.status_code, 200)
        self.assertTrue(r_class.get_json()["success"])

        r_chat = self.client.post("/api/chat", json={"message": "Show class attendance summary"})
        self.assertEqual(r_chat.status_code, 200)
        self.assertTrue(r_chat.get_json()["success"])

    def test_07_rag_ingestion_and_retrieval(self):
        with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as f:
            f.write("Unit 3 covers Neural Networks, Backpropagation, and Activation Functions.")
            tmp_txt = f.name
        try:
            res = ingest_document(tmp_txt, "ai_syllabus.txt", uploaded_by="faculty1")
            self.assertTrue(res["success"])
            chunks = retrieve_relevant_chunks("What does Unit 3 cover?", top_k=2)
            self.assertGreater(len(chunks), 0)
            self.assertIn("Neural Networks", chunks[0]["text"])
        finally:
            os.remove(tmp_txt)

    def test_08_student_registration_and_faculty_approval(self):
        # 1. Non-existent register number should fail
        r_bad_reg = self.client.post("/api/auth/register", json={
            "full_name": "Ghost Student",
            "username": "ghost1",
            "register_number": "99999",
            "department": "AI",
            "year": 3,
            "semester": 5,
            "password": "Password@123",
            "confirm_password": "Password@123",
        })
        self.assertEqual(r_bad_reg.status_code, 400)

        # 2. Valid registration for existing student 104 (Meena Devi) -> pending
        r_ok = self.client.post("/api/auth/register", json={
            "full_name": "Meena Devi",
            "username": "meena104",
            "register_number": "104",
            "department": "Artificial Intelligence",
            "year": 3,
            "semester": 5,
            "password": "Password@123",
            "confirm_password": "Password@123",
        })
        self.assertEqual(r_ok.status_code, 201)
        self.assertEqual(r_ok.get_json()["status"], "pending")

        # 3. Duplicate username or register number should fail
        r_dup = self.client.post("/api/auth/register", json={
            "full_name": "Meena Devi",
            "username": "meena104",
            "register_number": "104",
            "department": "Artificial Intelligence",
            "year": 3,
            "semester": 5,
            "password": "Password@123",
            "confirm_password": "Password@123",
        })
        self.assertEqual(r_dup.status_code, 400)

        # 4. Pending student cannot login yet (403)
        r_pending_login = self._login("meena104", "Password@123")
        self.assertEqual(r_pending_login.status_code, 403)

        # 5. Faculty logs in, views pending, and approves
        self._login("faculty1", "Faculty@123")
        r_pend = self.client.get("/api/auth/pending")
        self.assertEqual(r_pend.status_code, 200)
        pending_list = r_pend.get_json()["pending"]
        meena_entry = next(u for u in pending_list if u["username"] == "meena104")

        r_app = self.client.post(f"/api/auth/approve/{meena_entry['id']}", json={"action": "approve"})
        self.assertEqual(r_app.status_code, 200)
        self.client.post("/api/auth/logout")

        # 6. Approved student can now login and access only own records
        r_login = self._login("meena104", "Password@123")
        self.assertEqual(r_login.status_code, 200)
        self.assertEqual(self.client.get("/api/students/104").status_code, 200)
        self.assertEqual(self.client.get("/api/students/101").status_code, 403)

    def test_09_hybrid_csv_and_docx_upload_qa(self):
        import io
        import docx

        self._login("student101", "Student@123")

        # 1. Upload fictional CSV dataset
        csv_content = b"Subject,Score,Attendance\nPython,88,92\nML,74,80\nDBMS,81,85\n"
        r_csv = self.client.post(
            "/api/chat/upload",
            data={"file": (io.BytesIO(csv_content), "fictional_scores.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(r_csv.status_code, 201)
        csv_json = r_csv.get_json()
        self.assertEqual(csv_json["file_type"], "structured")
        self.assertEqual(csv_json["preview"]["row_count"], 3)
        sid = csv_json["session_id"]

        # Ask a question about the uploaded CSV
        r_chat = self.client.post("/api/chat", json={
            "session_id": sid,
            "message": "What is the average Score in the uploaded CSV?",
        })
        self.assertEqual(r_chat.status_code, 200)
        chat_json = r_chat.get_json()
        self.assertTrue(chat_json["success"])
        self.assertIsNotNone(chat_json["chart_data"])
        self.assertTrue(any(s["source"] == "fictional_scores.csv" for s in chat_json["sources"]))

        # 2. Upload fictional DOCX document
        doc = docx.Document()
        doc.add_paragraph("Unit 4 covers Reinforcement Learning and Markov Decision Processes.")
        docx_buf = io.BytesIO()
        doc.save(docx_buf)
        docx_buf.seek(0)

        r_docx = self.client.post(
            "/api/chat/upload",
            data={"file": (docx_buf, "rl_notes.docx")},
            content_type="multipart/form-data",
        )
        self.assertEqual(r_docx.status_code, 201)
        self.assertEqual(r_docx.get_json()["file_type"], "unstructured")

    def test_10_kavin_dataset_retrieval_and_followup(self):
        import io
        self._login("faculty1", "Faculty@123")

        csv_data = (
            b"Name,Register Number,Python,Maths,Attendance\n"
            b"Ananya,101,88,90,92\n"
            b"Kavin,105,55,40,60\n"
            b"Vikram,108,78,82,85\n"
        )
        r_up = self.client.post(
            "/api/chat/upload",
            data={"file": (io.BytesIO(csv_data), "class_performance.csv")},
            content_type="multipart/form-data",
        )
        self.assertEqual(r_up.status_code, 201)
        sid = r_up.get_json()["session_id"]

        # 1. Study plan for Kavin (case-insensitive)
        r1 = self.client.post("/api/chat", json={
            "session_id": sid,
            "message": "Suggest a study plan for kavin",
        })
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()
        self.assertTrue(d1["success"])
        self.assertIn("40", d1["reply"])
        self.assertIn("55", d1["reply"])
        self.assertIn("60", d1["reply"])
        self.assertIn("Performance Breakdown: Kavin", d1["chart_data"]["title"])

        # 2. Follow-up without repeating name
        r2 = self.client.post("/api/chat", json={
            "session_id": sid,
            "message": "How can he improve?",
        })
        self.assertEqual(r2.status_code, 200)
        d2 = r2.get_json()
        self.assertTrue(d2["success"])
        self.assertIn("Performance Breakdown: Kavin", d2["chart_data"]["title"])

    def test_11_knowledge_base_auto_sync_and_rbac(self):
        from backend.knowledge_base import sync_knowledge_base, list_knowledge_base_files
        from backend.rag import retrieve_relevant_chunks

        with tempfile.TemporaryDirectory() as kb_dir:
            txt_path = os.path.join(kb_dir, "exam_rules.txt")
            csv_path = os.path.join(kb_dir, "dept_schedule.csv")
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("Minimum 75 percent attendance is required for semester examinations.")
            with open(csv_path, "w", encoding="utf-8") as f:
                f.write("Subject,Credits\nAI,4\nDBMS,3\n")

            # 1. Initial sync -> 2 added
            s1 = sync_knowledge_base(kb_dir=kb_dir)
            self.assertEqual(s1["added"], 2)
            self.assertEqual(s1["unchanged"], 0)

            # 2. Duplicate prevention -> 2 unchanged
            s2 = sync_knowledge_base(kb_dir=kb_dir)
            self.assertEqual(s2["added"], 0)
            self.assertEqual(s2["unchanged"], 2)

            # 3. Retrieval works for student
            chunks = retrieve_relevant_chunks("What is the minimum attendance for semester examinations?", top_k=2)
            self.assertTrue(any("75 percent" in c["text"] for c in chunks))

            # 4. Modify file -> 1 updated
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write("Minimum 80 percent attendance is required for semester examinations.")
            s3 = sync_knowledge_base(kb_dir=kb_dir)
            self.assertEqual(s3["updated"], 1)

            # 5. Delete file -> 1 deleted
            os.remove(txt_path)
            s4 = sync_knowledge_base(kb_dir=kb_dir)
            self.assertEqual(s4["deleted"], 1)
            self.assertEqual(len(list_knowledge_base_files()), 1)

        # 6. RBAC: student cannot access /api/knowledge-base, faculty can
        self._login("student101", "Student@123")
        self.assertEqual(self.client.get("/api/knowledge-base").status_code, 403)
        self.assertEqual(self.client.post("/api/knowledge-base/sync").status_code, 403)

        self._login("faculty1", "Faculty@123")
        self.assertEqual(self.client.get("/api/knowledge-base").status_code, 200)
        self.assertEqual(self.client.post("/api/knowledge-base/sync").status_code, 200)

    def test_12_intelligent_routing_and_general_fallback(self):
        from backend.chatbot import generate_chat_response

        user = {"id": 2, "role": "student", "register_number": "101"}

        # 1. General academic question should route to 'general' and not fabricate document sources
        res_gen = generate_chat_response("What is polymorphism in object-oriented programming?", user)
        self.assertIn("general", res_gen["intents"])
        self.assertEqual(res_gen["sources"], [])
        self.assertTrue(len(res_gen["reply"]) > 20)

        # 2. Strict document-only question with no matching document should not invent citations
        res_strict = generate_chat_response(
            "Answer only from the document: what is the quantum teleportation protocol?",
            user,
        )
        self.assertIn("strict_doc_only", res_strict["intents"])
        self.assertEqual(res_strict["sources"], [])


if __name__ == "__main__":
    unittest.main()
