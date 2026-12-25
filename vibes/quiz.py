QUESTIONS = [
    ("energy", "A free evening looks like", ["Out with a group", "One close friend", "Time alone"]),
    ("clock", "You work best", ["Early morning", "Afternoon", "Late night"]),
    ("plans", "Your weekend is", ["Fully planned", "Loosely planned", "Decided on the spot"]),
    ("talk", "You prefer conversations that are", ["Deep", "Funny", "Practical"]),
    ("study", "Before an exam you", ["Start early", "Study in a group", "Cram the night before"]),
    ("food", "After class you pick", ["Street food", "A cafe", "Home food"]),
    ("trip", "Your ideal trip", ["Hills", "Sea", "A new city"]),
    ("conflict", "When upset you", ["Talk right away", "Cool down first", "Let it go"]),
]
INTERESTS = [
    "Music", "Movies", "Books", "Gaming", "Sports", "Travel",
    "Food", "Coding", "Photography", "Art", "Volunteering", "Fitness",
]


def score(a, b):
    """0-100: 70% from matching answers, 30% from overlapping interests."""
    same = sum(a.answers.get(k) == b.answers.get(k) for k, _, _ in QUESTIONS) / len(QUESTIONS)
    mine, theirs = set(a.interests), set(b.interests)
    overlap = len(mine & theirs) / len(mine | theirs) if mine | theirs else 0
    return round(70 * same + 30 * overlap)
