import re

# Улучшенное регулярное выражение: ищем @username, email или ссылки на linkedin
CONTACT_RE = re.compile(
    r"(@[a-zA-Z0-9_]{5,}|[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}|https?://(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+)"
)

BLACKLIST = [
    "курс", "обучение", "вебинар",
    "подписывайся", "акция", "реклама"
]

def extract_contact(text: str) -> str | None:
    # Ищем все совпадения
    matches = CONTACT_RE.findall(text)
    if matches:
        # Возвращаем все найденные контакты через запятую
        return ", ".join(matches)
    return None

def is_relevant(text: str) -> bool:
    t = text.lower()
    if any(b in t for b in BLACKLIST):
        return False

    keywords = [
        'developer', 'разработчик', 'qa', 'engineer', 'analyst', 
        'designer', 'дизайнер', 'ux', 'ui', 'product', 'owner'
    ]
    return any(k in t for k in keywords)