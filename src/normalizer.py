import re
from datetime import datetime, timezone
from typing import Any

from src.classifier import classify_category, growth_status


PUNCTUATION_RE = re.compile(r"[^a-z0-9\s]")
SPACE_RE = re.compile(r"\s+")

TOPIC_ALIASES = (
    (("chatgpt image", "chatgpt images", "image generator", "ai image", "midjourney"), "AI Image Generation"),
    (("sora ai", "openai sora", "ai video", "video generator"), "AI Video Generation"),
    (("chatgpt", "openai gpt", "gpt-4", "gpt 4", "gpt-5", "gpt 5"), "ChatGPT"),
    (("bitcoin", "btc"), "Bitcoin"),
    (("ipl", "indian premier league"), "IPL Cricket"),
)


def clean_topic(topic: str) -> str:
    text = topic.lower().strip()
    text = PUNCTUATION_RE.sub(" ", text)
    text = SPACE_RE.sub(" ", text).strip()
    return text


def normalize_topic(topic: str) -> str:
    cleaned = clean_topic(topic)
    for phrases, normalized in TOPIC_ALIASES:
        if any(phrase in cleaned for phrase in phrases):
            return normalized
    return cleaned.title() if cleaned else "Unknown"


def normalize_region(region: Any) -> str:
    if region in (None, ""):
        return "Unknown"
    text = str(region).strip()
    return text.upper() if len(text) <= 3 else text.title()


def estimate_score(score: float | None) -> float | None:
    if score is None:
        return None
    return max(0.0, min(float(score), 100.0))


def make_explanation(normalized_topic: str, category: str, growth: str, region: str) -> str:
    region_text = "globally" if region == "Unknown" else f"in {region}"
    article = "an" if category[:1].lower() in {"a", "e", "i", "o", "u"} else "a"
    if growth == "unknown":
        return f"{normalized_topic} appears in raw trend data {region_text} and is grouped under {category}."
    return f"{normalized_topic} is {article} {category} trend {region_text} with {growth} interest."


def refine_records(
    records: list[dict[str, Any]],
    limit: int | None = None,
    region: str | None = None,
    openai_api_key: str = "",
    use_ai_refinement: bool = False,
) -> tuple[list[dict[str, Any]], int]:
    from src.ai_refiner import maybe_ai_refine

    processed_at = datetime.now(timezone.utc).isoformat()
    refined: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    duplicates = 0

    for record in records:
        raw_region = normalize_region(record.get("region"))
        if region and raw_region.upper() != region.upper():
            continue

        normalized = normalize_topic(str(record.get("raw_topic", "")))
        key = (normalized.lower(), raw_region.upper())
        if key in seen:
            duplicates += 1
            continue
        seen.add(key)

        score = estimate_score(record.get("trend_score"))
        category = classify_category(normalized)
        growth = growth_status(score, record.get("growth_hint"))

        refined_record = {
            "source_raw_id": record.get("source_raw_id"),
            "raw_topic": record.get("raw_topic"),
            "normalized_topic": normalized,
            "category": category,
            "region": raw_region,
            "trend_score": score,
            "growth_status": growth,
            "explanation": make_explanation(normalized, category, growth, raw_region),
            "source_file": record.get("source_file"),
            "processed_at": processed_at,
        }
        refined.append(maybe_ai_refine(refined_record, openai_api_key, use_ai_refinement))

        if limit and len(refined) >= limit:
            break

    return refined, duplicates
