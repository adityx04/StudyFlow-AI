# StudyFlow AI — Personalized PDF Study Agent

A college-ready Streamlit project that turns course PDFs into summaries, an AI tutor, practice questions, tests, performance analytics, and an adaptive study plan.

## Features

- Multi-PDF upload with safe PyMuPDF text extraction and scanned-PDF guidance
- Gemini-powered structured summaries, topics, definitions, formulas and concepts
- Grounded chat tutor that says when the uploaded material does not cover an answer
- MCQ, True/False, short-answer and descriptive question generation
- Test mode, SQLite persistence, score history and topic performance charts
- Adaptive plan: <50% revises with easy work; 50–75% uses medium practice; >75% advances to hard work/new topics
- Clearly-labelled demo charts before the first test

## Architecture

`app.py` coordinates the Streamlit pages. `database/db.py` owns all SQLite queries and schema initialization. `services/pdf_processor.py` extracts and limits PDF text. `services/ai_service.py` calls Gemini and validates structured JSON; prompts live in `services/ai_prompts.py`. Analytics and adaptive recommendations are in `performance_analyzer.py` and `study_planner.py`.

## Installation (Windows PowerShell)

```powershell
cd C:\Users\PC\Documents\Codex\2026-08-17\files-pasted-by-the-user-build\outputs\studyflow_ai_django
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Open `.env` and replace `your_api_key_here` with a Gemini API key from Google AI Studio. Do not commit this file.

Run the application:

```powershell
streamlit run app.py
```

## Database

The local SQLite file is created at `data/study_agent.db`. It stores students, uploaded document metadata/text, extracted topics, generated questions, test attempts, individual answers and study-session events. Database work is intentionally separate from UI code.

## How personalization works

After every submitted test, the app calculates per-topic averages. The lowest topic becomes the next session recommendation. A below-50% topic receives revision plus easy questions; 50–75% receives targeted medium practice; above 75% is encouraged toward harder work or a related next topic. Because every attempt is retained, the Performance page also compares the latest score with earlier results.

## Future improvements

- OCR for image-only PDFs
- Login/password hashing and multiple user accounts
- Spaced-repetition scheduling and completion tracking
- Source citations to PDF page/chunk in tutor answers
- Question review/editing, exports, and instructor dashboards
- Background task queue for very large documents
