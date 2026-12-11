
import sqlite3
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATABASE = os.path.join(BASE_DIR, "documind.db")


def get_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            filename TEXT NOT NULL,
            file_type TEXT,
            uploaded_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            document_id INTEGER,
            report_type TEXT NOT NULL,
            question TEXT,
            content TEXT,
            language TEXT,
            audio_filename TEXT,
            created_at TEXT,
            FOREIGN KEY (document_id) REFERENCES documents(id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TEXT
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT NOT NULL UNIQUE,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.commit()
    conn.close()


def save_document(filename, file_type):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO documents (filename, file_type, uploaded_at)
        VALUES (?, ?, ?)
    """, (filename, file_type, datetime.now().isoformat()))

    document_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return document_id


def save_report(document_id, report_type, content,
                question=None, language=None, audio_filename=None):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO reports
        (document_id, report_type, question, content,
         language, audio_filename, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (
        document_id, report_type, question, content,
        language, audio_filename, datetime.now().isoformat()
    ))

    conn.commit()
    conn.close()


def get_history():
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            reports.id,
            documents.filename,
            documents.file_type,
            reports.report_type,
            reports.question,
            reports.content,
            reports.language,
            reports.audio_filename,
            reports.created_at
        FROM reports
        LEFT JOIN documents
        ON reports.document_id = documents.id
        ORDER BY reports.id DESC
    """)

    history = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return history


def get_report(report_id):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM reports WHERE id = ?",
        (report_id,)
    )

    report = cursor.fetchone()
    conn.close()
    return dict(report) if report else None
