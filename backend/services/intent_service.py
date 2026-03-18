import re


DOMAIN_KEYWORDS = {
    "software": ["software", "cse", "computer science", "it", "coding", "programming"],
    "data science": ["data", "ai", "ml", "analytics", "machine learning", "data science"],
    "electronics": ["ece", "electronics", "embedded", "iot", "vlsi", "robotics"],
    "mechanical": ["mechanical", "cad", "solidworks", "automobile", "manufacturing"],
    "civil": ["civil", "construction", "autocad", "structural", "surveying"],
    "business": ["bba", "mba", "business", "marketing", "sales", "operations", "hr"],
    "design": ["ui", "ux", "design", "figma", "graphic", "product design"],
    "finance": ["finance", "accounting", "investment", "economics", "banking"],
    "biotech": ["biotech", "biology", "bioinformatics", "genetics", "life science"],
}


def normalize_text(text):
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def contains_term(message, term):
    term = normalize_text(term)
    if not term:
        return False
    if " " in term:
        return term in message
    return re.search(rf"\b{re.escape(term)}\b", message) is not None


def extract_query_terms(message):
    message = normalize_text(message)
    if not message:
        return []

    stop_words = {
        "i", "me", "my", "for", "with", "want", "need", "an", "a", "the", "to", "of", "in",
        "on", "at", "and", "or", "is", "are", "can", "you", "please", "find", "show", "give",
        "internship", "internships", "job", "jobs", "role", "roles", "recommend", "recommended",
        "help", "skills", "skill", "about",
    }
    tokens = re.findall(r"[a-z0-9+#.]+", message)
    terms = [t for t in tokens if len(t) > 1 and t not in stop_words]
    return sorted(set(terms))


def detect_intent(message):
    message = normalize_text(message)

    if not message:
        return "help"

    # Support menu-number style inputs from help text.
    if re.fullmatch(r"[1-5][\)\.]?", message):
        option_map = {
            "1": "internship_recommendation",
            "2": "skill_advice",
            "3": "faq",
            "4": "candidate_matching",
            "5": "platform_guidance",
        }
        return option_map[message[0]]

    if any(contains_term(message, word) for word in ["hi", "hello", "hey", "good morning", "good evening"]):
        return "greeting"

    if any(contains_term(message, word) for word in ["help", "menu", "options", "what can you do", "commands"]):
        return "help"

    if any(contains_term(message, word) for word in ["thank you", "thanks", "thx"]):
        return "gratitude"

    if any(contains_term(message, word) for word in ["small talk", "how are you", "who are you"]):
        return "small_talk"

    if any(contains_term(message, word) for word in ["startup", "candidate", "hire", "hiring", "match student", "find talent"]):
        return "candidate_matching"

    if any(contains_term(message, word) for word in ["how to use", "profile", "apply", "dashboard", "platform", "crelon"]):
        return "platform_guidance"

    if any(contains_term(message, word) for word in ["learn", "skill", "upskill", "roadmap"]):
        return "skill_advice"

    internship_keywords = ["internship", "recommend", "job", "work", "opportunity", "role"]
    if any(contains_term(message, word) for word in internship_keywords):
        return "internship_recommendation"

    if any(contains_term(message, word) for word in ["faq", "how", "what", "where", "when", "details", "deadline"]):
        return "faq"

    return "unknown"


def extract_skills(message, db):
    message = normalize_text(message)
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT skill_name FROM skills")

    detected_skills = []
    for skill in cursor.fetchall():
        skill_name = skill["skill_name"].lower().strip()
        if skill_name and contains_term(message, skill_name):
            detected_skills.append(skill_name)

    return sorted(set(detected_skills))


def detect_domains(message, db):
    message = normalize_text(message)
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, domain_name FROM skill_domains")
    domains = cursor.fetchall()

    detected = []
    for row in domains:
        domain_name = row["domain_name"].strip().lower()
        keys = set([domain_name])

        for canonical, aliases in DOMAIN_KEYWORDS.items():
            if canonical == domain_name:
                keys.update(aliases)
            elif canonical in domain_name:
                keys.update(aliases)

        if any(contains_term(message, k) for k in keys if k):
            detected.append({"id": row["id"], "domain_name": domain_name})

    return detected
