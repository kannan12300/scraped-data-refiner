from src.normalizer import clean_topic, normalize_topic, refine_records


def test_clean_topic_removes_extra_punctuation_and_spaces():
    assert clean_topic("  ChatGPT!!!   Images  ") == "chatgpt images"


def test_normalize_topic_groups_ai_image_generation():
    assert normalize_topic("chatgpt image generator") == "AI Image Generation"
    assert normalize_topic("ai image maker") == "AI Image Generation"


def test_refine_records_removes_duplicate_normalized_topics():
    records = [
        {"raw_topic": "chatgpt images", "trend_score": 90, "region": "us", "source_file": "a.json"},
        {"raw_topic": "chatgpt image generator", "trend_score": 70, "region": "US", "source_file": "a.json"},
    ]

    refined, duplicates = refine_records(records)

    assert len(refined) == 1
    assert duplicates == 1
    assert refined[0]["normalized_topic"] == "AI Image Generation"
    assert refined[0]["growth_status"] == "exploding"
