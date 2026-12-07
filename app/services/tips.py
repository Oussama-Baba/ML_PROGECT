"""Personalized well-being tips based on the student's answers and the model explanation."""

TIPS = {
    "sleep_hours": ("bi-moon-stars", "Improve your sleep",
                    "Aim for 7-8 hours. Keep a fixed bedtime and put screens away 30 minutes before sleeping."),
    "academic_pressure": ("bi-journal-check", "Manage academic pressure",
                          "Break big tasks into small steps, use a weekly planner, and talk to your teachers early "
                          "when you fall behind."),
    "financial_stress": ("bi-wallet2", "Reduce financial stress",
                         "Ask your university about scholarships, grants or student-aid offices. A simple monthly "
                         "budget also helps."),
    "diet_score": ("bi-egg-fried", "Eat more regularly",
                   "Regular meals with fruit, vegetables and water help your energy and mood."),
    "study_hours": ("bi-hourglass-split", "Balance study time",
                    "Use focused sessions (for example 50 minutes of work, 10 minutes of rest) and protect time "
                    "for rest and friends."),
    "study_satisfaction": ("bi-emoji-smile", "Reconnect with your studies",
                           "Join a study group or talk to an academic advisor about what you find hard or boring."),
}
GENERAL = [
    ("bi-people", "Stay connected", "Talk regularly with friends or family. Sharing how you feel lightens the load."),
    ("bi-bicycle", "Move your body", "30 minutes of walking or sport a few times a week is good for mood."),
]


def build_tips(contributions, inputs):
    tips = []
    for c in contributions:
        if c["impact"] > 0 and c["key"] in TIPS and len(tips) < 4:
            icon, title, text = TIPS[c["key"]]
            tips.append({"icon": icon, "title": title, "text": text})
    for icon, title, text in GENERAL:
        if len(tips) < 4:
            tips.append({"icon": icon, "title": title, "text": text})
    return tips
