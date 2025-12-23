import re

CONTACT_RE = re.compile(
    r"(@[a-zA-Z0-9_]+|[\w\.-]+@[\w\.-]+|\+?\d[\d\s\-]{7,})"
)

BLACKLIST = [
    "курс", "обучение", "вебинар",
    "подписывайся", "акция", "реклама"
]

def extract_contact(text: str) -> str | None:
    m = CONTACT_RE.search(text)
    return m.group(0) if m else None


def is_relevant(text: str) -> bool:
    t = text.lower()
    if any(b in t for b in BLACKLIST):
        return False

    keywords = [
        "вакансия", "ищем", "требуется",
        "developer", "qa", "engineer",
        "manager", "analyst"
    ]
    return any(k in t for k in keywords)
