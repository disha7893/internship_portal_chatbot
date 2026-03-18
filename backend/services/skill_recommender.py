from services.intent_service import detect_domains, extract_skills, normalize_text


def recommend_skills(message, db, limit=12):
    message = normalize_text(message)
    detected_domains = detect_domains(message, db)
    existing_skills = set(extract_skills(message, db))

    cursor = db.cursor(dictionary=True)

    if detected_domains:
        domain_ids = [d["id"] for d in detected_domains]
        placeholders = ",".join(["%s"] * len(domain_ids))
        cursor.execute(
            f"""
            SELECT DISTINCT s.skill_name, sd.domain_name
            FROM domain_skills ds
            JOIN skills s ON ds.skill_id = s.id
            JOIN skill_domains sd ON ds.domain_id = sd.id
            WHERE ds.domain_id IN ({placeholders})
            ORDER BY s.skill_name
            """,
            tuple(domain_ids),
        )
    else:
        cursor.execute(
            """
            SELECT DISTINCT s.skill_name, sd.domain_name
            FROM domain_skills ds
            JOIN skills s ON ds.skill_id = s.id
            JOIN skill_domains sd ON ds.domain_id = sd.id
            ORDER BY s.skill_name
            LIMIT 40
            """
        )

    rows = cursor.fetchall()
    suggestions = []
    for row in rows:
        skill_name = row["skill_name"].strip()
        if skill_name.lower() in existing_skills:
            continue
        suggestions.append(
            {
                "skill": skill_name,
                "domain": row["domain_name"],
            }
        )

    return {
        "detected_domains": [d["domain_name"] for d in detected_domains],
        "existing_skills": sorted(existing_skills),
        "suggested_skills": suggestions[:limit],
    }
