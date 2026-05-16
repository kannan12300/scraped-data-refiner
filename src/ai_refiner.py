import json
from typing import Any

from src.logger import get_logger


def maybe_ai_refine(
    record: dict[str, Any],
    openai_api_key: str,
    enabled: bool,
) -> dict[str, Any]:
    if not enabled or not openai_api_key:
        return record

    logger = get_logger(__name__)
    try:
        from openai import OpenAI

        client = OpenAI(api_key=openai_api_key)
        prompt = {
            "raw_topic": record["raw_topic"],
            "normalized_topic": record["normalized_topic"],
            "category": record["category"],
            "region": record["region"],
        }
        response = client.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Improve this trend refinement. Return compact JSON only with "
                        "normalized_topic, category, and explanation. Use broad categories only."
                    ),
                },
                {"role": "user", "content": json.dumps(prompt)},
            ],
            temperature=0.1,
            timeout=20,
        )
        content = response.choices[0].message.content or "{}"
        improved = json.loads(content)
        for key in ("normalized_topic", "category", "explanation"):
            if improved.get(key):
                record[key] = str(improved[key]).strip()
    except Exception as exc:
        logger.warning("AI refinement failed for %s: %s", record.get("raw_topic"), exc)

    return record
