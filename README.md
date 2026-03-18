# Internship Portal Chatbot

A Flask-based Crelon Internship Assistant focused on:

1. Internship discovery
2. Skill recommendation across student domains
3. Platform FAQ and guidance
4. Startup candidate matching
5. Chat analytics for product insights

## Setup

1. Install dependencies: `pip install -r requirements.txt`
2. Set up MySQL database:
   - Install MySQL if not already installed.
   - Run the SQL script in `sql/setup.sql` to create the database and tables.
   - Update `.env` with your MySQL credentials (DB_PASSWORD).
3. Run the app: `python app.py`
4. Optional backend smoke test (after app starts): `powershell -ExecutionPolicy Bypass -File scripts/smoke_test.ps1`

## API Endpoints

- `GET /health`: Check backend and assistant identity
- `GET /chat/help`: Return assistant help menu
- `GET /internships?limit=20&offset=0`: Paginated internship listing
- `POST /recommend`: Structured recommendation API (`message` in JSON body)
- `POST /chat/message`: Main assistant chat (greeting/help/FAQ/skills/internships/startup support)
- `GET /chat/history?session_id=<id>&limit=100&offset=0`: Paginated chat history
- `GET /chat/analytics?days=7`: Intent/event analytics summary
- `GET /faqs`: List FAQ entries
- `POST /faqs`: Add FAQ (`question`, `answer` in JSON body)
- `POST /startup/match`: Candidate matching (`skills` list or comma-separated string)

## Backend Readiness Checklist

- `/health` returns `db: ok` and no missing schema in `missing_tables`.
- `/chat/message` works for greeting, FAQ, internship recommendation, and skill advice.
- `/startup/match` returns ranked candidates with `score`, `matched_skills`, `missing_skills`.
- `/chat/analytics` returns intent and event breakdown for recent days.
