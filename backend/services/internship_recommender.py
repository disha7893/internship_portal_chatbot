def recommend_internships(user_skills, db, user_domains=None, query_terms=None, limit=5):
    user_skills = {s.lower().strip() for s in (user_skills or []) if s}
    user_domains = {d.lower().strip() for d in (user_domains or []) if d}
    query_terms = {q.lower().strip() for q in (query_terms or []) if q}

    cursor = db.cursor(dictionary=True)
    cursor.execute(
        """
        SELECT
            i.id,
            i.title,
            i.location,
            i.stipend,
            sp.company_name,
            s.skill_name,
            sd.domain_name
        FROM internships i
        JOIN startup_profiles sp ON i.startup_id = sp.id
        LEFT JOIN internship_skills isk ON isk.internship_id = i.id
        LEFT JOIN skills s ON s.id = isk.skill_id
        LEFT JOIN domain_skills ds ON ds.skill_id = s.id
        LEFT JOIN skill_domains sd ON sd.id = ds.domain_id
        """
    )
    rows = cursor.fetchall()

    grouped = {}
    for row in rows:
        internship_id = row["id"]
        if internship_id not in grouped:
            grouped[internship_id] = {
                "id": internship_id,
                "title": row.get("title"),
                "company_name": row.get("company_name"),
                "location": row.get("location"),
                "stipend": row.get("stipend"),
                "required_skills": set(),
                "domains": set(),
            }

        skill_name = (row.get("skill_name") or "").lower().strip()
        domain_name = (row.get("domain_name") or "").lower().strip()
        if skill_name:
            grouped[internship_id]["required_skills"].add(skill_name)
        if domain_name:
            grouped[internship_id]["domains"].add(domain_name)

    results = []
    for internship in grouped.values():
        required = internship["required_skills"]
        if not required:
            continue

        matched_skills = sorted(required.intersection(user_skills))
        missing_skills = sorted(required.difference(user_skills))[:3]

        skill_score = len(matched_skills) / max(len(required), 1)
        domain_overlap = internship["domains"].intersection(user_domains)
        domain_boost = 0.15 if domain_overlap else 0.0
        searchable = " ".join(
            [
                (internship.get("title") or "").lower(),
                (internship.get("company_name") or "").lower(),
                (internship.get("location") or "").lower(),
                " ".join(required),
                " ".join(internship["domains"]),
            ]
        )
        term_hits = [term for term in query_terms if term and term in searchable]
        text_score = len(term_hits) / max(len(query_terms), 1) if query_terms else 0.0
        text_boost = min(text_score * 0.35, 0.35)

        total_score = min(skill_score + domain_boost + text_boost, 1.0)

        if skill_score > 0 or domain_overlap or text_score > 0:
            results.append(
                {
                    "id": internship["id"],
                    "title": internship["title"],
                    "company_name": internship["company_name"],
                    "location": internship["location"],
                    "stipend": internship["stipend"],
                    "score": round(total_score, 3),
                    "matched_skills": matched_skills,
                    "missing_skills": missing_skills,
                    "domain_fit": sorted(domain_overlap),
                    "text_match": sorted(term_hits)[:5],
                }
            )

    results.sort(key=lambda x: (x["score"], len(x["matched_skills"])), reverse=True)
    return results[:limit]
