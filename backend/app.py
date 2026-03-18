import logging
import os
import time

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from mysql.connector import Error as MySQLError
from mysql.connector import pooling
from werkzeug.exceptions import HTTPException

from services.candidate_matcher import match_candidates
from services.chat_analytics import ensure_analytics_table, get_analytics_summary, log_chat_event
from services.conversation_service import (
    HELP_MENU,
    gratitude_response,
    greeting_response,
    platform_guidance_response,
    small_talk_response,
)
from services.db_guard import get_missing_tables
from services.faq_service import add_faq, ensure_faq_table, get_all_faqs, get_faq_answer
from services.internship_recommender import recommend_internships
from services.intent_service import detect_domains, detect_intent, extract_query_terms, extract_skills
from services.skill_recommender import recommend_skills

load_dotenv()

app = Flask(__name__)
CORS(app)
app.logger.setLevel(logging.INFO)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE_DIR)
FRONTEND_DIR = os.path.join(PROJECT_ROOT, "frontend")

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "internship_chatbot"),
}
MAX_MESSAGE_LENGTH = int(os.getenv("MAX_MESSAGE_LENGTH", "800"))

def create_pool():
    return pooling.MySQLConnectionPool(
        pool_name="crelon_pool",
        pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
        pool_reset_session=True,
        **DB_CONFIG,
    )


def ensure_database_exists():
    try:
        bootstrap_conn = mysql.connector.connect(
            host=DB_CONFIG["host"],
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
        )
        bootstrap_cursor = bootstrap_conn.cursor()
        bootstrap_cursor.execute(f"CREATE DATABASE IF NOT EXISTS {DB_CONFIG['database']}")
        bootstrap_conn.commit()
        bootstrap_cursor.close()
        bootstrap_conn.close()
    except MySQLError:
        app.logger.exception("Failed to auto-create database '%s'", DB_CONFIG["database"])
        raise


try:
    db_pool = create_pool()
except MySQLError as db_error:
    if "Unknown database" in str(db_error):
        ensure_database_exists()
        db_pool = create_pool()
    else:
        raise


def get_db_connection():
    return db_pool.get_connection()


def parse_json_body():
    if not request.is_json:
        return None, (jsonify({"error": "Request body must be valid JSON"}), 400)
    return request.get_json(silent=True) or {}, None


def normalize_skill_list(raw_skills):
    if isinstance(raw_skills, str):
        raw_skills = raw_skills.split(",")

    if not isinstance(raw_skills, list):
        return []

    cleaned = []
    seen = set()
    for item in raw_skills:
        skill = str(item).strip().lower()
        if not skill or skill in seen:
            continue
        seen.add(skill)
        cleaned.append(skill)

    return cleaned


def safe_int(value, default_value, min_value=None, max_value=None):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default_value

    if min_value is not None:
        parsed = max(parsed, min_value)
    if max_value is not None:
        parsed = min(parsed, max_value)
    return parsed


def format_internship_response(recommendations):
    lines = ["Here are internships I found for you:"]
    for rec in recommendations:
        matched = ", ".join(rec.get("matched_skills", [])) or "No direct skill match"
        missing = ", ".join(rec.get("missing_skills", [])) or "None"
        term_hits = ", ".join(rec.get("text_match", []))
        text_part = f", related to: {term_hits}" if term_hits else ""
        lines.append(
            f"- {rec['title']} at {rec['company_name']} (score: {rec['score']}, matched: {matched}, suggested next skills: {missing}{text_part})"
        )
    return "\n".join(lines)


def init_db():
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_sessions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )

    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id INT NOT NULL,
            sender VARCHAR(20) NOT NULL,
            message TEXT NOT NULL,
            intent VARCHAR(50) DEFAULT 'unknown',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
        )
        """
    )

    for ddl in [
        "ALTER TABLE chat_messages ADD COLUMN intent VARCHAR(50) DEFAULT 'unknown'",
        "CREATE INDEX idx_chat_messages_session_time ON chat_messages (session_id, created_at)",
        "CREATE INDEX idx_chat_messages_intent ON chat_messages (intent)",
    ]:
        try:
            cursor.execute(ddl)
        except MySQLError:
            pass

    connection.commit()
    ensure_faq_table(connection)
    ensure_analytics_table(connection)

    cursor.close()
    connection.close()


init_db()


@app.before_request
def track_request_start():
    request._start_time = time.time()


@app.after_request
def add_common_headers(response):
    elapsed = 0.0
    if hasattr(request, "_start_time"):
        elapsed = (time.time() - request._start_time) * 1000.0
    response.headers["X-Response-Time-ms"] = f"{elapsed:.2f}"
    response.headers["X-Assistant-Role"] = "Crelon-Internship-Assistant"
    return response


@app.errorhandler(MySQLError)
def handle_db_error(err):
    app.logger.exception("Database error: %s", str(err))
    return jsonify({"error": "Database operation failed. Please try again."}), 500


@app.errorhandler(Exception)
def handle_general_error(err):
    if isinstance(err, HTTPException):
        return jsonify({"error": err.description}), err.code
    app.logger.exception("Unexpected server error: %s", str(err))
    return jsonify({"error": "Something went wrong. Please try again later."}), 500


@app.route("/health", methods=["GET"])
def health():
    connection = get_db_connection()
    missing_tables = get_missing_tables(connection)
    connection.close()

    return jsonify(
        {
            "status": "Backend is running",
            "assistant": "Crelon Internship Assistant",
            "db": "ok" if not missing_tables else "missing_schema",
            "missing_tables": missing_tables,
        }
    )


@app.route("/", methods=["GET"])
def frontend_index():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.route("/frontend/<path:filename>", methods=["GET"])
def frontend_assets(filename):
    return send_from_directory(FRONTEND_DIR, filename)


@app.route("/internships", methods=["GET"])
def get_internships():
    limit = safe_int(request.args.get("limit"), 20, min_value=1, max_value=100)
    offset = safe_int(request.args.get("offset"), 0, min_value=0)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT i.id, i.title, i.location, i.stipend, sp.company_name
        FROM internships i
        JOIN startup_profiles sp ON i.startup_id = sp.id
        ORDER BY i.id DESC
        LIMIT %s OFFSET %s
        """,
        (limit, offset),
    )
    internships = cursor.fetchall()
    cursor.close()
    connection.close()

    return jsonify({"count": len(internships), "items": internships, "limit": limit, "offset": offset})


@app.route("/recommend", methods=["POST"])
def recommend():
    data, err = parse_json_body()
    if err:
        return err

    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"message too long (max {MAX_MESSAGE_LENGTH} characters)"}), 400

    connection = get_db_connection()
    user_skills = extract_skills(message, connection)
    user_domains = [d["domain_name"] for d in detect_domains(message, connection)]
    query_terms = extract_query_terms(message)
    recommendations = recommend_internships(user_skills, connection, user_domains=user_domains, query_terms=query_terms, limit=5)

    skill_suggestions = None
    if not recommendations or len(user_skills) < 2:
        skill_suggestions = recommend_skills(message, connection, limit=8)

    connection.close()

    return jsonify(
        {
            "skills": user_skills,
            "domains": user_domains,
            "query_terms": query_terms,
            "recommendations": recommendations,
            "skill_suggestions": skill_suggestions,
        }
    )


@app.route("/chat/message", methods=["POST"])
def chat_message():
    data, err = parse_json_body()
    if err:
        return err

    message = (data.get("message") or "").strip()
    if not message:
        return jsonify({"error": "message is required"}), 400
    if len(message) > MAX_MESSAGE_LENGTH:
        return jsonify({"error": f"message too long (max {MAX_MESSAGE_LENGTH} characters)"}), 400

    session_id = data.get("session_id")
    user_id = safe_int(data.get("user_id"), 1, min_value=1)
    intent = detect_intent(message)

    connection = get_db_connection()
    cursor = connection.cursor()

    if not session_id:
        cursor.execute("INSERT INTO chat_sessions (user_id) VALUES (%s)", (user_id,))
        session_id = cursor.lastrowid

    if intent == "greeting":
        response_text = greeting_response()
    elif intent == "help":
        response_text = HELP_MENU
    elif intent == "gratitude":
        response_text = gratitude_response()
    elif intent == "small_talk":
        response_text = small_talk_response()
    elif intent == "platform_guidance":
        response_text = platform_guidance_response(message)
    elif intent == "faq":
        faq_answer = get_faq_answer(message, connection)
        response_text = faq_answer or (
            "I can answer common Crelon platform questions. Ask things like "
            "'How do I apply?', 'How can startups match candidates?', or type 'help'."
        )
    elif intent == "skill_advice":
        details = recommend_skills(message, connection)
        suggestions = details.get("suggested_skills", [])
        if suggestions:
            domain_text = ", ".join(details.get("detected_domains", [])) or "general"
            lines = [f"Suggested skills for {domain_text}:"]
            for item in suggestions:
                lines.append(f"- {item['skill']} ({item['domain']})")
            response_text = "\n".join(lines)
        else:
            response_text = "Please mention your target domain (for example: software, data science, electronics, business)."
    elif intent == "candidate_matching":
        required_skills = extract_skills(message, connection)
        if not required_skills:
            response_text = "For startup matching, share required skills like 'python, react, sql, communication'."
        else:
            matches = match_candidates(required_skills, connection, limit=5)
            if not matches:
                response_text = "No strong candidate matches right now. Try broader or alternate skills."
            else:
                lines = ["Top candidate matches:"]
                for match in matches:
                    matched = ", ".join(match["matched_skills"])
                    lines.append(f"- {match['name']} (score: {match['score']}, matched: {matched})")
                response_text = "\n".join(lines)
    elif intent == "internship_recommendation":
        skills = extract_skills(message, connection)
        domains = [d["domain_name"] for d in detect_domains(message, connection)]
        query_terms = extract_query_terms(message)
        recommendations = recommend_internships(skills, connection, user_domains=domains, query_terms=query_terms, limit=5)
        if not recommendations:
            response_text = (
                "I could not find close matches yet. Try adding details like domain, preferred role, "
                "tools, or interests (for example: marketing, CAD, finance, AI, design, sales)."
            )
        else:
            response_text = format_internship_response(recommendations)
    else:
        response_text = (
            "I am Crelon Internship Assistant. I can help with internships, skills, platform FAQs, "
            "startup candidate matching, and platform guidance. Type 'help' to view options, or reply with 1-5."
        )

    cursor.execute(
        """
        INSERT INTO chat_messages (session_id, sender, message, intent)
        VALUES (%s, %s, %s, %s)
        """,
        (session_id, "user", message, intent),
    )
    cursor.execute(
        """
        INSERT INTO chat_messages (session_id, sender, message, intent)
        VALUES (%s, %s, %s, %s)
        """,
        (session_id, "bot", response_text, intent),
    )
    connection.commit()

    log_chat_event(
        connection,
        session_id=session_id,
        event_type="chat_exchange",
        intent=intent,
        metadata={"message_length": len(message)},
    )

    cursor.close()
    connection.close()

    return jsonify({"session_id": session_id, "intent": intent, "response": response_text})


@app.route("/chat/history", methods=["GET"])
def chat_history():
    session_id = request.args.get("session_id")
    limit = safe_int(request.args.get("limit"), 100, min_value=1, max_value=500)
    offset = safe_int(request.args.get("offset"), 0, min_value=0)

    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if session_id:
        cursor.execute(
            """
            SELECT sender, message, intent, created_at
            FROM chat_messages
            WHERE session_id = %s
            ORDER BY created_at ASC
            LIMIT %s OFFSET %s
            """,
            (session_id, limit, offset),
        )
    else:
        cursor.execute(
            """
            SELECT sender, message, intent, created_at
            FROM chat_messages
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
            """,
            (limit, offset),
        )

    messages = cursor.fetchall()
    cursor.close()
    connection.close()
    return jsonify({"count": len(messages), "items": messages})


@app.route("/chat/analytics", methods=["GET"])
def chat_analytics():
    days = safe_int(request.args.get("days"), 7, min_value=1, max_value=90)
    connection = get_db_connection()
    summary = get_analytics_summary(connection, days=days)
    connection.close()
    return jsonify(summary)


@app.route("/chat/help", methods=["GET"])
def chat_help():
    return jsonify({"help": HELP_MENU})


@app.route("/faqs", methods=["GET"])
def list_faqs():
    connection = get_db_connection()
    faqs = get_all_faqs(connection)
    connection.close()
    return jsonify({"faqs": faqs})


@app.route("/faqs", methods=["POST"])
def create_faq():
    data, err = parse_json_body()
    if err:
        return err

    question = (data.get("question") or "").strip()
    answer = (data.get("answer") or "").strip()

    if not question or not answer:
        return jsonify({"error": "Both question and answer are required"}), 400

    connection = get_db_connection()
    new_id = add_faq(question, answer, connection)
    connection.close()
    return jsonify({"message": "FAQ added", "id": new_id}), 201


@app.route("/startup/match", methods=["POST"])
def match_students():
    data, err = parse_json_body()
    if err:
        return err

    required_skills = normalize_skill_list(data.get("skills", []))

    if not required_skills:
        return jsonify({"error": "skills must be a non-empty list or comma separated string"}), 400

    connection = get_db_connection()
    matches = match_candidates(required_skills, connection)
    connection.close()

    return jsonify({"required_skills": required_skills, "matched_students": matches, "count": len(matches)})


if __name__ == "__main__":
    app.run(debug=True)













