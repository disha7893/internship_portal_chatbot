import json


def ensure_analytics_table(db):
    cursor = db.cursor()
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS chat_analytics (
            id INT AUTO_INCREMENT PRIMARY KEY,
            session_id INT NULL,
            event_type VARCHAR(50) NOT NULL,
            intent VARCHAR(50) DEFAULT 'unknown',
            metadata JSON NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
        """
    )
    db.commit()


def log_chat_event(db, session_id, event_type, intent="unknown", metadata=None):
    cursor = db.cursor()
    metadata_text = json.dumps(metadata or {})
    cursor.execute(
        """
        INSERT INTO chat_analytics (session_id, event_type, intent, metadata)
        VALUES (%s, %s, %s, %s)
        """,
        (session_id, event_type, intent, metadata_text),
    )
    db.commit()


def get_analytics_summary(db, days=7):
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT intent, COUNT(*) AS total
        FROM chat_analytics
        WHERE created_at >= NOW() - INTERVAL %s DAY
        GROUP BY intent
        ORDER BY total DESC
        """,
        (days,),
    )
    intents = cursor.fetchall()

    cursor.execute(
        """
        SELECT event_type, COUNT(*) AS total
        FROM chat_analytics
        WHERE created_at >= NOW() - INTERVAL %s DAY
        GROUP BY event_type
        ORDER BY total DESC
        """,
        (days,),
    )
    events = cursor.fetchall()

    return {"days": days, "intent_breakdown": intents, "event_breakdown": events}
