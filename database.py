"""database.py - all SQLite operations for SkillTrack.

Every query is parameterized (uses ?) so user input can never change the SQL.
The app (app.py) only talks to the database through the functions in this file.
"""
import sqlite3
from contextlib import contextmanager
from datetime import date
from pathlib import Path

import pandas as pd

DB_PATH = Path(__file__).parent / "skilltrack.db"
CATEGORIES = ["Programming", "Web Development", "Database", "AI/ML", "Other"]
MAX_LEVEL = 10  # proficiency scale: 1 (beginner) to 10 (expert)

SKILL_COLUMNS = ["id", "name", "category", "current_level", "target_level", "created_at", "is_demo"]
ASSESSMENT_COLUMNS = ["id", "name", "subject", "score", "max_marks", "taken_on", "percentage", "is_demo"]


@contextmanager
def get_connection():
    """Open a connection, commit on success, roll back on error, always close."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """Create the tables if they do not exist yet (runs at every app start)."""
    with get_connection() as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS skills (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                current_level INTEGER NOT NULL,
                target_level INTEGER NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                is_demo INTEGER NOT NULL DEFAULT 0)"""
        )
        conn.execute(
            """CREATE TABLE IF NOT EXISTS assessments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                subject TEXT NOT NULL,
                score REAL NOT NULL,
                max_marks REAL NOT NULL,
                taken_on TEXT NOT NULL,
                is_demo INTEGER NOT NULL DEFAULT 0)"""
        )


# ---------- Validation (raises ValueError with a friendly message) ----------

def _check_skill(name, category, current, target, skill_id=None):
    name = (name or "").strip()
    if not name:
        raise ValueError("Skill name cannot be empty.")
    if category not in CATEGORIES:
        raise ValueError("Please choose a valid category.")
    if not (1 <= current <= MAX_LEVEL and 1 <= target <= MAX_LEVEL):
        raise ValueError(f"Levels must be between 1 and {MAX_LEVEL}.")
    if target < current:
        raise ValueError("Target level cannot be lower than the current level.")
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM skills WHERE LOWER(name) = LOWER(?) AND id != ?",
            (name, skill_id or -1),
        ).fetchone()
    if row:
        raise ValueError(f"The skill '{name}' already exists.")
    return name


def _check_assessment(name, subject, score, max_marks):
    name, subject = (name or "").strip(), (subject or "").strip()
    if not name or not subject:
        raise ValueError("Assessment name and subject cannot be empty.")
    if max_marks <= 0:
        raise ValueError("Maximum marks must be greater than 0.")
    if score < 0 or score > max_marks:
        raise ValueError("Score must be between 0 and the maximum marks.")
    return name, subject


# ---------- Skills ----------

def add_skill(name, category, current, target, is_demo=0):
    name = _check_skill(name, category, current, target)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO skills (name, category, current_level, target_level, is_demo) VALUES (?, ?, ?, ?, ?)",
            (name, category, int(current), int(target), is_demo),
        )


def update_skill(skill_id, name, category, current, target):
    name = _check_skill(name, category, current, target, skill_id)
    with get_connection() as conn:
        conn.execute(
            "UPDATE skills SET name = ?, category = ?, current_level = ?, target_level = ? WHERE id = ?",
            (name, category, int(current), int(target), skill_id),
        )


def delete_skill(skill_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM skills WHERE id = ?", (skill_id,))


def get_skills():
    """Return all skills as a DataFrame (newest first). Empty DataFrame if none."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM skills ORDER BY id DESC").fetchall()
    return pd.DataFrame([dict(r) for r in rows], columns=SKILL_COLUMNS)


# ---------- Assessments ----------

def add_assessment(name, subject, score, max_marks, taken_on, is_demo=0):
    name, subject = _check_assessment(name, subject, score, max_marks)
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO assessments (name, subject, score, max_marks, taken_on, is_demo) VALUES (?, ?, ?, ?, ?, ?)",
            (name, subject, float(score), float(max_marks), str(taken_on), is_demo),
        )


def update_assessment(assessment_id, name, subject, score, max_marks, taken_on):
    name, subject = _check_assessment(name, subject, score, max_marks)
    with get_connection() as conn:
        conn.execute(
            "UPDATE assessments SET name = ?, subject = ?, score = ?, max_marks = ?, taken_on = ? WHERE id = ?",
            (name, subject, float(score), float(max_marks), str(taken_on), assessment_id),
        )


def delete_assessment(assessment_id):
    with get_connection() as conn:
        conn.execute("DELETE FROM assessments WHERE id = ?", (assessment_id,))


def get_assessments():
    """Return all assessments with a calculated percentage column (newest first)."""
    with get_connection() as conn:
        rows = conn.execute("SELECT * FROM assessments ORDER BY taken_on DESC, id DESC").fetchall()
    df = pd.DataFrame([dict(r) for r in rows], columns=[c for c in ASSESSMENT_COLUMNS if c != "percentage"])
    df["percentage"] = (df["score"] / df["max_marks"] * 100).round(1) if not df.empty else []
    return df[ASSESSMENT_COLUMNS]


# ---------- Demo data ----------

DEMO_SKILLS = [
    ("Python", "Programming", 6, 9), ("C", "Programming", 4, 7),
    ("HTML & CSS", "Web Development", 7, 8), ("React.js", "Web Development", 4, 8),
    ("MySQL", "Database", 5, 8), ("SQLite", "Database", 6, 7),
    ("Machine Learning", "AI/ML", 3, 8), ("Pandas", "AI/ML", 5, 8),
    ("Git & GitHub", "Other", 5, 7),
]
DEMO_ASSESSMENTS = [
    ("Python Quiz 1", "Python", 38, 50, 60), ("DBMS Unit Test", "Database", 31, 50, 45),
    ("Web Dev Lab Exam", "Web Development", 44, 50, 30), ("ML Mid Test", "AI/ML", 27, 50, 15),
    ("C Programming Test", "Programming", 35, 50, 8), ("Python Quiz 2", "Python", 43, 50, 2),
]


def load_demo_data():
    """Insert demo rows (marked is_demo=1). Skips skills that already exist."""
    for name, cat, cur, tgt in DEMO_SKILLS:
        try:
            add_skill(name, cat, cur, tgt, is_demo=1)
        except ValueError:
            pass  # a skill with this name already exists, so leave it alone
    today = date.today()
    for name, subject, score, mx, days_ago in DEMO_ASSESSMENTS:
        add_assessment(name, subject, score, mx, today - pd.Timedelta(days=days_ago), is_demo=1)


def clear_demo_data():
    """Delete ONLY demo rows. Anything the user added themselves is kept."""
    with get_connection() as conn:
        conn.execute("DELETE FROM skills WHERE is_demo = 1")
        conn.execute("DELETE FROM assessments WHERE is_demo = 1")


def has_demo_data():
    with get_connection() as conn:
        n = conn.execute(
            "SELECT (SELECT COUNT(*) FROM skills WHERE is_demo = 1) + (SELECT COUNT(*) FROM assessments WHERE is_demo = 1)"
        ).fetchone()[0]
    return n > 0
