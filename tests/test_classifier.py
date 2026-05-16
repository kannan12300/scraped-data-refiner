from src.classifier import classify_category, growth_status


def test_classify_category_detects_ai():
    assert classify_category("OpenAI Sora") == "AI"


def test_classify_category_falls_back_to_general():
    assert classify_category("Local Weather") == "General"


def test_growth_status_uses_score_thresholds():
    assert growth_status(90) == "exploding"
    assert growth_status(50) == "rising"
    assert growth_status(20) == "stable"
    assert growth_status(10) == "declining"
    assert growth_status(None) == "unknown"
