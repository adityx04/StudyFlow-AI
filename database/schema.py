SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS students (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE, created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, filename TEXT NOT NULL, pages INTEGER NOT NULL,
    text TEXT NOT NULL, text_size INTEGER NOT NULL, summary_json TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(student_id) REFERENCES students(id)
);
CREATE TABLE IF NOT EXISTS topics (
    id INTEGER PRIMARY KEY, document_id INTEGER NOT NULL, name TEXT NOT NULL, description TEXT DEFAULT '',
    FOREIGN KEY(document_id) REFERENCES documents(id), UNIQUE(document_id, name)
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, topic TEXT NOT NULL, question_type TEXT NOT NULL,
    difficulty TEXT NOT NULL, question TEXT NOT NULL, options_json TEXT, correct_answer TEXT NOT NULL,
    explanation TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(student_id) REFERENCES students(id)
);
CREATE TABLE IF NOT EXISTS test_attempts (
    id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, topic TEXT NOT NULL, difficulty TEXT NOT NULL,
    total_questions INTEGER NOT NULL, correct_answers INTEGER NOT NULL, score REAL NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(student_id) REFERENCES students(id)
);
CREATE TABLE IF NOT EXISTS test_answers (
    id INTEGER PRIMARY KEY, attempt_id INTEGER NOT NULL, question_id INTEGER, topic TEXT NOT NULL,
    is_correct INTEGER NOT NULL, selected_answer TEXT, FOREIGN KEY(attempt_id) REFERENCES test_attempts(id)
);
CREATE TABLE IF NOT EXISTS study_sessions (
    id INTEGER PRIMARY KEY, student_id INTEGER NOT NULL, topic TEXT, activity TEXT NOT NULL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP, FOREIGN KEY(student_id) REFERENCES students(id)
);
"""
