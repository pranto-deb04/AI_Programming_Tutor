# AI Programming Tutor

An AI-powered, personalized programming tutor built with **FastAPI**, **Google Gemini**, **ChromaDB (RAG)**, **SQLAlchemy (SQLite)**, and **Matplotlib**.  
Instead of directly handing out solutions, the tutor adapts to each student's skill level (`Beginner` / `Advanced`), grounds answers in instructor-uploaded course PDFs, guides debugging with a **Hint → Logic** approach, logs recurring mistakes, and visualizes weak topics on a progress dashboard.

---

## Key Features

- **JWT Authentication & Student Profiles:** Secure registration, login, and profile management with skill-level tracking (`Beginner` / `Advanced`).
- **Course Material Ingestion (RAG + OCR):** Upload course lecture PDFs, extract text (with automatic Tesseract OCR fallback for scanned pages), chunk documents, and store vector embeddings in **ChromaDB**.
- **Course-Grounded AI Q&A (`/ask`):** Answers student questions using retrieved lecture chunks with filename and page-number citations.
- **Personalized AI Code Debugger (`/debug_code`):** Analyzes buggy code and error messages, logs each error to SQLite (`ErrorLog`), and provides skill-adapted **Hint → Logic** guidance without dumping the full solution.
- **AI Quiz Generator (`/generate_quiz`):** Generates topic-specific quizzes from indexed course materials tailored to the student's skill level.
- **Interactive Tutor Chat (`/chat`):** Conversational programming assistance adapted to learner level.
- **Progress Tracking & Analytics (`/progress`, `/progress/chart`, `progress.html`):** Identifies weakest topics, lists recent errors, and renders dynamic **Matplotlib** bar charts inside a web dashboard.
- **Automated End-to-End Testing (`test_e2e.py`):** Verifies the complete backend pipeline across all 11 core endpoints in a single run.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python, FastAPI, Uvicorn, Pydantic |
| **Database** | SQLite, SQLAlchemy ORM |
| **Authentication** | JWT (PyJWT), Password Hashing |
| **AI & RAG** | Google Gemini API (`google-genai`), ChromaDB |
| **PDF & OCR** | PyMuPDF (`pymupdf`), Tesseract OCR (`pytesseract`), Pillow |
| **Analytics** | Matplotlib |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (`progress.html`) |

---

## Project Structure

```text
AI Programming Tutor/
├── main.py                # FastAPI app, routes, CORS, and endpoint definitions
├── database.py            # SQLite connection and session management
├── models.py              # SQLAlchemy models (Student, ErrorLog)
├── security.py            # Password hashing and JWT token utilities
├── rag_service.py         # PDF ingestion, OCR, ChromaDB, and Gemini AI services
├── progress.html          # Student Progress Dashboard (connected via CORS)
├── test_e2e.py            # Automated end-to-end backend test suite
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (not tracked in Git)
└── .gitignore             # Ignored local/sensitive files
```

---

## Setup & Installation

### 1. Clone the Repository
```bash
git clone https://github.com/pranto-deb04/AI_Programming_Tutor
cd "AI Programming Tutor"
```

### 2. Create and Activate Virtual Environment
**Git Bash (Windows):**
```bash
python -m venv venv
source venv/Scripts/activate
```

**PowerShell (Windows):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables
Create a `.env` file in the project root:
```env
SECRET_KEY="your_secret_key_here"
GEMINI_API_KEY="your_google_ai_studio_api_key"
GEMINI_MODEL="gemini-3.5-flash-lite"
```

### 5. Run the FastAPI Server
```bash
uvicorn main:app --reload
```

- **API Docs (Swagger UI):** `http://127.0.0.1:8000/docs`
- **Progress Dashboard:** Open `progress.html` directly in your browser while the server is running.

---

## API Endpoints

| Method | Endpoint | Description | Auth |
| :--- | :--- | :--- | :---: |
| `GET` | `/` | Health check | No |
| `POST` | `/register` | Register a new student | No |
| `POST` | `/login` | Authenticate and receive JWT token | No |
| `GET` | `/me` | Get current logged-in student profile | Yes |
| `GET/PUT/DELETE` | `/students/{student_id}` | Student profile CRUD operations | Yes |
| `POST` | `/upload_material` | Upload a course PDF file | Yes |
| `POST` | `/ingest_material/{filename}` | Extract, chunk, and index PDF into ChromaDB | Yes |
| `POST` | `/ask` | Ask a question grounded in uploaded PDFs | Yes |
| `POST` | `/debug_code` | Debug code with Hint → Logic feedback & log error | Yes |
| `POST` | `/generate_quiz` | Generate a topic-based quiz | Yes |
| `POST` | `/chat` | Chat with the AI Programming Tutor | Yes |
| `GET` | `/progress` | Get error statistics, weakest topic & recent logs | Yes |
| `GET` | `/progress/chart` | Generate Matplotlib bar chart (PNG) of errors | Yes |

---

## Running End-to-End Tests

With `uvicorn main:app --reload` running in one terminal, open a second terminal (with `venv` activated) and run:

```bash
python test_e2e.py
```

Expected output:
```text
=== ALL 11 END-TO-END TESTS PASSED! ===
```

---

## Roadmap Status

- [x] **Phase 1:** Foundation, SQLite Database (`Student`, `ErrorLog`), JWT Auth & CRUD
- [x] **Phase 2:** RAG Pipeline, PDF Upload, OCR, Chunking & ChromaDB Indexing
- [x] **Phase 3:** Gemini AI Engine (RAG Q&A, Code Debugger, Quiz Generator, Chat)
- [x] **Phase 5:** Progress Analytics, Matplotlib Dashboard (`progress.html`), E2E Testing & Documentation
- [x] **Phase 4 :** Full Frontend UI, Teacher Upload Portal & Live Code Editor
