CATEGORY_KEYWORDS = {
    "AI": ("chatgpt", "openai", " ai ", "llm", "sora", "midjourney", "claude", "gemini"),
    "Sports": ("football", "cricket", "nba", "fifa", "match", "ipl", "soccer", "tennis"),
    "Finance": ("stock", "crypto", "bitcoin", "trading", "bank", "price", "market"),
    "Entertainment": ("movie", "song", "celebrity", "netflix", "actor", "music", "trailer"),
    "Gaming": ("game", "roblox", "minecraft", "fortnite", "xbox", "playstation"),
    "Health": ("fitness", "diet", "weight loss", "workout", "health", "doctor"),
    "Education": ("exam", "result", "school", "college", "cbse", "university", "course"),
    "Tech": ("iphone", "android", "windows", "app", "software", "laptop", "phone"),
    "Politics": ("election", "president", "prime minister", "government", "vote", "policy"),
}


def classify_category(topic: str) -> str:
    text = f" {topic.lower()} "
    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            return category
    return "General"


def growth_status(score: float | None, hint: str | None = None) -> str:
    if hint in {"exploding", "rising", "stable", "declining", "unknown"}:
        return hint
    if score is None:
        return "unknown"
    if score >= 80:
        return "exploding"
    if score >= 50:
        return "rising"
    if score >= 20:
        return "stable"
    return "declining"
