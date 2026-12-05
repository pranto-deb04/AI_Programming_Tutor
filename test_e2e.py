import fitz
import httpx

BASE_URL = "http://127.0.0.1:8000"
TEST_EMAIL = "e2e_test@example.com"
TEST_PASSWORD = "password123"
TEST_PDF_NAME = "e2e_test_notes.pdf"


def create_sample_pdf_bytes() -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        "Lecture: C Pointers\n"
        "A pointer stores the memory address of another variable.\n"
        "Common beginner error: Dereferencing an uninitialized pointer causes a Segmentation Fault.\n"
        "Always initialize pointers before use.",
    )
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def run_e2e_test():
    with httpx.Client(base_url=BASE_URL, timeout=90.0) as client:
        print("=== Starting End-to-End Backend Test ===\n")

        # 1. Health Check
        res = client.get("/")
        assert res.status_code == 200, f"Home failed: {res.text}"
        print("[PASS] 1. GET / (Server is running)")

        # 2. Register (ignore 409 if already exists)
        res = client.post(
            "/register",
            json={
                "name": "E2E Tester",
                "email": TEST_EMAIL,
                "password": TEST_PASSWORD,
            },
        )
        assert res.status_code in (201, 409), f"Register failed: {res.text}"
        print("[PASS] 2. POST /register")

        # 3. Login & Get JWT Token
        res = client.post(
            "/login",
            json={"email": TEST_EMAIL, "password": TEST_PASSWORD},
        )
        assert res.status_code == 200, f"Login failed: {res.text}"
        token = res.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        print("[PASS] 3. POST /login (JWT Token received)")

        # 4. Upload PDF Material
        pdf_bytes = create_sample_pdf_bytes()
        res = client.post(
            "/upload_material",
            headers=headers,
            files={"file": (TEST_PDF_NAME, pdf_bytes, "application/pdf")},
        )
        assert res.status_code == 200, f"Upload failed: {res.text}"
        print("[PASS] 4. POST /upload_material")

        # 5. Ingest PDF into ChromaDB
        res = client.post(f"/ingest_material/{TEST_PDF_NAME}", headers=headers)
        assert res.status_code == 200, f"Ingest failed: {res.text}"
        print("[PASS] 5. POST /ingest_material")

        # 6. Ask AI Tutor (RAG)
        res = client.post(
            "/ask",
            headers=headers,
            json={
                "question": "What is a common beginner error with pointers?", "top_k": 2},
        )
        assert res.status_code == 200, f"Ask failed: {res.text}"
        print("[PASS] 6. POST /ask")

        # 7. Generate Quiz
        res = client.post(
            "/generate_quiz",
            headers=headers,
            json={"topic": "Pointers", "num_questions": 2},
        )
        assert res.status_code == 200, f"Quiz failed: {res.text}"
        print("[PASS] 7. POST /generate_quiz")

        # 8. Debug Code (logs error to DB)
        res = client.post(
            "/debug_code",
            headers=headers,
            json={
                "topic": "Pointers",
                "code": "int *p; *p = 10;",
                "error_message": "Segmentation fault",
            },
        )
        assert res.status_code == 200, f"Debug failed: {res.text}"
        assert res.json().get("logged_in_db") is True
        print("[PASS] 8. POST /debug_code (Error logged in DB)")

        # 9. Chat with AI Tutor
        res = client.post(
            "/chat",
            headers=headers,
            json={"message": "Briefly explain what a pointer is in C."},
        )
        assert res.status_code == 200, f"Chat failed: {res.text}"
        print("[PASS] 9. POST /chat")

        # 10. Progress Analytics JSON
        res = client.get("/progress", headers=headers)
        assert res.status_code == 200, f"Progress failed: {res.text}"
        assert res.json()["total_errors"] >= 1
        print("[PASS] 10. GET /progress")

        # 11. Progress Chart PNG
        res = client.get("/progress/chart", headers=headers)
        assert res.status_code == 200, f"Chart failed: {res.text}"
        assert res.headers.get("content-type") == "image/png"
        print("[PASS] 11. GET /progress/chart (PNG generated)")

        print("\n=== ALL 11 END-TO-END TESTS PASSED! ===")


if __name__ == "__main__":
    run_e2e_test()
