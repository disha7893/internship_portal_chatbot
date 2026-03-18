import mysql.connector

DEFAULT_FAQS = [
    {
        "question": "How can I apply for internships on Crelon?",
        "answer": "Go to /internships, choose a role, and apply via the internship portal with your profile details."
    },
    {
        "question": "What skills are needed for a software engineering internship?",
        "answer": "Common skills: Python, Java, SQL, Git, problem-solving, and basic data structures."
    },
    {
        "question": "How does the AI recommendation work?",
        "answer": "The bot analyzes your message to extract skills and recommends internships that match those skills."
    },
    {
        "question": "Can I get personalized internship matches?",
        "answer": "Yes, provide your top skills and goals and use /startup/match with required skills to find candidates/startups."
    },
    {
        "question": "How often are internships updated?",
        "answer": "Internship listings are refreshed daily; check /internships for latest opportunities."
    },
    {
        "question": "How do I apply for an internship?",
        "answer": "Go to the internships section, open a role, review requirements, and submit your application from your Crelon profile."
    },
    {
        "question": "How do I update my profile?",
        "answer": "Open your profile settings, edit your education, projects, skills, and preferences, then save changes."
    },
    {
        "question": "How do I track my applications?",
        "answer": "You can track each application from your applications dashboard where status updates are shown."
    },
    {
        "question": "How do I add skills to my profile?",
        "answer": "Go to profile -> skills, add your technical and soft skills, and save to improve recommendations."
    },
    {
        "question": "How do I upload my resume?",
        "answer": "In your profile, use the resume upload option, choose your file (PDF recommended), and save."
    },
    {
        "question": "How do I contact a startup?",
        "answer": "Open the startup or internship page and use the available contact or messaging option to connect."
    },
    {
        "question": "What if my application is rejected?",
        "answer": "Review required skills, update your profile and resume, build missing skills, and apply to similar roles again."
    },
    {
        "question": "How can startups post internships?",
        "answer": "Startups can create an internship listing from their startup dashboard by adding role, skills, stipend, and timeline."
    },
    {
        "question": "How do I shortlist candidates?",
        "answer": "Use candidate filters or skill matching tools to rank applicants, then mark selected profiles as shortlisted."
    },
    {
        "question": "How do I contact students?",
        "answer": "From the candidate list or application view, use the platform messaging/contact feature to reach students."
    },
    {
        "question": "How do I edit an internship listing?",
        "answer": "Go to your startup dashboard, open the listing, update details, and save to publish the latest version."
    },
    {
        "question": "How do I close an internship posting?",
        "answer": "In your startup dashboard, open the internship and mark it as closed to stop new applications."
    },
    {
        "question": "What is Crelon?",
        "answer": "Crelon is an internship and talent-matching platform that connects students with startups."
    },
    {
        "question": "Is Crelon free for students?",
        "answer": "Yes, Crelon is free for students to create profiles, discover internships, and apply."
    },
    {
        "question": "How are internships recommended?",
        "answer": "Recommendations are based on your skills, domain interests, and internship requirement matching."
    },
    {
        "question": "How does candidate matching work?",
        "answer": "Candidate matching compares required startup skills with student profiles and ranks candidates by match score."
    }
]

def ensure_faq_table(db):
    cursor = db.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS faqs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            question TEXT NOT NULL,
            answer TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    db.commit()

    cursor.execute("SELECT question FROM faqs")
    existing_questions = {row[0].strip().lower() for row in cursor.fetchall() if row and row[0]}

    inserted_any = False
    for faq in DEFAULT_FAQS:
        question_key = faq["question"].strip().lower()
        if question_key in existing_questions:
            continue
        cursor.execute(
            "INSERT INTO faqs (question, answer) VALUES (%s, %s)",
            (faq["question"], faq["answer"])
        )
        inserted_any = True

    if inserted_any:
        db.commit()

    try:
        cursor.execute("ALTER TABLE faqs ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP")
        db.commit()
    except mysql.connector.Error:
        pass


def get_all_faqs(db):
    ensure_faq_table(db)
    cursor = db.cursor(dictionary=True)
    cursor.execute("SELECT id, question, answer FROM faqs ORDER BY created_at DESC")
    return cursor.fetchall()


def add_faq(question, answer, db):
    ensure_faq_table(db)
    cursor = db.cursor()
    cursor.execute(
        "INSERT INTO faqs (question, answer) VALUES (%s, %s)",
        (question.strip(), answer.strip())
    )
    db.commit()
    return cursor.lastrowid


def get_faq_answer(message, db):
    message = message.lower()
    faqs = get_all_faqs(db)

    for faq in faqs:
        q_str = faq["question"].lower()
        if q_str in message or any(word in message for word in q_str.split() if len(word) > 3):
            return faq["answer"]

    for faq in DEFAULT_FAQS:
        if faq["question"].lower() in message:
            return faq["answer"]

    return None
