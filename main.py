from rag_service import ingest_pdf, ask_question, debug_student_code, generate_quiz, chat_with_tutor
from security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)
from models import Student, ErrorLog
from database import get_db, init_db
from fastapi import UploadFile, File
import matplotlib.pyplot as plt
from fastapi import (
    FastAPI,
    Depends,
    HTTPException,
    Security
)

from fastapi.security import (
    HTTPBearer,
    HTTPAuthorizationCredentials
)

from pydantic import (
    BaseModel,
    Field,
    EmailStr,
    ConfigDict
)

from sqlalchemy.orm import Session

import jwt
import os
from fastapi.middleware.cors import CORSMiddleware


from rag_service import (
    ingest_pdf,
    ask_question,
    debug_student_code,
    generate_quiz,
    chat_with_tutor,
    compare_ask_question,
    compare_debug_code,
)


# RAG service


app = FastAPI(title="AI Tutor API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize database
init_db()

# JWT Authentication Scheme
bearer_scheme = HTTPBearer()


# ==============================
# PYDANTIC SCHEMAS
# ==============================

class StudentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)


class StudentLogin(BaseModel):
    email: EmailStr
    password: str


class StudentUpdate(BaseModel):
    name: str | None = Field(
        default=None,
        min_length=2,
        max_length=100
    )
    email: EmailStr | None = None


class StudentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: EmailStr
    skill_level: str


# ==============================
# RAG QUESTION SCHEMA
# ==============================

class TutorQuestion(BaseModel):
    question: str = Field(
        min_length=2,
        max_length=2000
    )

    top_k: int = Field(
        default=4,
        ge=1,
        le=10
    )


# ==============================
# HOME API
# ==============================

@app.get("/")
def home():
    return {
        "message": "Welcome to AI Tutor API"
    }


# ==============================
# STUDENT REGISTRATION API
# ==============================

@app.post(
    "/register",
    response_model=StudentResponse,
    status_code=201
)
def register_student(
    student_data: StudentCreate,
    db: Session = Depends(get_db)
):

    existing_student = db.query(Student).filter(
        Student.email == student_data.email
    ).first()

    if existing_student:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    hashed_password = hash_password(
        student_data.password
    )

    new_student = Student(
        name=student_data.name,
        email=student_data.email,
        password=hashed_password
    )

    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return new_student


# ==============================
# STUDENT LOGIN API WITH JWT
# ==============================

@app.post("/login")
def login_student(
    login_data: StudentLogin,
    db: Session = Depends(get_db)
):

    student = db.query(Student).filter(
        Student.email == login_data.email
    ).first()

    if not student:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    if not verify_password(
        login_data.password,
        student.password
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(
        data={"sub": str(student.id)}
    )

    return {
        "message": "Login Successful!",
        "access_token": access_token,
        "token_type": "bearer",
        "student_id": student.id,
        "name": student.name,
        "email": student.email
    }


# ==============================
# GET CURRENT STUDENT
# ==============================

def get_current_student(
    credentials: HTTPAuthorizationCredentials = Security(
        bearer_scheme
    ),
    db: Session = Depends(get_db)
):

    token = credentials.credentials

    try:
        payload = decode_access_token(token)

        student_id = payload.get("sub")

        if not student_id:
            raise ValueError("Student ID missing")

        student_id = int(student_id)

    except (
        jwt.InvalidTokenError,
        ValueError,
        TypeError
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=401,
            detail="Student not found",
            headers={
                "WWW-Authenticate": "Bearer"
            }
        )

    return student


# ==============================
# PROTECTED STUDENT PROFILE API
# ==============================

@app.get(
    "/me",
    response_model=StudentResponse
)
def read_current_student(
    current_student: Student = Depends(
        get_current_student
    )
):

    return current_student


# ==============================
# GET ALL STUDENTS API
# ==============================

@app.get(
    "/students",
    response_model=list[StudentResponse]
)
def get_students(
    current_student: Student = Depends(
        get_current_student
    ),
    db: Session = Depends(get_db)
):

    students = db.query(Student).all()

    return students


# ==============================
# GET STUDENT BY ID API
# ==============================

@app.get(
    "/students/{student_id}",
    response_model=StudentResponse
)
def get_student_by_id(
    student_id: int,
    current_student: Student = Depends(
        get_current_student
    ),
    db: Session = Depends(get_db)
):

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    return student


# ==============================
# UPDATE STUDENT PROFILE API
# ==============================

@app.put(
    "/students/{student_id}",
    response_model=StudentResponse
)
def update_student(
    student_id: int,
    student_data: StudentUpdate,
    current_student: Student = Depends(
        get_current_student
    ),
    db: Session = Depends(get_db)
):

    # Student can update only their own profile
    if current_student.id != student_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own profile"
        )

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    update_data = student_data.model_dump(
        exclude_unset=True
    )

    if not update_data:
        raise HTTPException(
            status_code=400,
            detail="No update data provided"
        )

    if "name" in update_data and update_data["name"] is None:
        raise HTTPException(
            status_code=422,
            detail="Name cannot be null"
        )

    if "email" in update_data and update_data["email"] is None:
        raise HTTPException(
            status_code=422,
            detail="Email cannot be null"
        )

    if "email" in update_data:
        existing_student = db.query(Student).filter(
            Student.email == update_data["email"],
            Student.id != student_id
        ).first()

        if existing_student:
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

    for key, value in update_data.items():
        setattr(student, key, value)

    db.commit()
    db.refresh(student)

    return student


# ==============================
# DELETE STUDENT ACCOUNT API
# ==============================

@app.delete("/students/{student_id}")
def delete_student(
    student_id: int,
    current_student: Student = Depends(
        get_current_student
    ),
    db: Session = Depends(get_db)
):

    # Student can delete only their own account
    if current_student.id != student_id:
        raise HTTPException(
            status_code=403,
            detail="You can only delete your own account"
        )

    student = db.query(Student).filter(
        Student.id == student_id
    ).first()

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Student not found"
        )

    db.delete(student)
    db.commit()

    return {
        "message": "Student account deleted successfully",
        "student_id": student_id
    }


# ==============================
# TEACHER MATERIAL UPLOAD API
# ==============================

UPLOAD_DIR = "uploaded_materials"

os.makedirs(
    UPLOAD_DIR,
    exist_ok=True
)


@app.post("/upload_material")
def upload_course_material(
    file: UploadFile = File(...),
    current_student: Student = Depends(
        get_current_student
    )
):

    # Check if the file is a PDF
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Only PDF files are allowed"
        )

    file_location = os.path.join(
        UPLOAD_DIR,
        file.filename
    )

    with open(
        file_location,
        "wb"
    ) as file_object:

        file_object.write(
            file.file.read()
        )

    return {
        "message": "File uploaded successfully!",
        "filename": file.filename,
        "saved_location": file_location
    }


# ==============================
# RAG - INDEX COURSE MATERIAL
# ==============================

@app.post("/ingest_material/{filename}")
def ingest_course_material(
    filename: str,
    current_student: Student = Depends(
        get_current_student
    )
):

    try:

        result = ingest_pdf(filename)

        return result

    except FileNotFoundError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e)
        )

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"Failed to index PDF: {str(e)}"
        )


# ==============================
# RAG - ASK AI TUTOR
# ==============================

@app.post("/ask")
def ask_ai_tutor(
    question_data: TutorQuestion,
    current_student: Student = Depends(
        get_current_student
    )
):

    try:

        result = ask_question(
            question=question_data.question,
            top_k=question_data.top_k,
            skill_level=current_student.skill_level
        )

        return result

    except ValueError as e:

        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:

        raise HTTPException(
            status_code=500,
            detail=f"AI Tutor error: {str(e)}"
        )

# ==============================
# AI CODE DEBUGGER API
# ==============================


class DebugCodeRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    code: str = Field(min_length=1, max_length=5000)
    error_message: str = Field(min_length=2, max_length=1000)


@app.post("/debug_code")
def debug_code(
    payload: DebugCodeRequest,
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    try:
        error_entry = ErrorLog(
            student_id=current_student.id,
            topic=payload.topic,
            error_message=payload.error_message,
        )
        db.add(error_entry)
        db.commit()

        ai_feedback = debug_student_code(
            code=payload.code,
            error_message=payload.error_message,
            topic=payload.topic,
            skill_level=current_student.skill_level,
        )

        return {
            "student_id": current_student.id,
            "skill_level": current_student.skill_level,
            "topic": payload.topic,
            "logged_in_db": True,
            "feedback": ai_feedback,
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Code Debugger error: {str(e)}"
        )

# ==============================
# AI QUIZ GENERATOR API
# ==============================


class QuizRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=100)
    num_questions: int = Field(default=3, ge=1, le=10)


@app.post("/generate_quiz")
def create_quiz(
    payload: QuizRequest,
    current_student: Student = Depends(get_current_student),
):
    try:
        result = generate_quiz(
            topic=payload.topic,
            num_questions=payload.num_questions,
            skill_level=current_student.skill_level
        )
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Quiz Generator error: {str(e)}"
        )

# ==============================
# AI TUTOR CHAT API
# ==============================


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


@app.post("/chat")
def chat_tutor(
    payload: ChatRequest,
    current_student: Student = Depends(get_current_student),
):
    try:
        result = chat_with_tutor(
            message=payload.message,
            skill_level=current_student.skill_level
        )
        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Chat API error: {str(e)}"
        )
# ==============================
# PROGRESS TRACKING API
# ==============================


@app.get("/progress")
def get_student_progress(
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    logs = (
        db.query(ErrorLog)
        .filter(ErrorLog.student_id == current_student.id)
        .all()
    )

    topic_counts = {}
    for log in logs:
        topic_counts[log.topic] = topic_counts.get(log.topic, 0) + 1

    weakest_topic = (
        max(topic_counts, key=topic_counts.get)
        if topic_counts
        else "None yet"
    )

    recent_errors = [
        {
            "topic": log.topic,
            "error_message": log.error_message,
        }
        for log in logs[-5:][::-1]
    ]

    return {
        "student_id": current_student.id,
        "skill_level": current_student.skill_level,
        "total_errors": len(logs),
        "weakest_topic": weakest_topic,
        "errors_by_topic": topic_counts,
        "recent_errors": recent_errors,
    }


# ==============================
# PROGRESS CHART API (MATPLOTLIB)
# ==============================

@app.get("/progress/chart")
def get_student_progress_chart(
    db: Session = Depends(get_db),
    current_student: Student = Depends(get_current_student),
):
    import io
    from fastapi.responses import StreamingResponse
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    logs = (
        db.query(ErrorLog)
        .filter(ErrorLog.student_id == current_student.id)
        .all()
    )

    if not logs:
        raise HTTPException(
            status_code=404,
            detail="No errors logged yet to generate a chart."
        )

    topic_counts = {}
    for log in logs:
        topic_counts[log.topic] = topic_counts.get(log.topic, 0) + 1

    topics = list(topic_counts.keys())
    counts = list(topic_counts.values())

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(topics, counts, color="#4A90E2")
    ax.set_title(f"Error Breakdown - {current_student.name}")
    ax.set_xlabel("Topic")
    ax.set_ylabel("Number of Errors")
    ax.yaxis.get_major_locator().set_params(integer=True)
    plt.tight_layout()

    buf = io.BytesIO()
    plt.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)

    return StreamingResponse(buf, media_type="image/png")


# ==============================
# PARALLEL MODEL COMPARISON API (GEMINI vs GROQ)
# ==============================

class CompareAskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)
    top_k: int = Field(default=4, ge=1, le=4)


@app.post("/compare_ask")
def compare_ask_endpoint(
    payload: CompareAskRequest,
    current_student: Student = Depends(get_current_student),
):
    try:
        return compare_ask_question(
            question=payload.question,
            top_k=payload.top_k,
            skill_level=current_student.skill_level,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Comparison error: {str(e)}")


@app.post("/compare_debug")
def compare_debug_endpoint(
    payload: DebugCodeRequest,
    current_student: Student = Depends(get_current_student),
):
    try:
        return compare_debug_code(
            code=payload.code,
            error_message=payload.error_message,
            topic=payload.topic,
            skill_level=current_student.skill_level,
        )
    except Exception as e:
        raise HTTPException(
            status_code=500, detail=f"Compare Debug error: {str(e)}")
