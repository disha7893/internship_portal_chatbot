def match_candidates(required_skills, db, limit=10):
    required = {s.lower().strip() for s in (required_skills or []) if s}
    if not required:
        return []

    cursor = db.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT
            sp.id AS student_id,
            u.name,
            GROUP_CONCAT(DISTINCT LOWER(s.skill_name) SEPARATOR ',') AS skills_csv
        FROM student_profiles sp
        JOIN users u ON sp.user_id = u.id
        LEFT JOIN student_skills ss ON ss.student_id = sp.id
        LEFT JOIN skills s ON s.id = ss.skill_id
        GROUP BY sp.id, u.name
        """
    )

    results = []
    for row in cursor.fetchall():
        skill_csv = row.get("skills_csv") or ""
        student_skills = {s.strip() for s in skill_csv.split(",") if s.strip()}

        matched_skills = sorted(student_skills.intersection(required))
        if not matched_skills:
            continue

        missing_skills = sorted(required.difference(student_skills))
        score = len(matched_skills) / len(required)

        results.append(
            {
                "student_id": row["student_id"],
                "name": row["name"],
                "score": round(score, 3),
                "matched_skills": matched_skills,
                "missing_skills": missing_skills[:5],
            }
        )

    results.sort(key=lambda x: (x["score"], len(x["matched_skills"])), reverse=True)
    return results[:limit]
