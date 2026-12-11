
from flask import request, jsonify, send_file
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from database import get_connection, get_report

from io import BytesIO
from xml.sax.saxutils import escape

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

from docx import Document

import json
import re


def register_extra_routes(app, generate_ai_response, get_pdf_text,
                          save_ai_report):

    # =========================================
    # AUTHENTICATION HELPER
    # =========================================

    def get_authenticated_user():

        authorization = request.headers.get("Authorization", "")

        if not authorization.startswith("Bearer "):
            return None

        token = authorization[7:].strip()

        if not token:
            return None

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT users.id, users.name, users.email,
                   users.password_hash
            FROM users
            JOIN user_sessions
            ON users.id = user_sessions.user_id
            WHERE user_sessions.token = ?
        """, (token,))

        user = cursor.fetchone()
        conn.close()

        return user

    # =========================================
    # GET USER PROFILE
    # =========================================

    @app.route("/profile", methods=["GET"])
    def get_profile():

        user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please login again."
            }), 401

        return jsonify({
            "user": {
                "id": user["id"],
                "name": user["name"],
                "email": user["email"]
            }
        }), 200

    # =========================================
    # UPDATE USER PROFILE
    # =========================================

    @app.route("/profile", methods=["PUT"])
    def update_profile():

        user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please login again."
            }), 401

        data = request.get_json(silent=True) or {}

        name = data.get("name", "").strip()
        email = data.get("email", "").strip().lower()

        if not name or not email:
            return jsonify({
                "error": "Name and email are required."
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

            cursor.execute("""
                UPDATE users
                SET name = ?, email = ?
                WHERE id = ?
            """, (name, email, user["id"]))

            conn.commit()

            return jsonify({
                "message": "Profile updated successfully.",
                "user": {
                    "id": user["id"],
                    "name": name,
                    "email": email
                }
            }), 200

        except Exception as e:

            if "UNIQUE" in str(e).upper():
                return jsonify({
                    "error": "This email is already registered."
                }), 409

            return jsonify({
                "error": str(e)
            }), 500

        finally:
            conn.close()

    # =========================================
    # CHANGE PASSWORD
    # =========================================

    @app.route("/change-password", methods=["POST"])
    def change_password():

        user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please login again."
            }), 401

        data = request.get_json(silent=True) or {}

        current_password = data.get("current_password", "")
        new_password = data.get("new_password", "")

        if not current_password or not new_password:
            return jsonify({
                "error": "Both password fields are required."
            }), 400

        if not check_password_hash(
            user["password_hash"], current_password
        ):
            return jsonify({
                "error": "Current password is incorrect."
            }), 400

        if len(new_password) < 8:
            return jsonify({
                "error": "New password must contain at least 8 characters."
            }), 400

        new_hash = generate_password_hash(new_password)

        conn = get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE id = ?
        """, (new_hash, user["id"]))

        conn.commit()
        conn.close()

        return jsonify({
            "message": "Password changed successfully."
        }), 200

    # =========================================
    # GENERATE AI QUIZ FROM PDF
    # =========================================

    @app.route("/generate-quiz/<filename>", methods=["POST"])
    def generate_quiz(filename):

        user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please login again."
            }), 401

        filename = secure_filename(filename)

        text = get_pdf_text(filename)

        if text is None:
            return jsonify({
                "error": "PDF file not found."
            }), 404

        if not text.strip():
            return jsonify({
                "error": "No readable text found in this PDF."
            }), 400

        data = request.get_json(silent=True) or {}

        try:
            count = int(data.get("count", 5))
        except (ValueError, TypeError):
            count = 5

        count = max(3, min(count, 10))

        prompt = f"""
Create exactly {count} multiple-choice questions from the
following document.

Return ONLY valid JSON.
Do not include Markdown code fences.

Use this exact structure:

{{
  "questions": [
    {{
      "question": "Question text",
      "options": {{
        "A": "Option A",
        "B": "Option B",
        "C": "Option C",
        "D": "Option D"
      }},
      "correct_answer": "A",
      "explanation": "Short explanation"
    }}
  ]
}}

Rules:
- Questions must be based only on the document.
- Every question must have exactly four options.
- Only one option must be correct.
- correct_answer must be A, B, C or D.
- Do not invent facts.
- Use simple English.

DOCUMENT:
{text[:25000]}
"""

        try:

            ai_response = generate_ai_response(prompt)

            cleaned = ai_response.strip()

            cleaned = re.sub(
                r"^```(?:json)?\s*",
                "",
                cleaned,
                flags=re.IGNORECASE
            )

            cleaned = re.sub(r"\s*```$", "", cleaned)

            start = cleaned.find("{")
            end = cleaned.rfind("}")

            if start == -1 or end == -1:
                raise ValueError(
                    "AI did not return valid JSON."
                )

            quiz_data = json.loads(
                cleaned[start:end + 1]
            )

            questions = quiz_data.get("questions", [])

            valid_questions = []

            for question in questions:

                if not isinstance(question, dict):
                    continue

                options = question.get("options", {})
                answer = str(
                    question.get("correct_answer", "")
                ).strip().upper()

                question_text = str(
                    question.get("question", "")
                ).strip()

                explanation = str(
                    question.get("explanation", "")
                ).strip()

                # Accept dictionary or list options
                if isinstance(options, dict):

                    option_list = [
                        options.get("A"),
                        options.get("B"),
                        options.get("C"),
                        options.get("D")
                    ]

                elif isinstance(options, list):

                    option_list = options[:4]

                else:
                    continue

                # Validate all four options
                if len(option_list) != 4:
                    continue

                if not all(
                    isinstance(option, str) and option.strip()
                    for option in option_list
                ):
                    continue

                if not question_text:
                    continue

                if answer not in ["A", "B", "C", "D"]:
                    continue

                # Convert A/B/C/D into option text
                correct_option = option_list[
                    ["A", "B", "C", "D"].index(answer)
                ]

                # Frontend expects an array of options
                valid_questions.append({
                    "question": question_text,

                    "options": option_list,

                    "correct_answer": correct_option,

                    "correct_answer_letter": answer,

                    "explanation": explanation
                })

            if not valid_questions:
                raise ValueError(
                    "No valid questions were generated. Please try again."
                )

            # Save quiz report
            save_ai_report(
                filename,
                "AI Generated Quiz",
                json.dumps(
                    valid_questions,
                    ensure_ascii=False
                ),
                question="Generated practice quiz"
            )

            return jsonify({
                "filename": filename,
                "total_questions": len(valid_questions),
                "questions": valid_questions
            }), 200

        except Exception as e:

            return jsonify({
                "error": "Quiz generation failed: " + str(e)
            }), 500

    # =========================================
    # EXPORT REPORT AS PDF OR WORD
    # =========================================

    @app.route(
        "/export-report/<int:report_id>/<file_format>",
        methods=["GET"]
    )
    def export_report(report_id, file_format):

        user = get_authenticated_user()

        if not user:
            return jsonify({
                "error": "Please login again."
            }), 401

        file_format = file_format.lower()

        if file_format not in ["pdf", "docx"]:
            return jsonify({
                "error": "Choose pdf or docx format."
            }), 400

        report = get_report(report_id)

        if report is None:
            return jsonify({
                "error": "Report not found."
            }), 404

        title = str(
            report.get("report_type", "AI Report")
        )

        content = str(
            report.get("content", "")
        )

        created_at = str(
            report.get("created_at", "")
        )

        safe_title = re.sub(
            r"[^A-Za-z0-9_-]+",
            "_",
            title
        ).strip("_") or "AI_Report"

        # PDF EXPORT
        if file_format == "pdf":

            buffer = BytesIO()

            pdf = SimpleDocTemplate(
                buffer,
                pagesize=A4,
                rightMargin=45,
                leftMargin=45,
                topMargin=45,
                bottomMargin=45
            )

            styles = getSampleStyleSheet()

            story = [
                Paragraph(
                    escape(title),
                    styles["Title"]
                ),
                Spacer(1, 12)
            ]

            if created_at:

                story.append(
                    Paragraph(
                        "Created: " + escape(created_at),
                        styles["Normal"]
                    )
                )

                story.append(Spacer(1, 15))

            for line in content.splitlines():

                if line.strip():

                    story.append(
                        Paragraph(
                            escape(line),
                            styles["BodyText"]
                        )
                    )

                else:
                    story.append(Spacer(1, 8))

            pdf.build(story)

            buffer.seek(0)

            return send_file(
                buffer,
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{safe_title}_{report_id}.pdf"
            )

        # WORD EXPORT
        document = Document()

        document.add_heading(title, level=1)

        if created_at:
            document.add_paragraph(
                "Created: " + created_at
            )

        for line in content.splitlines():
            document.add_paragraph(line)

        buffer = BytesIO()

        document.save(buffer)

        buffer.seek(0)

        return send_file(
            buffer,
            mimetype=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
            as_attachment=True,
            download_name=f"{safe_title}_{report_id}.docx"
        )

    print("DocuMind AI extra feature routes registered.")
