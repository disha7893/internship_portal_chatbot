HELP_MENU = """Crelon Internship Assistant Help
1) Find internships: "I want internships in marketing", "show AI internships", "mechanical roles in Pune"
2) Get skill suggestions: "suggest skills for finance", "what should I learn for design internships?"
3) Platform FAQs: "how do I apply on Crelon?"
4) Startup candidate matching: use /startup/match with required skills
5) Platform guidance: "how to improve my profile?"
"""


def greeting_response():
    return (
        "Hi! I am your Crelon Internship Assistant. I can help with internships, "
        "skill suggestions, FAQs, startup candidate matching, and platform guidance. "
        "Type 'help' to see examples."
    )


def small_talk_response():
    return (
        "I am here and ready to help you with Crelon platform tasks. "
        "Share your skills or ask for help menu to get started."
    )


def gratitude_response():
    return "Happy to help. Ask anytime for internships, skills, FAQs, or startup hiring support."


def platform_guidance_response(message):
    text = (message or "").lower()

    if "profile" in text:
        return (
            "To improve your Crelon profile: add core skills, projects, resume, "
            "and preferred internship domain so matching quality improves."
        )
    if "apply" in text:
        return (
            "To apply: open internship listings, review requirements, and submit your profile. "
            "Keep your skills updated so recommendations stay relevant."
        )
    if "startup" in text or "hire" in text:
        return (
            "Startups can use /startup/match with required skills to discover top-fit students, "
            "including match score and missing-skill insights."
        )

    return (
        "Crelon supports both students and startups: discover internships, build skills, "
        "get FAQs, and match candidates by domain and skill fit."
    )
