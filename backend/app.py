
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
from gtts import gTTS
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from groq import Groq

from database import (
    init_db,
    get_connection,
    save_document,
    save_report,
    get_history,
    get_report
)

import os
import uuid
import re
import difflib
import fitz
import pandas as pd
import sqlite3
import secrets
import pytesseract

from PIL import Image
from datetime import datetime


# =====================================================
# APPLICATION CONFIGURATION
# =====================================================

app = Flask(__name__)
CORS(app)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
AUDIO_FOLDER = os.path.join(UPLOAD_FOLDER, "audio")

ALLOWED_EXTENSIONS = {"pdf", "xlsx", "xls", "csv"}

MODEL_NAME = "openai/gpt-oss-20b"

# Tesseract OCR executable path
pytesseract.pytesseract.tesseract_cmd = (
    r"C:\Program Files\Tesseract-OCR\tesseract.exe"
)

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(AUDIO_FOLDER, exist_ok=True)

load_dotenv(os.path.join(BASE_DIR, ".env"))

init_db()


# =====================================================
# COMMON HELPER FUNCTIONS
# =====================================================

def allowed_file(filename):
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS
    )


def get_groq_client():
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise ValueError(
            "GROQ_API_KEY not found in backend/.env file."
        )

    return Groq(api_key=api_key)


def generate_ai_response(prompt):
    try:
        client = get_groq_client()

        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            temperature=0.5,
            max_completion_tokens=4000
        )

        if not response.choices:
            return "No response generated."

        return (
            response.choices[0].message.content
            or "No response generated."
        )

    except Exception as e:
        error_text = str(e)

        print("Groq API Error:", error_text)

        if "429" in error_text or "rate_limit" in error_text.lower():
            raise RuntimeError(
                "Groq usage limit reached. Please try again later "
                "or check your Groq Console limits."
            ) from e

        if "401" in error_text or "authentication" in error_text.lower():
            raise RuntimeError(
                "Groq API authentication failed. Check your API key."
            ) from e

        if "model" in error_text.lower() and "not found" in error_text.lower():
            raise RuntimeError(
                "Groq model is unavailable. Check the model name."
            ) from e

        raise RuntimeError(
            "Groq API request failed: " + error_text
        ) from e


# =====================================================
# PDF TEXT EXTRACTION WITH OCR SUPPORT
# =====================================================

def get_pdf_text(filename):

    filename = secure_filename(filename)

    file_path = os.path.join(UPLOAD_FOLDER, filename)

    if not os.path.isfile(file_path):
        return None

    extracted_pages = []

    with fitz.open(file_path) as pdf:

        for page_number, page in enumerate(pdf, start=1):

            # First try normal PDF text extraction
            page_text = page.get_text("text").strip()

            # If the page has no readable text, use OCR
            if len(page_text) < 30:

                print(
                    f"Running OCR on PDF page {page_number}..."
                )

                pix = page.get_pixmap(
                    matrix=fitz.Matrix(2, 2),
                    alpha=False
                )

                image = Image.frombytes(
                    "RGB",
                    [pix.width, pix.height],
                    pix.samples
                )

                ocr_text = pytesseract.image_to_string(
                    image,
                    lang="eng",
                    config="--psm 3"
                )

                page_text = ocr_text.strip()

            extracted_pages.append(page_text)

    return "\n\n".join(extracted_pages)


def read_dataset(filename):

    filename = secure_filename(filename)

    file_path = os.path.join(UPLOAD_FOLDER, filename)

    if not os.path.isfile(file_path):
        return None

    extension = filename.rsplit(".", 1)[1].lower()

    if extension == "csv":
        return pd.read_csv(file_path)

    if extension in ["xlsx", "xls"]:
        return pd.read_excel(file_path)

    return None


def get_document_id(filename):

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        """
        SELECT id FROM documents
        WHERE filename = ?
        ORDER BY id DESC
        LIMIT 1
        """,
        (secure_filename(filename),)
    )

    row = cursor.fetchone()

    conn.close()

    return row["id"] if row else None


def save_ai_report(
    filename,
    report_type,
    content,
    question=None,
    language=None,
    audio_filename=None
):

    document_id = get_document_id(filename)

    if document_id is not None:

        save_report(
            document_id=document_id,
            report_type=report_type,
            content=content,
            question=question,
            language=language,
            audio_filename=audio_filename
        )


def validate_pdf(filename):

    filename = secure_filename(filename)

    if not filename.lower().endswith(".pdf"):
        return None

    return get_pdf_text(filename)


# =====================================================
# HOME
# =====================================================

@app.route("/", methods=["GET"])
def home():

    return jsonify({
        "message": "Welcome to DocuMind AI",
        "status": "Backend is running",
        "ai_provider": "Groq",
        "model": MODEL_NAME
    })


# =====================================================
# USER REGISTRATION
# =====================================================

@app.route("/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({
            "error": "All fields are required."
        }), 400

    if len(password) < 8:
        return jsonify({
            "error": "Password must contain at least 8 characters."
        }), 400

    if len(name) > 100 or len(email) > 254:
        return jsonify({
            "error": "Input is too long."
        }), 400

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return jsonify({
            "error": "Enter a valid email address."
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    try:

        password_hash = generate_password_hash(password)

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                name,
                email,
                password_hash,
                datetime.now().isoformat()
            )
        )

        conn.commit()

        return jsonify({
            "message": "Registration successful. Please login."
        }), 201

    except sqlite3.IntegrityError:

        return jsonify({
            "error": "Email already registered."
        }), 409

    finally:
        conn.close()


# =====================================================
# USER LOGIN
# =====================================================

@app.route("/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or not password:
        return jsonify({
            "error": "Email and password are required."
        }), 400

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM users WHERE email = ?",
        (email,)
    )

    user = cursor.fetchone()

    if not user or not check_password_hash(
        user["password_hash"], password
    ):

        conn.close()

        return jsonify({
            "error": "Invalid email or password."
        }), 401

    token = secrets.token_urlsafe(32)

    cursor.execute(
        """
        INSERT INTO user_sessions (user_id, token, created_at)
        VALUES (?, ?, ?)
        """,
        (
            user["id"],
            token,
            datetime.now().isoformat()
        )
    )

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Login successful.",
        "token": token,
        "user": {
            "id": user["id"],
            "name": user["name"],
            "email": user["email"]
        }
    }), 200


# =====================================================
# USER LOGOUT
# =====================================================

@app.route("/logout", methods=["POST"])
def logout():

    token = request.headers.get("Authorization", "")

    if token.startswith("Bearer "):
        token = token[7:]

    if not token:
        return jsonify({
            "error": "Token required."
        }), 401

    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "DELETE FROM user_sessions WHERE token = ?",
        (token,)
    )

    conn.commit()
    conn.close()

    return jsonify({
        "message": "Logged out successfully."
    }), 200


# =====================================================
# FILE UPLOAD
# =====================================================

@app.route("/upload", methods=["POST"])
def upload_file():

    try:

        if "file" not in request.files:
            return jsonify({
                "error": "No file selected"
            }), 400

        file = request.files["file"]

        if file.filename == "":
            return jsonify({
                "error": "No file selected"
            }), 400

        if not allowed_file(file.filename):
            return jsonify({
                "error": "Unsupported file format"
            }), 400

        filename = secure_filename(file.filename)

        if not filename:
            return jsonify({
                "error": "Invalid filename"
            }), 400

        file.save(
            os.path.join(UPLOAD_FOLDER, filename)
        )

        extension = filename.rsplit(".", 1)[1].lower()

        document_id = save_document(filename, extension)

        return jsonify({
            "message": "File uploaded successfully",
            "filename": filename,
            "document_id": document_id
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# TEXT EXTRACTION
# =====================================================

@app.route("/extract/<filename>", methods=["GET"])
def extract_file(filename):

    try:

        filename = secure_filename(filename)

        file_path = os.path.join(UPLOAD_FOLDER, filename)

        if not os.path.isfile(file_path):
            return jsonify({
                "error": "File not found"
            }), 404

        extension = filename.rsplit(".", 1)[1].lower()

        if extension == "pdf":

            return jsonify({
                "filename": filename,
                "extracted_text": get_pdf_text(filename)
            })

        if extension in ["xlsx", "xls", "csv"]:

            df = read_dataset(filename)

            return jsonify({
                "filename": filename,
                "columns": df.columns.tolist(),
                "total_rows": len(df),
                "total_columns": len(df.columns),
                "data": df.fillna("").to_dict(
                    orient="records"
                )
            })

        return jsonify({
            "error": "Unsupported format"
        }), 400

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# PDF SUMMARY
# =====================================================

@app.route("/summarize/<filename>", methods=["POST"])
def summarize_pdf(filename):

    try:

        filename = secure_filename(filename)

        text = get_pdf_text(filename)

        if text is None:
            return jsonify({
                "error": "PDF file not found"
            }), 404

        if not text.strip():
            return jsonify({
                "error": "No text found in PDF. OCR could not read this file."
            }), 400

        summary = generate_ai_response(
            "Summarize this PDF in simple English. "
            "Include main points and important information.\n\n"
            + text
        )

        save_ai_report(
            filename,
            "PDF Summary",
            summary
        )

        return jsonify({
            "filename": filename,
            "summary": summary
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# PDF QUESTION AND ANSWER
# =====================================================

@app.route("/ask/<filename>", methods=["POST"])
def ask_pdf(filename):

    try:

        filename = secure_filename(filename)

        text = get_pdf_text(filename)

        if text is None:
            return jsonify({
                "error": "PDF file not found"
            }), 404

        if not text.strip():
            return jsonify({
                "error": "No readable text found in PDF."
            }), 400

        question = (
            request.get_json(silent=True) or {}
        ).get("question", "").strip()

        if not question:
            return jsonify({
                "error": "Please provide a question"
            }), 400

        answer = generate_ai_response(
            "Answer using only this PDF. "
            "If the answer is unavailable, say so. "
            "Use simple English.\n\n"
            "DOCUMENT:\n" + text +
            "\n\nQUESTION:\n" + question
        )

        save_ai_report(
            filename,
            "PDF Question & Answer",
            answer,
            question=question
        )

        return jsonify({
            "filename": filename,
            "question": question,
            "answer": answer
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# PDF COMPARISON
# =====================================================

@app.route("/compare", methods=["POST"])
def compare_pdfs():

    try:

        file1 = secure_filename(
            request.form.get("file1", "").strip()
        )

        file2 = secure_filename(
            request.form.get("file2", "").strip()
        )

        if not file1 or not file2:
            return jsonify({
                "error": "Provide both PDF filenames"
            }), 400

        text1 = validate_pdf(file1)
        text2 = validate_pdf(file2)

        if text1 is None or text2 is None:
            return jsonify({
                "error": "One or both PDFs not found"
            }), 404

        if not text1.strip() or not text2.strip():
            return jsonify({
                "error": "One or both PDFs contain no readable text"
            }), 400

        comparison = generate_ai_response(
            "Compare these two PDF documents. Explain overview, "
            "similarities, differences and important points.\n\n"
            "DOCUMENT 1:\n" + text1 +
            "\n\nDOCUMENT 2:\n" + text2
        )

        save_ai_report(
            file1,
            "PDF Comparison",
            comparison,
            question="Compared with: " + file2
        )

        return jsonify({
            "file1": file1,
            "file2": file2,
            "comparison": comparison
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# DATASET INSIGHTS
# =====================================================

@app.route("/insights/<filename>", methods=["POST"])
def dataset_insights(filename):

    try:

        filename = secure_filename(filename)

        df = read_dataset(filename)

        if df is None:
            return jsonify({
                "error": "Dataset not found"
            }), 404

        if df.empty:
            return jsonify({
                "error": "Dataset is empty"
            }), 400

        question = (
            request.get_json(silent=True) or {}
        ).get("question", "").strip()

        if not question:
            question = (
                "Analyze this dataset and provide useful insights."
            )

        dataset_info = {
            "columns": df.columns.tolist(),
            "total_rows": len(df),
            "total_columns": len(df.columns),
            "data_types": df.dtypes.astype(str).to_dict(),
            "missing_values": df.isnull().sum().to_dict(),
            "statistics": df.describe(
                include="all"
            ).fillna("").to_dict(),
            "sample_data": df.head(30).fillna(
                ""
            ).to_dict(orient="records")
        }

        insights = generate_ai_response(
            "You are a data analyst. Analyze this dataset information "
            "and answer the question. Do not invent information.\n\n"
            "DATASET:\n" + str(dataset_info) +
            "\n\nQUESTION:\n" + question
        )

        save_ai_report(
            filename,
            "Dataset Insights",
            insights,
            question=question
        )

        return jsonify({
            "filename": filename,
            "question": question,
            "insights": insights
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# SMART EXTRACTION
# =====================================================

@app.route("/smart-extract/<filename>", methods=["POST"])
def smart_extract(filename):

    try:

        filename = secure_filename(filename)

        text = get_pdf_text(filename)

        if text is None:
            return jsonify({
                "error": "PDF file not found"
            }), 404

        if not text.strip():
            return jsonify({
                "error": "No text found in PDF"
            }), 400

        prompt = """
Extract the following information from this document:

1. Document type
2. Names of people or organizations
3. Important dates
4. Monetary amounts
5. Deadlines
6. Key points
7. Action items
8. Missing or unclear information

Do not invent information.
Write "Not mentioned" if information is unavailable.
Use simple English and clear headings.

DOCUMENT:
""" + text

        extracted_info = generate_ai_response(prompt)

        save_ai_report(
            filename,
            "Smart Extraction",
            extracted_info
        )

        return jsonify({
            "filename": filename,
            "smart_extraction": extracted_info
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# AUDIO SUMMARY
# =====================================================

@app.route("/audio-summary/<filename>", methods=["POST"])
def audio_summary(filename):

    try:

        filename = secure_filename(filename)

        text = get_pdf_text(filename)

        if text is None:
            return jsonify({
                "error": "PDF file not found"
            }), 404

        if not text.strip():
            return jsonify({
                "error": "No text found in PDF"
            }), 400

        language = (
            request.get_json(silent=True) or {}
        ).get("language", "en").lower()

        if language not in ["en", "te"]:
            return jsonify({
                "error": "Choose English (en) or Telugu (te)"
            }), 400

        language_instruction = (
            "Write the summary in simple Telugu."
            if language == "te"
            else "Write the summary in simple English."
        )

        summary = generate_ai_response(
            "Summarize this document in a short, clear format. "
            + language_instruction
            + " Keep it suitable for listening as audio.\n\n"
            + text
        )

        audio_filename = str(uuid.uuid4()) + ".mp3"

        audio_path = os.path.join(
            AUDIO_FOLDER,
            audio_filename
        )

        gTTS(
            text=summary,
            lang=language,
            slow=False
        ).save(audio_path)

        save_ai_report(
            filename,
            "Audio Summary",
            summary,
            language=language,
            audio_filename=audio_filename
        )

        return jsonify({
            "filename": filename,
            "language": language,
            "summary": summary,
            "audio_url": "/audio/" + audio_filename
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# PLAY AUDIO
# =====================================================

@app.route("/audio/<filename>", methods=["GET"])
def get_audio(filename):

    filename = secure_filename(filename)

    if not filename.lower().endswith(".mp3"):
        return jsonify({
            "error": "Invalid audio file"
        }), 400

    return send_from_directory(
        AUDIO_FOLDER,
        filename,
        mimetype="audio/mpeg"
    )


# =====================================================
# DOCUMENT HISTORY
# =====================================================

@app.route("/history", methods=["GET"])
def document_history():

    try:

        history = get_history()

        return jsonify({
            "total_reports": len(history),
            "history": history
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# VIEW INDIVIDUAL REPORT
# =====================================================

@app.route("/report/<int:report_id>", methods=["GET"])
def view_report(report_id):

    try:

        report = get_report(report_id)

        if report is None:
            return jsonify({
                "error": "Report not found"
            }), 404

        return jsonify({
            "report": report,
            "content": report.get("content", "")
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# AI RESUME ANALYZER
# =====================================================

@app.route("/resume-analyze/<filename>", methods=["POST"])
def resume_analyze(filename):

    try:

        filename = secure_filename(filename)

        resume_text = validate_pdf(filename)

        if resume_text is None:
            return jsonify({
                "error": "Resume PDF not found"
            }), 404

        if not resume_text.strip():
            return jsonify({
                "error": "No readable text found in resume. "
                         "OCR could not extract text."
            }), 400

        prompt = """
You are an experienced resume reviewer.

Analyze the following resume for general ATS readiness.

Provide:
1. Estimated ATS score out of 100.
2. Resume formatting and readability feedback.
3. Skills identified.
4. Education details identified.
5. Experience and project highlights.
6. Strengths.
7. Weaknesses.
8. Missing or recommended resume sections.
9. Specific improvement suggestions.

Important:
- Clearly say that the ATS score is an estimate, not a real score from a company's ATS.
- Do not invent qualifications, skills, experience or achievements.
- If information is missing, say "Not mentioned".
- Give practical suggestions in simple English.

RESUME:
""" + resume_text

        analysis = generate_ai_response(prompt)

        score_match = re.search(
            r"(?:ATS\s*)?Score\s*[:\-]?\s*(\d{1,3})\s*(?:/100|%)?",
            analysis,
            re.IGNORECASE
        )

        ats_score = None

        if score_match:
            ats_score = min(
                100,
                int(score_match.group(1))
            )

        save_ai_report(
            filename,
            "Resume ATS Analysis",
            analysis
        )

        return jsonify({
            "filename": filename,
            "ats_score": ats_score,
            "score_note": (
                "Estimated score only; actual ATS scores vary "
                "by employer and system."
            ),
            "analysis": analysis
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# JOB DESCRIPTION MATCHER
# =====================================================

@app.route("/job-match/<filename>", methods=["POST"])
def job_description_match(filename):

    try:

        filename = secure_filename(filename)

        resume_text = validate_pdf(filename)

        if resume_text is None:
            return jsonify({
                "error": "Resume PDF not found"
            }), 404

        if not resume_text.strip():
            return jsonify({
                "error": "No readable text found in resume"
            }), 400

        data = request.get_json(silent=True) or {}

        job_description = data.get(
            "job_description", ""
        ).strip()

        if not job_description:
            return jsonify({
                "error": "Please provide a job description"
            }), 400

        prompt = """
You are an AI resume and job matching assistant.

Compare the candidate's resume with the job description.

Provide:
1. Estimated job match percentage out of 100.
2. Matching skills.
3. Missing or weak skills.
4. Relevant project or experience matches.
5. Important job-description keywords missing from the resume.
6. Suggestions to improve the resume for this role.
7. A short overall conclusion.

Do not invent candidate skills or experience.
Clearly state that the match percentage is an estimate, not an employer's actual ATS result.
Use simple English.

RESUME:
""" + resume_text + """

JOB DESCRIPTION:
""" + job_description

        match_result = generate_ai_response(prompt)

        score_match = re.search(
            r"(?:match(?:\s+percentage|\s+score)?|overall\s+match)"
            r"\s*[:\-]?\s*(\d{1,3})\s*%?",
            match_result,
            re.IGNORECASE
        )

        match_percentage = None

        if score_match:
            match_percentage = min(
                100,
                int(score_match.group(1))
            )

        save_ai_report(
            filename,
            "Job Description Match",
            match_result,
            question="Job Description matching analysis"
        )

        return jsonify({
            "filename": filename,
            "match_percentage": match_percentage,
            "match_note": (
                "Estimated match only; employers may use "
                "different criteria."
            ),
            "analysis": match_result
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# SMART DOCUMENT VERSION TRACKING
# =====================================================

@app.route("/compare-versions", methods=["POST"])
def compare_versions():

    try:

        old_filename = secure_filename(
            request.form.get("old_file", "").strip()
        )

        new_filename = secure_filename(
            request.form.get("new_file", "").strip()
        )

        if not old_filename or not new_filename:
            return jsonify({
                "error": "Provide both old_file and new_file"
            }), 400

        old_text = validate_pdf(old_filename)
        new_text = validate_pdf(new_filename)

        if old_text is None or new_text is None:
            return jsonify({
                "error": "One or both PDF documents were not found"
            }), 404

        if not old_text.strip() or not new_text.strip():
            return jsonify({
                "error": "One or both PDFs contain no readable text"
            }), 400

        prompt = """
You are a document version comparison assistant.

Compare the old and new versions of the document.

Explain:
1. Main changes.
2. Newly added information.
3. Removed information.
4. Modified information.
5. Important changes in dates, amounts or conditions.
6. Overall summary of the version changes.

Do not invent changes. If a change cannot be identified, say so.
Use clear headings and simple English.

OLD VERSION:
""" + old_text + """

NEW VERSION:
""" + new_text

        ai_comparison = generate_ai_response(prompt)

        diff_lines = list(difflib.unified_diff(
            old_text.splitlines(),
            new_text.splitlines(),
            fromfile="Old Version",
            tofile="New Version",
            lineterm=""
        ))

        text_difference = "\n".join(
            diff_lines[:300]
        )

        final_result = (
            "AI VERSION ANALYSIS\n\n"
            + ai_comparison
            + "\n\nTEXT-LEVEL DIFFERENCES\n\n"
            + (
                text_difference
                if text_difference
                else "No text differences found."
            )
        )

        save_ai_report(
            old_filename,
            "Document Version Tracking",
            final_result,
            question="Compared with new version: " + new_filename
        )

        return jsonify({
            "old_file": old_filename,
            "new_file": new_filename,
            "comparison": ai_comparison,
            "text_difference": text_difference
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# DOCUMENT RISK CHECKER
# =====================================================

@app.route("/risk-check/<filename>", methods=["POST"])
def document_risk_check(filename):

    try:

        filename = secure_filename(filename)

        document_text = validate_pdf(filename)

        if document_text is None:
            return jsonify({
                "error": "PDF document not found"
            }), 404

        if not document_text.strip():
            return jsonify({
                "error": "No readable text found in PDF"
            }), 400

        prompt = """
You are a document review assistant.

Review this document and identify possible risks or missing information.

Check for:
1. Missing important details.
2. Unclear or ambiguous statements.
3. Important dates and deadlines.
4. Expired dates, if clearly identifiable.
5. Inconsistent amounts or details.
6. Missing signatures or fields, if relevant.
7. Unusual or potentially concerning clauses.
8. Important conditions that may need clarification.

For every issue:
- Explain what was found.
- Explain why it may need attention.
- Suggest what the reader should verify.

Do not declare a clause illegal or make unsupported legal conclusions.
Do not invent facts.
If no issue is identified, say that no obvious issue was found in the provided text.
Clearly mention that this is an AI-assisted review, not professional legal advice.
Use simple English.

DOCUMENT:
""" + document_text

        risk_result = generate_ai_response(prompt)

        save_ai_report(
            filename,
            "Document Risk Check",
            risk_result
        )

        return jsonify({
            "filename": filename,
            "risk_analysis": risk_result,
            "note": (
                "AI-assisted review only. Verify important matters "
                "with a qualified professional."
            )
        })

    except Exception as e:

        return jsonify({
            "error": str(e)
        }), 500


# =====================================================
# START SERVER
# =====================================================

# =====================================================
# REGISTER EXTRA FEATURES
# =====================================================

from extra_features import register_extra_routes

register_extra_routes(
    app,
    generate_ai_response,
    get_pdf_text,
    save_ai_report
)


# =====================================================
# START SERVER
# =====================================================

if __name__ == "__main__":

    app.run(debug=True)