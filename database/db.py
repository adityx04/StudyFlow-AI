import json
import sqlite3
from pathlib import Path
from typing import Any
from .schema import SCHEMA

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "study_agent.db"

def connection() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn

def get_or_create_student(name: str) -> int:
    with connection() as c:
        c.execute("INSERT OR IGNORE INTO students(name) VALUES (?)", (name.strip() or "Student",))
        return c.execute("SELECT id FROM students WHERE name=?", (name.strip() or "Student",)).fetchone()["id"]

def save_document(student_id: int, filename: str, pages: int, text: str, summary: dict[str, Any], topics: list[dict[str, str]]) -> int:
    with connection() as c:
        cur = c.execute("INSERT INTO documents(student_id,filename,pages,text,text_size,summary_json) VALUES(?,?,?,?,?,?)",
            (student_id, filename, pages, text, len(text), json.dumps(summary)))
        doc_id = cur.lastrowid
        c.executemany("INSERT OR IGNORE INTO topics(document_id,name,description) VALUES(?,?,?)",
            [(doc_id, x.get("name", "General"), x.get("description", "")) for x in topics])
        return doc_id

def documents(student_id: int) -> list[dict]:
    with connection() as c:
        return [dict(x) for x in c.execute("SELECT * FROM documents WHERE student_id=? ORDER BY id DESC", (student_id,))]

def document_topics(student_id: int) -> list[str]:
    with connection() as c:
        rows = c.execute("SELECT DISTINCT t.name FROM topics t JOIN documents d ON d.id=t.document_id WHERE d.student_id=? ORDER BY t.name", (student_id,)).fetchall()
        return [r["name"] for r in rows]

def material(student_id: int, limit: int = 30000) -> str:
    return "\n\n".join(d["text"] for d in documents(student_id))[:limit]

def save_questions(student_id: int, items: list[dict]) -> None:
    with connection() as c:
        c.executemany("INSERT INTO questions(student_id,topic,question_type,difficulty,question,options_json,correct_answer,explanation) VALUES(?,?,?,?,?,?,?,?)",
        [(student_id, q["topic"], q["type"], q["difficulty"], q["question"], json.dumps(q.get("options", [])), q["answer"], q["explanation"]) for q in items])

def recent_questions(student_id: int, topic: str, difficulty: str, count: int) -> list[dict]:
    with connection() as c:
        rows = c.execute("SELECT * FROM questions WHERE student_id=? AND topic=? AND difficulty=? ORDER BY id DESC LIMIT ?", (student_id,topic,difficulty,count)).fetchall()
    out=[]
    for r in rows:
        q=dict(r); q["options"]=json.loads(q["options_json"] or "[]"); out.append(q)
    return out

def save_attempt(student_id: int, topic: str, difficulty: str, answers: list[dict]) -> None:
    total=len(answers); correct=sum(a["correct"] for a in answers); score=round(100*correct/total, 1) if total else 0
    with connection() as c:
        cur=c.execute("INSERT INTO test_attempts(student_id,topic,difficulty,total_questions,correct_answers,score) VALUES(?,?,?,?,?,?)",(student_id,topic,difficulty,total,correct,score))
        c.executemany("INSERT INTO test_answers(attempt_id,question_id,topic,is_correct,selected_answer) VALUES(?,?,?,?,?)",[(cur.lastrowid,a.get("id"),a["topic"],int(a["correct"]),a.get("selected")) for a in answers])

def analytics(student_id: int) -> tuple[list[dict], list[dict]]:
    with connection() as c:
        attempts=[dict(x) for x in c.execute("SELECT * FROM test_attempts WHERE student_id=? ORDER BY created_at",(student_id,))]
        topics=[dict(x) for x in c.execute("SELECT topic, ROUND(AVG(score),1) score, COUNT(*) attempts FROM test_attempts WHERE student_id=? GROUP BY topic",(student_id,))]
    return attempts, topics

def dashboard(student_id: int) -> dict:
    attempts, topic_scores=analytics(student_id)
    with connection() as c: sessions=c.execute("SELECT COUNT(*) n FROM study_sessions WHERE student_id=?",(student_id,)).fetchone()["n"]
    ordered=sorted(topic_scores,key=lambda x:x["score"])
    return {"sessions":sessions,"tests":len(attempts),"average":round(sum(x["score"] for x in attempts)/len(attempts),1) if attempts else 0,"strong":ordered[-1]["topic"] if ordered else "—","weak":ordered[0]["topic"] if ordered else "—"}

def log_session(student_id: int, topic: str, activity: str) -> None:
    with connection() as c: c.execute("INSERT INTO study_sessions(student_id,topic,activity) VALUES(?,?,?)",(student_id,topic,activity))
