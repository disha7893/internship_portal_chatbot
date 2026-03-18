REQUIRED_TABLES = [
    "users",
    "student_profiles",
    "student_skills",
    "skills",
    "skill_domains",
    "domain_skills",
    "startup_profiles",
    "internships",
    "internship_skills",
    "faqs",
    "chat_sessions",
    "chat_messages",
    "chat_analytics",
]


def get_missing_tables(db, table_names=None):
    table_names = table_names or REQUIRED_TABLES
    cursor = db.cursor()

    missing = []
    for table_name in table_names:
        cursor.execute(
            """
            SELECT COUNT(*) FROM information_schema.tables
            WHERE table_schema = DATABASE() AND table_name = %s
            """,
            (table_name,),
        )
        exists = cursor.fetchone()[0] > 0
        if not exists:
            missing.append(table_name)

    return missing
